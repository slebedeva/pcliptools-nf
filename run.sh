#!/bin/bash
# Launch the PAR-CLIP pipeline on SLURM with singularity, keeping every cache, temp and
# work dir under /scratch/$USER/nf. The pipeline is pulled from GitHub at a fixed release;
# extra arguments go to nextflow, e.g.
#   ./run.sh -params-file params.yaml -resume
#   PCLIPTOOLS_NF_REV=<tag-or-commit> ./run.sh -params-file params.yaml
# Run it inside screen/tmux or an sbatch job: nextflow stays alive as the head process.
set -euo pipefail

NF_SCRATCH="${NF_SCRATCH:-/scratch/$USER/nf}"
PCLIPTOOLS_NF_REPO="${PCLIPTOOLS_NF_REPO:-slebedeva/pcliptools-nf}"
PCLIPTOOLS_NF_REV="${PCLIPTOOLS_NF_REV:-v0.1.0}"   # tag or commit SHA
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

nextflow run "${PCLIPTOOLS_NF_REPO}" -r "${PCLIPTOOLS_NF_REV}" -profile singularity --nf_scratch "${NF_SCRATCH}" "$@"
