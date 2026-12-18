## Set parameters on the command line

Pipeline parameters use two hyphens and usually have underscores, such as
`--star_2_pass_basic`. A bare boolean flag sets it to `true`. Some existing
parameters are case-sensitive exceptions, such as `--outputDir`.
Launcher options such as `--output` and `--dry-run` are not pipeline parameters.
Nextflow engine options such as `-params-file`, `-profile`, and `-c` use one
hyphen.

```bash
renee run --output analysis --input samplesheet.csv --genome hg38_36 \
    --create_nidap_folder --mode slurm --dry-run
```

## Save choices in a YAML file

Create `params.yml` in a text editor. Use parameter names without the dashes,
one `name: value` per line. Use full paths for any files listed in the YAML:
the launcher resolves the `-params-file` path before changing directories but
does not rewrite paths inside it.

```yaml
input: /data/myproject/samplesheet.csv
genome: hg38_36
create_nidap_folder: true
```

Replace the example input path with yours. Keep the launcher options on the
command line:

```bash
renee run --output analysis -params-file params.yml --mode slurm --dry-run
```

Once the preview looks right, remove `--dry-run` to run. Command-line
pipeline values override the same keys in the parameter file. To pass a legacy
FASTQ list or import a legacy `.json` genome reference, use `--input` or
`--genome` on the command line so the launcher can convert it.

## Resources and Nextflow configuration

`--threads` controls the local CPU budget. `--max_memory`, `--max_cpus`, and
`--max_time` set resource caps; they are not requests to increase every task's
resources. For site-specific scheduler settings or a per-process override,
pass a Nextflow config with `-c my-site.config`. See
[Nextflow configuration](https://www.nextflow.io/docs/latest/config.html) and
[Troubleshooting](troubleshooting.md) before adjusting a failed task.
