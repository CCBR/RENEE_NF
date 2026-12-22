import groovy.json.JsonException
import groovy.json.JsonSlurper
import java.nio.file.Files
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
        def suffixes = [
            /(.+)[._]R([12])\.f(?:ast)?q\.gz/,
            /(.+)[._]R([12])[._](...)\.f(?:ast)?q\.gz/,
            /(.+)_([12])\.f(?:ast)?q\.gz/
        ]
        for (def suffix in suffixes) {
            def match = filename =~ suffix
            if (match.matches()) {
                def sample = match.groupCount() == 3 ? "${match.group(1)}_${match.group(3)}".toString() : match.group(1)
                return [sample, match.group(2)]
            }
        }
        throw new IllegalArgumentException("Cannot determine the extension of FASTQ ${filename}. Use sample.R1.fastq.gz, sample_R1.fastq.gz, sample_R1_001.fastq.gz, or sample_1.fq.gz (and R2 equivalents).")
    }
}
