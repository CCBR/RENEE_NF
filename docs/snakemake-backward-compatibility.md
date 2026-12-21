---
pagetitle: Migrating from Snakemake
aliases: [snakemake-backward-compatibility/]
---

# Migrating from Snakemake RENEE

RENEE 3 and later use Nextflow; RENEE 2 and earlier use Snakemake.
The installed command is still `renee`.
The `ccbrpipeliner` module includes RENEE v3.0.0 as of module release 9.

## Quick start

An old paired-end command:

```bash
renee run --input reads/*.R?.fastq.gz --output analysis \
    --genome hg38_36 --mode slurm --star-2-pass-basic --wait
```

now becomes:

```bash
renee run --input reads/*.R?.fastq.gz --output analysis \
    --genome hg38_36 --mode slurm --star_2_pass_basic --wait
```

New working directories are initialized automatically. Existing configuration
files are not overwritten by `run`. However, you're encouraged to initialize the project directory explicitly with
`renee init --output analysis` or `renee run --output analysis --runmode init`.
Initialization only copies configuration; it does not save the other invocation
parameters. Supply analysis parameters when running, or save them in a Nextflow
params file and pass `-params-file params.yml`.

Native pipeline parameters use **double dashes and underscores**. The `renee run`
and `renee build` launchers also accept the legacy hyphenated spellings in the
tables below. Keep underscores in Nextflow config and params files and when
invoking `nextflow run` directly.
Nextflow engine options use **single dashes**, such as `-profile`, `-resume`,
`-params-file`, `-c`, and `-work-dir`. The RENEE launcher options retain their existing
spelling, including `--output`, `--mode`, `--dry-run`, and `--wait`.
The launcher passes additional Nextflow options through without flattening
quoted arguments or discarding repeated configuration options.

Use launcher flags for `--time` and `--wait` when submitting the driver with
SLURM. Select the partition with a profile: on Biowulf, `-profile student`
submits the driver and tasks to the student partition, caps tasks at 8 hours
and 32 CPUs, and limits the queue to 10 jobs. A Nextflow params file is read by the workflow, not by
the launcher that submits the driver. Set `--max_jobs` and `--threads` on
the command line or in a params file; a late `-c` override can be read after
the executor settings have already been calculated.

## Complete option mapping

### Global options and commands

| Snakemake CLI         | Nextflow CLI                        | Notes                                                                                                                                                                                               |
| --------------------- | ----------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `-h`, `--help`        | Unchanged                           | Also available for subcommands.                                                                                                                                                                     |
| `--version`           | Unchanged                           | `-v` is also available.                                                                                                                                                                             |
| `run`                 | Unchanged                           | Automatically initializes new working directories.                                                                                                                                                  |
| `build`               | Unchanged                           | Convenience command for `run --build`; reference flags are native parameters.                                                                                                                       |
| `cache`               | Unchanged                           | Uses Nextflow's container inspection and image naming; see cache differences below.                                                                                                                 |
| `debug`               | Unchanged                           | Prints installation directory and version.                                                                                                                                                          |
| `unlock --output DIR` | Same invocation, informational only | Nextflow releases locks when its driver exits. This command does not delete locks or session metadata. Stop live drivers before restarting; persistent filesystem locks require administrator help. |
| `gui`                 | Unchanged                           | Original PySimpleGUI form and dialogs, wired to Nextflow preview and SLURM submission; requires a graphical display.                                                                                |
| Not available         | `init`, `cite`, `--citation`        | Additional Nextflow launcher conveniences.                                                                                                                                                          |

### Analysis (`run`)

