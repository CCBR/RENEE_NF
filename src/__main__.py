"""
Entrypoint for RENEE CLI

Check out the wiki for a detailed look at customizing this file:
https://github.com/beardymcjohnface/Snaketool/wiki/Customising-your-Snaketool
"""

import json
import os
import pathlib
import re
import subprocess

import ccbr_tools.pipeline.nextflow
import ccbr_tools.pkg_util
import cffconvert.cli.cli
import click


def repo_base(*paths):
    """Locate a file in the installed pipeline."""
    basedir = pathlib.Path(__file__).absolute().parent.parent
    return basedir.joinpath(*paths)


def import_legacy_genome(source: pathlib.Path, output: pathlib.Path) -> pathlib.Path:
    """Write a RENEE 3 config for reference paths in a RENEE 2 genome JSON."""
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
        genome = json.loads(source.read_text())
        legacy = genome["references"]["rnaseq"]
        if not isinstance(legacy, dict):
            raise TypeError("Expected references.rnaseq to be an object.")
        required = ("GENOMEFILE", "GTFFILE", "GENEINFO", "RSEMREF", "ORGANISM")
        missing = [
            key
            for key in required
            if not isinstance(legacy.get(key), str) or not legacy[key]
        ]
        if missing:
            raise ValueError(f"Missing legacy reference fields: {', '.join(missing)}")

        values = {}
        for old, new in keys.items():
            value = legacy.get(old)
            if value in (None, ""):
                continue
            if not isinstance(value, str):
                raise TypeError(f"{old} must be a string.")
            if new == "organism":
                values[new] = value
                continue
            path = pathlib.Path(os.path.expandvars(value)).expanduser()
            if new == "rsem_ref":
                path = path.parent.resolve() / path.name
                group_file = pathlib.Path(f"{path}.grp")
                if not group_file.is_file():
                    raise ValueError(f"{old} must have a .grp index file: {group_file}")
            else:
                path = path.resolve()
                if not path.exists():
                    raise ValueError(f"{old} path does not exist: {path}")
            values[new] = str(path)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise click.BadParameter(
            f"Cannot import genome {source}: {error}",
            param_hint="--import-legacy-json",
        ) from error

    def quote(value: str) -> str:
        return (
            "'"
            + value.replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace("\r", "\\r")
            .replace("\n", "\\n")
            + "'"
        )

    name = source.stem
    entries = ",\n".join(f"    {key}: {quote(value)}" for key, value in values.items())
    destination = output / "results" / "genome" / f"{name}.config"
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as config:
            config.write(f"params.genomes[{quote(name)}] = [\n{entries}\n]\n")
    except OSError as error:
        if isinstance(error, FileExistsError) and error.filename == str(destination):
            raise click.ClickException(
                f"Genome config already exists: {destination}"
            ) from error
        raise click.ClickException(
            f"Cannot write genome config {destination}: {error}"
        ) from error
    return destination


