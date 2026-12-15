Any parameter can be set via the CLI using two hyphens (`--`) followed by the
parameter name and value. For example:

```sh
renee run --output /data/$USER/renee_project \
    --input assets/samplesheet_hg38.csv \
    --contrasts assets/contrasts_hg38.csv \
    --genome hg38
```

Alternatively, you can create a YAML file with the parameters you want to set.
This is useful for managing multiple parameters or for sharing configurations
with others. Here's an example YAML file with some common parameters:

`assets/params.yml`

```YAML
input: './assets/samplesheet_hg38.csv'
contrasts: './assets/contrasts_hg38.csv'
genome: hg38
```

You can then use these parameters with the `-params-file` option:

```sh
renee run --output /data/$USER/renee_project \
    -params-file assets/params.yml
```
