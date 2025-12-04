"""
I/O utilities for HFSP solver.

Handles reading/writing HFSP data files and converting to/from
standardized snapshot format.
"""

import numpy as np
import h5py
from pathlib import Path
from typing import Tuple, Optional, Dict


def read_hfsp_lumen_file(lumen_file: Path) -> Tuple[np.ndarray, float]:
    """
    Read HFSP lumen data file (*_lumen.dat).
    
    Parameters
    ----------
    lumen_file : Path
        Path to HFSP lumen .dat file.
    
    Returns
    -------
    u_lumen : np.ndarray, shape (ny, nx)
        Lumen phase field.
    time : float
        Simulation time.
    """
    # HFSP format: first row has parameters, third row onwards has data
    # Format: time, label, x_G, y_G, t_since_div, cell_id, mother_id, ...phase_values...
    # Phase values are flattened array of size xmax*xmax
    
    with open(lumen_file, 'r') as f:
        # Skip first row (parameters)
        f.readline()
        # Skip second row (empty or header)
        line = f.readline()
        
        # Read data line
        line = f.readline()
        if not line:
            raise ValueError(f"No data found in {lumen_file}")
        
        parts = line.strip().split('\t')
        
        # Extract time (first column)
        time = float(parts[0])
        
        # Extract phase values (columns 8 onwards)
        # Need to know system size - this should come from config
        # For now, assume we can infer from data length
        phase_values = [float(x) for x in parts[8:] if x.strip()]
        
        # Reshape to 2D (need to know xmax from system_size.h or config)
        # This is a placeholder - actual implementation needs system size
        n = int(np.sqrt(len(phase_values)))
        if n * n != len(phase_values):
            raise ValueError(f"Cannot infer square grid size from {len(phase_values)} values")
        
        u_lumen = np.array(phase_values).reshape(n, n) / 255.0  # Normalize from [0,255] to [0,1]
    
    return u_lumen, time


def read_hfsp_cell_file(cell_file: Path) -> Tuple[np.ndarray, float]:
    """
    Read HFSP cell data file (*_cell.dat) and sum all cell fields.
    
    Parameters
    ----------
    cell_file : Path
        Path to HFSP cell .dat file.
    
    Returns
    -------
    u_tissue : np.ndarray, shape (ny, nx)
        Sum of all cell phase fields (tissue field).
    time : float
        Simulation time.
    """
    # Similar to read_hfsp_lumen_file but need to sum multiple cells
    # This is more complex - placeholder for now
    # Actual implementation needs to read all cell entries and sum them
    raise NotImplementedError("Cell file reading needs full HFSP format specification")


def write_snapshot(
    output_path: Path,
    u_lumen: np.ndarray,
    u_tissue: Optional[np.ndarray] = None,
    time: float = 0.0,
    dx: float = 1.0,
    dy: float = 1.0,
    metadata: Optional[Dict] = None
) -> None:
    """
    Write snapshot to HDF5 format.
    
    Parameters
    ----------
    output_path : Path
        Output HDF5 file path.
    u_lumen : np.ndarray, shape (ny, nx)
        Lumen phase field.
    u_tissue : np.ndarray, optional, shape (ny, nx)
        Tissue phase field (sum of cell fields).
    time : float, default=0.0
        Simulation time.
    dx : float, default=1.0
        Grid spacing in x direction.
    dy : float, default=1.0
        Grid spacing in y direction.
    metadata : dict, optional
        Additional metadata to store.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with h5py.File(output_path, 'w') as f:
        f.create_dataset('u_lumen', data=u_lumen)
        if u_tissue is not None:
            f.create_dataset('u_tissue', data=u_tissue)
        f.attrs['time'] = time
        f.attrs['dx'] = dx
        f.attrs['dy'] = dy
        f.attrs['ny'], f.attrs['nx'] = u_lumen.shape
        
        if metadata:
            for key, value in metadata.items():
                if isinstance(value, (str, int, float)):
                    f.attrs[key] = value

