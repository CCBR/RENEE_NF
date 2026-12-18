"""Check STAR arguments resolved from conf/modules.config against RENEE v2.7.7."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

PIPELINE_DIR = Path(__file__).parent.parent
PROTRUDE_ARGS = ("--alignEndsProtrude 10 ConcordantPair", "--peOverlapNbasesMin 10")


def get_ext_args(process: str) -> str:
    """Return the resolved ext.args for a process from `nextflow config -flat`."""
    config = subprocess.run(
        ["nextflow", "config", "-flat", str(PIPELINE_DIR)],
        capture_output=True,
        check=True,
        text=True,
    ).stdout
    match = re.search(
        rf"^process\.'withName:{process}'\.ext\.args = '(.*)'$", config, re.MULTILINE
    )
    assert match, f"ext.args not found for {process}"
    return match.group(1)


@pytest.mark.skipif(shutil.which("nextflow") is None, reason="nextflow not installed")
@pytest.mark.parametrize(
    ("process", "expected"),
    [
        ("STAR_ALIGN_BASIC", True),
        ("STAR_ALIGN_PASS1", True),
        ("STAR_ALIGN_PASS2", True),
        ("STAR_ALIGN_SMALL", False),
    ],
)
def test_star_protrude_args(process, expected):
    args = get_ext_args(process)
    assert all((arg in args) == expected for arg in PROTRUDE_ARGS)
