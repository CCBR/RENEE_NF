---
title: Migrating from Snakemake RENEE
aliases:
  - /snakemake-backward-compatibility/index.html
---

RENEE 3 and later use Nextflow; RENEE 2 and earlier use Snakemake.
The installed command is still `renee`.
The `ccbrpipeliner` module includes RENEE v3.0.0 as of module release 9.

If you are moving an existing project, keep your original FASTQs, sample names,
and genome/annotation release, but start in a **new run directory**. Check
`renee --version` first. Do not copy the old `.snakemake` directory, try to
resume old intermediates, or assume results will be numerically identical
across versions.

## What changed at a glance

| In Snakemake                                                              | In Nextflow                                                                                                                                        |
| ------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| A rule defines a step; a job runs that rule.                              | A process defines a step; a task is one run of that process, often for one sample.                                                                 |
| Dry run lists jobs Snakemake plans to execute.                            | `--dry-run` previews the workflow structure without running tasks.                                                                                 |
| The master log and per-rule SLURM logs explain failures.                  | Start with `log/slurm_JOB_ID.log` or `.nextflow.log`, then open the failed task's `.command.err` and `.command.out` in its `Work dir`.             |
| Restart after fixing the error; unlock stale Snakemake state when needed. | Rerun after fixing the error. RENEE uses `-resume` by default; keep `.nextflow/` and the task work directory. No manual unlock is normally needed. |
| Most pipeline flags use hyphens, e.g. `--small-rna`.                      | Pipeline flags use underscores, e.g. `--small_rna`. Launcher options such as `--dry-run` retain their spelling.                                    |

See [Troubleshooting](user-guide/troubleshooting.md) for a step-by-step guide and
[Expected output](user-guide/output.md) before updating any scripts that read
result paths.

## Rules, processes, and tasks

Both workflow managers split the analysis into named steps, but use different
words for them:

| Snakemake (RENEE 2)                                 | Nextflow (RENEE 3)                                                                            |
| --------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| **rule**: a named step, e.g. `star2p`               | **process**: a named step, e.g. `STAR_ALIGN_WF:STAR_ALIGN_PASS2`                              |
| **job**: one run of a rule, for one sample          | **task**: one run of a process, for one sample, e.g. `STAR_ALIGN_WF:STAR_ALIGN_PASS2 (WT_S1)` |
| SLURM job named `pl:renee` (main job)               | SLURM job named `RENEE` (main, or "driver", job)                                              |
| SLURM jobs named `pl:` + rule, e.g. `pl:star2p`     | SLURM jobs named `nf-` + process + sample, e.g. `nf-STAR_ALIGN_WF_STAR_ALIGN_PASS2_(WT_S1)`   |
| `.snakemake/` hidden folder: Snakemake's run record | `.nextflow/` hidden folder and `work/` folder: Nextflow's run record and step folders         |

Process names are written in capital letters. A name such as
`STAR_ALIGN_WF:STAR_ALIGN_PASS2` means "the `STAR_ALIGN_PASS2` process inside the
`STAR_ALIGN_WF` group of steps".

## Debugging a failed run {#debugging-a-failed-run}

| Question                        | Snakemake (RENEE 2)                                                          | Nextflow (RENEE 3)                                                                                                             |
| ------------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Did the run finish?             | Email for `pl:renee`; `logfiles/master.log`                                  | Email for `RENEE`; end of `log/slurm_JOB_ID.log`                                                                               |
| Which step failed?              | `FAILED` rows in `logfiles/snakemake.log.jobby.short.tsv`                    | `Error executing process > '...'` in `log/slurm_JOB_ID.log`; or `FAILED` rows in `results/pipeline_info/execution_trace_*.txt` |
| What was the error?             | The step's `.err` file in `logfiles/slurmfiles/`                             | `.command.err` in the step's `Work dir` (the path is printed with the error)                                                   |
| What command was run?           | `logfiles/snakemake.log`                                                     | `.command.sh` in the step's `Work dir`                                                                                         |
| Workflow-level errors           | `logfiles/snakemake.log`                                                     | `.nextflow.log` (hidden) in the output directory                                                                               |
| How do I continue after fixing? | Run `renee unlock`, then re-run; Snakemake works out what still needs to run | Re-run the same command; finished steps are reused automatically (`-resume`). No unlock needed                                 |
| A stopped run left a mess       | Rename `.snakemake/` to fix `MissingInputException`                          | Nothing to clean up. Do **not** delete `.nextflow/` or `work/` if you want to resume                                           |

A typical Nextflow error message in `log/slurm_JOB_ID.log` looks like this
(shortened):

```text
ERROR ~ Error executing process > 'STAR_ALIGN_WF:STAR_ALIGN_PASS2 (WT_S1)'

Caused by:
  Process `STAR_ALIGN_WF:STAR_ALIGN_PASS2 (WT_S1)` terminated with an error exit status (137)

Command exit status:
  137

Command error:
  ...

Work dir:
  /data/user/analysis/work/3f/a1b2c3d4e5f6...
```

This tells you the step (`STAR_ALIGN_PASS2`), the sample (`WT_S1`), the exit
status, the last lines of the error, and the folder with all of the details:

```bash
cd /data/user/analysis/work/3f/a1b2c3d4e5f6...
cat .command.err   # full error message
cat .command.sh    # the command that was run
```

