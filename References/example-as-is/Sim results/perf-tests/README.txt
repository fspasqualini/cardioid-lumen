Repository standard run parameters
=================================

Simulation presets (all via `custom-script/CH1-gast_v0.py`):
- Mesh: `nelems=50` with `stable=True` and `matrix='scipy'` for the sparse linear solver.
- Time stepping: `timestep='0.1s'`.
- Two canonical durations:
  * Quick check (≈10 frames): `endtime='1s'`.
  * Full baseline (≈600 frames): `endtime='60s'`.
- Prefer `showflux=False` to skip quiver overlays during previews.

Example commands (absolute outdir required so Nutils can write the log URI):
- Quick run:
  `python custom-script/CH1-gast_v0.py timestep='0.1s' endtime='1s' nelems=50 stable=True matrix='scipy' showflux=False outdir='/abs/path/to/run_dir'`
- Full run:
  `python custom-script/CH1-gast_v0.py timestep='0.1s' endtime='60s' nelems=50 stable=True matrix='scipy' showflux=False outdir='/abs/path/to/run_dir'`

Post-processing (frame naming + media bundles):
1. After each run, rename the raw `phase.png` outputs so filenames encode their time stamps and produce helper artefacts:
   `custom-script/tools/postprocess_frames.py /abs/path/to/run_dir --movie /abs/path/to/run_dir/run.mp4 --montage /abs/path/to/run_dir/run_montage.png`
2. The script reads `log.html` to determine the timestep, writes `frames_manifest.csv`, and generates an MP4 movie plus a tiled montage using `ffmpeg`.
3. All downstream automation assumes the renamed frame pattern `frame_####_tXs.png`.

These steps are now considered part of the "standard conditions" workflow.
