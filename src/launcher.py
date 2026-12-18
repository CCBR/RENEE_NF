"""Launcher helpers for legacy FASTQ inputs and reliable Nextflow execution."""

import contextlib
import csv
import datetime
import glob
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import ccbr_tools.pipeline.nextflow
import click
from ccbr_tools.pipeline.util import rename


LEGACY_PIPELINE_OPTIONS = {
    "--star-2-pass-basic",
    "--small-rna",
    "--shared-resources",
    "--sif-cache",
    "--create-nidap-folder",
    "--tmp-dir",
    "--max-jobs",
    "--ref-fa",
    "--ref-gtf",
    "--ref-name",
    "--gtf-ver",
    "--small-genome",
}

# Options that RENEE v2 saved in config.json when initializing an output directory.
SAVED_RUN_OPTIONS = {
    "--input",
    "--genome",
    "--small_rna",
    "--star_2_pass_basic",
    "--create_nidap_folder",
    "--shared_resources",
    "--sif_cache",
    "--tmp_dir",
}
SAVED_RUN_STATE = Path("log") / "launcher_args.json"
DRIVER_WALLTIME = "4-00:00:00"


def split_saved_options(args: tuple[str, ...]) -> tuple[list[str], list[str]]:
    """Separate the analysis options RENEE v2 saved at initialization from the rest."""
    saved, other = [], []
    index = 0
    while index < len(args):
        token = args[index]
        option, equals, _ = token.partition("=")
        if option in LEGACY_PIPELINE_OPTIONS:
            option = "--" + option[2:].replace("-", "_")
        index += 1
        if option not in SAVED_RUN_OPTIONS:
            other.append(token)
            continue
        saved.append(token)
        while (
            not equals
            and index < len(args)
            and not args[index].startswith("-")
            and (option == "--input" or saved[-1] == token)
        ):
            saved.append(args[index])
            index += 1
    return saved, other


def resolve_run_args(
    args: tuple[str, ...],
    output: Path,
    base: Path,
    reinitialize: bool,
    partition: str | None = None,
) -> tuple[list[str], str | None]:
    """Reuse saved analysis options on reruns, as RENEE v2 reused config.json.

    Returns the Nextflow arguments and the task partition: the given partition,
    otherwise the one saved when the output directory was initialized.
    """
    saved_args, other_args = split_saved_options(args)
    state_file = output / SAVED_RUN_STATE
    if reinitialize or not state_file.is_file():
        state = {
            "args": prepare_args(tuple(saved_args), output, base),
            "partition": partition,
        }
        state_file.write_text(json.dumps(state, indent=2) + "\n")
    else:
        click.echo(f"Loading existing pipeline configuration from {state_file}")
        state = json.loads(state_file.read_text())
        if saved_args:
            click.echo(
                "Ignoring analysis options for this initialized output directory "
                f"(use --runmode init to replace them): {shlex.join(saved_args)}",
                err=True,
            )
    return [*state["args"], *prepare_args(tuple(other_args), output, base)], (
        partition or state.get("partition")
    )


@contextlib.contextmanager
def tee_output(log_path: Path):
    """Copy subprocess stdout and stderr to a log file while still displaying them."""
    sys.stdout.flush()
    sys.stderr.flush()
    saved_out, saved_err = os.dup(1), os.dup(2)
    read_fd, write_fd = os.pipe()

    def pump() -> None:
        with (
            os.fdopen(read_fd, "rb") as pipe,
            log_path.open("wb") as log,
            os.fdopen(os.dup(saved_out), "wb") as terminal,
        ):
            for chunk in iter(lambda: pipe.read1(65536), b""):
                terminal.write(chunk)
                terminal.flush()
                log.write(chunk)

    thread = threading.Thread(target=pump)
    thread.start()
    os.dup2(write_fd, 1)
    os.dup2(write_fd, 2)
    os.close(write_fd)
    try:
        yield
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os.dup2(saved_out, 1)
        os.dup2(saved_err, 2)
        thread.join()
        os.close(saved_out)
        os.close(saved_err)


