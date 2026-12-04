#!/usr/bin/env nextflow
/*
 * PAR-CLIP QC: T>C substitution profile + T>C bigWig for every library in the manifest,
 * and pcliptools-cluster peak calling for the PAR-CLIP libraries; one HTML report each.
 *
 * Manifest (TSV, no header): sample<TAB>group, '#' lines and blank lines ignored.
 *   sample  -> <bam_dir>/<sample>.genomeUnique.dedup.bam(.bai)
 *   group   -> label used by the substitution report; libraries of group
 *              params.peak_group (default "PAR-CLIP") also go through peak calling.
 *              Non-4sU libraries (eCLIP) belong in a different group as negative control.
 *
 * Run: nextflow run main.nf -profile singularity -params-file params.example.yaml
 */
nextflow.enable.dsl = 2

params.manifest     = null   // TSV, see above
params.bam_dir      = null   // dir with <sample>.genomeUnique.dedup.bam + .bai
params.fasta        = null   // genome FASTA, with .fai next to it
params.chrom_sizes  = null
params.gtf          = null   // Ensembl-style GTF (peak calling only)
params.peak_group   = 'PAR-CLIP'
params.outdir       = 'results'

process SUBSTITUTION {
    tag "$sample"
    publishDir "${params.outdir}/substitution", mode: 'copy'

    input:
    tuple val(sample), val(group), path(bam), path(bai)
    tuple path(fasta), path(fai)

    output:
    tuple val(sample), path("${sample}.substitution.pdf"), emit: pdf
    tuple val(sample), path("${sample}.substitution_counts.tsv"), emit: counts

    script:
    """
    pcliptools-compute-substitution -b ${bam} -t ${sample} -d 1 -f ${fasta}
    mv ${sample}.pdf ${sample}.substitution.pdf
    substitution_counts.sh ${bam} ${fasta} > ${sample}.substitution_counts.tsv
    """
}

process PDF_TO_PNG {
    tag "$sample"
    publishDir "${params.outdir}/substitution", mode: 'copy'

    input:
    tuple val(sample), path(pdf)

    output:
    tuple val(sample), path("${sample}.substitution.png")

    script:
    """
    pdftoppm -png -r 150 -singlefile ${pdf} ${sample}.substitution
    """
}

process T2C_BIGWIG {
    tag "$sample"
    publishDir "${params.outdir}/substitution", mode: 'copy'

    input:
    tuple val(sample), val(group), path(bam), path(bai)
    tuple path(fasta), path(fai)
    path chrom_sizes

    output:
    tuple val(sample), path("${sample}-T2C-bs-1.CPM.bw")

    script:
    """
    mismatch_bedgraph.sh ${bam} ${fasta} ${sample}
    pcliptools-compute-bigwig -f ${sample}.forward.bedg.gz -r ${sample}.reverse.bedg.gz \\
        -n ${sample} -g ${chrom_sizes} -t T2C
    # the uncompressed intermediate is redundant with the .bw and large genome-wide
    rm -f ${sample}-T2C-bs-1.CPM.bedg
    """
}

process PEAKS {
    tag "$sample"
    publishDir "${params.outdir}/peaks", mode: 'copy'
    // resources: see nextflow.config

    input:
    tuple val(sample), val(group), path(bam), path(bai)
    tuple path(fasta), path(fai)
    path gtf

    output:
    path "out/*"

    script:
    """
    mkdir out && cd out
    pcliptools-cluster -b ../${bam} -n ${sample} -t ${task.cpus} -g ../${gtf} -f ../${fasta}
    """
}

process SUBSTITUTION_REPORT {
    publishDir params.outdir, mode: 'copy'

    input:
    path manifest, stageAs: 'manifest_in.tsv'
    path files

    output:
    path "parclip_substitution_report.html"

    script:
    """
    cp manifest_in.tsv samples_manifest.tsv
    substitution_report.py .
    """
}

process PEAKS_REPORT {
    publishDir params.outdir, mode: 'copy'

    input:
    path files

    output:
    path "peak_calling_report.html"

    script:
    """
    peaks_report.py .
    """
}

workflow {
    [ 'manifest', 'bam_dir', 'fasta', 'chrom_sizes', 'gtf' ].each { p ->
        if( !params[p] ) error "missing --${p}"
    }

    manifest = file(params.manifest, checkIfExists: true)
    fasta    = Channel.value( [ file(params.fasta, checkIfExists: true),
                                file("${params.fasta}.fai", checkIfExists: true) ] )

    libs = Channel.fromPath(manifest)
        .splitCsv(sep: '\t')
        .filter { row -> row[0] && !row[0].startsWith('#') }
        .map { row ->
            def bam = file("${params.bam_dir}/${row[0]}.genomeUnique.dedup.bam", checkIfExists: true)
            tuple(row[0], row[1], bam, file("${bam}.bai", checkIfExists: true))
        }

    SUBSTITUTION(libs, fasta)
    png = PDF_TO_PNG(SUBSTITUTION.out.pdf)
    bw  = T2C_BIGWIG(libs, fasta, file(params.chrom_sizes, checkIfExists: true))

    SUBSTITUTION_REPORT(
        manifest,
        SUBSTITUTION.out.counts.mix(png, bw).map { it[1] }.collect()
    )

    peaks = PEAKS(libs.filter { it[1] == params.peak_group }, fasta, file(params.gtf, checkIfExists: true))
    PEAKS_REPORT(peaks.collect())
}
