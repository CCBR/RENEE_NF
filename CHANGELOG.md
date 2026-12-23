## RENEE development version

- Fix single-end MultiQC rows for sample IDs ending in `_1` or `_2` by using RENEE 2's `.R1.trim.fastq.gz` naming. (#152, @kelly-sovacool)

## RENEE 3.0.0-alpha.3

- Fix RNA report rendering when RENEE is installed in a read-only directory. (#144, @kelly-sovacool)
- Skip the RNA report for single-end-only runs while still producing MultiQC and quantification outputs. (#142, @kelly-sovacool)
- Use the Snakemake RENEE container for Arriba fusion calling, BAM sorting and indexing, and PDF rendering; render a PDF for every sample. (#140, @kelly-sovacool)
- Fix Arriba failing on STAR indexes built with a GTF, such as custom genomes from `renee build`. STAR rejected the `--sjdbOverhang` computed from read length when it differed from the index's value. Arriba now uses the index's value in that case. Built-in genomes are unaffected. (#140, @kelly-sovacool)
- Reject RENEE 2 JSON files passed to `--genome` before checking the samplesheet. (#139, @kelly-sovacool)

## RENEE 3.0.0-alpha.2

- Add `renee build --import-legacy-json` to convert RENEE 2 genome JSON files into configs for RENEE 3 runs. (#135, @kelly-sovacool)
- Publish `results/pipeline_info/samplesheet.valid.csv` for both CSV and direct FASTQ inputs. (#134, @kelly-sovacool)
- Selecting RENEE 2 in the docs version menu now opens the legacy Snakemake documentation. (#130, @kelly-sovacool)
- Fix `CollectRnaSeqMetrics` failures when a STAR BAM contains contigs missing from the configured FASTA, as with `mm10_M25`. (#127, @kelly-sovacool)
- `renee run` and `renee build` now accept the legacy hyphenated flags. (#125, @kelly-sovacool)
- `--input` accepts RENEE 2 FASTQ names, including Illumina names with lane suffixes. (#125, @kelly-sovacool)
- Default to 2 local CPUs and a SLURM queue limit of 100 jobs. (#125, @kelly-sovacool)
- Replace `--partition` with a Biowulf `student` profile. Use `-profile student` to run on the student partition. (#125, @kelly-sovacool)
- `--small-genome` now adjusts STAR index sizing when building references. (#125, @kelly-sovacool)
- The Kraken2 database set in `--shared_resources` now takes priority over the site default. (#125, @kelly-sovacool)
- Remove `--singularity-cache` from `renee run` and `renee build`. Set `SINGULARITY_CACHEDIR` or `APPTAINER_CACHEDIR` instead. (#125, @kelly-sovacool)
- Fix `--star-2-pass-basic` so STAR runs with `--alignEndsProtrude 10 ConcordantPair` and `--peOverlapNbasesMin 10`, matching the `star_basic` rule in RENEE v2.7.7. (#124, @kelly-sovacool)
- Reference FASTA and GTF files can now be gzip-compressed for STAR indexing and custom reference builds. (#129, @kelly-sovacool)
- Fix fastq_screen config files so database index paths are relative inside containers. (#113, @kelly-sovacool)
- FastQ Screen uses the bundled config files by default, so HPC profiles only need to provide the database directory. (#114, @kelly-sovacool)
- Improve container support on HPC clusters: (#112, @kelly-sovacool)
  - `renee cache` uses the detected HPC profile instead of assuming Biowulf.
  - `--sif-cache` is now optional for `renee cache` and defaults to the cluster's per-user image cache.
  - On FRCE, images download to `/scratch/cluster_scratch/$USER/nxf_singularity_cache` and the shared CCBR image library is reused.
  - Add a standalone `apptainer` profile that can pull uncached images on Nextflow 25.10.0. It forwards proxy and SLURM environment variables into containers.
  - On Biowulf, an explicit `singularity` selection is no longer overridden, and either container engine reuses the shared CCBR image library.
  - The `singularity` profile forwards the configured proxy, SLURM, and other listed environment variables into containers.
- Port the legacy RENEE user guide to the Quarto site and expand the Snakemake-to-Nextflow migration guide. (#122, @kelly-sovacool)
- Reject retired parameter spellings such as `--small_rna`, which could otherwise run with unintended settings. (#122, @kelly-sovacool)
- Use the configured RSEM reference even when several indexes share a directory. (#128, @kelly-sovacool)

## RENEE 3.0.0-alpha.1

### API-breaking changes

- Rename the Nextflow implementation to RENEE and its CLI to `renee` for the planned v3.0.0 release. RENEE versions below v3.0.0 use Snakemake. (@kelly-sovacool)

### New features

- Standardize SLURM driver output and error logs as `log/slurm_%j.log`. (#103, @kelly-sovacool)
- Restore the original PySimpleGUI `renee gui`, wired to the Nextflow launcher for preview and SLURM submission. (#103, @kelly-sovacool)
- Restore Snakemake-style launcher initialization, FASTQ-list input, reference building, container caching, scheduler controls, and portable NIDAP outputs; document CLI migration differences. (#103, @kelly-sovacool)
- Build mode now downloads and creates all files for config, such as arriba files, and qualimap info and rsem refs
- Added `kraken2` module for taxonomic classification of reads. (#66, @AlecSilver)
- Added `MultiQC` report (#68, @AlecSilver)
- Implemented `RSeQC` for post-alignment RNA-seq quality control, including read distribution, infer experiment, and junction annotation analyses.
- Added a local `BAM2STRANDEDBW` module that converts STAR-aligned, duplicate-marked BAMs into forward and reverse strand BigWig files, porting the `bam2bw_rnaseq` rule from Snakemake RENEE. Handles both paired-end and single-end libraries and supports strand swapping via `--swap_strands` for non-dUTP libraries.
- Added `preseq` module from nf-core and incorporated into QC (#62, @AlecSilver)
- STAR align now uses the max read length of samples to calculate --sjdbOverhang, matching snakemake
- Incorporated the nf-core `qualimap/bamqc` module to perform post-alignment BAM quality control. (#61, @AlecSilver)
- Added CCBR `samtools_flagstat` module into pipeline (#60, @AlecSilver)
- Added first steps of `picard` (add-or-replace-groups, and mark-duplicates) (#56, @AlecSilver)
- Ported the `rsem` and `rsem_merge` rules from the RENEE Snakemake pipeline into Nextflow.
- Added `PICARD_COLLECTRNASEQMETRICS` to the main workflow to collect RNA-seq alignment metrics (strand specificity, 5'/3' bias, UTR/intronic/coding distributions) from the duplicate-marked BAM, matching the RENEE Snakemake `stats` rule. (#65, @AlecSilver)
- Added `arriba` gene-fusion subworkflow (`subworkflows/local/arriba/main.nf`) with a dedicated `STAR_ALIGN_ARRIBA` modules.config block carrying all chimeric-detection flags (`--twopassMode Basic`, `--chimSegmentMin`, `--chimOutType WithinBAM HardClip`, etc.) matching the RENEE Snakemake `arriba` rule; updated nf-test module tests for `arriba/arriba` and `arriba/visualisation` to use local `params.test_data` references instead of `params.modules_testdata_base_path`.
- Added `small_rna` mode, which trims reads to a minimum length of 16 bp and aligns them with STAR in a single pass followed by samtools sort, matching the `trim_se` and `star_small` rules in RENEE. (#92, @kelly-sovacool)
- Added star_2_pass_basic mode, which does not pool splice junctions between samples in STAR alignment
- Updated template placeholders and project metadata for RENEE.
- Added a samplesheet-derived paired-read input channel from `params.input` and pointed the bundled samplesheet at the test FASTQs.
- Installed the nf-core `cutadapt` module, tracked it in `modules.json`, and wired `CUTADAPT(ch_reads)` into the main workflow after the local `FASTQC` step.
- Added a local BBtools `BBTOOLS_BBMERGE` module for paired-end insert-size histograms and a matching nf-test module test covering Snakemake-compatible `*_insert_sizes.txt` output naming.
- Incorporated the nf-core `fastq_screen` module to screen reads against multiple reference genomes and detect sample contamination.
- Added nested `snakemake_results` test-data links for the local RENEE hg38 Snakemake expected-output set.
- Migrated pipeline result publishing from process-level `publishDir` directives to entry-workflow `publish` and top-level `output` blocks, with dynamic per-sample paths and CSV index manifests for FastQC and Cutadapt outputs.

### Bug fixes

- Preserve executable permissions for pipeline scripts installed with `pip`. (#106, @kelly-sovacool)
- Single-end samples no longer break the QC report: RSeQC `inner_distance` is now only run on paired-end samples (it requires mate pairs), and `MULTIQCPARSER`/`RNA_REPORT` still run when no inner distance files are produced. (#18, @AlecSilver)
- Fixed bundled samplesheet FASTQ paths to resolve relative to the pipeline directory. (#95, @kelly-sovacool)
- Fix `FASTQ_SCREEN_2` results being dropped by MultiQC, which crashed `RNA_REPORT`. (#91, @kelly-sovacool)
- Deduplicate `rNA_flowcells.Rmd` to match Snakemake RENEE. (#91, @kelly-sovacool)
- Fixed `bin/get_isoform_annotate.py` to derive isoform annotations from any GTF line carrying a `transcript_id` (CDS/exon/etc.), not just explicit `transcript`-type lines -- `gtfToGenePred` builds gene models from CDS/exon lines regardless, so a transcript_id with no matching `transcript` line (seen both with NCBI/GenBank-style GTFs and with hand-trimmed test fixtures that drop a transcript's header line) was silently missing from `annotate.isoforms.txt`, causing `make_refFlat.py` to crash with a `KeyError` in `BUILD_ANNOTATE`.
- Swapped container in Qualimap bamQC so behavior matches snakemake
- Normalized volatile Cutadapt CPU-count log lines in module snapshots so harmless `--cores` differences do not fail nf-test comparisons.
- Fixed local `FASTQC` module metadata scoping by switching to a closure-based `tag` directive and removing module-local `publishDir`, resolving `ERROR ~ No such variable: meta` during Nextflow preview/CI runs.

## RENEE_NF v0.1.0

This is the first release of RENEE_NF 🎉