| Snakemake option          | Nextflow option                           | Behavior / differences                                                                                                                                                                                                                |
| ------------------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--input FILE [FILE ...]` | Same, or `--input samplesheet.csv`        | Legacy FASTQ lists are converted to a samplesheet automatically. See input details below.                                                                                                                                             |
| `--output DIR`            | Unchanged                                 | Working/launch directory, not the published-results directory. Defaults to the current directory; see directory layout below.                                                                                                         |
| `--genome NAME`           | Unchanged                                 | Default is `hg38_36`; available presets depend on the profile. A legacy JSON or a generated Nextflow genome config path is also accepted by the launcher.                                                                             |
| `--small-rna`             | `--small_rna`                             | Single-end small RNA analysis. Cannot be combined with `--star_2_pass_basic`.                                                                                                                                                         |
| `--star-2-pass-basic`     | `--star_2_pass_basic`                     | Per-sample STAR two-pass mode rather than pooled splice junctions.                                                                                                                                                                    |
| `--dry-run`               | Same; `--dry_run` also accepted           | Maps to Nextflow `-preview`, without submitting a SLURM driver. It previews the workflow structure, not Snakemake's exact list of missing files/jobs.                                                                                 |
| `--runmode {init,run}`    | Unchanged                                 | `init` only initializes; `run` executes. Default: `run`.                                                                                                                                                                              |
| `--mode {slurm,local}`    | Unchanged                                 | Default: `slurm`. SLURM submits a driver with `sbatch`; local runs the driver in the foreground. HPC profiles are detected on supported clusters.                                                                                     |
| `--shared-resources DIR`  | `--shared_resources DIR`                  | Shared database root. As in RENEE 2, the specified root supplies the Kraken2 database instead of the site's default. An explicit `--kraken2_db_dir` takes precedence.                                                                 |
| `--singularity-cache DIR` | Removed; configure the engine environment | Export `SINGULARITY_CACHEDIR` or `APPTAINER_CACHEDIR` for the container engine's download cache. This does not change Nextflow's image cache.                                                                                         |
| `--sif-cache DIR`         | `--sif_cache DIR`                         | Nextflow image cache; supports Singularity and Apptainer. Image names differ from the old Snakemake cache.                                                                                                                            |
| `--create-nidap-folder`   | `--create_nidap_folder`                   | Copies the RNA report, MultiQC report, gene FPKM table, and isoform FPKM table into `NIDAP/` under the published-results directory. Copies are portable and do not depend on work-directory links.                                    |
| `--wait`                  | Unchanged                                 | Adds `sbatch --wait` so the launcher waits for the SLURM driver and reports its failure. Local execution always waits.                                                                                                                |
| `--tmp-dir DIR`           | `--tmp_dir DIR`                           | Task scratch directory. Persistent Nextflow task/cache storage is controlled separately with `-work-dir DIR`; do not delete it if you want to resume.                                                                                 |
| `--partition NAME`        | `-profile student`                        | Removed. On Biowulf, `-profile student` sends tasks and the SLURM driver to the student partition with its limits. Use `-c` with `process.queue` for other partitions.                                                                |
| `--time TIME`             | Unchanged                                 | SLURM walltime for the driver and maximum task walltime. Use `D-HH:MM:SS` or `HH:MM:SS` with the launcher. Direct Nextflow use also accepts durations such as `12 h` for tasks. Existing resource limits can further constrain tasks. |
| `--max-jobs N`            | `--max_jobs N`                            | Positive integer SLURM executor queue size. Defaults to 100, or 10 with the `student` profile.                                                                                                                                        |
| `--threads N`             | Unchanged                                 | Positive integer local CPU budget and local per-task CPU cap; does not limit SLURM tasks. Defaults to 2, matching Snakemake's local `--cores` budget.                                                                                 |
| Not available             | `--forceall`, `-F`                        | Start without Nextflow `-resume`, forcing new task execution.                                                                                                                                                                         |

### Desktop launcher (`gui`)

Run `renee gui` to launch the GUI. The original PySimpleGUI
implementation is retained, using the same `PySimpleGUI-4-foss < 5` dependency
as Snakemake RENEE. Python must have Tk support and a graphical display must be
available (for example, an X-forwarded session on Biowulf). CLI-only commands do
not import PySimpleGUI.

1. Select an input FASTQ folder using legacy `.R1`/`.R2` naming.
2. Select an output folder and a genome/annotation preset. The dropdown now reads
   the bundled Nextflow Biowulf/FRCE configs instead of Snakemake reference JSON
   files. References require their matching site profile and accessible files;
   supported HPC profiles are detected by the launcher.
3. Click **Submit** and review the scrollable preview output.
4. Confirm **Submit run to slurm?** to submit, or choose **No** to clear the
   selections and return to the form.

The original form, synchronous event loop, popup dialogs, clipboard actions, and
cancel exit status (69) are retained. The execution adapter invokes `renee run`
with `--mode slurm --threads 2`; the preview adds `--dry-run`, which uses
Nextflow `-preview`, not Snakemake's job-level dry run. Launcher exit statuses
replace the old error-text check because successful Nextflow previews include
process names such as `HANDLE_PRESEQ_ERROR`. Failed previews prevent submission;
submission failures are reported in an error popup.
After successful submission, inspect `log/slurm_*.log` under the launch directory
for workflow progress. Closing the GUI does not cancel submitted SLURM jobs.
**Documentation** now copies the Nextflow documentation URL; **Help** still
copies the support email address.

As in the original GUI, samplesheet input, custom reference browsing, local
execution, and additional analysis/resource controls are not exposed in the
form. Use `renee run` directly for those options.

### Reference building (`build`)

`build` supports `--output`, `--dry-run`, `--wait`, `--time`,
`--sif-cache`, and `--tmp-dir`. `--mode local` is additionally supported.
As with `run`, use the container engine's environment variable instead of
`--singularity-cache`.

| Snakemake option         | Native Nextflow parameter | Notes                                                                                                                       |
| ------------------------ | ------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `--ref-fa FASTA`         | `--ref_fa FASTA`          | Alias for `--genome_fasta`.                                                                                                 |
| `--ref-gtf GTF`          | `--ref_gtf GTF`           | Alias for `--genes_gtf`.                                                                                                    |
| `--ref-name NAME`        | `--ref_name NAME`         | Combined with annotation version to produce `NAME_VERSION`.                                                                 |
| `--gtf-ver VERSION`      | `--gtf_ver VERSION`       | Used in the built genome name.                                                                                              |
| `--small-genome`         | `--small_genome`          | Scale STAR's `genomeSAindexNbases` to `min(14, int(log2(genome size)/2 - 1))`. A reference build without this flag uses 14. |
| `--shared-resources DIR` | `--shared_resources DIR`  | In build mode, also enables shared database downloads to this directory. In analysis mode, reuses those databases.          |

```bash
renee build --ref_fa references/genome.fa \
    --ref_gtf references/genes.gtf --ref_name hg38 --gtf_ver 47 \
    --output reference-build --mode slurm --wait

