workflow CHECK_INPUT {
    take:
        sample_input  // CSV samplesheet or legacy FASTQ input

    main:
        def rows = sample_input?.toString()?.endsWith('.csv')
            ? Channel.fromPath(sample_input, glob: false, checkIfExists: true).splitCsv(header: true)
            : Channel.fromList(LegacyInputs.fastqSamples(sample_input))
        def fastq_path = { path ->
            def fastq = file(path.toString().replace('${projectDir}', projectDir.toString()), glob: false)
            if (!fastq.isFile()) {
                error "FASTQ file not found: ${fastq}"
            }
            fastq
        }

        ch_samples = rows
            .map { row ->
                if (!row.sample?.toString()?.trim() || !row.fastq_1?.toString()?.trim()) {
                    error "Each samplesheet row must specify a sample and fastq_1: ${row}"
                }
                def replicate = row.replicate?.toString()?.trim() ? row.replicate : ''
                def paired = !!row.fastq_2?.toString()?.trim()
                def meta = [
                    id       : replicate ? "${row.sample}_${replicate}" : row.sample,
                    sample   : row.sample,
                    replicate: replicate,
                    single_end: !paired
                ]

                if (params.smallRna && paired) {
                    error "The --small-rna option is only supported with single-end data, but sample ${meta.id} is paired-end."
                }
                def reads = [fastq_path(row.fastq_1)]
                if (paired) {
                    reads << fastq_path(row.fastq_2)
                }
                tuple(meta, reads)
            }
            .toList()
            .map { samples ->
                if (!samples) {
                    error 'The samplesheet contains no samples.'
                }
                def ids = new HashSet()
                samples.each { meta, reads ->
                    if (!ids.add(meta.id.toString())) {
                        error "Duplicate sample ID ${meta.id}. Use a unique sample or replicate label."
                    }
                }
                samples
            }

        ch_reads = ch_samples.flatMap { it }
        ch_samplesheet = ch_samples
            .map { samples ->
                def lines = samples.collect { meta, reads ->
                    [meta.sample, meta.replicate, reads[0], reads.size() == 2 ? reads[1] : '']
                        .collect { csvField(it.toString()) }
                        .join(',')
                }
                (['sample,replicate,fastq_1,fastq_2'] + lines).join('\n') + '\n'
            }
            .collectFile(name: 'samplesheet.valid.csv', sort: false)

    emit:
        reads = ch_reads  // channel: [ meta, [ reads ] ]
        samplesheet = ch_samplesheet
}

def csvField(String value) {
    value.find(/[,"\r\n]/) ? '"' + value.replace('"', '""') + '"' : value
}