def prepare_args(args: tuple[str, ...]) -> list[str]:
    """Resolve CLI paths before Nextflow starts in the output directory."""
    schema = json.loads(repo_base("nextflow_schema.json").read_text())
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
        option, equals, value = args[index].partition("=")
        schema_option = re.sub(
            r"-([a-z0-9])", lambda match: match[1].upper(), option[2:]
        )
        if option in {"--singularity-cache", "--singularity_cache"}:
            raise click.UsageError(
                f"{option} has been removed. Set SINGULARITY_CACHEDIR or "
                "APPTAINER_CACHEDIR in your environment instead."
            )
        if option == "--partition":
            raise click.UsageError(
                "--partition has been removed. Use the Nextflow profile instead, "
                "e.g. -profile student for the Biowulf student partition."
            )
        if option == "--input":
            inputs = [value] if equals else []
            index += 1
            while index < len(args) and not args[index].startswith("-"):
                inputs.append(args[index])
                index += 1
            if not inputs or not all(inputs):
                raise click.UsageError("--input requires a samplesheet or FASTQ files.")
            if len(inputs) == 1 and inputs[0].endswith(".csv"):
                input_arg = str(pathlib.Path(inputs[0]).expanduser().resolve())
            else:
                # Preserve the input basenames and let Nextflow expand FASTQ globs.
                paths = [
                    str(pathlib.Path(path).expanduser().absolute()) for path in inputs
                ]
                input_arg = paths[0] if len(paths) == 1 else json.dumps(paths)
            result.extend(["--input", input_arg])
            continue
        if (
            option == "--genome"
            or (option.startswith("--") and f"--{schema_option}" in path_options)
            or option in path_options
        ):
            if not equals:
                index += 1
                if index == len(args) or args[index].startswith("-"):
                    expected = (
                        "a name or reference config"
                        if option == "--genome"
                        else "a path"
                    )
                    raise click.UsageError(f"{option} requires {expected}.")
                value = args[index]
            if option != "--genome":
                result.extend([option, str(pathlib.Path(value).expanduser().resolve())])
            elif value.endswith(".config"):
                config = pathlib.Path(value).expanduser().resolve()
                if not config.is_file():
                    raise click.BadParameter(f"Genome config not found: {config}")
                result.extend(["-c", str(config), "--genome", config.stem])
            elif value.endswith(".json"):
                raise click.UsageError(
                    "RENEE 3 no longer accepts RENEE 2 reference JSON files. "
                    "Run `renee build` with your FASTA and GTF to create a genome "
                    "config, then pass it with `--genome path/to/NAME.config`."
                )
            else:
                result.extend(["--genome", value])
        else:
            result.append(args[index])
        index += 1
    return result


def selected_profiles(args: list[str]) -> set[str]:
    """Return the Nextflow profiles named by -profile arguments."""
    profiles = set()
    for index, arg in enumerate(args):
        if arg.startswith("-profile="):
            profiles.update(arg.split("=", 1)[1].split(","))
        elif arg == "-profile" and index + 1 < len(args):
            profiles.update(args[index + 1].split(","))
    return profiles


def print_citation_flag(ctx, param, value):
    """Print the citation for the eager global citation flag."""
    if not value or ctx.resilient_parsing:
        return
    ccbr_tools.pkg_util.print_citation(
        citation_file=repo_base("CITATION.cff"), output_format="bibtex"
    )
    ctx.exit()


@click.group(
    cls=ccbr_tools.pkg_util.CustomClickGroup,
    context_settings={"help_option_names": ["-h", "--help"]},
)
@click.version_option(
    ccbr_tools.pkg_util.get_version(repo_base=repo_base),
    "-v",
    "--version",
    is_flag=True,
)
@click.option(
    "-c",
    "--citation",
    callback=print_citation_flag,
    is_eager=True,
    is_flag=True,
    expose_value=False,
    help="Print the citation in bibtex format and exit.",
)
def cli():
    """RENEE: RNA-seq analysis pipeline in Nextflow.

    docs: https://ccbr.github.io/RENEE_NF

    For more options, run:
    renee [command] --help"""


help_msg_extra = """
\b
Nextflow options:
-profile <profile>    Nextflow profile to use (e.g. test, or student on Biowulf)
-params-file <file>   Nextflow params file to use (e.g. assets/params.yml)
-preview              Preview the processes that will run without executing them
--input <csv|FASTQs>  Samplesheet CSV or sample.R1/R2.fastq.gz files
--genome <name>       Reference genome (default: hg38_36)
--small-rna           Small RNA analysis (single-end only)
--star-2-pass-basic   Per-sample STAR two-pass alignment
--shared-resources   Shared FastQ Screen/Kraken2/Arriba resources directory
--time <walltime>    SLURM walltime for driver and tasks
--max-jobs <int>     Maximum queued SLURM tasks
--threads <int>      Total CPUs available in local mode
--tmp-dir <path>     Task scratch directory
--sif-cache <path>   Nextflow SIF image cache
--create-nidap-folder  Copy portable reports and FPKM tables to NIDAP/

\b
EXAMPLES:
Execute with slurm:
    renee run --output path/to/outdir --mode slurm
Preview the processes that will run:
    renee run --output path/to/outdir --mode local -preview
Pass Nextflow options to RENEE:
    renee run --output path/to/outdir --mode slurm -profile test
    renee run --output path/to/outdir --mode slurm -profile test -params-file assets/params.yml
"""


