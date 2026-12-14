"""Check RENEE outputs against a frozen Snakemake run."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path


def load_table(
    path: Path, key: str, *, counts: bool
) -> tuple[set[str], dict[str, dict[str, Decimal | str]]]:
    """Load a keyed TSV, rejecting incomplete rows and duplicate keys."""
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t", strict=True)
        header = next(reader, [])
        if not header or "" in header or len(header) != len(set(header)):
            raise ValueError(f"{path}: missing, empty, or duplicate column names")
        if key not in header or (counts and "GeneName" not in header):
            raise ValueError(f"{path}: missing {key} or required RSEM metadata column")
        columns = set(header) - ({key, "GeneName"} if counts else {key})
        if not columns:
            raise ValueError(f"{path}: no values to compare")
        records: dict[str, dict[str, Decimal | str]] = {}
        for fields in reader:
            if len(fields) != len(header):
                raise ValueError(f"{path}:{reader.line_num}: invalid column count")
            row = dict(zip(header, fields, strict=True))
            label = row[key]
            if not label or label in records:
                raise ValueError(
                    f"{path}:{reader.line_num}: empty or duplicate {key}: {label!r}"
                )
            values: dict[str, Decimal | str] = {}
            for column in columns:
                value = row[column]
                try:
                    number = Decimal(value)
                except InvalidOperation:
                    number = None
                if number is not None and number.is_finite():
                    values[column] = number
                elif counts:
                    raise ValueError(
                        f"{path}: invalid count for {label} / {column}: {value!r}"
                    )
                else:
                    values[column] = value
            records[label] = values
        if not records:
            raise ValueError(f"{path}: no rows to compare")
    return columns, records


def compare(expected: Path, actual: Path, key: str, *, counts: bool) -> bool:
    """Compare every cell by row and column key; report structural drift and examples."""
    expected_columns, expected_rows = load_table(expected, key, counts=counts)
    actual_columns, actual_rows = load_table(actual, key, counts=counts)
    same_structure = True
    for kind, left, right in (
        ("rows", set(expected_rows), set(actual_rows)),
        ("columns", expected_columns, actual_columns),
    ):
        missing, extra = sorted(left - right), sorted(right - left)
        if missing or extra:
            same_structure = False
            print(
                f"{actual.name}: missing {kind} ({len(missing)}): {missing[:5]}; "
                f"extra {kind} ({len(extra)}): {extra[:5]}"
            )
    changed = 0
    columns = sorted(expected_columns & actual_columns)
    for label in sorted(expected_rows.keys() & actual_rows.keys()):
        for column in columns:
            before, after = expected_rows[label][column], actual_rows[label][column]
            if before != after:
                changed += 1
                if changed <= 5:
                    print(
                        f"{actual.name}: {label} / {column}: expected {before}, got {after}"
                    )
    print(
        f"{actual.name}: {len(actual_rows)} rows, {len(actual_columns)} value columns, "
        f"{changed} changed cells"
    )
    return same_structure and changed == 0


def main() -> None:
    """Run both parity checks and fail if either output differs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="frozen Snakemake output directory")
    parser.add_argument("results", type=Path, help="fresh Nextflow results directory")
    args = parser.parse_args()
    outcomes = []
    for relative, key, counts in (
        ("DEG_ALL/RSEM.genes.expected_count.all_samples.txt", "gene_id", True),
        ("Reports/multiqc_matrix.tsv", "Sample", False),
    ):
        try:
            outcomes.append(
                compare(
                    args.baseline / relative,
                    args.results / relative,
                    key,
                    counts=counts,
                )
            )
        except (OSError, ValueError, csv.Error) as error:
            print(f"{relative}: {error}")
            outcomes.append(False)
    if not all(outcomes):
        parser.exit(1, "Snakemake parity check failed.\n")


if __name__ == "__main__":
    main()
