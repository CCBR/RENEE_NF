---
title: Expected output
aliases:
  - /user-guide/output/index.html
  - /RNA-seq/output/index.html
---

After a successful `renee run` for multi-sample paired-end data, the following
files and folders are created in the output folder (the folder you gave to
`--output`).

```bash
renee_output/
├── assets/            # Copy of the pipeline's assets, used for this run
├── conf/              # Copy of the pipeline's configuration files
├── nextflow.config    # Main configuration file for this run
├── log/               # Log of the main (driver) job, e.g. slurm_JOBID.log
├── .nextflow.log      # Detailed Nextflow log of the most recent run
├── .nextflow/         # Nextflow's record of the run; needed to resume
├── work/              # Working folder for every step; needed to resume
└── results/           # <-- All of the results are here
    ├── bams/
    ├── bbtools/
    ├── bigwigs/
    ├── cutadapt/
    ├── DEG_ALL/
    ├── fastqc/
    ├── fastqvalidator/
    ├── FQscreen/
    ├── FQscreen2/
    ├── fusions/
    ├── kraken2/
    ├── log_files/
    ├── picard/
    ├── pipeline_info/
    ├── preseq/
    ├── QualiMap/
    ├── rawQC/
    ├── Reports/
    ├── RSeQC/
    ├── STAR_files/
    └── NIDAP/         # only with --create_nidap_folder
```

::: {.callout-note}

## Coming from RENEE 2?

All results are now inside a `results/` folder. Some folders were renamed:
`trim/` is now `cutadapt/`, `QC/` is now `fastqc/`, `kraken/` is now `kraken2/`,
`logfiles/` is now `log_files/` (pipeline logs are in `log/` and
`results/pipeline_info/`), and the BigWig files moved from `bams/` to
`bigwigs/`. The `config/`, `resources/`, `nciccbr/`, `workflow/` folders and
the links to your input FASTQ files are no longer created. The most important
files (the reports and the counts tables) have the same names as before.
:::

## Where to start

