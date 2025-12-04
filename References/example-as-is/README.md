# example-as-is feature folder

This folder captures the exploratory work that produced the current optimised
settings for the gastruloid Cahn–Hilliard example.  It acts as the historical
record for the "example-as-is" feature effort.

## Directory layout

- `scripts/`
  - `CH1-gast_v0.py`: copy of the upstream Cahn–Hilliard example used in every
    run here.
  - `postprocess_frames.py`: helper that renames output PNGs with their time
    stamps, writes `frames_manifest.csv`, and optionally creates an MP4 movie
    plus montage using `ffmpeg`.
- `Sim results/`
  - `Example-as-is-250-600timesteps/`: first long run (default parameters) kept
    for reference.
  - `perf-tests/`: timing and diagnostic runs grouped by scenario.  Each
    subfolder mirrors the raw log, frames, renaming manifest, and any generated
    movie/montage.

## Adopted standard settings

The following configuration became the recommended default (now mirrored in
`Current model version/`):

```
timestep='0.1s'
endtime='60s'   # or '1s' for the 10-frame smoke test
nelems=50
stable=True
matrix='scipy'
showflux=False
```

Outputs are always post-processed with `postprocess_frames.py` so that frame
names encode their physical time (`frame_0007_t0.7s.png`), and to generate a
movie (`*.mp4`) and montage (`*_montage.png`).

## How we arrived here

### Solver backend comparison

The dense (`matrix='numpy'`) and sparse (`matrix='scipy'`) backends were tested
on the 10-frame scenario (timestep 0.1 s, endtime 1 s, nelems 50):

| Matrix backend | real time |
| -------------- | --------- |
| `numpy`        | 59.45 s   |
| `scipy`        | 8.46 s    |

The sparse backend is therefore the default for single-core runs.

### Parallelisation experiments

We tried Nutils assembly parallelism (`NUTILS_NPROCS`) and threaded BLAS.
Results showed marginal gains at best for this problem size; the single-core
setup stays the baseline.

_10-frame case (≈8 seconds total):_

| Configuration                    | real time |
| -------------------------------- | --------- |
| baseline (`NUTILS_NPROCS=1`)     | 8.29 s    |
| `NUTILS_NPROCS=4`                | 7.95 s    |
| BLAS threads = 4                 | 8.37 s    |
| `NUTILS_NPROCS=4`, BLAS threads 4| 8.01 s    |

_100-frame case (endtime 10 s, ≈55 seconds total):_

| Configuration                    | real time |
| -------------------------------- | --------- |
| baseline (`NUTILS_NPROCS=1`)     | 55.02 s   |
| `NUTILS_NPROCS=4`                | 56.08 s   |
| BLAS threads = 4                 | 55.49 s   |
| `NUTILS_NPROCS=4`, BLAS threads 4| 56.33 s   |

Longer runs show no sustained benefit from parallel options.

### Parameter trials

- Large timesteps (≥1.5 s) failed to converge even with stabilisation and
  coarser meshes. We therefore keep the default `0.1 s` timestep.
- Coarser meshes (e.g. `nelems=25`) were acceptable for visual smoke tests but
  the standard setting keeps `nelems=50` to avoid solver instability warnings.
- The post-processing helper was introduced to replace hashed filenames and to
  generate consistent movies/montages after each run.

### Output catalogue

Every simulation mentioned above (including failed convergence attempts) is
stored under `Sim results/`.  Logs (`log.html`), renamed frames, manifest, and
any generated media live alongside each run for reproducibility.

Refer back to this README when exploring new feature branches; new experiments
can follow the same structure to keep results traceable.
