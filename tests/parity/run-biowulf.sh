#!/usr/bin/env bash
# Run RENEE on the benchmark samples and compare with the frozen Snakemake v2.7.7 outputs.
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 || ! -d "$1" ]]; then
    printf 'Usage: bash %s EXISTING_RUNS_DIRECTORY [RENEE_CHECKOUT]\n' "$0" >&2
    exit 2
fi

harness=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=$(realpath "${2:-$(git -C "$harness" rev-parse --show-toplevel)}")
runs=$(realpath "$1")
baseline=/data/CCBR_Pipeliner/testdata/RENEE/renee_smk_v2.7.7_2026-08-17_15-53-03
(
    cd "$baseline"
    sha256sum --check <<'CHECKSUMS'
2a4abd565ffe3d738e10ff7531d546ccf43cb028d426cbeb35c5d5883f1bf2d8  DEG_ALL/RSEM.genes.expected_count.all_samples.txt
ed35333adcf22dcd7d61e57fae31bb089632befd1402e27ab5026b14d287012f  Reports/multiqc_matrix.tsv
CHECKSUMS
)

commit=$(git -C "$repo" rev-parse HEAD)
run_dir=$(mktemp -d "$runs/renee-parity.${commit:0:7}.XXXXXXXX")
printf 'RENEE commit: %s\nRun directory: %s\n' "$commit" "$run_dir"
# Biowulf rejects `sbatch --wait`, so this job runs the Nextflow driver itself
# and the slurm profile submits each task.
mkdir -p "$runs/.singularity"
export SINGULARITY_CACHEDIR="$runs/.singularity" APPTAINER_CACHEDIR="$runs/.singularity"
uv run --project "$repo" renee run --main "$repo/main.nf" \
    --output "$run_dir" --mode local -profile slurm \
    --input "$repo/assets/samplesheet_biowulf.csv" --genome hg38_48 \
    --outputDir "$run_dir/results"
uv run --project "$repo" python "$harness/compare.py" "$baseline" "$run_dir/results"
# Keep outputs and logs for passing runs, but drop the task work directory.
rm -rf "$run_dir/work"
