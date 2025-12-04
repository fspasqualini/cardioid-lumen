#!/usr/bin/env python3
"""
Launch baseline MCPFM simulations for metric validation.

This script runs baseline epithelial cyst simulations using any of the
available solvers (HFSP, MCPFM_tauV, MCPFM_Lumen_Fusion) and extracts
lumen metrics for comparison.
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from models.solver_hfsp.hfsp_runner import HFSPRunner
from postprocessing.lumen_metrics import compute_coarsening_stats


def main():
    parser = argparse.ArgumentParser(
        description="Run baseline MCPFM simulation and compute metrics"
    )
    parser.add_argument(
        "config",
        type=Path,
        help="Path to YAML config file (e.g., configs/baseline_mdck.yml)"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Override output directory from config"
    )
    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="Only extract snapshots from existing run, don't run simulation"
    )
    
    args = parser.parse_args()
    
    # Load config
    with open(args.config, 'r') as f:
        config = yaml.safe_load(f)
    
    solver_name = config.get('solver', 'hfsp')
    output_dir = args.output_dir or Path(config['output']['output_dir'])
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize runner based on solver
    if solver_name == 'hfsp':
        hfsp_repo = Path(config['paths']['hfsp_repo']).resolve()
        runner = HFSPRunner(
            hfsp_path=hfsp_repo,
            work_dir=output_dir,
            config_path=args.config
        )
        
        if not args.extract_only:
            print(f"Running HFSP simulation...")
            runner.run(params=config['parameters'])
        
        print(f"Extracting snapshots...")
        snapshot_paths = runner.extract_snapshots(output_dir)
        print(f"Extracted {len(snapshot_paths)} snapshots")
        
    elif solver_name == 'mcpfm_tauv':
        # TODO: Implement MCPFM_tauV runner
        raise NotImplementedError("MCPFM_tauV runner not yet implemented")
    
    elif solver_name == 'mcpfm_lumen_fusion':
        # TODO: Implement MCPFM_Lumen_Fusion runner
        raise NotImplementedError("MCPFM_Lumen_Fusion runner not yet implemented")
    
    else:
        raise ValueError(f"Unknown solver: {solver_name}")
    
    # TODO: Load snapshots and compute metrics
    # This requires implementing snapshot loading from HDF5
    print("Metrics computation not yet implemented - snapshots saved to", output_dir)


if __name__ == '__main__':
    main()