@click.command(
    epilog=help_msg_extra,
    context_settings={
        "help_option_names": ["-h", "--help"],
        "ignore_unknown_options": True,
    },
)
@click.option(
    "--main",
    "main_path",
    help="Path to the RENEE main.nf file or the GitHub repo (CCBR/RENEE_NF). Defaults to the version installed in the $PATH.",
    type=str,
    default=repo_base("main.nf"),
    show_default=True,
    hidden=True,
)
@click.option(
    "--output",
    help="Output directory path for renee init & run. Equivalient to nextflow launchDir. Defaults to your current working directory.",
    type=click.Path(file_okay=False, dir_okay=True, writable=True),
    default=pathlib.Path.cwd(),
    show_default=False,
)
@click.option(
    "--mode",
    "_mode",
    help="Run mode (slurm, local)",
    type=click.Choice(["slurm", "local"]),
    default="slurm",
    show_default=True,
)
@click.option(
    "--forceall",
    "-F",
    "force_all",
    help="Force all processes to run (i.e. do not use nextflow -resume)",
    is_flag=True,
    default=False,
    show_default=True,
)
@click.argument("nextflow_args", nargs=-1)
@click.option(
    "--dry-run", "--dry_run", is_flag=True, help="Preview without executing tasks."
)
@click.option("--runmode", type=click.Choice(["init", "run"]), default="run")
@click.option("--wait", is_flag=True, help="Wait for the SLURM driver job to complete.")
@click.option("--time", "walltime", help="SLURM walltime for driver and tasks.")
@click.pass_context
def run(
    ctx,
    main_path,
    output,
    _mode,
    force_all,
    nextflow_args,
    dry_run,
    runmode,
    wait,
    walltime,
):
    """
    Run the workflow

    New output directories are initialized automatically. Use hyphenated pipeline
    flags (e.g. --small-rna) on the command line and camelCase in parameter files.

    docs: https://ccbr.github.io/RENEE_NF
    """
    if main_path != "CCBR/RENEE_NF":
        if not pathlib.Path(main_path).is_file():
            raise click.BadParameter(
                f"Path to the RENEE main.nf file not found: {main_path}"
            )
        main_path = str(pathlib.Path(main_path).resolve())
    output_dir = pathlib.Path(output).expanduser().resolve()
    if not (output_dir / "nextflow.config").is_file():
        ctx.invoke(init, output=output_dir)
    (output_dir / "log").mkdir(exist_ok=True)
    if runmode == "run":
        args = prepare_args(nextflow_args)
        if dry_run and "-preview" not in args:
            args.append("-preview")
        if walltime:
            args.extend(["--time", walltime])
        # The student profile only selects the task partition, not the driver's.
        student = "student" in selected_profiles(args)
        try:
            ccbr_tools.pipeline.nextflow.run(
                nextfile_path=main_path,
                cwd=output_dir,
                mode=_mode,
                force_all=force_all,
                nextflow_args=args,
                pipeline_name="RENEE",
                hpc_memory="4G",
                hpc_walltime=walltime or ("08:00:00" if student else "1-00:00:00"),
                hpc_partition="student" if student else None,
                wait=wait,
                preview=False,
            )
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            raise click.ClickException(f"Workflow launch failed: {error}") from error


@click.command()
@click.option(
    "--output",
    help="Output directory path for renee init & run. Equivalient to nextflow launchDir. Defaults to your current working directory.",
    type=click.Path(file_okay=False, dir_okay=True, writable=True),
    default=pathlib.Path.cwd(),
    show_default=False,
)
def init(output, **kwargs):
    """Initialize the working directory by copying the system default config files"""
    ccbr_tools.pipeline.nextflow.init(
        output, repo_base=repo_base, pipeline_name="RENEE"
    )