renee run --input reads/*.R?.fastq.gz --output analysis \
    --genome reference-build/results/genome/hg38_47.config --mode slurm
```

The equivalent native build invocation is `renee run --build` with the same
parameters. Advanced `--genome_fasta`/`--genes_gtf` spelling remains supported.
If both a native parameter and its legacy alias are given, the native value
takes precedence. Built reference descriptions are now Nextflow `.config`
files rather than Snakemake `.json` files.

To download databases without building a reference:

```bash
renee run --build_shared_resources_only --shared_resources shared-databases \
    --output database-build --mode slurm --wait
```

The shared root contains `fastq_screen_db/`, `20180907_standard_kraken2/`,
and `arriba_v2.5.0/database/`. Builds also write `shared_resources.config`
under the published-results directory. Old shared resources can be reused
when their layout matches; otherwise supply `--fastq_screen_conf`,
`--fastq_screen_conf2`, `--fastq_screen_db_dir`, `--kraken2_db_dir`, and/or
`--arriba_db_dir` explicitly.

For custom FastQ Screen configs, write `DATABASE` prefixes relative to the
Nextflow task directory, using the basename of `--fastq_screen_db_dir` as the
first path component (for example, `fastq_screen_db/hg19/hg19`). The bundled
configs expect that directory to be named `fastq_screen_db`. The pipeline
defaults to the same bundled configs that shared-resource builds publish.
The Biowulf and FRCE profiles set only the FastQ Screen database directory.
If an older generated config still uses absolute paths, update its `DATABASE`
prefixes before reusing it in a container.

### Container caching (`cache`)

```bash
renee cache --dry-run
renee cache
renee run --input samplesheet.csv --output analysis
```

Use `renee cache` to prepare container images before a run. RENEE reuses
shared images when available and saves downloads to your cluster's default
cache: `/data/$USER/nxf_singularity_cache` on Biowulf or
`/scratch/cluster_scratch/$USER/nxf_singularity_cache` on FRCE. To use a
different directory, set `--sif-cache DIR` and pass the same directory to
`renee run`.
Use `--dry-run` to list the images without downloading them.

`cache` also accepts `--sif_cache` and `--dry_run`.

The container engine's download cache is separate from Nextflow's cache of
finished images. To change the engine's cache, export `SINGULARITY_CACHEDIR`
for Singularity or `APPTAINER_CACHEDIR` for Apptainer before launching RENEE.
Nextflow uses `NXF_SINGULARITY_CACHEDIR` for finished Singularity images only
when `singularity.cacheDir` is unset. The Biowulf and FRCE profiles set
`singularity.cacheDir`; use `--sif_cache DIR` to override the profile's image cache.

## Input and sample identity

Legacy FASTQ lists accept RENEE 2 naming conventions, including
`sample.R1.fastq.gz`, `sample_R1_001.fastq.gz`, and `sample_1.fq.gz`.
Expanded shell globs and quoted glob patterns both
work. Single-end runs supply only R1 files. Duplicates, missing mates, and
mixed single-/paired-end FASTQ lists are rejected before launch, matching the
legacy list-input restrictions.

The launcher writes `log/launcher_samplesheet.csv` with absolute FASTQ paths.
Each normalized legacy basename becomes `sample`, with an empty `replicate`.
For example, `sample_R1_001.fastq.gz` becomes `sample_001`, as in RENEE 2.
Explicit samplesheet rows with a replicate use
the existing Nextflow identity `sample_replicate`. Use a samplesheet for explicit sample and replicate metadata,
arbitrary FASTQ filenames, or mixed single-/paired-end experiments:

```csv
sample,replicate,fastq_1,fastq_2
tumor,1,/path/to/tumor_R1.fastq.gz,/path/to/tumor_R2.fastq.gz
control,1,/path/to/control.fastq.gz,
```

CLI file/directory paths are resolved relative to the invocation directory
before the launcher enters `--output`. Paths _inside_ a user-supplied CSV or
params file retain Nextflow's semantics: use absolute paths for portability;
relative FASTQ paths in a CSV are relative to the launch directory.
Bundled samplesheets use `${projectDir}` placeholders.

`--genome custom.json` imports the legacy `references.rnaseq` structure into
`log/imported_genome.config`. The original file is not changed, reference paths
must still be accessible, and container/tool-version compatibility is not
guaranteed merely because the JSON can be imported. A generated Nextflow
`--genome NAME.config` is shorthand for `-c NAME.config --genome NAME`.

## RNA-seq alignment metrics

As in RENEE v2, Picard `CollectRnaSeqMetrics` uses the BAM sequence dictionary
instead of a separate reference FASTA. This lets it process STAR alignments
whose BAM headers include contigs absent from the configured FASTA, as with
`mm10_M25`. The refFlat annotation and any configured rRNA intervals still
apply.

## Output, profiles, and resuming

- `--output analysis` selects the launch directory. Published results default to
  `analysis/results/`; `--outputDir` controls this separately. For example,
  `--output analysis --outputDir .` publishes directly under `analysis`.
- The Nextflow `work/` directory, `.nextflow/` session database, trace files, and
  output layout replace Snakemake's working state. Start a **new output
  directory** when migrating; old Snakemake intermediates cannot be resumed.
- Runs resume automatically using Nextflow `-resume`. Keep both the session
  metadata and task work directories. `--forceall` disables resume.
- `--mode local` controls where the driver runs. To run tasks locally as well,
  do not select an executor profile such as `-profile slurm`. Container profiles
  such as `-profile docker` or `-profile singularity` are independent.
- Supported HPC profiles are added automatically. Generic SLURM clusters can
  use `--mode slurm`; configure storage, containers, and scheduler settings for
  the site. The launcher no longer loads Snakemake.
- Local workflow failures, submission failures, and waited-for SLURM driver
  failures return a nonzero launcher status. Without `--wait`, successful
  submission is not confirmation that the workflow completed successfully.

For all current pipeline parameters, see the
[parameter reference](user-guide/params.qmd) and `nextflow_schema.json`.
