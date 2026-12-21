## RENEE development version

- Use hyphenated pipeline flags such as `--small-rna` on the command line and camelCase keys such as `smallRna` in parameter files; reject retired snake_case spellings. (#131, @kelly-sovacool)
- Use `indexDir` in generated genome configs so they can be reused with `renee run --genome`. (#131, @kelly-sovacool)
- Open the legacy Snakemake documentation when selecting RENEE 2 in the docs version menu. (#130, @kelly-sovacool)
- Fix `CollectRnaSeqMetrics` failures when a STAR BAM contains contigs absent from the configured FASTA, as with `mm10_M25`. (#127, @kelly-sovacool)
- Accept legacy hyphenated flags in `renee run` and `renee build`. (#125, @kelly-sovacool)
- Accept RENEE 2 FASTQ naming conventions in `--input`, including lane-suffixed Illumina names. (#125, @kelly-sovacool)
- Default to 2 local CPUs and a SLURM queue limit of 100 jobs. (#125, @kelly-sovacool)
- Add a Biowulf `student` profile and remove `--partition`; use `-profile student` to run on the student partition. (#125, @kelly-sovacool)
- Make `--small_genome` scale STAR index sizing during reference builds. (#125, @kelly-sovacool)
- Honor the Kraken2 database specified by `--shared_resources` before the site's default. (#125, @kelly-sovacool)
- Remove `--singularity-cache` from `renee run` and `renee build`; use `SINGULARITY_CACHEDIR` or `APPTAINER_CACHEDIR` instead. (#125, @kelly-sovacool)
- Fix `--star_2_pass_basic` mode to run STAR with `--alignEndsProtrude 10 ConcordantPair` and `--peOverlapNbasesMin 10`, matching the `star_basic` rule in RENEE v2.7.7. (#124, @kelly-sovacool)
- Accept gzip-compressed reference FASTA and GTF files for STAR indexing and custom reference builds. (#129, @kelly-sovacool)
- Fix fastq_screen configuration files to set database indexes as relative paths inside containers. (#113, @kelly-sovacool)
- Use bundled FastQ Screen configs by default, with HPC profiles providing only the database directory. (#114, @kelly-sovacool)
- Make `renee cache` use the detected HPC profile instead of assuming Biowulf. (#112, @kelly-sovacool)
- Make `--sif-cache` optional for `renee cache`, defaulting to the cluster's per-user image cache. (#112, @kelly-sovacool)
- Download FRCE images to `/scratch/cluster_scratch/$USER/nxf_singularity_cache` and reuse the shared CCBR image library. (#112, @kelly-sovacool)
- Add a standalone `apptainer` profile that can pull uncached images on Nextflow 25.10.0 and forwards proxy and SLURM environment variables into containers. (#112, @kelly-sovacool)
- Preserve explicit `singularity` selection on Biowulf and reuse the shared CCBR image library with either container engine. (#112, @kelly-sovacool)
- Forward the configured proxy, SLURM, and other listed environment variables into containers when using the `singularity` profile. (#112, @kelly-sovacool)
- Port the legacy RENEE user guide to the Quarto site and expand the Snakemake-to-Nextflow migration guide. (#122, @kelly-sovacool)
- Reject unrecognized pipeline parameters so legacy spellings like `--small-rna` cannot run with unintended settings. (#122, @kelly-sovacool)
- Use the configured RSEM reference even when multiple indexes share a directory. (#128, @kelly-sovacool)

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
