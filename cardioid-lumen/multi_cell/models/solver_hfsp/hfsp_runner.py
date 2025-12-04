"""
HFSP solver runner wrapper.

Wraps the C++ HFSP executable and manages simulation runs.
"""

import subprocess
import yaml
from pathlib import Path
from typing import Dict, Optional
import numpy as np

from .hfsp_io import read_hfsp_lumen_file, read_hfsp_cell_file, write_snapshot


class HFSPRunner:
    """
    Wrapper for running HFSP simulations.
    """
    
    def __init__(
        self,
        hfsp_path: Path,
        work_dir: Path,
        config_path: Optional[Path] = None
    ):
        """
        Initialize HFSP runner.
        
        Parameters
        ----------
        hfsp_path : Path
            Path to HFSP repository root (References/cardioid_repos/hfsp/).
        work_dir : Path
            Working directory for simulation outputs.
        config_path : Path, optional
            Path to YAML config file. If None, uses defaults.
        """
        self.hfsp_path = Path(hfsp_path).resolve()
        self.work_dir = Path(work_dir).resolve()
        self.work_dir.mkdir(parents=True, exist_ok=True)
        
        self.config = {}
        if config_path:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        
        # Paths to HFSP executables
        self.no_volume_noise_dir = self.hfsp_path / "NoVolumeNoise"
        self.volume_noise_dir = self.hfsp_path / "VolumeNoise"
    
    def build(self, use_volume_noise: bool = False) -> Path:
        """
        Build HFSP executable.
        
        Parameters
        ----------
        use_volume_noise : bool, default=False
            Whether to build VolumeNoise variant.
        
        Returns
        -------
        executable : Path
            Path to built executable.
        """
        source_dir = self.volume_noise_dir if use_volume_noise else self.no_volume_noise_dir
        
        executable = source_dir / "run.out"
        
        # Check if already built
        if executable.exists():
            return executable
        
        # Build command
        cmd = [
            "g++", "-g", "-std=c++11",
            str(source_dir / "main.cpp"),
            str(source_dir / "cell.cpp"),
            str(source_dir / "interaction_field.cpp"),
            "-o", str(executable)
        ]
        
        subprocess.run(cmd, check=True, cwd=str(source_dir))
        
        return executable
    
    def create_params_file(self, params: Dict, output_path: Path) -> None:
        """
        Create HFSP parameter file from config dictionary.
        
        Parameters
        ----------
        params : dict
            Parameter dictionary.
        output_path : Path
            Output parameter file path.
        """
        # HFSP params format: value//parameter_name
        param_order = [
            'tstep', 'xi', 'eta', 'rho', 'initial_lumen_size', 'td', 'vd'
        ]
        
        with open(output_path, 'w') as f:
            for param_name in param_order:
                value = params.get(param_name, 0.0)
                f.write(f"{value}//{param_name}\n")
    
    def run(
        self,
        params: Optional[Dict] = None,
        use_volume_noise: bool = False,
        snapshot_interval: float = 10.0
    ) -> Path:
        """
        Run HFSP simulation.
        
        Parameters
        ----------
        params : dict, optional
            Simulation parameters. If None, uses config defaults.
        use_volume_noise : bool, default=False
            Whether to use VolumeNoise variant.
        snapshot_interval : float, default=10.0
            Time interval between snapshots.
        
        Returns
        -------
        output_dir : Path
            Directory containing simulation outputs.
        """
        if params is None:
            params = self.config.get('parameters', {})
        
        # Build executable
        executable = self.build(use_volume_noise=use_volume_noise)
        
        # Create parameter file
        param_file = self.work_dir / "params_run.txt"
        self.create_params_file(params, param_file)
        
        # Run simulation
        # HFSP uses a bash script - need to adapt this
        # For now, placeholder
        source_dir = self.volume_noise_dir if use_volume_noise else self.no_volume_noise_dir
        
        # Run the simulation script
        run_script = source_dir / "3_run_simulation.sh"
        if run_script.exists():
            # Modify script to use our param file
            # This is a simplified version - actual implementation needs
            # to properly interface with HFSP's script system
            subprocess.run(
                ["bash", str(run_script)],
                cwd=str(source_dir),
                check=True
            )
        
        return self.work_dir
    
    def extract_snapshots(
        self,
        output_dir: Path,
        snapshot_dir: Optional[Path] = None
    ) -> list:
        """
        Extract snapshots from HFSP output files.
        
        Parameters
        ----------
        output_dir : Path
            Directory containing HFSP output files.
        snapshot_dir : Path, optional
            Directory to save extracted snapshots. If None, uses output_dir/snapshots.
        
        Returns
        -------
        snapshot_paths : list
            List of Path objects to snapshot files.
        """
        if snapshot_dir is None:
            snapshot_dir = output_dir / "snapshots"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        
        # Find lumen and cell files
        lumen_files = sorted(output_dir.glob("*_lumen.dat"))
        cell_files = sorted(output_dir.glob("*_cell.dat"))
        
        snapshot_paths = []
        
        for lumen_file in lumen_files:
            try:
                u_lumen, time = read_hfsp_lumen_file(lumen_file)
                
                # Try to find corresponding cell file
                u_tissue = None
                # TODO: Implement cell file reading
                
                snapshot_path = snapshot_dir / f"snapshot_t{time:.6f}.h5"
                write_snapshot(
                    snapshot_path,
                    u_lumen,
                    u_tissue=u_tissue,
                    time=time
                )
                snapshot_paths.append(snapshot_path)
            except Exception as e:
                print(f"Warning: Failed to process {lumen_file}: {e}")
        
        return snapshot_paths

