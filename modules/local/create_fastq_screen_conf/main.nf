process CREATE_FASTQ_SCREEN_CONF {
    tag "fastq_screen_conf"
    label 'process_single'
    container "${params.containers.base}"

    input:
        path(conf1_template)
        path(conf2_template)

    output:
        path("fastq_screen_p1.conf"), emit: conf1
        path("fastq_screen_p2.conf"), emit: conf2

    when:
        task.ext.when == null || task.ext.when

    script:
        // DATABASE paths in the templates already point to the staged database directory.
    """
        cp "${conf1_template}" fastq_screen_p1.conf
        cp "${conf2_template}" fastq_screen_p2.conf
    """
}
