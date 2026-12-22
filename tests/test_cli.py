import json
import os
import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

import ccbr_tools.pipeline.hpc
import click
import pytest
from click.testing import CliRunner

from src.__main__ import cli, prepare_args, repo_base


def invoke(*args):
    """Invoke the CLI using the installed command's program name."""
    result = CliRunner().invoke(cli, list(args), prog_name="renee")
    assert result.exit_code == 0, result.output
    return result.output


def test_help():
    output = invoke("--help")
    assert "RENEE" in output
    assert "Usage: renee [OPTIONS]" in output
    assert "renee_nf" not in output


def test_version():
    output = invoke("--version")
    assert f"renee, version {repo_base('VERSION').read_text().strip()}" in output


def test_installed_command():
    """Verify the installed console script uses the renamed package entry point."""
    result = subprocess.run(
        ["renee", "--version"], capture_output=True, text=True, check=True
    )
    assert f"renee, version {repo_base('VERSION').read_text().strip()}" in result.stdout


def test_citation():
    output = invoke("--citation")
    assert "@misc{" in output
    assert "RENEE:" in output
    assert "RENEE_NF:" not in output


def test_subcommands_help():
    for cmd in ["run", "init", "cite", "build", "cache", "debug", "unlock", "gui"]:
        assert f"renee {cmd} [OPTIONS]" in invoke(cmd, "--help")


def test_run_repository_name(tmp_path, monkeypatch):
    """Accept the current repository URL and forward the RENEE pipeline name."""
    (tmp_path / "nextflow.config").touch()
    nextflow_run = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", nextflow_run)

    invoke(
        "run", "--main", "CCBR/RENEE_NF", "--output", str(tmp_path), "--mode", "local"
    )

    assert nextflow_run.call_args.kwargs["nextfile_path"] == "CCBR/RENEE_NF"
    assert nextflow_run.call_args.kwargs["cwd"] == tmp_path


def test_auto_init_and_dry_run(tmp_path, monkeypatch):
    """A first run initializes the directory and previews without submission."""
    launch = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    output = tmp_path / "new run"
    invoke("run", "--output", str(output), "--dry-run", "--mode", "local")
    assert (output / "nextflow.config").is_file()
    assert launch.call_args.kwargs["nextflow_args"] == ["-preview"]
    config = output / "nextflow.config"
    config.write_text("// user configuration\n")
    invoke("run", "--output", str(output), "--runmode", "init")
    assert config.read_text() == "// user configuration\n"
    launch.assert_called_once()


def test_pipeline_flag_forwarding(tmp_path, monkeypatch):
    """Keep native flags while resolving schema-defined paths."""
    monkeypatch.chdir(tmp_path)
    args = (
        "--small-rna",
        "--star-2-pass-basic",
        "--create-nidap-folder",
        "--small-genome",
        "--max-jobs",
        "7",
        "--shared-resources=shared data",
        "--tmp-dir",
        "/scratch/$SLURM_JOB_ID",
        "--sif-cache",
        "cache",
        "--ref-fa",
        "my refs/genome.fa",
        "--ref-gtf",
        "my refs/genes.gtf",
        "--ref-name",
        "example",
        "--gtf-ver=47",
        "-work-dir",
        "work",
        "--some-new-option=keep-me",
    )
    assert prepare_args(args) == [
        "--small-rna",
        "--star-2-pass-basic",
        "--create-nidap-folder",
        "--small-genome",
        "--max-jobs",
        "7",
        "--shared-resources",
        str(tmp_path / "shared data"),
        "--tmp-dir",
        "/scratch/$SLURM_JOB_ID",
        "--sif-cache",
        str(tmp_path / "cache"),
        "--ref-fa",
        str(tmp_path / "my refs/genome.fa"),
        "--ref-gtf",
        str(tmp_path / "my refs/genes.gtf"),
        "--ref-name",
        "example",
        "--gtf-ver=47",
        "-work-dir",
        str(tmp_path / "work"),
        "--some-new-option=keep-me",
    ]


