#!/usr/bin/env bash
set -eu

if [[ "$1" == --version ]]; then
    echo 'Current version: RSEM v1.3.3'
    exit
fi

if [[ ! -f indexes/selected.grp || ! -f indexes/other.grp ]]; then
    echo 'Expected both reference indexes to be staged' >&2
    exit 1
fi

if [[ "${@: -3:1}" != reads.bam || "${@: -2:1}" != indexes/selected ]]; then
    printf 'Expected reads.bam followed by only indexes/selected; got: %s\n' "$*" >&2
    exit 1
fi

sample="${@: -1}"
printf '%s\n' "${@: -2:1}" > "$sample.genes.results"
touch "$sample.isoforms.results"
mkdir "$sample.stat"
