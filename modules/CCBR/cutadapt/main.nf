process CUTADAPT {
    tag { meta.id }
    label 'process_high'

    container 'nciccbr/ncigb_cutadapt_v1.18:latest'

    input:
        tuple val(meta), path(reads)

    output:
        tuple val(meta), path('*.trim.fastq.gz'), emit: reads
        tuple val(meta), path('*.log')          , emit: log
        tuple val("${task.process}"), val("cutadapt"), eval('cutadapt --version'), topic: versions, emit: versions_cutadapt

    when:
        task.ext.when == null || task.ext.when

    script:
    def prefix = task.ext.prefix ?: "${meta.id}"
    def isSingle = meta.single_end
    // Keep sample IDs ending in _1 or _2 distinct from paired-end mate suffixes.
    def trimmed  = isSingle ? "-o ${prefix}.R1.trim.fastq.gz" : "-o ${prefix}_1.trim.fastq.gz -p ${prefix}_2.trim.fastq.gz"

    // Snakemake parameters:
    //"FASTAWITHADAPTERSETD": "resources/TruSeq_and_nextera_adapters.consolidated.fa", I think okay to be different
    //"LEADINGQUALITY": 10, for -q
    //"TRAILINGQUALITY": 10, for -q
    //"MINLEN": 35,
    //"CUTADAPT_MIN_READS": 100 not implemented yet

    // minimum read length to keep after trimming; 16 for small RNA libraries
    def minlen = task.ext.min_length ?: 35

    def args = [
            '--nextseq-trim=2',
            '--trim-n -n 5 -O 5',
            '-q 10,10',
            '-b file:/opt2/TruSeq_and_nextera_adapters.consolidated.fa'
        ]
    if (isSingle) {
        args += [
            "-m ${minlen}" // 35 by default, to match Snakemake parameters
        ]
    } else {
        args += [
            '-B file:/opt2/TruSeq_and_nextera_adapters.consolidated.fa',
            "-m ${minlen}:${minlen}", // 35:35 by default, to match Snakemake parameters
        ]
    }
    args = args.join(' ').trim()
    // if user overrides args, use those instead
    args = task.ext.args ?: args
    """
    cutadapt \
        --cores ${task.cpus} \
        ${args} \
        ${trimmed} \
        ${reads} \
        > ${prefix}.cutadapt.log 2>&1
    """

    stub:
    def prefix  = task.ext.prefix ?: "${meta.id}"
    def isSingle = meta.single_end
    def trimmed = isSingle ? "${prefix}.R1.trim.fastq.gz" : "${prefix}_1.trim.fastq.gz ${prefix}_2.trim.fastq.gz"
    """
    touch ${prefix}.cutadapt.log
    touch ${trimmed}
    """
}
