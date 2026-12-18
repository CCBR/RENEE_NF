---
title: Getting started
aliases:
  - /user-guide/getting-started/index.html
  - /RNA-seq/TLDR-RNA-seq/index.html
---

## 1. Introduction

When processing RNA-sequencing data, there are many steps that must be repeated
for every project: removing adapter sequences, aligning reads to a reference
genome, checking data quality, and quantifying expression. RENEE automates these
repetitive steps. With RENEE, you can run your samples through a highly
reproducible pipeline, build resources for new reference genomes, and more.

RENEE produces quality-control reports, alignments, and gene and transcript
expression tables. It does **not** test which genes differ between conditions.
If you are planning an experiment or are new to RNA-seq, start with the
[RNA-seq theory](../theory.qmd) page.

Here is a list of the available `renee` sub commands:

- [**`run`**](run.md): run the RNA-seq pipeline
- [**`build`**](build.qmd): build reference files for a new genome or annotation
- [**`cache`**](cache.qmd): cache software containers locally
- [**`unlock`**](unlock.qmd): explains how to restart a stopped run
- [**`gui`**](gui.qmd): run the pipeline from a graphical interface
- **`init`**: copy the default configuration files into a new output directory
  (optional; `renee run` does this automatically)
- **`cite`**: print the citation for RENEE

::: {.callout-tip}

## Used RENEE before version 3?

RENEE 3 runs on Nextflow instead of Snakemake. The `renee` command is the same,
but pipeline options now use underscores instead of hyphens (for example,
`--star_2_pass_basic` instead of `--star-2-pass-basic`) and you will find logs
and results in different places. See
[Migrating from Snakemake](../snakemake-backward-compatibility.md) for a
side-by-side comparison.
:::

## 2. Setup RENEE

_Estimated reading time: 3 minutes_

On Biowulf, RENEE and everything it needs (Nextflow and Singularity) are
provided by the `ccbrpipeliner` module, so there is nothing to install. Follow
the steps below to get started.

### 2.1 Login to cluster

Open a terminal (on a Mac, the **Terminal** app; on Windows, **PowerShell**)
and connect to the cluster. Replace `USERNAME` with your NIH username.

```bash
# Setup Step 0.) ssh into the cluster's head (login) node
# example below for the Biowulf cluster
ssh -Y USERNAME@biowulf.nih.gov
```

### 2.2 Grab an interactive node

The login node is shared by everyone, so do **not** run RENEE on it. Request an
interactive session on a compute node first. This session is only used to
launch the pipeline; the analysis steps themselves are submitted to the cluster
as separate jobs.

```bash
# Setup Step 1.) Please do not run RENEE on the head node!
# Grab an interactive node first
sinteractive --time=12:00:00 --mem=8g --cpus-per-task=4 --gres=lscratch:20
```

### 2.3 Load dependencies

```bash
# Setup Step 2.) Add renee, nextflow, and singularity to your $PATH
module purge
module load ccbrpipeliner/9

# Check the version: it should start with 3
renee --version
```