def prepare_args(args: tuple[str, ...], output: Path, base: Path) -> list[str]:
    """Translate legacy flags and FASTQ lists; resolve paths before changing directory."""
    schema = json.loads((base / "nextflow_schema.json").read_text())
    path_options = {"-c", "-config", "-params-file", "-work-dir", "-w"}
    for group in schema["$defs"].values():
        path_options.update(
            f"--{name}"
            for name, spec in group.get("properties", {}).items()
            if spec.get("format") in {"file-path", "directory-path"}
        )
    result = []
    index = 0
    while index < len(args):
        token = args[index]
        option, equals, value = token.partition("=")
        if option in LEGACY_PIPELINE_OPTIONS:
            option = "--" + option[2:].replace("-", "_")
            token = f"{option}{equals}{value}"
        if option == "--input":
            inputs = [value] if equals else []
            index += 1
            while index < len(args) and not args[index].startswith("-"):
                inputs.append(args[index])
                index += 1
            if not inputs:
                raise click.UsageError("--input requires a samplesheet or FASTQ files.")
            if len(inputs) == 1 and inputs[0].endswith(".csv"):
                samplesheet = Path(inputs[0]).expanduser().resolve()
                if not samplesheet.is_file():
                    raise click.BadParameter(f"Samplesheet not found: {samplesheet}")
            else:
                files = []
                for pattern in inputs:
                    matches = sorted(glob.glob(os.path.expanduser(pattern)))
                    if not matches:
                        raise click.BadParameter(f"No FASTQ files match: {pattern}")
                    files.extend(Path(match).absolute() for match in matches)
                samplesheet = output / "log" / "launcher_samplesheet.csv"
                write_samplesheet(files, samplesheet)
            result.extend(["--input", str(samplesheet)])
        elif option == "--genome":
            if not equals:
                index += 1
                if index == len(args) or args[index].startswith("-"):
                    raise click.UsageError(
                        "--genome requires a name or reference config."
                    )
                value = args[index]
            if value.endswith((".json", ".config")):
                source = Path(value).expanduser().resolve()
                if not source.is_file():
                    raise click.BadParameter(f"Genome config not found: {source}")
                config = (
                    import_genome(source, output)
                    if source.suffix == ".json"
                    else source
                )
                result.extend(["-c", str(config), "--genome", source.stem])
            else:
                result.extend(["--genome", value])
            index += 1
        elif option in path_options:
            if not equals:
                index += 1
                if index == len(args) or args[index].startswith("-"):
                    raise click.UsageError(f"{option} requires a path.")
                value = args[index]
            result.extend([option, str(Path(value).expanduser().resolve())])
            index += 1
        else:
            result.append(token)
            index += 1
    return result


def import_genome(source: Path, output: Path) -> Path:
    """Translate a legacy references.rnaseq JSON file into a Nextflow genome preset."""
    keys = {
        "GENOMEFILE": "fasta",
        "GTFFILE": "genes_gtf",
        "GENOME_STARDIR": "star_index",
        "ANNOTATE": "annotate",
        "ANNOTATEISOFORMS": "annotate_isoforms",
        "REFFLAT": "refflat",
        "BEDREF": "bed_ref",
        "GENEINFO": "gene_info",
        "QUALIMAP_INFO": "qualimap_info",
        "KARYOBEDS": "karyobeds",
        "KARYOPLOTER": "karyoploter",
        "RSEMREF": "rsem_ref",
        "RRNALIST": "rrna_list",
        "ORGANISM": "organism",
        "TINREF": "tin_ref",
        "FUSIONBLACKLIST": "fusion_blacklist",
        "FUSIONCYTOBAND": "fusion_cytoband",
        "FUSIONPROTDOMAIN": "fusion_protdomain",
    }
    try:
        legacy = json.loads(source.read_text())["references"]["rnaseq"]
        missing = {
            "GENOMEFILE",
            "GTFFILE",
            "GENEINFO",
            "RSEMREF",
            "ORGANISM",
        } - legacy.keys()
        if missing:
            raise ValueError(
                f"Missing legacy reference fields: {', '.join(sorted(missing))}"
            )
        values = {new: legacy[old] for old, new in keys.items() if legacy.get(old)}
        if not all(isinstance(value, str) for value in values.values()):
            raise ValueError("Reference values must be strings.")
        values = {
            key: value
            if key == "organism"
            else str(Path(os.path.expandvars(value)).expanduser().resolve())
            for key, value in values.items()
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise click.BadParameter(f"Cannot import genome {source}: {error}") from error

    def quote(value: str) -> str:
        """Quote a literal without Groovy interpolation."""
        return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"

    entries = ",\n".join(f"    {key}: {quote(value)}" for key, value in values.items())
    destination = output / "log" / "imported_genome.config"
    destination.write_text(f"params.genomes[{quote(source.stem)}] = [\n{entries}\n]\n")
    return destination


def write_samplesheet(files: list[Path], destination: Path) -> None:
    """Normalize legacy FASTQ names and group mates without renaming the input files."""
    samples = {}
    seen = set()
    for fastq in files:
        try:
            name = rename(fastq.name)
        except NameError as error:
            raise click.BadParameter(str(error)) from error
        match = re.fullmatch(r"(.+)\.R([12])\.fastq\.gz", name)
        if not fastq.is_file() or not match:
            raise click.BadParameter(
                f"Expected an existing sample.R1.fastq.gz or sample.R2.fastq.gz: {fastq}"
            )
        if fastq in seen:
            raise click.BadParameter(f"Duplicate FASTQ input: {fastq}")
        seen.add(fastq)
        sample, mate = match.groups()
        reads = samples.setdefault(sample, {})
        if mate in reads:
            raise click.BadParameter(f"Multiple R{mate} files for sample {sample}")
        reads[mate] = str(fastq.resolve())
    if not samples:
        raise click.BadParameter("No FASTQ inputs provided.")
    paired = any("2" in reads for reads in samples.values())
    for sample, reads in samples.items():
        if "1" not in reads or (paired and "2" not in reads):
            raise click.BadParameter(f"Missing FASTQ mate for sample {sample}")
    with destination.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["sample", "replicate", "fastq_1", "fastq_2"])
        for sample, reads in sorted(samples.items()):
            writer.writerow([sample, "", reads["1"], reads.get("2", "")])


