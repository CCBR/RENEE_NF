"""Verify that the Biowulf parity gate accepts equality and rejects regressions."""

import subprocess
import sys
from pathlib import Path

import pytest

COMPARE = Path(__file__).parent / "parity" / "compare.py"
RSEM = "DEG_ALL/RSEM.genes.expected_count.all_samples.txt"
MULTIQC = "Reports/multiqc_matrix.tsv"
BASELINE = {
    RSEM: "gene_id\tGeneName\tWT\tKO\ng1\tGene1\t1\t0\ng2\tGene2\t2\t1.5\n",
    MULTIQC: "Sample\treads\tlanes\nWT\t12\tA;B\nKO\t0\t\n",
}


@pytest.mark.parametrize(
    ("updates", "errors"),
    [
        (
            {
                RSEM: "gene_id\tGeneName\tKO\tWT\ng2\tGene2\t1.50\t2\ng1\tGene1\t0.0\t1\n",
                MULTIQC: "Sample\tlanes\treads\nKO\t\t0\nWT\tA;B\t12.0\n",
            },
            (),
        ),
        (
            {
                RSEM: BASELINE[RSEM].replace("1.5", "1.5001"),
                MULTIQC: BASELINE[MULTIQC].replace("KO\t0", "KO\t1"),
            },
            ("g2 / KO: expected 1.5, got 1.5001", "KO / reads: expected 0, got 1"),
        ),
        (
            {MULTIQC: "Sample\treads\nWT\t12\n"},
            ("missing rows (1): ['KO']", "missing columns (1): ['lanes']"),
        ),
        (
            {RSEM: BASELINE[RSEM] + "g1\tGene1\t1\t0\n", MULTIQC: None},
            ("duplicate gene_id", "No such file"),
        ),
    ],
)
def test_compare_archived_outputs(tmp_path, updates, errors):
    """Compare by key and fail the command on drift in either artifact."""
    for name, tables in (("baseline", BASELINE), ("actual", BASELINE | updates)):
        for relative, content in tables.items():
            if content is not None:
                path = tmp_path / name / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, COMPARE, tmp_path / "baseline", tmp_path / "actual"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == bool(errors), (result.stdout, result.stderr)
    for error in errors:
        assert error in result.stdout
