#!/bin/bash
# Per-strand mismatch bedgraphs (chr,start,end,ref_base,depth,strand,T2C,nonT2C), the same
# intermediate pcliptools-cluster produces, generated standalone since bigwig export
# doesn't need the GTF-based peak calling that follows it.
# Usage: mismatch_bedgraph.sh BAM GENOME_FASTA SAMPLE
#   -> SAMPLE.forward.bedg.gz, SAMPLE.reverse.bedg.gz
set -euo pipefail
INPUT_BAM="$1"
GENOME_FASTA="$2"
S="$3"
FORWARD_FLAG="--excl-flags 272"
REVERSE_FLAG="--incl-flags 16 --excl-flags 256"
MINMAPQ="55"
MINBASEQ="20"
LIMITDEPTH="0"
USE_THREADS="${USE_THREADS:-4}"
source /opt/pcliptools/bin/pcliptools-functions
fun_get_mpileup "${FORWARD_FLAG}" \
    | fun_unify_mpileup \
    | fun_get_mismatch_count "+" \
    | gzip -c > "${S}.forward.bedg.gz"
fun_get_mpileup "${REVERSE_FLAG}" \
    | fun_reverse_complement_mpileup \
    | fun_unify_mpileup \
    | fun_get_mismatch_count "-" \
    | gzip -c > "${S}.reverse.bedg.gz"