See [Troubleshooting](user-guide/troubleshooting.md#q-failed) for more help.

## Parameter names: kebab-case to snake_case

RENEE 2 options were written in "kebab-case", with hyphens between words
(`--small-rna`). RENEE 3 pipeline options are written in "snake_case", with
underscores (`--small_rna`). The [complete option mapping](#complete-option-mapping)
below lists every option. A few launcher options keep their old spelling
(for example `--dry-run`, `--singularity-cache`), and some accept both spellings.

::: {.callout-warning}
If you use the old spelling for a pipeline option (for example `--small-rna`),
RENEE stops before running any analysis tasks. [Nextflow converts hyphenated
pipeline flags to camel case](https://github.com/nextflow-io/nextflow/blob/v25.10.4/docs/cli.md#L249-L251)
before validation, so the error may show
`--smallRna`. Neither spelling sets the `small_rna` parameter. Use
`--small_rna` instead. For a SLURM submission without `--wait`, check the
driver log for the validation error.
:::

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

Pipeline parameters use **double dashes and underscores**.
Nextflow engine options use **single dashes**, such as `-profile`, `-resume`,
`-params-file`, `-c`, and `-work-dir`. The RENEE launcher options retain their existing
spelling, including `--output`, `--mode`, `--dry-run`, and `--wait`.
The launcher passes additional Nextflow options through without flattening
quoted arguments or discarding repeated configuration options.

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
| `--shared-resources DIR`  | `--shared_resources DIR`                  | Shared database root, reusable across output directories; explicit per-tool database/config parameters take precedence.                                                                                                               |
| `--singularity-cache DIR` | Same; `--singularity_cache` also accepted | Private download cache. Sets `SINGULARITY_CACHEDIR` and `APPTAINER_CACHEDIR`; the directory must be owned by you.                                                                                                                     |
| `--sif-cache DIR`         | `--sif_cache DIR`                         | Nextflow image cache; supports Singularity and Apptainer. Image names differ from the old Snakemake cache.                                                                                                                            |
| `--create-nidap-folder`   | `--create_nidap_folder`                   | Copies the RNA report, MultiQC report, gene FPKM table, and isoform FPKM table into `NIDAP/` under the published-results directory. Copies are portable and do not depend on work-directory links.                                    |
| `--wait`                  | Unchanged                                 | Adds `sbatch --wait` so the launcher waits for the SLURM driver and reports its failure. Local execution always waits.                                                                                                                |
| `--tmp-dir DIR`           | `--tmp_dir DIR`                           | Task scratch directory. Persistent Nextflow task/cache storage is controlled separately with `-work-dir DIR`; do not delete it if you want to resume.                                                                                 |
| `--partition NAME`        | Unchanged                                 | Applies to both the SLURM driver and tasks. Profile defaults apply when omitted.                                                                                                                                                      |
| `--time TIME`             | Unchanged                                 | SLURM walltime for the driver and maximum task walltime. Use `D-HH:MM:SS` or `HH:MM:SS` with the launcher. Direct Nextflow use also accepts durations such as `12 h` for tasks. Existing resource limits can further constrain tasks. |
| `--max-jobs N`            | `--max_jobs N`                            | Positive integer executor queue size; no automatic Snakemake student-partition 10-job default.                                                                                                                                        |
| `--threads N`             | Unchanged                                 | Positive integer local CPU budget and local per-task CPU cap; does not limit SLURM tasks. This replaces Snakemake's local `--cores` budget. Nextflow profile defaults apply when omitted.                                             |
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

All orchestration flags in the legacy `build` command remain available:
`--output`, `--dry-run`, `--wait`, `--partition`, `--time`,
`--singularity-cache`, plus underscore versions of `--sif-cache` and `--tmp-dir`.
`--mode local` is additionally supported.

| Snakemake option         | Native Nextflow parameter | Notes                                                                                                                                                                        |
| ------------------------ | ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--ref-fa FASTA`         | `--ref_fa FASTA`          | Alias for `--genome_fasta`.                                                                                                                                                  |
| `--ref-gtf GTF`          | `--ref_gtf GTF`           | Alias for `--genes_gtf`.                                                                                                                                                     |
| `--ref-name NAME`        | `--ref_name NAME`         | Combined with annotation version to produce `NAME_VERSION`.                                                                                                                  |
| `--gtf-ver VERSION`      | `--gtf_ver VERSION`       | Used in the built genome name.                                                                                                                                               |
| `--small-genome`         | `--small_genome`          | Accepted for compatibility, but no longer necessary: the nf-core STAR module automatically chooses a genome-size-dependent `genomeSAindexNbases` for every custom reference. |
| `--shared-resources DIR` | `--shared_resources DIR`  | In build mode, also enables shared database downloads to this directory. In analysis mode, reuses those databases.                                                           |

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

## Input and sample identity

Legacy inputs must use `sample.R1.fastq.gz` / `sample.R2.fastq.gz` naming
(`.fq.gz` is also accepted). Expanded shell globs and quoted glob patterns both
work. Single-end runs supply only R1 files. Duplicates, missing mates, and
mixed single-/paired-end FASTQ lists are rejected before launch, matching the
legacy list-input restrictions.

The launcher writes `log/launcher_samplesheet.csv` with absolute FASTQ paths.
Each legacy basename becomes `sample`, with an empty `replicate`, preserving
the basename in result names. Explicit samplesheet rows with a replicate use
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
