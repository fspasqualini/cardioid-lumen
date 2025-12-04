# 0. Goal

Build a **cohesive modelling framework for active cardioid lumen coarsening** by:

* Using **multicellular phase-field models** (HFSP/MCPFM, MorphoSim) to explore cell-scale rules and define robust **lumen shape/roughness metrics**.
* Developing a **few-phase Cahn–Hilliard + active-mechanics model** in 2D and 3D, calibrated against the multicellular simulations via those metrics.

The two lines of development are **numerically independent** but **coupled by shared metrics, scenarios, and parameter dictionaries**.

---

# 1. Top-level repository layout

Target layout for the new project repo (e.g. `cardioid-lumen`):

```text
cardioid-lumen/
  README.md
  starting_plan.md
  sim-results/           # gitignored; per-run artifacts + notes
  papers/                 # optional: PDFs, citation lists, notes

  multi_cell/             # Track 1: many cells (HFSP/MCPFM + MorphoSim)
    docs/
    configs/
    models/
      solver_hfsp/              # DEFERRED - C++ HFSP wrapper
      solver_mcpfm_tauv/        # DEFERRED - C++ MCPFM_tauV wrapper
      solver_mcpfm_lumen_fusion/ # CUDA MCPFM_for_Lumen_Fusion wrapper (canonical)
      solver_morphosim/         # DEFERRED - MATLAB GUI-based
      cardioid_phys/
    launchers/
    postprocessing/
      lumen_metrics/
    viz/

  continuum/              # Track 2: few-phase CH (+ mechanics) in 2D/3D
    docs/
    configs/
    models/
    launchers/
    postprocessing/
      lumen_metrics/      # re-uses same API as multi_cell
    viz/
```

**Conventions**

* **`docs/`** – design notes, model derivations, links to relevant papers, small “how-to run” guides.
* **`configs/`** – YAML/JSON/TOML files encoding parameters and initial conditions for each named experiment.
* **`models/`** – simulation code (wrappers around external repos + project-specific modules).
* **`launchers/`** – command-line entrypoints, job scripts (local + cluster).
* **`postprocessing/`** – pure analysis of saved fields (HDF5/NPZ/VTK), no solver dependencies.
* **`viz/`** – plotting and movie-making scripts/notebooks, taking post-processed data as input.
* **Viz outputs** – save 2D snapshots as `.png`, 3D fields as `.vti`, and prepare either PNG montages or ParaView time-series state for each simulation.
* **`sim-results/`** – gitignored; each sim run gets a timestamped subfolder with artifacts and a short markdown note linking configs and scripts.

External repos (`hfsp`, `MCPFM_tauV-model`, `MorphoSim`, `GutCH`, etc.) stay **outside** and are accessed via wrappers / path configs, or added as git submodules if needed.

**Solver slots and status**

* `solver_mcpfm_lumen_fusion/`: canonical baseline for B0 (use first).
* `solver_mcpfm_tauv/`: deferred; same API to wire later if needed.
* `solver_hfsp/`: deferred; same API to wire later if needed.
* `solver_morphosim/`: deferred; rely on upstream GUI-less mode as a bridge at ~100 cells, no dev work until core pipeline is stable.

---

# 2. Track 1 – `multi_cell/` (many cells via FD + MorphoSim)

## 2.1. Structure