def execute(
    main_path: str,
    output: Path,
    mode: str,
    force_all: bool,
    args: list[str],
    wait: bool = False,
    partition: str | None = None,
    walltime: str | None = None,
    singularity_cache: str | None = None,
) -> None:
    """Validate RENEE's private cache and delegate execution to the shared runner.

    Like RENEE v2, the Singularity cache defaults to <output>/.singularity and
    previews are also written to <output>/dryrun.<timestamp>.log.
    """
    try:
        cache_dir = Path(singularity_cache or output / ".singularity")
        cache_dir = cache_dir.expanduser().resolve()
        cache_dir.mkdir(parents=True, exist_ok=True)
        if cache_dir.stat().st_uid != os.getuid():
            raise click.BadParameter(
                "The private Singularity cache must be owned by you."
            )
        env = {
            "SINGULARITY_CACHEDIR": str(cache_dir),
            "APPTAINER_CACHEDIR": str(cache_dir),
        }
        preview = "-preview" in args
        timestamp = datetime.datetime.now().strftime("%y%m%d%H%M%S")
        log = (
            tee_output(output / f"dryrun.{timestamp}.log")
            if preview
            else contextlib.nullcontext()
        )
        with log:
            ccbr_tools.pipeline.nextflow.run(
                nextfile_path=main_path,
                cwd=output,
                mode=mode,
                force_all=force_all,
                nextflow_args=args,
                pipeline_name="RENEE",
                hpc_memory="4G",
                hpc_walltime=walltime or DRIVER_WALLTIME,
                hpc_partition=partition,
                wait=wait,
                env=env,
                preview=False,
            )
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise click.ClickException(f"Workflow launch failed: {error}") from error


def cache_images(base: Path, destination: Path | None, dry_run: bool) -> None:
    """Populate Nextflow's image cache using the detected cluster profile."""
    # Same cluster profile selection as `renee run`; inspection needs a container
    # engine, so fall back to Singularity when no cluster is detected.
    cluster = ccbr_tools.pipeline.nextflow.get_hpc()
    profile = cluster.name if cluster else "singularity"
    command = [
        "nextflow",
        "inspect",
        str(base / "main.nf"),
        "-profile",
        profile,
        "-format",
        "json",
    ]
    try:
        with tempfile.TemporaryDirectory() as config_dir:
            if destination:
                # Like RENEE v2, check the requested directory and pull any missing
                # images into it, rather than relying on the site image library.
                config = Path(config_dir) / "sif_cache.config"
                quoted = "'{}'".format(
                    str(destination).replace("\\", "\\\\").replace("'", "\\'")
                )
                config.write_text(
                    "".join(
                        f"{engine}.{setting} = {quoted}\n"
                        for engine in ("singularity", "apptainer")
                        for setting in ("libraryDir", "cacheDir")
                    )
                )
                command[1:1] = ["-c", str(config)]
            if not dry_run:
                command.append("-concretize")
            inspection = subprocess.run(
                command, check=True, capture_output=True, text=True
            )
        processes = json.loads(inspection.stdout)["processes"]
        images = sorted(
            {process["container"] for process in processes if process.get("container")}
        )
        if not images:
            raise click.ClickException(
                "Nextflow inspection did not report any containers."
            )
        for image in images:
            click.echo(image)
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        detail = (
            # Nextflow may report errors on stdout rather than stderr.
            "\n".join(filter(None, (error.stderr, error.stdout))).strip()
            if isinstance(error, subprocess.CalledProcessError)
            else str(error)
        )
        raise click.ClickException(f"Container caching failed: {detail}") from error
