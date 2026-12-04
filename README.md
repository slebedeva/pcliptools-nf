# parclip_nf

Nextflow pipeline for PAR-CLIP QC on nf-core/clipseq output
(T>C substitution profile, T>C bigWig, pcliptools-cluster peaks, one HTML report each).

    ./run.sh -params-file params.yaml [-resume]   # start from params.example.yaml

`run.sh` pulls `slebedeva/pcliptools-nf` at release `v0.1.0`; pick another tag or commit with
`PCLIPTOOLS_NF_REV=<tag-or-sha> ./run.sh ...`. To test local changes: `nextflow run . -profile singularity ...`.

Runs on SLURM (`smp`) with singularity; all caches/work/tmp go to `/scratch/$USER/nf`
(`NF_SCRATCH=... ./run.sh` to relocate). Required inputs: `manifest`, `bam_dir`, `fasta` (+`.fai`), `chrom_sizes`, `gtf`.
Manifest: `sample<TAB>group`, `#` lines ignored;
groups equal to `--peak_group` (default `PAR-CLIP`) also get peak calling.

## Container

`docker://crc1678inf/pcliptools:0.1`, built from git tag `0.1` of
<https://github.com/slebedeva/pcliptools_container> (pcliptools + poppler-utils). Singularity
pulls it on first use and caches it under `/scratch/$USER/nf/singularity`; override with
`--container`. To pre-pull:

    cd /scratch/$USER/nf/singularity && apptainer pull crc1678inf-pcliptools-0.1.img docker://crc1678inf/pcliptools:0.1

## Note

This pipeline was generated with [Claude Code](https://claude.com/claude-code) (Anthropic) and
reviewed/run by the author. Check results against your own expectations before relying on them.