```text
multi_cell/
  docs/
    00_overview.md
    01_mcpfm_baselines.md
    02_cardioid_extension.md
    03_morphosim_bridge.md

  configs/
    baseline_pancreas.yml
    baseline_mdck.yml
    cardioid_passive_2d.yml
    cardioid_active_2d.yml
    morphosim_bridge_2d.yml

  models/
    solver_hfsp/              # DEFERRED - C++ HFSP wrapper (align API)
      hfsp_io.py              # read/write fields, parameter mapping
      hfsp_runner.py          # thin wrapper around upstream code
    solver_mcpfm_tauv/        # DEFERRED - C++ MCPFM_tauV wrapper
      mcpfm_tauv_io.py
      mcpfm_tauv_runner.py
    solver_mcpfm_lumen_fusion/ # CUDA MCPFM_for_Lumen_Fusion wrapper (canonical B0 target)
      mcpfm_fusion_io.py
      mcpfm_fusion_runner.py
    solver_morphosim/         # DEFERRED - MATLAB GUI-based, use as-is
      morphosim_io.py
      morphosim_runner.py
    cardioid_phys/
      cm_noncm_types.py    # cell type flags & rules
      cm_contractility.py  # energy modifiers for CM cells
      beating_schedules.py # zeta(t) patterns
      init_geometries.py   # cardioid initial conditions

  launchers/
    run_mcpfm_baseline.py
    run_mcpfm_cardioid_passive.py
    run_mcpfm_cardioid_active.py
    run_morphosim_bridge.py

  postprocessing/
    lumen_metrics/
      __init__.py
      segmentation.py      # threshold + connected components
      roughness_2d.py      # R_iso, R_rad, R_kappa
      coarsening_stats.py  # N_lumen(t), A_tot(t), distributions
    coarse_grain/
      cm_fraction_field.py # build coarse c_CM(x,y) from cell data

  viz/
    plot_lumen_shapes.py
    plot_coarsening_curves.py
    make_lumen_movies.py     # produce PNG frames + montages; export VTI for 3D if present
```

## 2.2. Milestones (B0–B2 + MorphoSim bridge)

### B0 – Reproduce MCPFM baselines and build metrics

**Objective**

* Validate we can run MCPFM_for_Lumen_Fusion and reproduce published lumen morphology regimes.
* Build a solver-agnostic **lumen metrics library** that operates purely on field snapshots.

**Tasks**

1. **Runner + I/O**

   * `models/solver_mcpfm_lumen_fusion/mcpfm_fusion_runner.py`: wrapper that:

     * reads a config from `configs/*.yml`,
     * calls upstream MCPFM executable or scripts,
     * dumps lumen and tissue fields at fixed delta t as `.npy` or HDF5 2D arrays.
   * Minimal requirement per snapshot:

     * `u_lumen(x,y)`
     * `u_tissue(x,y)` (or sum of all cell fields).

2. **Lumen segmentation (postprocessing/lumen_metrics/segmentation.py)**

   * Threshold: `lumen_mask = (u_lumen > 0.5)`.
   * Connected components labelling (4/8-connectivity).
   * Size threshold to drop tiny components.

3. **Roughness + coarsening metrics (roughness_2d.py, coarsening_stats.py)**

   * Per-lumen:

     * Area `A` and perimeter `P`.
     * Isoperimetric ratio (R_iso = P / (2 sqrt(pi A))).
     * Radial roughness (R_rad = sigma_r / r_bar) from centroid-based polar sampling.
     * Optional curvature-based roughness (R_kappa).
   * Per snapshot:

     * Number of lumens `N_lumen`.
     * Total lumen area `A_tot`.
     * Distributions of `R_iso`, `R_rad`, `R_kappa`.
     * Optional “rough lumen fraction” (f_rough).

4. **Baseline experiments**

   * Use MCPFM default MDCK / pancreatic configs.
   * Run, postprocess, and record baseline distributions of roughness metrics:

     * Expect R_iso ~ 1, low R_rad.

**Deliverable**

* `docs/01_mcpfm_baselines.md` summarising:

  * which upstream configs were used,
  * typical values of metrics in “smooth epithelial cyst” regime,
  * chosen threshold(s) for “rough vs smooth”.

These metrics become **frozen API** and will be reused in `continuum/`.

---

### B1 – Minimal 2D cardioid extension (passive CM vs non-CM)

**Objective**

Introduce CM vs non-CM cell identities and simple mechanical differences, without time-dependent beating, and see if we can increase lumen roughness.

**Tasks**

1. **Cell types and rules (`cardioid_phys/cm_noncm_types.py`)**

   * Type flag per cell: `type[i]` in {CM, nonCM}.
   * Initial patterns:

     * Option A: outer CM shell + inner non-CM.
     * Option B: all non-CM, then CM differentiation at boundary at `t_diff`.

2. **Division rules**

   * Non-CM: keep MCPFM division (volume threshold + minimum inter-division time).
   * CM: division rate approx 0.

3. **Mechanical parameters (`cm_noncm_types.py`)**

   * CM–CM, CM–nonCM, nonCM–nonCM adhesion/interaction coefficients.
   * CM–lumen vs nonCM–lumen interface terms.