@pytest.mark.parametrize(
    ("source", "spelling", "accepted"),
    [
        ("cli", "small-rna", True),
        ("cli", "smallRna", True),
        ("yaml", "smallRna", True),
        ("cli", "small_rna", False),
        ("yaml", "small_rna", False),
        ("json", "small_rna", False),
    ],
)
def test_nextflow_small_rna_parameter(tmp_path, source, spelling, accepted):
    """Check real Nextflow parsing against the mutually exclusive STAR mode."""
    nextflow = shutil.which("nextflow")
    if nextflow is None:
        pytest.skip("Nextflow is required to exercise pipeline parameter parsing")
    command = [
        nextflow,
        "run",
        str(repo_base("main.nf")),
        "-profile",
        "ci_stub",
        "-preview",
        "-ansi-log",
        "false",
        "--input",
        str(repo_base("tests/test_data/single_end_samplesheet.csv")),
        "--star-2-pass-basic",
    ]
    if source == "cli":
        command.append(f"--{spelling}")
    else:
        params_file = tmp_path / f"params.{source}"
        params_file.write_text(
            f"{spelling}: true\n" if source == "yaml" else json.dumps({spelling: None})
        )
        command.extend(["-params-file", str(params_file)])
    result = subprocess.run(
        command, check=False, cwd=tmp_path, capture_output=True, text=True
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    if accepted:
        assert (
            "Parameters --small-rna and --star-2-pass-basic are mutually exclusive."
            in output
        )
    else:
        assert f"Retired pipeline parameter spelling: {spelling} -> smallRna" in output


def test_build_forwarding(tmp_path, monkeypatch):
    """Build preserves native reference parameters and driver options."""
    launch = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    invoke(
        "build",
        "--output",
        str(tmp_path),
        "--mode",
        "local",
        "--ref-fa",
        str(repo_base("tests/test_data/hg38_stub/genome.fa")),
        "--refGtf",
        str(repo_base("tests/test_data/hg38_stub/genes.gtf")),
        "--refName",
        "hg38",
        "--gtf-ver",
        "47",
        "--small-genome",
        "--time",
        "12:00:00",
        "--wait",
    )
    args = launch.call_args.kwargs
    assert args["nextflow_args"][0] == "--build"
    assert "--small-genome" in args["nextflow_args"]
    assert args["wait"] and args["hpc_walltime"] == "12:00:00"


def test_removed_partition_option(tmp_path, monkeypatch):
    """Direct users to the student profile instead of a partition flag."""
    launch = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    result = CliRunner().invoke(
        cli, ["run", "--output", str(tmp_path), "--partition", "student"]
    )
    assert result.exit_code == 2, result.output
    assert "-profile student" in result.output
    launch.assert_not_called()


@pytest.mark.parametrize("command", ["run", "build"])
@pytest.mark.parametrize(
    "args", [("--singularity-cache", "cache"), ("--singularity_cache=cache",)]
)
def test_removed_singularity_cache_option(tmp_path, monkeypatch, command, args):
    """Direct users to the native cache variables instead of forwarding old flags."""
    launch = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    result = CliRunner().invoke(cli, [command, "--output", str(tmp_path), *args])
    assert result.exit_code == 2, result.output
    assert "SINGULARITY_CACHEDIR or APPTAINER_CACHEDIR" in result.output
    launch.assert_not_called()


@pytest.mark.parametrize(
    "names, message",
    [
        (["a.R2.fastq.gz"], "Missing FASTQ mate"),
        (["a.R1.fastq.gz", "b.R1.fastq.gz", "b.R2.fastq.gz"], "Missing FASTQ mate"),
        (["a.R1.fastq.gz", "a.R1.fastq.gz"], "Duplicate FASTQ"),
        (["a.fastq.gz"], "Cannot determine the extension"),
        (["a.R1.fastq.gz", "a_1.fq.gz"], "Multiple R1 files for sample a"),
        (["sampleXR1YfastqXgz"], "Cannot determine the extension"),
        (["missing*.fastq.gz"], "No FASTQ files match"),
    ],
)
def test_invalid_fastqs(tmp_path, names, message):
    nextflow = shutil.which("nextflow")
    if nextflow is None:
        pytest.skip("Nextflow is required to exercise FASTQ input validation")
    for name in names:
        if "*" not in name:
            (tmp_path / name).touch()
    result = subprocess.run(
        [
            nextflow,
            "run",
            str(repo_base("main.nf")),
            "-profile",
            "ci_stub",
            "-preview",
            "--input",
            json.dumps(names),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert message in result.stdout + result.stderr
    assert not (tmp_path / "results/pipeline_info/samplesheet.valid.csv").exists()


def test_cli_paths_and_native_arguments(tmp_path, monkeypatch):
    """Resolve paths at invocation, but preserve quoted values and repeated configs."""
    monkeypatch.chdir(tmp_path)
    args = prepare_args(
        (
            "--refFa=genome.fa",
            "-c",
            "one.config",
            "-c",
            "two.config",
            "-params-file",
            "params.yml",
            "--star-pass2-args",
            "--foo bar",
        )
    )
    assert args == [
        "--refFa",
        str(tmp_path / "genome.fa"),
        "-c",
        str(tmp_path / "one.config"),
        "-c",
        str(tmp_path / "two.config"),
        "-params-file",
        str(tmp_path / "params.yml"),
        "--star-pass2-args",
        "--foo bar",
    ]


@pytest.mark.parametrize("launch", ["renee", "nextflow", "params-file"])
def test_legacy_inputs_in_nextflow(tmp_path, monkeypatch, launch):
    """Keep legacy commands working and exercise the same conversions directly."""
    nextflow = shutil.which("nextflow")
    if nextflow is None:
        pytest.skip("Nextflow is required to exercise legacy inputs")
    output = tmp_path / "new run" if launch == "renee" else tmp_path
    monkeypatch.chdir(tmp_path)
    target = tmp_path / 'sequencer, "download".gz'
    target.touch()
    (tmp_path / "sample_R1_001.fastq.gz").symlink_to(target)
    mate = tmp_path / "sample_R2_001.fastq.gz"
    mate.touch()
    options = ["-profile", "ci_stub", "-preview"]
    if launch == "renee":
        invoke(
            "run",
            "--mode",
            "local",
            "--output",
            str(output),
            *options,
            "--input",
            "sample_R1_001.fastq.gz",
            "sample_R2_001.fastq.gz",
        )
    else:
        if launch == "params-file":
            params_file = tmp_path / "params.json"
            params_file.write_text(json.dumps({"input": ["sample_R?_001.fastq.gz"]}))
            input_options = ["-params-file", str(params_file)]
        else:
            input_options = ["--input", "sample_R?_001.fastq.gz"]
        result = subprocess.run(
            [
                nextflow,
                "run",
                str(repo_base("main.nf")),
                *options,
                *input_options,
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
    assert not (output / "log/launcher_samplesheet.csv").exists()


def test_genome_json_rejected_by_cli():
    with pytest.raises(click.UsageError, match="renee build"):
        prepare_args(("--genome", "hg38_36.json"))


def test_genome_json_rejected_by_nextflow(tmp_path):
    nextflow = shutil.which("nextflow")
    if nextflow is None:
        pytest.skip("Nextflow is required to exercise genome validation")
    source = tmp_path / "hg38_36.json"
    source.write_text("{}")
    result = subprocess.run(
        [
            nextflow,
            "run",
            str(repo_base("main.nf")),
            "-profile",
            "ci_stub",
            "-preview",
            "--input",
            str(repo_base("tests/test_data/single_end_samplesheet.csv")),
            "--genome",
            str(source),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "no longer accepts RENEE 2 reference JSON" in (result.stdout + result.stderr)


@pytest.mark.parametrize("concurrent", [False, True], ids=["new", "competing-write"])
def test_build_import_legacy_genome_json(tmp_path, monkeypatch, concurrent):
    monkeypatch.chdir(tmp_path)
    reference_dir = tmp_path / "refs with ' spaces"
    reference_dir.mkdir()
    for name in ("genome.fa", "genes.gtf", "geneinfo.bed", "rsem.v1.grp"):
        (reference_dir / name).touch()
    rsem = reference_dir / "rsem.v1"
    source = tmp_path / "custom.json"
    original = json.dumps(
        {
            "references": {
                "rnaseq": {
                    "GENOMEFILE": str(reference_dir / "genome.fa"),
                    "GTFFILE": str(reference_dir / "genes.gtf"),
                    "GENEINFO": str(reference_dir / "geneinfo.bed"),
                    "RSEMREF": str(rsem.relative_to(tmp_path)),
                    "ORGANISM": "custom",
                }
            }
        }
    )
    source.write_text(original)
    launch = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    monkeypatch.setenv("HOME", str(tmp_path))
    output = tmp_path / "reference"
    config = output / "results/genome/custom.config"
    if concurrent:
        open_path = Path.open

        def create_config_before_open(path, mode="r", *args, **kwargs):
            if path == config and mode in {"w", "x"}:
                with open_path(path, "x", encoding="utf-8") as existing:
                    existing.write("config from another import\n")
            return open_path(path, mode, *args, **kwargs)

        monkeypatch.setattr(Path, "open", create_config_before_open)

    result = CliRunner().invoke(
        cli,
        [
            "build",
            "--import-legacy-json",
            f"~/{source.name}",
            "--output",
            str(output),
        ],
        prog_name="renee",
    )

    if concurrent:
        assert result.exit_code == 1, result.output
        assert f"Genome config already exists: {config}" in result.output
        assert config.read_text() == "config from another import\n"
    else:
        assert result.exit_code == 0, result.output
        contents = config.read_text()
        assert "params.genomes['custom']" in contents
        escaped_fasta = (
            str(reference_dir / "genome.fa").replace("\\", "\\\\").replace("'", "\\'")
        )
        assert f"fasta: '{escaped_fasta}'" in contents
        escaped_rsem = str(rsem).replace("\\", "\\\\").replace("'", "\\'")
        assert f"rsem_ref: '{escaped_rsem}'" in contents
    assert source.read_text() == original
    assert not (output / "nextflow.config").exists()
    launch.assert_not_called()


def test_build_import_legacy_genome_json_rejects_missing_reference(tmp_path):
    source = tmp_path / "custom.json"
    source.write_text(json.dumps({"references": {"rnaseq": {"ORGANISM": "custom"}}}))
    result = CliRunner().invoke(
        cli,
        ["build", "--import-legacy-json", str(source), "--output", str(tmp_path)],
        prog_name="renee",
    )
    assert result.exit_code != 0
    assert "Missing legacy reference fields" in result.output


@pytest.mark.parametrize("missing", ["GENOMEFILE", "RSEMREF"])
def test_build_import_legacy_genome_json_rejects_missing_paths(tmp_path, missing):
    fasta = tmp_path / "genome.fa"
    gtf = tmp_path / "genes.gtf"
    gene_info = tmp_path / "geneinfo.bed"
    rsem = tmp_path / "rsem"
    rsem.mkdir()
    rsem_group = tmp_path / "rsem.grp"
    for path in (gtf, gene_info, rsem_group if missing == "GENOMEFILE" else fasta):
        path.touch()
    source = tmp_path / "custom.json"
    source.write_text(
        json.dumps(
            {
                "references": {
                    "rnaseq": {
                        "GENOMEFILE": str(fasta),
                        "GTFFILE": str(gtf),
                        "GENEINFO": str(gene_info),
                        "RSEMREF": str(rsem),
                        "ORGANISM": "custom",
                    }
                }
            }
        )
    )
    result = CliRunner().invoke(
        cli,
        ["build", "--import-legacy-json", str(source), "--output", str(tmp_path)],
        prog_name="renee",
    )
    assert result.exit_code != 0
    expected = (
        f"GENOMEFILE path does not exist: {fasta}"
        if missing == "GENOMEFILE"
        else f"RSEMREF must have a .grp index file: {rsem_group}"
    )
    assert expected in result.output


def test_legacy_genome_config_shorthand(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = tmp_path / "custom.config"
    config.touch()
    assert prepare_args(("--genome=custom.config",)) == [
        "-c",
        str(config),
        "--genome",
        "custom",
    ]


def test_local_quoting_and_failures(tmp_path, monkeypatch):
    """Execute a fake Nextflow binary to verify real shell argument boundaries."""
    executable = tmp_path / "nextflow"
    executable.write_text(
        "#!/usr/bin/env python\nimport json, os, sys\n"
        "from pathlib import Path\n"
        "Path('argv.json').write_text(json.dumps(sys.argv[1:]))\n"
        "Path('cache_env.json').write_text(json.dumps({key: os.environ[key] "
        "for key in ('SINGULARITY_CACHEDIR', 'APPTAINER_CACHEDIR')}))\n"
        "sys.exit(9 if '--fail' in sys.argv else 0)\n"
    )
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    cache_env = {
        "SINGULARITY_CACHEDIR": str(tmp_path / "singularity cache"),
        "APPTAINER_CACHEDIR": str(tmp_path / "apptainer cache"),
    }
    for key, value in cache_env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.get_hpc", lambda: None)
    monkeypatch.chdir(tmp_path)
    nextfile = tmp_path / "main file.nf"
    nextfile.touch()
    invoke(
        "run",
        "--main",
        "main file.nf",
        "--mode",
        "local",
        "--output",
        str(tmp_path),
        "--star-pass2-args",
        "--foo bar",
        "-c",
        "one config",
        "-c",
        "two config",
    )
    args = json.loads((tmp_path / "argv.json").read_text())
    assert args == [
        "run",
        str(nextfile),
        "--star-pass2-args",
        "--foo bar",
        "-c",
        str(tmp_path / "one config"),
        "-c",
        str(tmp_path / "two config"),
        "-resume",
    ]
    assert json.loads((tmp_path / "cache_env.json").read_text()) == cache_env
    result = CliRunner().invoke(
        cli, ["run", "--mode", "local", "--output", str(tmp_path), "--fail"]
    )
    assert result.exit_code == 1
    assert "Workflow launch failed" in result.output


def test_slurm_wait_and_preview(tmp_path, monkeypatch):
    """Wait, walltime and the student driver partition reach sbatch."""
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.get_hpc", lambda: None)
    process = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.subprocess.run", process)
    invoke(
        "run",
        "--output",
        str(tmp_path),
        "--forceall",
        "-profile",
        "singularity",
        "-resume=old",
        "--wait",
        "--time",
        "12:00:00",
    )
    command = process.call_args.args[0]
    assert "--wait" in command
    assert not any(arg.startswith("--partition") for arg in command)
    script = (tmp_path / "submit_slurm.sh").read_text()
    assert "#SBATCH --time=12:00:00" in script
    assert "#SBATCH --mem=4G" in script
    assert '#SBATCH -J "RENEE"' in script
    assert "-resume" not in script
    assert "singularity,slurm" in script
    invoke("run", "--output", str(tmp_path), "-profile=singularity,student")
    assert "--partition=student" in process.call_args.args[0]
    script = (tmp_path / "submit_slurm.sh").read_text()
    assert "#SBATCH --time=08:00:00" in script
    assert "singularity,slurm,student" in script
    process.reset_mock()
    invoke("run", "--output", str(tmp_path), "-preview")
    assert process.call_args.args[0][:2] == ["bash", "-c"]


@pytest.mark.parametrize("command", ["run", "build"])
def test_shared_runner_delegation(tmp_path, monkeypatch, command):
    """Run and build use ccbr_tools for execution, not a second launcher."""
    launch = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    cache = tmp_path / "image cache"
    invoke(
        command,
        "--output",
        str(tmp_path),
        "--mode",
        "slurm",
        "--wait",
        "--time",
        "12:00:00",
        "--sif-cache",
        str(cache),
        "--dry-run",
    )
    args = ["--build"] if command == "build" else []
    launch.assert_called_once_with(
        nextfile_path=str(repo_base("main.nf")),
        cwd=tmp_path,
        mode="slurm",
        force_all=False,
        nextflow_args=[
            *args,
            "--sif-cache",
            str(cache),
            "-preview",
            "--time",
            "12:00:00",
        ],
        pipeline_name="RENEE",
        hpc_memory="4G",
        hpc_walltime="12:00:00",
        hpc_partition=None,
        wait=True,
        preview=False,
    )


def test_shared_runner_failure(tmp_path, monkeypatch):
    """Surface shared-runner failures."""
    launch = Mock(side_effect=subprocess.CalledProcessError(9, "sbatch"))
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.run", launch)
    result = CliRunner().invoke(cli, ["run", "--output", str(tmp_path)])
    assert result.exit_code == 1
    assert "Workflow launch failed" in result.output


@pytest.mark.parametrize(
    ("site", "profile"),
    [
        ("biowulf", "biowulf"),
        ("frce", "frce"),
        ("unknown", "singularity"),
    ],
)
def test_cache_inspection(tmp_path, monkeypatch, site, profile):
    """`renee cache` uses the detected cluster profile and only pulls outside a dry run."""
    monkeypatch.setattr(
        "ccbr_tools.pipeline.nextflow.get_hpc",
        lambda: ccbr_tools.pipeline.hpc.get_hpc(debug=site),
    )
    process = Mock(
        return_value=Mock(
            stdout=json.dumps({"processes": [{"container": "quay.io/org/tool:1"}]})
        )
    )
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.subprocess.run", process)
    destination = tmp_path / "cache"
    expected = [
        "nextflow",
        "inspect",
        str(repo_base() / "main.nf"),
        "-profile",
        profile,
        "-format",
        "json",
    ]
    assert invoke("cache", "--dry-run") == "quay.io/org/tool:1\n"
    assert process.call_args.args[0] == expected
    invoke("cache", "--sif-cache", str(destination))
    assert process.call_args.args[0] == [
        *expected,
        f"--sif-cache={destination}",
        "-concretize",
    ]


def test_cache_inspection_failure(monkeypatch):
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.get_hpc", lambda: None)
    process = Mock(
        side_effect=subprocess.CalledProcessError(
            1, ["nextflow"], output="Cannot pull image"
        )
    )
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.subprocess.run", process)
    result = CliRunner().invoke(cli, ["cache"])

    assert result.exit_code == 1
    assert "Error: Container caching failed:" in result.output
    assert "Cannot pull image" in result.output


def test_invalid_mode(tmp_path):
    """Reject invalid modes before initializing or running a workflow."""
    result = CliRunner().invoke(
        cli, ["run", "--mode", "invalid", "--output", str(tmp_path)]
    )
    assert result.exit_code == 2
    assert "Invalid value" in result.output
