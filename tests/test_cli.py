import csv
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

from src.__main__ import cli, repo_base
from src.launcher import execute, prepare_args, write_samplesheet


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
    monkeypatch.setattr("src.__main__.execute", nextflow_run)

    invoke(
        "run", "--main", "CCBR/RENEE_NF", "--output", str(tmp_path), "--mode", "local"
    )

    nextflow_run.assert_called_once_with(
        "CCBR/RENEE_NF", tmp_path, "local", False, [], False, None
    )


def test_auto_init_and_dry_run(tmp_path, monkeypatch):
    """A first run initializes the directory and previews without submission."""
    launch = Mock()
    monkeypatch.setattr("src.__main__.execute", launch)
    output = tmp_path / "new run"
    invoke("run", "--output", str(output), "--dry-run", "--mode", "local")
    assert (output / "nextflow.config").is_file()
    assert launch.call_args.args[4] == ["-preview"]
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
    assert prepare_args(args, tmp_path, repo_base()) == [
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
    monkeypatch.setattr("src.__main__.execute", launch)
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
    args = launch.call_args.args
    assert args[4][0] == "--build"
    assert "--small-genome" in args[4]
    assert args[5:7] == (True, "12:00:00")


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


@pytest.mark.parametrize("paired", [True, False])
def test_fastq_inputs(tmp_path, monkeypatch, paired):
    """Legacy FASTQ lists are converted without losing the sample name."""
    files = [tmp_path / "sample.R1.fastq.gz"]
    if paired:
        files.append(tmp_path / "sample.R2.fastq.gz")
    for fastq in files:
        fastq.touch()
    output = tmp_path / "output"
    (output / "log").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    args = prepare_args(
        ("--input", "sample.R?.fastq.gz", "--small-rna", "-profile", "ci_stub"),
        output,
        repo_base(),
    )
    with Path(args[1]).open() as handle:
        rows = list(csv.DictReader(handle))
    assert rows == [
        {
            "sample": "sample",
            "replicate": "",
            "fastq_1": str(files[0]),
            "fastq_2": str(files[1]) if paired else "",
        }
    ]
    assert args[2:] == ["--small-rna", "-profile", "ci_stub"]


@pytest.mark.parametrize(
    "names, message",
    [
        (["a.R2.fastq.gz"], "Missing FASTQ mate"),
        (["a.R1.fastq.gz", "b.R1.fastq.gz", "b.R2.fastq.gz"], "Missing FASTQ mate"),
        (["a.R1.fastq.gz", "a.R1.fastq.gz"], "Duplicate FASTQ"),
        (["a.fastq.gz"], "Cannot determine the extension"),
        (["a.R1.fastq.gz", "a_1.fq.gz"], "Multiple R1 files for sample a"),
    ],
)
def test_invalid_fastqs(tmp_path, names, message):
    """Fail before launch rather than silently dropping invalid samples."""
    files = [tmp_path / name for name in names]
    for fastq in files:
        fastq.touch()
    with pytest.raises(click.BadParameter, match=message):
        write_samplesheet(files, tmp_path / "samples.csv")


def test_legacy_fastq_names_and_symlinks(tmp_path, monkeypatch):
    """Match RENEE's filename normalization, including lane suffixes."""
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "sequencer-download.gz"
    target.touch()
    (tmp_path / "sample_R1_001.fastq.gz").symlink_to(target)
    mate = tmp_path / "sample_R2_001.fastq.gz"
    mate.touch()
    (tmp_path / "log").mkdir()
    args = prepare_args(("--input", "sample_R?_001.fastq.gz"), tmp_path, repo_base())
    with Path(args[1]).open() as handle:
        assert list(csv.DictReader(handle)) == [
            {
                "sample": "sample_001",
                "replicate": "",
                "fastq_1": str(target),
                "fastq_2": str(mate),
            }
        ]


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
        ),
        tmp_path,
        repo_base(),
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


def test_legacy_genome_json(tmp_path):
    """Import the legacy schema without rebuilding or mutating the source file."""
    source = tmp_path / "custom.json"
    source.write_text(
        json.dumps(
            {
                "references": {
                    "rnaseq": {
                        "GENOMEFILE": "/references/genome.fa",
                        "GTFFILE": "/references/genes.gtf",
                        "GENEINFO": "/references/geneinfo.bed",
                        "RSEMREF": "/references/rsem/prefix",
                        "ORGANISM": "custom",
                    }
                }
            }
        )
    )
    (tmp_path / "log").mkdir()
    args = prepare_args(("--genome", str(source)), tmp_path, repo_base())
    assert args[0] == "-c"
    assert args[2:] == ["--genome", "custom"]
    config = Path(args[1]).read_text()
    assert "params.genomes['custom']" in config
    assert "rsem_ref: '/references/rsem/prefix'" in config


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
    execute(
        "main file.nf",
        tmp_path,
        "local",
        False,
        ["--star-pass2-args", "--foo bar", "-c", "one config", "-c", "two config"],
    )
    args = json.loads((tmp_path / "argv.json").read_text())
    assert args == [
        "run",
        "main file.nf",
        "--star-pass2-args",
        "--foo bar",
        "-c",
        "one config",
        "-c",
        "two config",
        "-resume",
    ]
    assert json.loads((tmp_path / "cache_env.json").read_text()) == cache_env
    with pytest.raises(click.ClickException, match="Workflow launch failed"):
        execute("main.nf", tmp_path, "local", False, ["--fail"])


def test_slurm_wait_and_preview(tmp_path, monkeypatch):
    """Wait, walltime and the student driver partition reach sbatch."""
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.get_hpc", lambda: None)
    process = Mock()
    monkeypatch.setattr("ccbr_tools.pipeline.nextflow.subprocess.run", process)
    execute(
        "main.nf",
        tmp_path,
        "slurm",
        True,
        ["-profile", "singularity", "-resume=old"],
        wait=True,
        walltime="12:00:00",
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
    execute("main.nf", tmp_path, "slurm", False, ["-profile=singularity,student"])
    assert "--partition=student" in process.call_args.args[0]
    script = (tmp_path / "submit_slurm.sh").read_text()
    assert "#SBATCH --time=08:00:00" in script
    assert "singularity,slurm,student" in script
    process.reset_mock()
    execute("main.nf", tmp_path, "slurm", False, ["-preview"])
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
    monkeypatch.setattr("src.launcher.subprocess.run", process)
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
    invoke("cache", "--dry-run")
    assert process.call_args.args[0] == expected
    invoke("cache", "--sif-cache", str(destination))
    assert process.call_args.args[0] == [
        *expected,
        f"--sif-cache={destination}",
        "-concretize",
    ]


def test_invalid_mode(tmp_path):
    """Reject invalid modes before initializing or running a workflow."""
    result = CliRunner().invoke(
        cli, ["run", "--mode", "invalid", "--output", str(tmp_path)]
    )
    assert result.exit_code == 2
    assert "Invalid value" in result.output
