---
title: Try RENEE with test data
aliases:
  - /user-guide/test-info/index.html
---

This example uses four subsampled paired-end libraries (two `WT` and two `KO`)
and the prebuilt `hg38_36` reference. The reads are for learning the workflow,
not for drawing biological conclusions.

## 1. Set up a test run on Biowulf

Follow [Getting started](getting-started.md) to start an interactive session and
load RENEE 3. Then copy the bundled Biowulf samplesheet into a new run directory
by initializing it:

```bash
renee init --output "/data/$USER/renee-test"
```

The file `assets/samplesheet_biowulf.csv` in that directory points to shared
Biowulf test FASTQs. On other systems, use the bundled `assets/samplesheet.csv`
with a reference and QC databases accessible at your site; the Biowulf CSV's
absolute FASTQ paths will not work there.

## 2. Preview and submit

```bash
renee run --input "/data/$USER/renee-test/assets/samplesheet_biowulf.csv" \
    --genome hg38_36 --output "/data/$USER/renee-test" --dry-run

renee run --input "/data/$USER/renee-test/assets/samplesheet_biowulf.csv" \
    --genome hg38_36 --output "/data/$USER/renee-test" --mode slurm --wait
```

The first command previews the workflow; it does not run the analysis.
The second submits it and waits for the SLURM driver to finish. If it fails,
see [Troubleshooting](troubleshooting.md).

## 3. Find the results

Look in `/data/$USER/renee-test/results/Reports/` for the HTML QC reports and
`results/DEG_ALL/` under the same run directory for expression tables. See
[Expected output](output.md) to learn what the files mean.