4. **Barrier cells (optional)**

   * Mark a subset of non-CM as “barrier” with different lumen interaction (low permeability proxy).

5. **Parameter sweeps**

   * Use `configs/cardioid_passive_2d.yml` variants to sweep:

     * CM shell thickness.
     * CM–lumen tension.
     * Barrier cell fraction/strength.

6. **Analysis**

   * Run `postprocessing/lumen_metrics` on all sweeps.
   * Identify parameters that significantly increase `R_iso`, `R_rad`, or change coarsening behaviour `N_lumen(t)`.

**Deliverable**

* `docs/02_cardioid_extension.md` with:

  * summary of passive cardioid parameter regimes,
  * which knobs consistently increase lumen roughness **without** beating.

---

### B2 – Add CM contractility and simple “beating”

**Objective**

Demonstrate that time-dependent CM activity can robustly push lumen shapes into a “rough” regime as measured by our metrics.

**Tasks**

1. **Static CM contractility (`cm_contractility.py`)**

   * Add energy term increasing CM cortical tension / preferred smaller area.
   * Calibrate so that CM shell visibly tightens lumen boundary.

2. **Time-dependent beating (`beating_schedules.py`)**

   * Implement zeta(t) = zeta0[1 + A_zeta sin(omega t)] for CM contractility parameter.
   * Allow config to control A_zeta, omega, onset time.

3. **Simulations**

   * Use `configs/cardioid_active_2d.yml` to explore:

     * A_zeta from 0 (static) to sufficiently large.
     * omega relative to relaxation times (slow vs fast beating).

4. **Analysis**

   * Compare roughness metrics and coarsening across (A_zeta, omega).
   * Identify parameter ranges where:

     * Mean `R_iso`, `R_rad` increase beyond epithelial baseline.
     * Lumen coarsening statistics differ (e.g. more frequent fusion/fission).

**Deliverable**

* Updated `docs/02_cardioid_extension.md` with:

  * “phase diagram” slices of roughness vs (A_zeta, omega).
  * Precise definition of scenarios to be replicated in `continuum/`.

---

#### MorphoSim bridge (~100-cell regime) [DEFERRED]

**Objective**

Use MorphoSim as a bridge between fully multicellular PF (MCPFM) and coarse-grained CH models.

**Status**: Deferred until core pipeline (B0-B2) is validated. MorphoSim requires MATLAB GUI integration which is non-trivial.

**Tasks**

1. **Wrapper (`models/solver_morphosim`)**

   * Implement `morphosim_runner.py` to:

     * configure a ~100-cell spheroid with lumen,
     * tag CM vs non-CM analogues,
     * run using MorphoSim GUI-less mode.

2. **Output**

   * Export coarse fields analogous to MCPFM:

     * `u_lumen(x,y)`
     * `u_tissue(x,y)`
     * approximate CM fraction field.

3. **Comparison**

   * Run lumen metrics on MorphoSim outputs.
   * Compare with MCPFM cardioid runs to check whether key roughness/coarsening trends persist at similar cell counts.

**Deliverable**

* `docs/03_morphosim_bridge.md` with:

  * description of MorphoSim setups,
  * comparison plots vs MCPFM metrics,
  * notes on which observables are robust to model choice.

---

# 3. Track 2 – `continuum/` (few-phase CH + mechanics, 2D to 3D)

Track 2 starts **after** B0–B2 metrics are stable, so it can immediately use the same analysis pipeline.

## 3.1. Structure

