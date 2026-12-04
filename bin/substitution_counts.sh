#!/bin/bash
# Raw 12-category substitution table (same pipeline as pcliptools-compute-substitution,
# minus the R plotting step) for the HTML summary.
# Usage: substitution_counts.sh BAM GENOME_FASTA > counts.tsv
set -euo pipefail
INPUT_BAM="$1"
GENOME_FASTA="$2"
MIN_READ_DEPTH="1"
LIMITDEPTH="0"
FORWARD_FLAG="--excl-flags 272"
REVERSE_FLAG="--incl-flags 16 --excl-flags 256"
MINMAPQ="55"
MINBASEQ="20"
source /opt/pcliptools/bin/pcliptools-functions
cat \
    <( fun_get_mpileup "${FORWARD_FLAG}" ) \
    <( fun_get_mpileup "${REVERSE_FLAG}" | fun_reverse_complement_mpileup ) \
| awk -v min_read_depth=$MIN_READ_DEPTH \
    '{OFS="\t"} { if ($3!="N" && $4 >= min_read_depth) print($3,$4,$5)}' \
| awk '{reg_string=patsplit($3,string_array,/[ATCG]/)}
    { for (idx=1; idx<=reg_string; ++idx)
        printf "%s", $1">"string_array[idx] (idx < reg_string ? OFS : ORS)
    }' \
| tr " " "\n" \
| sort \
| uniq -c \
| awk '{OFS="\t"}
    { if (NR==1) print "substitution\toccurances"}
    { print $2,$1}'
