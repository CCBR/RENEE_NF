import groovy.json.JsonException
import groovy.json.JsonSlurper
import java.nio.file.Files
import java.nio.file.Path
import nextflow.Nextflow

class LegacyInputs {
    static List<Map> fastqSamples(input) {
        def patterns = input instanceof CharSequence ? [input] : input
        // The RENEE CLI packs multiple FASTQs into one Nextflow argument.
        if (input instanceof CharSequence && input.startsWith('[') && input.endsWith(']')) {
            try {
                patterns = new JsonSlurper().parseText(input.toString())
            } catch (JsonException error) {
                throw new IllegalArgumentException("--input contains an invalid FASTQ list: ${error.message}", error)
            }
        }
        if (!(patterns instanceof List) || !patterns || !patterns.every { it instanceof CharSequence && it }) {
            throw new IllegalArgumentException('--input requires a samplesheet or FASTQ files.')
        }

        def samples = new TreeMap()
        def seen = new HashSet()
        patterns.each { pattern ->
            def matches = Nextflow.files(pattern).findAll { Files.isRegularFile(it) }
            if (!matches) {
                throw new IllegalArgumentException("No FASTQ files match: ${pattern}")
            }
            matches.each { fastq ->
                if (!seen.add(fastq.toAbsolutePath())) {
                    throw new IllegalArgumentException("Duplicate FASTQ input: ${fastq}")
                }
                // Derive the sample from the supplied name before resolving symlinks.
                def (sample, mate) = sampleAndMate(fastq.fileName.toString())
                def reads = samples.computeIfAbsent(sample) { [:] }
                if (reads.containsKey(mate)) {
                    throw new IllegalArgumentException("Multiple R${mate} files for sample ${sample}")
                }
                reads[mate] = fastq.toRealPath().toString()
            }
        }

        def paired = samples.values().any { it.containsKey('2') }
        return samples.collect { sample, reads ->
            if (!reads['1'] || (paired && !reads['2'])) {
                throw new IllegalArgumentException("Missing FASTQ mate for sample ${sample}")
            }
            [sample: sample, replicate: '', fastq_1: reads['1'], fastq_2: reads['2'] ?: '']
        }
    }

    private static List<String> sampleAndMate(String filename) {
        // Match RENEE 2's read suffixes, retaining the three-character lane suffix.
        def suffixes = [/(.+).R([12]).f(?:ast)?q.gz/, /(.+).R([12]).(...).f(?:ast)?q.gz/, /(.+)_([12]).f(?:ast)?q.gz/]
        for (def suffix in suffixes) {
            def match = filename =~ suffix
            if (match.matches()) {
                def sample = match.groupCount() == 3 ? "${match.group(1)}_${match.group(3)}".toString() : match.group(1)
                return [sample, match.group(2)]
            }
        }
        throw new IllegalArgumentException("Cannot determine the extension of FASTQ ${filename}. Use sample.R1.fastq.gz, sample_R1_001.fastq.gz, or sample_1.fq.gz (and R2 equivalents).")
    }

    static boolean isGenomeJson(genome) {
        genome?.toString()?.endsWith('.json')
    }

    static String genomeName(genome) {
        isGenomeJson(genome) ? Path.of(genome.toString()).fileName.toString().replaceFirst(/\.json$/, '') : genome?.toString()
    }

    static Map importGenome(source, String name, Path inputDir, Path launchDir) {
        def keys = [
            GENOMEFILE: 'fasta', GTFFILE: 'genes_gtf', GENOME_STARDIR: 'star_index',
            ANNOTATE: 'annotate', ANNOTATEISOFORMS: 'annotate_isoforms', REFFLAT: 'refflat',
            BEDREF: 'bed_ref', GENEINFO: 'gene_info', QUALIMAP_INFO: 'qualimap_info',
            KARYOBEDS: 'karyobeds', KARYOPLOTER: 'karyoploter', RSEMREF: 'rsem_ref',
            RRNALIST: 'rrna_list', ORGANISM: 'organism', TINREF: 'tin_ref',
            FUSIONBLACKLIST: 'fusion_blacklist', FUSIONCYTOBAND: 'fusion_cytoband',
            FUSIONPROTDOMAIN: 'fusion_protdomain'
        ]
        def path = Nextflow.file(source, glob: false, checkIfExists: true)
        def legacy
        try {
            def json = new JsonSlurper().parse(path)
            legacy = json instanceof Map && json.references instanceof Map ? json.references.rnaseq : null
        } catch (IOException | JsonException error) {
            throw new IllegalArgumentException("Cannot import genome ${source}: ${error.message}", error)
        }
        if (!(legacy instanceof Map)) {
            throw new IllegalArgumentException("Cannot import genome ${source}: expected a references.rnaseq object.")
        }
        def required = ['GENOMEFILE', 'GTFFILE', 'GENEINFO', 'RSEMREF', 'ORGANISM']
        def missing = required.findAll { !legacy[it] }.sort()
        if (missing) {
            throw new IllegalArgumentException("Cannot import genome ${source}: missing legacy reference fields: ${missing.join(', ')}")
        }
        def values = keys.findAll { old, key -> legacy[old] != null && legacy[old] != '' }.collectEntries { old, key ->
            def value = legacy[old]
            if (!(value instanceof String)) {
                throw new IllegalArgumentException("Cannot import genome ${source}: ${old} must be a string.")
            }
            [(key): key == 'organism' ? value : referencePath(value, inputDir)]
        }

        def destination = Files.createDirectories(launchDir.resolve('log')).resolve('imported_genome.config')
        def entries = values.collect { key, value -> "    ${key}: ${quote(value)}" }.join(',\n')
        Files.writeString(destination, "params.genomes[${quote(name)}] = [\n${entries}\n]\n")
        return values
    }

    private static String referencePath(String value, Path inputDir) {
        def expanded = value.replaceAll(/\$(?:\{([^}]+)\}|(\w+))/) { match, braced, bare ->
            def variable = System.getenv(braced ?: bare)
            variable == null ? match : variable
        }
        if (expanded == '~' || expanded.startsWith('~/')) {
            expanded = System.getProperty('user.home') + expanded.substring(1)
        }
        return inputDir.resolve(expanded).toFile().canonicalPath
    }

    private static String quote(String value) {
        return "'" + value.replace('\\', '\\\\').replace("'", "\\'").replace('\r', '\\r').replace('\n', '\\n') + "'"
    }
}