```text
continuum/
  docs/
    00_overview.md
    01_ch_core.md
    02_multispecies_cm_noncm.md
    03_active_cardioid_2d.md
    04_active_cardioid_3d.md

  configs/
    ch_drop_2d.yml
    ch_tissue_lumen_2d.yml
    ch_cm_noncm_passive_2d.yml
    ch_cm_active_2d.yml
    ch_cm_active_3d.yml

  models/
    ch_core_nutils.py         # baseline 2D CH solver
    ch_tissue_lumen.py        # adds growth and lumen
    ch_multispecies_cm.py     # adds c_CM, c_N
    ch_active_cm.py           # adds active stress / simple Q
    # optional: wrappers for FEniCS / PetIGA later

  launchers/
    run_ch_drop_2d.py
    run_cardioid_passive_2d.py
    run_cardioid_active_2d.py
    run_cardioid_active_3d.py

  postprocessing/
    lumen_metrics/            # same API as multi_cell
      (symlink or copy of multi_cell/postprocessing/lumen_metrics)
    calibration/
      compare_to_multicell.py # matching metrics between tracks

  viz/
    plot_cardioid_2d.py
    plot_cardioid_3d_slices.py
    make_3d_movies.py        # produce PNG frames/montages; export VTI + ParaView time series for 3D
```

## 3.2. Milestones (A0–A4)

**A0 – CH core in 2D**

* Implement CH on a periodic square in Nutils (`ch_core_nutils.py`).
* Verify mass conservation and standard coarsening.

**A1 – Tissue vs lumen + growth**

* Introduce phi as tissue vs lumen order parameter.
* Add growth term in tissue regions (simple logistic).
* Recreate a passive “epithelial cyst” toy problem in 2D.
* Run lumen metrics; confirm it falls into the smooth baseline regime identified in B0.

**A2 – CM vs non-CM composition**

* Add fields c_CM, c_N with c_CM + c_N = phi.
* Implement differentiation and proliferation rules mirroring B1 passive cardioid.
* Use same initial geometry and approximated CM fraction from B1/B2 as calibration targets.

**A3 – Active CM (2D)**

* Introduce active stress (simplest first: scalar active tension at lumen boundary modulated by local CM fraction).
* Optionally add a simple Q-like anisotropy field.
* Define zeta(t) beating schedules paralleling B2.
* Tune parameters until metrics (R_iso, R_rad, N_lumen(t)) match multicellular runs for at least one scenario.

**A4 – 3D extension**

* Port A3 PDE system to 3D in Nutils.
* Start with one simple calibration scenario (single rough lumen).
* Reuse lumen metrics where applicable (now operating on 3D surfaces; may need adapted roughness metrics in postprocessing).

---

# 4. Shared conventions and data formats

* **Snapshot format:**

  * Prefer HDF5 with datasets: `u_lumen`, `u_tissue`, `c_cm` (optional), `dx`/`dy`/`dz`, `time`.
  * Numpy `.npz` acceptable for 2D prototypes.
  * For viz: save derived 2D snapshots as `.png`; export 3D fields as `.vti` and prepare ParaView-readable time series.
* **Coordinate convention:**

  * 2D: arrays indexed as `[ny, nx]`, with `x` along axis 1, `y` along axis 0.
  * 3D: `[nz, ny, nx]`.
* **Units:**

  * Use dimensionless units internally; record mapping to physical scales in `docs/` for each track.

---

# 5. Immediate next actions

1. **Create this repo skeleton** (folders + empty `README.md` and `starting_plan.md`).
2. **Focus B0 on `solver_mcpfm_lumen_fusion`** and write the minimal runner that:

   * Loads a simple MCPFM example config.
   * Runs one 2D simulation.
   * Dumps `u_lumen` and `u_tissue` snapshots as `.npy` or HDF5.
   * Keep `solver_hfsp/` and `solver_mcpfm_tauv/` as API-aligned placeholders to be wired later.
   * MorphoSim stays deferred; use the upstream repo “as is” when we reach the bridge step.
3. **Implement `postprocessing/lumen_metrics/segmentation.py` and `roughness_2d.py`** and run on the MCPFM baseline.
4. **Document everything you did in `multi_cell/docs/01_mcpfm_baselines.md`** with the exact config and git commit IDs of upstream repos.
5. **Standardise simulation result drops**: for each run, create `sim-results/<tag>_<YYYYMMDD-HHMMSS>/` with:
   * A short `notes.md` pointing to the config and scripts used (run + viz).
   * Final artifacts (metrics, movies, montages); frame dumps go under `frames/`.
   * PNG snapshots for 2D, VTI + ParaView time series for 3D.

Once those four steps are done, you have:

* A concrete baseline,
* A frozen metrics API, and
* A clean place for Cursor to start grafting CH/Nutils code later without touching the multicellular line.
