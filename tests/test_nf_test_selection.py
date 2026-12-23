"""Regression tests for the CI detector's include rules."""

import os
from pathlib import Path
import shutil
import subprocess

import pytest
import yaml


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq is needed by the CI step")
def test_nf_test_include_rules(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    workflow = yaml.safe_load(
        (repo / ".github/workflows/build-nextflow.yml").read_text()
    )
    run = next(
        step["run"]
        for step in workflow["jobs"]["nf-test-changes"]["steps"]
        if step.get("name") == "Prepare nf-test include rules"
    )

    def git(*args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
            cwd=tmp_path,
            text=True,
        ).strip()

    git("init", "-q")
    (tmp_path / ".github").mkdir()
    shutil.copyfile(repo / ".github/include.yml", tmp_path / ".github/include.yml")
    git("add", ".github/include.yml")
    git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD")

    module = "modules/local/rna_report"
    resources = [
        f"{module}/resources/usr/bin/rna_report.R",
        f"{module}/resources/usr/bin/helper[1].R",
    ]
    for path in resources + ["bin/shared.R"]:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch()
    git("add", "modules", "bin")
    git("commit", "-qm", "change resources")
    subprocess.run(
        ["bash", "-eo", "pipefail", "-c", run],
        cwd=tmp_path,
        env={**os.environ, "BASE_SHA": base, "RUNNER_TEMP": str(tmp_path)},
        check=True,
    )
    rules = yaml.safe_load((tmp_path / "nf-test-include.yml").read_text())

    def matches(path):
        # Match the generated rules the same way as the pinned detector.
        return {
            suite
            for suite, patterns in rules.items()
            if any((tmp_path / path).match(pattern) for pattern in patterns)
        }

    assert [matches(path) for path in resources] == [{module}, {module}]
    assert matches("bin/shared.R") == {"tests"}
    assert matches("nextflow.config") == {"."}
    assert matches("modules/local/other/nextflow.config") == set()
