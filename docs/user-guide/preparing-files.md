---
title: Preparing files
aliases:
  - /user-guide/preparing-files/index.html
---

## 1. Gather the sequencing reads

Use the demultiplexed FASTQ files from your sequencing facility, usually ending
in `.fastq.gz` or `.fq.gz`. Each file contains read sequences and their quality
scores. For **paired-end** sequencing, find both mates (R1 and R2) from the same
library; for **single-end** sequencing, use only R1. If your facility delivered
separate files per lane, ask how to combine lanes from the same library before
making the samplesheet. Lanes are not biological replicates.

## 2. Create a samplesheet (recommended)

Save a comma-separated text file named `samplesheet.csv`, with one row per
library. In a spreadsheet editor, export as CSV (not `.xlsx`). Keep the header
shown below and replace the example paths with the actual paths to your reads.

```csv
sample,replicate,fastq_1,fastq_2
control,1,/data/myproject/reads/ctl1_R1.fastq.gz,/data/myproject/reads/ctl1_R2.fastq.gz
control,2,/data/myproject/reads/ctl2_R1.fastq.gz,/data/myproject/reads/ctl2_R2.fastq.gz
treated,1,/data/myproject/reads/trt1_R1.fastq.gz,/data/myproject/reads/trt1_R2.fastq.gz
```

| Column      | What to enter                                                                                                                    |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `sample`    | A short sample or condition name, such as `control`.                                                                             |
| `replicate` | A label that distinguishes libraries sharing a `sample` name. It can be empty if the sample name already identifies the library. |
| `fastq_1`   | Full path to read 1.                                                                                                             |
| `fastq_2`   | Full path to read 2. For single-end libraries, leave this cell empty (keep the final comma).                                     |

With a replicate label, output files use `sample_replicate`, such as
`control_1`; without one, they use `sample`. Keep these final names unique and
stick to letters, numbers, and underscores. The labels identify libraries;
they do not tell RENEE to compare conditions.

Paths must be readable from the compute nodes. Use absolute paths (beginning
with `/`) inside the CSV: relative paths are resolved from the run directory
selected by `--output`, not from the CSV's directory. Single- and paired-end
rows can be mixed in a CSV, but steps that require paired reads skip single-end
libraries. `--small_rna` requires all libraries to be single-end.

## 3. Or pass legacy FASTQ names directly

If the files already follow `sample.R1.fastq.gz` and `sample.R2.fastq.gz`
naming, the launcher can make the samplesheet for you:

```bash
renee run --input 'reads/*.R?.fastq.gz' --genome hg38_36 \
    --output analysis --dry-run
```

The quoted pattern matches files such as `WT_S1.R1.fastq.gz` and
`WT_S1.R2.fastq.gz`. Use a samplesheet instead for arbitrary filenames or mixed
single- and paired-end libraries. For long-term reproducibility, keep a copy
of the samplesheet alongside your [pipeline parameters](params.qmd).
