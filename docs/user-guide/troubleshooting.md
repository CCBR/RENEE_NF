---
title: Troubleshooting
aliases:
  - /user-guide/troubleshooting/index.html
  - /troubleshooting/index.html
---

If you are experiencing an issue, please read through this list first before
contacting our team.

We have compiled this FAQ from the most common problems. If you are running into
an issue that is not on this page, please feel free to
[reach out to our team](#get-help).

## Job status {#job-status}

### Q: How do I know if the RENEE pipeline finished running? How do I check the status of each job? {#is-my-run-still-going}

**A.** When you submit RENEE with `--mode slurm` (the default), it prints a
**job ID**. This is the main (driver) job, named `RENEE`, which runs the
pipeline and submits a separate job for each step. On Biowulf, you will receive
an email when this job starts and when it ends, with a header like

`Slurm Job_id=xxxx Name=RENEE Ended, Run time xx:xx:xx, COMPLETED, ExitCode 0`

`COMPLETED` with `ExitCode 0` means the pipeline finished successfully. Any other
status (for example `FAILED`) means something went wrong; see the
[next question](#q-failed).

To check the status of the run while it is going, there are several different
ways. Here are a few suggestions:

#### Biowulf Dashboard

You can check the status of Biowulf jobs through your
[user dashboard](https://hpc.nih.gov/dashboard/).

The main job is named `RENEE`. The jobs it submits for each step are named
`nf-` followed by the step name and the sample, for example
`nf-STAR_ALIGN_WF_STAR_ALIGN_PASS2_(WT_S1)`.

#### Query Job Scheduler

SLURM has built-in commands that allow a user to view the status of jobs
submitted to the cluster.

**Method 1:** To see what jobs you have running, run the following command:

```bash
squeue -u $USER
```

**Method 2:** You can also run this alternative command (on Biowulf) to check the
status of your running jobs:

```bash
sjobs
```

**Method 3:** To see the status of a job that has already finished, use
`sacct` with the job ID printed when you submitted the run:

```bash
sacct -j JOB_ID --format=JobID,JobName,State,ExitCode,Elapsed
```

#### Log file

The progress of the pipeline is written to `log/slurm_JOB_ID.log` inside your
output directory. It lists each step as it is submitted, for example:

```text
[e5/f6a7b8] Submitted process > STAR_ALIGN_WF:STAR_ALIGN_PASS2 (WT_S1)
```

When the run finishes, the end of the log shows a summary, including the number
of tasks that `Succeeded` (and `Failed`, if any).

::: {.callout-tip}
A successful submission does not mean the analysis finished. If you want the
`renee run` command to wait until the pipeline is done and report whether it
succeeded, add `--wait`.
:::

### Q: What if the pipeline is finished running but I received a "FAILED" status? How do I identify failed jobs? {#q-failed}

**A.** In case there was an error during the run, the easiest way to diagnose
the problem is to go to the RENEE output directory (set by `--output`) and look at
the end of the main log file, `log/slurm_JOB_ID.log`.

```bash
# Go to the renee output directory (set by the --output option)
cd /path/to/output/dir

# Look at the end of the main log file
tail -n 50 log/slurm_*.log
```

If one of the steps failed, the log contains a message like
`ERROR ~ Error executing process > 'STAR_ALIGN_WF:STAR_ALIGN_PASS2 (WT_S1)'`. This tells
you which step (**process**) failed and for which sample. Below it you will find:

- `Command exit status`: the error code of the failed step.
- `Command error`: the last lines of the error message from the tool.
- `Work dir`: the folder where the step ran. It contains the full error message
  (`.command.err`), the output (`.command.out`), and the exact command that was
  run (`.command.sh`).

```bash
# Look at the full error message of the failed step
# (copy the "Work dir" path from the log)
cat /path/to/output/dir/work/ab/cdef1234.../.command.err
```

Many failures are caused by temporary filesystem or network issues on the
cluster, and in such cases, simply
[re-running the pipeline](#cancel-or-restart-a-run) should resolve the issue.
RENEE automatically determines which steps have already been completed and only
runs the steps that still need to be run. If you are still running into problems
after re-running the pipeline, see [Which log should I open?](#which-log-should-i-open)
and the [common errors](#job-errors) below, or [contact us](#get-help).

### Which log should I open? {#which-log-should-i-open}

Start in the directory you passed to `--output`. If your failure happened before
submission, start with the error shown in your terminal.

| Where                               | What to look for                                                                                                                                                                                                    |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `log/slurm_JOB_ID.log`              | Output of the main (driver) job. Search for `Error executing process`, an exit status, or a scheduler error. A local run instead prints its progress in your terminal.                                              |
| `.nextflow.log`                     | Nextflow's detailed log. The leading dot makes it hidden in ordinary `ls` output (use `ls -a`). Check this for startup, configuration, and workflow errors.                                                         |
| The `Work dir` in the error message | `.command.err` and `.command.out` contain the tool's error and output. `.command.sh` shows the command and `.exitcode` the exit status. Use the exact path from the error; these folders have random-looking names. |
| `results/pipeline_info/`            | Execution report, timeline, and trace. The trace lists every task with its status, work folder, and resource use (time and memory).                                                                                 |

A **process** is a named pipeline step (similar to a **rule** in RENEE 2); a
**task** is one run of that step, usually for one sample. Copy both the process
name and the sample name when reporting a failure. See the
[migration guide](../snakemake-backward-compatibility.md#debugging-a-failed-run)
for how this compares to debugging RENEE 2.

### Q. How do I cancel ongoing RENEE jobs? {#cancel}

**A.** Sometimes, you might need to manually stop a RENEE run prematurely,
perhaps because the run was configured incorrectly or a job is stalled.

To stop a RENEE run, cancel the main job. Find its job ID with `sjobs` or
`squeue -u $USER` (it is named `RENEE`), then use
[`scancel`](https://hpc.nih.gov/docs/userguide.html#delete):

```bash
scancel JOB_ID
```

Nextflow then tries to cancel the jobs it submitted for each step. After a minute
or two, check that no jobs from this run are left with `squeue -u $USER` (their
names start with `nf-`). If some are still running, cancel them individually with
`scancel`, after checking that they belong to the run you want to stop.

For a local run (`--mode local`), press `Ctrl+C` in the terminal where it is
running. Closing the terminal or the GUI does **not** cancel jobs that were
submitted to SLURM.

Unlike RENEE 2, you do **not** need to unlock the output directory after
cancelling a run.

### Q. How do I restart a run that failed or that I cancelled? {#cancel-or-restart-a-run}

**A.** First fix the cause of the problem, then run the **same command** again
with the same `--output` directory. RENEE automatically resumes the run: steps
that already finished successfully are reused, and only the remaining steps are
run.

For this to work, do not delete the hidden `.nextflow/` folder or the `work/`
folder in your output directory. If you have changed your inputs or options,
the steps affected by the change are re-run automatically. To start over from
the beginning, use a new `--output` directory or add `--forceall`.

## Job errors {#job-errors}

### Q. Why am I getting `sbatch: command not found error`?

**A.** Are you running `renee` on `helix.nih.gov` by mistake?
[Helix](https://hpc.nih.gov/systems/) does not have a job scheduler. You may be
able to do a dry run on `helix`, but to submit jobs you need to log into
`biowulf` using `ssh -Y username@biowulf.nih.gov`. On another computer without
SLURM, see [running RENEE locally](run.md#local-execution).

### Q. Why am I getting a message saying `Error: Directory cannot be locked. ...` when I do the dry run?

**A.** This error came from Snakemake, which was used by RENEE 2. RENEE 3 does
not lock output directories in this way, and you do not need to run
`renee unlock` (see [renee unlock](unlock.qmd)). If you see this message, you are
probably still using RENEE 2. Check your version with `renee --version`, and load
the latest version with `module load ccbrpipeliner/9` on Biowulf.

If you see `Unable to acquire lock on session` instead, another RENEE run may
still be running in the same output directory. Check with `squeue -u $USER` and
wait for it to finish, or [cancel it](#cancel). Do not start two runs in the
same output directory at the same time.

### Q. Why am I getting a message saying `MissingInputException in line ...` when I do the dry run?

**A.** This error also came from Snakemake (RENEE 2), usually after a run was
stopped abruptly, and was fixed by renaming the hidden `.snakemake/` folder.
In RENEE 3 this is not needed, and you should **not** rename or delete the
hidden `.nextflow/` folder if you want to resume a run.

Note that an output directory created by RENEE 2 cannot be resumed by RENEE 3.
Use a new `--output` directory when you switch to RENEE 3.

### Q. What do other common errors mean?

| Symptom                                          | First check                                                                                                                                                                                                                                                          |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Missing FASTQ, validation error, or missing mate | Check the spelling and case of paths, CSV commas, R1/R2 pairing, file permissions, and whether the files can be read from the compute nodes. See [Preparing input files](preparing-files.md).                                                                        |
| Unknown or missing reference genome or database  | Check the `--genome` name and that it is available on your cluster: a genome available on Biowulf may not be available on FRCE. See [Reference genomes](../resources.qmd#reference-genomes).                                                                         |
| Container download, cache, or mount error        | Check your container software, network access, and cache permissions; the `--singularity-cache` folder must be owned by you. Make sure the input and output folders can be seen inside the container. See [renee cache](cache.qmd).                                  |
| `OUT_OF_MEMORY`, `TIMEOUT`, or no space left     | Check the failed step's job with `sacct`, and the free space in the work, scratch, and output folders. RENEE automatically retries steps that run out of memory or time (up to two more times, with more resources). If a step still fails, [contact us](#get-help). |
| Unrecognized parameter, such as `--smallRna`     | Nextflow translates `--small-rna` to `--smallRna`, which fails validation. Use `--small_rna` instead. See the [migration guide](../snakemake-backward-compatibility.md#complete-option-mapping).                                                                     |

## Get help {#get-help}

For a reproducible problem, [open an issue](https://github.com/CCBR/RENEE_NF/issues)
or [contact CCBR](mailto:CCBR_Pipeliner@mail.nih.gov) for help with non-public
data. Please include:

- the RENEE version (`renee --version`),
- the command you ran,
- the cluster you used, and the job ID, if any,
- the failed process and sample name, and
- the relevant part of the error message.

Remove patient identifiers, sensitive paths, and passwords before posting.
