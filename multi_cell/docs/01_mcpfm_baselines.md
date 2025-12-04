# MCPFM baselines (WIP)

This note tracks the MCPFM_for_Lumen_Fusion (primary) and HFSP/MCPFM_tauV (deferred) baselines used to define lumen roughness metrics before adding cardioid-specific rules.

## What counts as a baseline

* Upstream solver config (MDCK or pancreas default) plus the exact git commit of the external repo.
* Snapshot cadence and fields exported: `u_lumen(x,y)`, `u_tissue(x,y)` on a 2D grid with recorded `dx`, `dy`, and `time`.
* Postprocessing via `postprocessing/lumen_metrics` to extract `N_lumen`, `A_tot`, `R_iso`, `R_rad` distributions for the smooth cyst regime.

## Current status

* The upstream solver is not wired in this repo yet.
* A mock config is available to exercise the pipeline end-to-end for the Lumen_Fusion slot:
  * Config: `multi_cell/configs/mcpfm_lumen_fusion_mock.yml`
  * Runner: `python multi_cell/models/solver_mcpfm_lumen_fusion/mcpfm_fusion_runner.py --config multi_cell/configs/mcpfm_lumen_fusion_mock.yml --mock`
  * Outputs: `outputs/mcpfm_lumen_fusion_mock/snapshot_*.npz` containing `u_lumen`, `u_tissue`, `dx`, `dy`, `time`.
* Metrics example on one snapshot:

```bash
python - <<'PY'
from multi_cell.models.solver_mcpfm_lumen_fusion.mcpfm_fusion_io import load_snapshot_npz
from multi_cell.postprocessing.lumen_metrics.coarsening_stats import snapshot_metrics

snap = load_snapshot_npz("outputs/mcpfm_lumen_fusion_mock/snapshot_0002.npz")
metrics = snapshot_metrics(snap["u_lumen"], spacing=(snap["dx"], snap["dy"]))
print(metrics["n_lumen"], metrics["total_area"], metrics["per_lumen"][0]["r_iso"], metrics["per_lumen"][0]["r_rad"])
PY
```

## TODO when upstream MCPFM is available

1. Record the upstream repo URL and git commit hash used for MDCK/pancreas baselines.
2. Update `multi_cell/configs/baseline_mdck.yml` (or a dedicated Lumen_Fusion baseline config) with the real `upstream_command` and `workdir`.
3. Run the baseline, save snapshots as `.npz`, and log typical metric values here (mean/variance of `R_iso`, `R_rad`, coarsening curves).
