#!/usr/bin/env bash
# Slurm job: run the parity check and publish the result as a GitHub commit status.
set -uo pipefail

runs=$1
checkout=$2
harness=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
commit=$(git -C "$checkout" rev-parse HEAD)
log_url="Biowulf job ${SLURM_JOB_ID:-local}"

status() {
    gh api --silent "repos/CCBR/RENEE_NF/statuses/$commit" \
        -f state="$1" -f context=biowulf/snakemake-parity \
        -f description="$2 ($log_url)" ||
        echo "Could not post GitHub status $1 for $commit." >&2
}

status pending "Comparing RSEM counts and MultiQC with Snakemake v2.7.7"
if bash "$harness/run-biowulf.sh" "$runs" "$checkout"; then
    status success "RSEM counts and MultiQC values match Snakemake v2.7.7"
    rm -rf "$checkout"
else
    status failure "RSEM counts or MultiQC values differ, or the run failed"
    exit 1
fi