1. **Check the quality of your samples.** Open the reports in `Reports/` in a web
   browser: `multiqc_report.html` and `RNA_Report.html`. Compare samples of the
   same library type and look for outliers in read quality, alignment,
   duplication, strandedness, and RNA integrity. A flagged value is a reason to
   investigate, not an automatic reason to discard a sample. See
   [Theory: Quality control](../theory.qmd#quality-control).
2. **Use the expected counts for differential expression.**
   `DEG_ALL/RSEM.genes.expected_count.all_samples.txt` is the gene-by-sample counts
   table to use in downstream differential expression analysis (for example
   with DESeq2, edgeR, or limma-voom, or with an RSEM-aware import such as
   [tximport](https://bioconductor.org/packages/tximport/)). Note that `DEG_ALL/`
   contains expression **estimates**, not a list of differentially expressed
   genes. TPM and FPKM are normalized values for comparing expression levels; do
   not use them in place of counts for differential expression. See
   [Theory: Quantification](../theory.qmd#quantification).

::: {.callout-important}

## Keep `work/` if you plan to resume

By default (`--publish_dir_mode link`), Nextflow publishes files as **hard
links**. After the run finishes, the published files in `results/` remain
readable if you remove `work/`, but Nextflow needs both `work/` and `.nextflow/`
to resume without repeating completed tasks.

:::

## Folder details and file descriptions

All of the folders below are inside `results/`. In the examples, `sample1` stands
for each sample name (or `sample_replicate` if you gave a replicate in your
samplesheet).

### 1. `bams`

Contains the STAR aligned reads for each sample analyzed in the run.

```bash
bams/
├── sample1.star_rg_added.sorted.dmark.bam     # Genomic BAM file with read groups added and duplicates marked (STAR two-pass)
├── sample1.star_rg_added.sorted.dmark.bam.bai # Index for the BAM file
├── sample1.p2.Aligned.toTranscriptome.out.bam # BAM alignments to the transcriptome, used by RSEM
...
```

### 2. `bigwigs`

Strand-specific coverage tracks, suitable for a genome browser like
[IGV](https://igv.org/). Load them together with the same genome assembly used
for the run.

```bash
bigwigs/
├── sample1.fwd.bw # Forward strand bigwig file
├── sample1.rev.bw # Reverse strand bigwig file
...
```

### 3. `DEG_ALL`

Contains the output from RSEM estimating gene and isoform expression levels for
each sample, and combined data matrices with all samples.

```bash
DEG_ALL/
├── RSEM.genes.expected_count.all_samples.txt               # Expected gene counts matrix for all samples (use for differential expression analysis)
├── RSEM.genes.expected_counts.all_samples.reformatted.tsv  # Expected gene counts matrix with gene IDs reformatted as ENSEMBLID|GeneName
├── RSEM.genes.expected_counts.all_samples.matrix           # Expected gene counts matrix created by rsem-generate-data-matrix
├── RSEM.genes.FPKM.all_samples.txt                         # FPKM normalized gene expression matrix for all samples
├── RSEM.genes.TPM.all_samples.txt                          # TPM normalized gene expression matrix for all samples
├── RSEM.isoforms.expected_count.all_samples.txt            # Isoform (transcript) level expected counts for all samples
├── RSEM.isoforms.expected_counts.all_samples.matrix        # Isoform expected counts matrix created by rsem-generate-data-matrix
├── RSEM.isoforms.FPKM.all_samples.txt                      # FPKM normalized isoform expression matrix for all samples
├── RSEM.isoforms.TPM.all_samples.txt                       # TPM normalized isoform expression matrix for all samples
├── sample1.RSEM.genes.results                              # Gene level expression estimates for sample 1
├── sample1.RSEM.isoforms.results                           # Isoform level expression estimates for sample 1
...
```

### 4. `FQscreen` and `FQscreen2`

These folders contain results from a quality-control step to screen for
different sources of contamination. FastQ Screen compares your sequencing data
to a set of different reference genomes to determine if there is
contamination. It allows you to see if the composition of your library matches
what you expect. These results are plotted in the MultiQC report.

### 5. `fusions`

Contains gene fusion predictions from Arriba for each sample. Fusion detection
only runs for paired-end data with a human or mouse reference genome. The
predictions are candidates and should be confirmed experimentally.

```bash
fusions/
├── sample1.p2.arriba.fusions.tsv                     # Fusions for sample 1 that pass all of Arriba's filters, listed from highest to lowest confidence
├── sample1.p2.arriba.fusions.discarded.tsv           # Events that Arriba classified as artifacts or that are also observed in healthy tissue
├── sample1.p2.arriba.Aligned.out.sorted.bam          # Sorted BAM file for Arriba's visualization
├── sample1.p2.arriba.Aligned.out.sorted.bam.bai
├── sample1.pdf                                       # Plots of the predicted fusions
...
```

The STAR log files from the fusion alignment are in `STAR_files/arriba/`.

### 6. `kraken2`

Contains per-sample Kraken2 output, a quality-control step to assess potential
sources of microbial contamination. Kraken2 is used in conjunction with Krona to
produce interactive reports stored in `.html` files. These results are present
in the MultiQC report.

### 7. `log_files` and `pipeline_info`

`log_files/` contains per-sample alignment statistics from `samtools flagstat`.
The per-sample statistics are also in the MultiQC report.

`pipeline_info/` contains Nextflow's reports for the whole run, which are useful
for checking how long each step took and how much memory it used:

```bash
pipeline_info/
├── execution_report_{datetime}.html   # Summary of the run, with resource usage for each step
├── execution_timeline_{datetime}.html # Timeline of when each step ran
├── execution_trace_{datetime}.txt     # Table of every step (task), its status, and its work folder
└── pipeline_dag_{datetime}.png        # Diagram of the pipeline's steps
```

The log of the main pipeline job is **not** in `results/`. It is in the `log/`
folder of the output directory (`log/slurm_JOBID.log`), next to the detailed
`.nextflow.log`. These are the files to check if the pipeline fails; see
[Troubleshooting](troubleshooting.md#which-log-should-i-open).

### 8. `preseq`

Contains library complexity curves for each sample. These results are part of
the MultiQC report.

### 9. `fastqc`, `fastqvalidator`, `bbtools`, and `rawQC`

Contain per-sample quality-control output:

- `fastqvalidator/`: checks that each FASTQ file is valid.
- `fastqc/raw/` and `fastqc/trimmed/`: FastQC reports for the raw and
  adapter-trimmed FASTQ files.
- `bbtools/`: insert size estimates for paired-end samples.
- `rawQC/`: flowcell and lane information from the FASTQ files.

These results are part of the MultiQC report.

### 10. `QualiMap`

Contains per-sample output from a quality-control step that assesses various
post-alignment metrics, and a secondary method to calculate insert size. These
results are part of the MultiQC report.

### 11. `picard`

Contains per-sample duplicate metrics (Picard MarkDuplicates) and RNA-seq
alignment metrics (Picard CollectRnaSeqMetrics). These results are part of the
MultiQC report.

### 12. `Reports`

Contains the MultiQC report, which visually summarizes the quality-control
metrics and other statistics for each sample (`multiqc_report.html`). All of the
data tables used to generate the MultiQC report are available in the
`multiqc_data` folder. The `RNA_Report.html` file is an interactive report that
aggregates sample quality-control metrics across all samples, to help you
identify problematic samples prior to downstream analysis. It uses flowcell and
lane information from the FASTQ files.

```bash
Reports/
├── multiqc_report.html       # MultiQC report: QC metrics for all samples
├── multiqc_data/             # Data tables used to make the MultiQC report
├── RNA_Report.html           # Interactive QC report across all samples
├── multiqc_matrix.tsv        # Table of the main QC metrics for all samples
├── rseqc_median_tin.txt      # Median transcript integrity number (TIN) for each sample
├── rseqc_inner_distances.txt # Inner distance between read pairs for each sample
└── fastq_flowcell_lanes.txt  # Flowcell and lane information for each sample
```

### 13. `RSeQC`

Contains various QC metrics for each sample collected by RSeQC, including
strandedness (`infer_experiment`), read distribution across gene features,
inner distance between read pairs, and transcript integrity numbers (TIN).
These results are part of the MultiQC report.

### 14. `STAR_files`

Contains log files, splice junction tab files (`SJ.out.tab`), `ReadsPerGene.out.tab`
files, and other output files for each sample generated by the STAR aligner.

```bash
STAR_files/
├── pass1/                          # First pass of STAR two-pass alignment
│   ├── sample1.Log.final.out       # Alignment statistics for sample 1
│   ├── sample1.SJ.out.tab          # Splice junctions found in sample 1
│   └── uniq.filtered.SJ.out.tab    # Splice junctions from all samples, used for the second pass
├── pass2/                          # Second pass
│   ├── sample1.p2.Log.final.out    # Final alignment statistics for sample 1
│   ├── sample1.p2.SJ.out.tab       # High confidence splice junctions for sample 1
│   ├── sample1.p2.ReadsPerGene.out.tab # Read counts per gene from STAR
│   └── ...
└── arriba/                         # Alignment logs for gene fusion detection
```

### 15. `cutadapt`

Contains the adapter-trimmed FASTQ files for each sample, used for all of the
downstream analysis, and the Cutadapt trimming report.

```bash
cutadapt/
├── sample1/
│   ├── sample1_1.trim.fastq.gz  # Trimmed read 1
│   ├── sample1_2.trim.fastq.gz  # Trimmed read 2
│   └── sample1.cutadapt.log     # Trimming report
...
```

### 16. `NIDAP`

Only created with [`--create_nidap_folder`](run.md#analysis-options). Contains
copies of the files needed to continue the analysis on NIDAP: the RNA report,
the MultiQC report, and the gene and isoform FPKM tables.

### 17. Reference build output

When you [build a reference genome](build.qmd), `results/` instead contains
`genome/` (the new reference files and the `.config` file to give to
`renee run --genome`) and, with `--shared_resources`, the downloaded shared
databases.
