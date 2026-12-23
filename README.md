<!-- README.md is generated from README.qmd. Edit the source and run `quarto render README.qmd`. -->

# RENEE

**R**na s**E**quencing a**N**alysis pip**E**lin**E** in Nextflow

[![build](https://github.com/CCBR/RENEE_NF/actions/workflows/build-nextflow.yml/badge.svg)](https://github.com/CCBR/RENEE_NF/actions/workflows/build-nextflow.yml)
[![docs](https://github.com/CCBR/RENEE_NF/actions/workflows/docs-quarto.yml/badge.svg)](https://github.com/CCBR/RENEE_NF/actions/workflows/docs-quarto.yml)

> [!WARNING]
>
> This pipeline is under active development. We are accepting beta testers! Please report any issues you encounter (see [Help & contributing](#help--contributing)).

See the [documentation site](https://ccbr.github.io/RENEE_NF/) for the full user guide.

Starting with v3.0.0, RENEE uses Nextflow and is run with the `renee` CLI.
Versions below v3.0.0 use Snakemake ([legacy documentation](https://ccbr.github.io/RENEE/)).
If you used RENEE 2 before, see [Migrating from RENEE 2](docs/help/migrating-from-renee-2.qmd).

## Introduction

RNA-sequencing (_RNA-seq_) has a wide variety of applications. This popular
transcriptome profiling technique can be used to quantify gene and isoform
expression, detect alternative splicing events, predict gene fusions, call
variants and much more.

**RENEE** is a comprehensive, open-source RNA-seq pipeline that relies on
technologies like [Docker](https://www.docker.com/) and
[Singularity (now called Apptainer)](https://apptainer.org/docs/) to maintain the
highest level of reproducibility. The pipeline consists of a series of data
processing and quality-control steps orchestrated by
[Nextflow](https://www.nextflow.io/), a flexible and scalable workflow management
system, to submit jobs to a cluster or run them on a single computer.

**In short:** you give RENEE your FASTQ files and choose a reference genome.
RENEE checks the quality of your data, aligns the reads to the genome, and counts
how many reads come from each gene and transcript. You get a counts table that
is ready for differential expression analysis, together with quality-control
reports.

## Overview

A bioinformatics pipeline is more than the sum of its data processing steps. A
pipeline without quality-control steps provides a myopic view of the potential
sources of variation within your data (i.e., biological versus technical sources
of variation). The RENEE pipeline is composed of a series of quality-control and
data processing steps.

The accuracy of the downstream interpretations made from transcriptomic data is
highly dependent on the initial sample library. Unwanted sources of technical
variation, if not accounted for properly, can influence the results. RENEE’s
comprehensive quality control helps ensure your results are reliable and
_reproducible across experiments_. In the data processing steps, RENEE quantifies
gene and isoform expression and predicts gene fusions.

![](https://raw.githubusercontent.com/CCBR/RENEE/5e88c208846d8098a0e26570243cb987bc2d7402/resources/RENEE_Pipeline.svg)
<sup>**Fig 1. An overview of the RENEE pipeline.** Gene and isoform counts are
quantified and a series of QC checks are performed to assess the quality of the
data. This pipeline stops at the generation of a raw counts matrix and gene-fusion
calling. To run the pipeline, a user must select their raw data, a reference
genome, and an output directory (i.e., the location where the pipeline performs
the analysis). Quality-control information is summarized across all samples in a
MultiQC report.</sup>

**Quality control**

[_FastQC_](https://www.bioinformatics.babraham.ac.uk/projects/fastqc/) is used to
assess the sequencing quality. FastQC is run twice, before and after adapter
trimming. It generates a set of basic statistics to identify problems that can
arise during sequencing or library preparation. FastQC summarizes per-base and
per-read QC metrics such as quality scores and GC content. It also summarizes the
distribution of sequence lengths and reports the presence of adapter sequences.

[_Kraken2_](https://ccb.jhu.edu/software/kraken2/) and
[_FastQ Screen_](https://www.bioinformatics.babraham.ac.uk/projects/fastq_screen/)
are used to screen for various sources of contamination. During the process from
sample collection to library preparation, there is a risk of introducing unwanted
sources of DNA. FastQ Screen compares your sequencing data to a set of different
reference genomes to determine if there is contamination. It allows you to see if
the composition of your library matches what you expect. Also, if there are high
levels of microbial contamination, Kraken2 can provide an estimate of the
taxonomic composition. Kraken2 is used in conjunction with
[_Krona_](https://github.com/marbl/Krona/wiki/KronaTools) to produce interactive
reports.

[_Preseq_](http://smithlabresearch.org/software/preseq/) is used to estimate the
complexity of the library for each sample. If the duplication rate is very high,
the overall library complexity will be low. Low library complexity could signal
an issue with library preparation where very little input RNA was over-amplified,
or the sample may be degraded.

[_Picard_](https://broadinstitute.github.io/picard/) is used to estimate the
duplication rate, and it has another particularly useful sub-command called
CollectRnaSeqMetrics, which reports the number and percentage of reads that align
to various regions, such as coding, intronic, UTR, intergenic and ribosomal
regions. This is particularly useful as you would expect a library constructed
with poly(A) selection to have a high percentage of reads that map to coding
regions. Picard CollectRnaSeqMetrics also reports the uniformity of coverage
across all genes, which is useful for determining whether a sample has a 3’ bias
(observed in poly(A)-selection libraries containing degraded RNA).

[_RSeQC_](https://rseqc.sourceforge.net/) is another particularly useful package
that is tailored for RNA-seq data. It is used to calculate the inner distance
between paired-end reads and to calculate TIN values for a set of canonical
protein-coding transcripts. A median TIN value is calculated for each sample,
which is analogous to a computationally derived RIN.

[_MultiQC_](https://multiqc.info/) is used to aggregate the results of each tool
into a single interactive report.

**Quantification**

[_Cutadapt_](https://cutadapt.readthedocs.io/en/stable/) is used to remove adapter
sequences, perform quality trimming, and remove very short sequences that would
otherwise multi-map all over the genome prior to alignment.

[_STAR_](https://github.com/alexdobin/STAR) is used to align reads to the reference
genome. The RENEE pipeline runs STAR in two passes, where splice junctions are
collected and aggregated across all samples and provided to the second pass of
STAR. In the second pass, the splice junctions detected in the first pass are
inserted into the genome indices prior to alignment.

[_RSEM_](https://github.com/deweylab/RSEM) is used to quantify gene and isoform
expression. The expected counts from RSEM are merged across samples to create two
counts matrices, for gene counts and isoform counts.

[_Arriba_](https://arriba.readthedocs.io/en/latest/) is used to predict gene-fusion
events for paired-end data. The pre-built human and mouse reference genomes use
Arriba blacklists to reduce the false-positive rate.
Fusion calling, BAM sorting and indexing, and PDF rendering use the same
`nciccbr/ccbr_arriba_2.0.0:v0.0.1` container as the Snakemake version of RENEE.

To learn more about RNA-seq experimental design, quality control, and the tools RENEE uses, see [Theory](docs/theory.qmd).

## Quick start

RENEE is installed on Biowulf and FRCE.
A typical run on Biowulf looks like this:

```bash
# Grab an interactive node (do not run on the head node!)
sinteractive --time=12:00:00 --mem=8g --cpus-per-task=4 --gres=lscratch:20
module load ccbrpipeliner/9

# Initialize the output directory (recommended)
renee init --output /data/$USER/RENEE_hg38

# Preview locally without executing tasks
renee run --input /data/$USER/fastqs/*.R?.fastq.gz \
    --output /data/$USER/RENEE_hg38 \
    --genome hg38_36 \
    --mode local -preview

# Submit the full analysis to the cluster
renee run --input /data/$USER/fastqs/*.R?.fastq.gz \
    --output /data/$USER/RENEE_hg38 \
    --genome hg38_36 \
    --mode slurm
```

On a Biowulf student account, add `-profile student` to the `renee run` command.
It submits the SLURM driver and tasks to the student partition, caps tasks at
8 hours and 32 CPUs, and limits the queue to 10 jobs.

See [Getting started](docs/user-guide/getting-started.qmd) for a step-by-step walkthrough,
[Reference genomes](docs/user-guide/genomes.qmd) for the prebuilt genomes and how to build your own,
and [Other environments](docs/user-guide/other-environments.qmd) to run RENEE outside Biowulf and FRCE.

## Help & contributing

Come across a **bug**? Open an [issue](https://github.com/CCBR/RENEE_NF/issues) and include a minimal reproducible example.

Have a **question**? Open an [issue](https://github.com/CCBR/RENEE_NF/issues) or email <CCBR_Pipeliner@mail.nih.gov>, especially if your question involves non-public data.

Want to **contribute** to this project? Check out the [contributing guidelines](https://github.com/CCBR/RENEE_NF/blob/main/.github/CONTRIBUTING.md).

## Citation

See [Citation](docs/citation.qmd) for how to cite RENEE and acknowledge Biowulf.

## About

This repo was originally generated from the [CCBR Nextflow Template](https://github.com/CCBR/CCBR_NextflowTemplate).
The template takes inspiration from [nektool](https://github.com/beardymcjohnface/nektool) and the [nf-core](https://nf-co.re/) template, and relies on [nf-core](https://github.com/nf-core/modules) and [custom](https://github.com/CCBR/nf-modules) modules.
