#!/usr/bin/env bash
# Cron entry point: submit a parity run when RENEE main has an untested commit.
set -euo pipefail

if [[ $# != 1 || ! -d "$1" ]]; then
    printf 'Usage: bash %s EXISTING_RUNS_DIRECTORY\n' "$0" >&2
    exit 2
fi

harness=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
runs=$(realpath "$1")
repo_url=https://github.com/CCBR/RENEE_NF.git
job_name=renee-parity

if [[ -n $(squeue --me --noheader --name "$job_name" --format %i) ]]; then
    echo "A $job_name job is already queued or running."
    exit 0
fi
commit=$(git ls-remote "$repo_url" refs/heads/main | cut -f 1)
if [[ ! $commit =~ ^[0-9a-f]{40}$ ]]; then
    echo "Could not resolve RENEE main." >&2
    exit 1
fi
if [[ -f "$runs/last-submitted" && $(<"$runs/last-submitted") == "$commit" ]]; then
    echo "RENEE main $commit was already submitted."
    exit 0
fi

checkout="$runs/checkouts/$commit"
if [[ ! -d "$checkout" ]]; then
    mkdir -p "$runs/checkouts" "$runs/logs"
    git clone --quiet "$repo_url" "$checkout.tmp"
    git -C "$checkout.tmp" checkout --quiet --detach "$commit"
    mv "$checkout.tmp" "$checkout"
fi
mkdir -p "$runs/logs"
job=$(sbatch --parsable --job-name "$job_name" --cpus-per-task 2 --mem 8G \
    --time 1-12:00:00 --mail-type FAIL \
    --output "$runs/logs/$job_name.%j.${commit:0:7}.log" \
    --wrap "$(printf 'bash %q %q %q' "$harness/report-biowulf.sh" "$runs" "$checkout")")
printf '%s\n' "$commit" >"$runs/last-submitted"
echo "Submitted $job_name job $job for RENEE main $commit."