@click.command(
    context_settings={
        "help_option_names": ["-h", "--help"],
        "ignore_unknown_options": True,
    },
    epilog=help_msg_extra,
)
@click.option("--output", type=click.Path(file_okay=False), default=".")
@click.option("--mode", type=click.Choice(["slurm", "local"]), default="slurm")
@click.option("--dry-run", "--dry_run", is_flag=True)
@click.option("--wait", is_flag=True)
@click.option("--time", "walltime")
@click.option(
    "--import-legacy-json",
    type=click.Path(dir_okay=False, path_type=pathlib.Path),
    help="Convert a RENEE 2 genome JSON into a config without rebuilding indexes.",
)
@click.argument("nextflow_args", nargs=-1)
@click.pass_context
def build(
    ctx,
    output,
    mode,
    dry_run,
    wait,
    walltime,
    import_legacy_json,
    nextflow_args,
):
    """Build or import reference configs.

    Build references with --ref-fa, --ref-gtf, --ref-name and --gtf-ver.
    Use --import-legacy-json to convert existing references without rebuilding indexes.
    Use --small-genome to scale STAR's index to the genome size.
    --shared-resources optionally downloads shared databases.
    Use run --build-shared-resources-only for databases alone.
    """
    if import_legacy_json:
        if nextflow_args or dry_run or wait or walltime or mode != "slurm":
            raise click.UsageError(
                "--import-legacy-json cannot be combined with workflow options."
            )
        import_legacy_json = import_legacy_json.expanduser()
        if not import_legacy_json.is_file():
            raise click.BadParameter(
                f"Genome JSON not found: {import_legacy_json}",
                param_hint="--import-legacy-json",
            )
        config = import_legacy_genome(
            import_legacy_json, pathlib.Path(output).expanduser().resolve()
        )
        click.echo(f"Created genome config: {config}")
        click.echo(
            "Check that these reference files are compatible with the RENEE 3 tools; "
            "the import does not rebuild indexes."
        )
        return

    ctx.invoke(
        run,
        output=output,
        _mode=mode,
        dry_run=dry_run,
        wait=wait,
        walltime=walltime,
        nextflow_args=("--build", *nextflow_args),
    )


@click.command()
@click.option(
    "--sif-cache",
    "--sif_cache",
    type=click.Path(file_okay=False),
    help="Directory for downloaded container images. Defaults to the cluster profile's cache.",
)
@click.option("--dry-run", "--dry_run", is_flag=True)
def cache(sif_cache, dry_run):
    """Cache workflow containers using the detected cluster's Nextflow profile."""
    try:
        images = ccbr_tools.pipeline.nextflow.cache_images(
            repo_base("main.nf"), destination=sif_cache or None, dry_run=dry_run
        )
    except (OSError, RuntimeError) as error:
        raise click.ClickException(f"Container caching failed: {error}") from error
    for image in images:
        click.echo(image)


@click.command()
def debug():
    """Print the installed pipeline base directory and version."""
    click.echo(f"RENEE BASE: {repo_base()}")
    click.echo(ccbr_tools.pkg_util.get_version(repo_base=repo_base))


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
def gui():
    """Select inputs, preview, and submit a workflow using a desktop GUI."""
    from .gui import launch_gui

    launch_gui(repo_base())


@click.command()
@click.option("--output", required=True, type=click.Path(exists=True, file_okay=False))
def unlock(output):
    """Explain Nextflow's automatic lock handling; never remove a live session lock."""
    click.echo(
        f"Nextflow releases session locks when its driver exits; no unlock is needed for {output}. "
        "Stop any running driver before restarting. If a stale filesystem lock persists, "
        "check for live Java processes and contact your filesystem administrator."
    )


@click.command()
@click.argument(
    "citation_file",
    type=click.Path(exists=True),
    required=True,
    default=repo_base("CITATION.cff"),
)
@click.option(
    "--output-format",
    "-f",
    default="bibtex",
    help="Output format for the citation",
    type=cffconvert.cli.cli.options["outputformat"]["type"],
)
def cite(citation_file, output_format):
    """
    Print the citation in the desired format

    citation_file : Path to a file in Citation File Format (CFF) [default: the CFF for ccbr_tools]
    """
    ccbr_tools.pkg_util.print_citation(
        citation_file=citation_file, output_format=output_format
    )


cli.add_command(run)
cli.add_command(init)
cli.add_command(cite)
cli.add_command(build)
cli.add_command(cache)
cli.add_command(debug)
cli.add_command(unlock)
cli.add_command(gui)


def main():
    """Run the RENEE command-line interface."""
    cli(prog_name="renee")


if __name__ == "__main__":
    main()
