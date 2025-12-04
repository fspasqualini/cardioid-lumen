# Cardioid Lumen Coarsening Framework

A two-track modelling framework for cardiac organoid ("cardioid") lumen coarsening that connects cell-scale mechanics to continuum 3D mechanics.

## Overview

This framework consists of two independent but cross-calibrated tracks:

1. **Multicellular track** (`multi_cell/`): Many-cell phase-field models (HFSP/MCPFM variants) used to explore cell-scale rules and define robust lumen shape/roughness metrics.

2. **Continuum track** (`continuum/`): Few-phase Cahn-Hilliard + active-mechanics model in 2D and 3D, calibrated against multicellular simulations via shared metrics.

## Structure

- `multi_cell/` - Track 1: Multicellular phase-field simulations
- `continuum/` - Track 2: Continuum Cahn-Hilliard models
- `papers/` - Reference papers and documentation
- `starting_plan.md` - Detailed project plan and milestones

## Quick Start

See `starting_plan.md` for detailed milestones and implementation roadmap.

## External Dependencies

External solver repositories (HFSP, MCPFM_tauV-model, MCPFM_for_Lumen_Fusion, MorphoSim) are referenced via path configurations and should be available separately. See `multi_cell/docs/` for setup instructions.

## License

[To be determined]

