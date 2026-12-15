process WRITE_SHARED_RESOURCES_CONFIG {
    label 'process_single'
    container "${params.containers.base}"

    input:
        path(kraken_db_dir)
        path(fastq_screen_conf1, stageAs: 'bundled/*')
        path(fastq_screen_conf2, stageAs: 'bundled/*')
        path(arriba_blacklist)

    output:
        path("shared_resources.config"), emit: conf
        path("fastq_screen_p1.conf"), emit: fastq_screen_conf1
        path("fastq_screen_p2.conf"), emit: fastq_screen_conf2

    script:
    // Sibling of shared_resources/ itself, mirroring WRITE_GENOME_CONFIG's
    // <genome name>.config sitting alongside genome/<genome name>/. Absolute,
    // so a later analysis run's `-c` keeps working regardless of its own
    // --outputDir -- matches how the databases this points at are actually
    // published (see Utils.sharedResourcesDir / main.nf's output {} block).
    def shared_resources_dir = Utils.sharedResourcesDir(params)
    // Version pin mirrors main.nf's arriba_database output {} block and
    // modules/nf-core/arriba/download/main.nf -- keep these in sync.
    def arriba_db_dir = "${shared_resources_dir}/arriba_v2.5.0/database"
    """
    cp "${fastq_screen_conf1}" fastq_screen_p1.conf
    cp "${fastq_screen_conf2}" fastq_screen_p2.conf

    {
        echo 'params {'
        echo '    kraken2_db_dir     = "${shared_resources_dir}/${kraken_db_dir.name}"'
        echo '    fastq_screen_db_dir = "${shared_resources_dir}/fastq_screen_db"'
        echo '    fastq_screen_conf  = "${shared_resources_dir}/fastq_screen_db/fastq_screen_p1.conf"'
        echo '    fastq_screen_conf2 = "${shared_resources_dir}/fastq_screen_db/fastq_screen_p2.conf"'
        echo '    arriba_db_dir      = "${arriba_db_dir}"'
        echo '}'
    } > shared_resources.config
    """

    // No stub block: copying and writing configs is cheap enough to run under -stub-run.
}