_Note: `ccbrpipeliner` is a custom module on Biowulf and FRCE that contains
NGS data-analysis pipelines developed, tested, and benchmarked by CCBR.
RENEE 3 (Nextflow) is available in `ccbrpipeliner` release 9 and later. If
`renee --version` reports version 2, you are using the older Snakemake release;
see the [legacy documentation](https://ccbr.github.io/RENEE/)._

### 2.4 Other systems {#other-systems}

On FRCE, use the same steps after connecting to FRCE. On any other cluster or
workstation, ask your system administrator which modules provide the following,
or install them yourself:

- [Nextflow](https://www.nextflow.io/docs/latest/install.html) 25.10 or later
- A container engine: Singularity/Apptainer (most clusters) or Docker
- Python 3.11 or later, for the `renee` command

Install the `renee` command in its own Python environment, not in your
system Python:

```bash
python3 -m venv ~/renee-env
source ~/renee-env/bin/activate
python -m pip install git+https://github.com/CCBR/RENEE_NF
renee --version
```

For reproducibility, append `@TAG` to the installation URL, replacing `TAG`
with a specific [release](https://github.com/CCBR/RENEE_NF/releases), for
example `git+https://github.com/CCBR/RENEE_NF@v3.0.0`.

Outside of Biowulf and FRCE, there are no prebuilt references, so you will
need to [build reference files](#building-reference-files) and
[download the shared screening databases](build.qmd#shared-resources) once
before running your samples.

## 3. Building reference files {#building-reference-files}

A **reference** combines a genome sequence (FASTA) with a matching gene
annotation (GTF) that tells RENEE where genes and transcripts are located.
On Biowulf and FRCE, RENEE comes with many prebuilt references. Check
[this list](../resources.qmd#reference-genomes) first, and only build your own if
your **genome + annotation combination** is not available. If you think your
combination would benefit other RENEE users, please request it by
[opening an issue on GitHub](https://github.com/CCBR/RENEE_NF/issues).

In this example, we build reference files from [GENCODE](https://www.gencodegenes.org/).
We recommend downloading the `PRI` genome FASTA file and annotation, which
contain the primary chromosomes and scaffolds. We **do not** recommend
downloading the `CHR` reference files.

### 3.1 Download references from GENCODE

```bash
# Build Step 0.) Please do not run RENEE on the head node!
# Grab an interactive node first (see above), then
# move to a directory where you have plenty of space
cd /data/$USER

# Build Step 1.) Download the PRI genome FASTA file for GRCh38
wget https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human/release_36/GRCh38.primary_assembly.genome.fa.gz
gzip -d GRCh38.primary_assembly.genome.fa.gz

# Build Step 2.) Download the PRI release 36 annotation
wget https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human/release_36/gencode.v36.primary_assembly.annotation.gtf.gz
gzip -d gencode.v36.primary_assembly.annotation.gtf.gz
```

### 3.2 Run build pipeline

```bash
# Build Step 3.) Load dependencies
module purge
module load ccbrpipeliner/9

# Build Step 4.) Dry-run the build pipeline
renee build --ref_fa GRCh38.primary_assembly.genome.fa \
    --ref_name hg38 \
    --ref_gtf gencode.v36.primary_assembly.annotation.gtf \
    --gtf_ver 36 \
    --output /data/$USER/hg38_36 \
    --dry-run

# Build Step 5.) Submit the build pipeline to the cluster
renee build --ref_fa GRCh38.primary_assembly.genome.fa \
    --ref_name hg38 \
    --ref_gtf gencode.v36.primary_assembly.annotation.gtf \
    --gtf_ver 36 \
    --output /data/$USER/hg38_36 \
    --mode slurm
```

You will receive an email when the build job starts and ends. When it finishes,
the new reference is described by
`/data/$USER/hg38_36/results/genome/hg38_36.config`. Pass that file to
`--genome` when you run RENEE. See [`renee build`](build.qmd) for all options.

## 4. Running RENEE

Before running your own data, we recommend running the small
[test dataset](test-info.md) once to make sure everything works. To analyze your
own samples, first [prepare your files](preparing-files.md): you will need a
**samplesheet**, a small spreadsheet (CSV file) that lists each sample and the
location of its FASTQ files.

### 4.1 Dry-run pipeline

Dry-run the pipeline before submitting it. A dry run checks your inputs and
shows which steps will run, without running any analysis. For a new dataset,
you only need to change the values passed to `--input` and `--output` (and
maybe `--genome`). If this is the first time running RENEE for a dataset, the
`--output` directory should not exist yet; RENEE creates it.

```bash
# Run Step 0.) Please do not run RENEE on the head node!
# Grab an interactive node first (see above)

# Run Step 1.) Load dependencies
module purge
module load ccbrpipeliner/9

# Run Step 2.) Dry-run the pipeline with your samplesheet
# and a prebuilt reference genome (or the .config file built above)
renee run \
    --input samplesheet.csv \
    --output /data/$USER/my_rnaseq_project \
    --genome hg38_36 \
    --mode slurm \
    --dry-run
```

### 4.2 Run pipeline

Start the pipeline by submitting it to the cluster. It is the same command as
above, without `--dry-run`.

```bash
# Run Step 3.) Submit the pipeline to the cluster
renee run \
    --input samplesheet.csv \
    --output /data/$USER/my_rnaseq_project \
    --genome hg38_36 \
    --mode slurm
```

RENEE prints a SLURM **job ID** and you will receive an email when the pipeline
starts and ends. You can close your terminal; the pipeline keeps running on the
cluster. See [Troubleshooting](troubleshooting.md#job-status) to check on your
run, and [Expected output](output.md) to explore your results, starting with
the QC reports.

Prefer pointing and clicking? See the [graphical interface](gui.qmd).
