#!/bin/bash
# Launch the PAR-CLIP pipeline on SLURM with singularity, keeping every cache, temp and
# work dir under /scratch/$USER/nf. Extra arguments go to nextflow, e.g.
#   ./run.sh --manifest my_samples.tsv --container /scratch/$USER/nf/pcliptools.sif -resume
# Run it inside screen/tmux or an sbatch job: nextflow stays alive as the head process.
set -euo pipefail

NF_SCRATCH="${NF_SCRATCH:-/scratch/$USER/nf}"
export NXF_HOME="${NF_SCRATCH}/home"
export NXF_WORK="${NF_SCRATCH}/work"
export NXF_TEMP="${NF_SCRATCH}/tmp"
export NXF_SINGULARITY_CACHEDIR="${NF_SCRATCH}/singularity"
export NXF_APPTAINER_CACHEDIR="${NF_SCRATCH}/singularity"
export SINGULARITY_TMPDIR="${NF_SCRATCH}/tmp"
export APPTAINER_TMPDIR="${NF_SCRATCH}/tmp"
export SINGULARITY_CACHEDIR="${NF_SCRATCH}/singularity"
export APPTAINER_CACHEDIR="${NF_SCRATCH}/singularity"
mkdir -p "${NXF_HOME}" "${NXF_WORK}" "${NXF_TEMP}" "${NXF_SINGULARITY_CACHEDIR}"

cd "$(dirname "${BASH_SOURCE[0]}")"
nextflow run main.nf -profile singularity --nf_scratch "${NF_SCRATCH}" "$@"
