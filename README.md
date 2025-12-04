# Cardioid Lumen Coarsening

Scaffold for a two-track modelling effort on active cardioid lumen formation and coarsening:

* **Track 1 (`multi_cell/`)** – Multicellular phase-field models (HFSP/MCPFM) plus MorphoSim to explore cell-scale rules and define lumen roughness/coarsening metrics.
* **Track 2 (`continuum/`)** – Few-phase Cahn–Hilliard with active mechanics (Nutils-based) calibrated against Track 1 via shared metrics and scenarios.

Both tracks share common conventions for configs, launchers, postprocessing, and visualization so that lumen metrics and parameter dictionaries stay aligned.

Current focus: MCPFM_for_Lumen_Fusion as the primary multicellular solver (HFSP/MCPFM_tauV deferred), with MorphoSim used later as a ~100-cell bridge.
