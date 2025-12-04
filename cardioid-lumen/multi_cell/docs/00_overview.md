# Multi-Cell Track Overview

This track implements multicellular phase-field models to explore cell-scale rules and define robust lumen shape/roughness metrics.

## Solvers

- **HFSP** (`solver_hfsp/`): C++ implementation with detailed division/growth model
- **MCPFM_tauV** (`solver_mcpfm_tauv/`): C++ implementation with lumen pressure + growth time scale
- **MCPFM_Lumen_Fusion** (`solver_mcpfm_lumen_fusion/`): CUDA GPU-accelerated implementation
- **MorphoSim** (`solver_morphosim/`): DEFERRED - MATLAB GUI-based bridge

## Metrics

All solvers output to a common format analyzed by `postprocessing/lumen_metrics/`:
- Lumen segmentation and connected components
- Roughness metrics (R_iso, R_rad, R_kappa)
- Coarsening statistics (N_lumen(t), A_tot(t))

See `01_mcpfm_baselines.md` for baseline metric values.

