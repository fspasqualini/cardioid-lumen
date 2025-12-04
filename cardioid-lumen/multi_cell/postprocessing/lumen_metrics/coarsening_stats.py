"""
Coarsening statistics and time-series analysis for lumen evolution.

Tracks number of lumens, total area, and distributions of roughness metrics
over time.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Optional
from .segmentation import segment_lumens, filter_small_components, get_lumen_properties
from .roughness_2d import compute_roughness_metrics


def analyze_snapshot(
    u_lumen: np.ndarray,
    time: float,
    threshold: float = 0.5,
    min_area: int = 10
) -> Dict:
    """
    Analyze a single snapshot and compute aggregate statistics.
    
    Parameters
    ----------
    u_lumen : np.ndarray, shape (ny, nx)
        Lumen phase field snapshot.
    time : float
        Simulation time for this snapshot.
    threshold : float, default=0.5
        Threshold for lumen segmentation.
    min_area : int, default=10
        Minimum area for lumen components.
    
    Returns
    -------
    stats : dict
        Dictionary containing:
        - 'time': simulation time
        - 'N_lumen': number of lumens
        - 'A_tot': total lumen area
        - 'lumens': list of per-lumen metrics dictionaries
    """
    # Segment lumens
    labeled_mask, n_lumens = segment_lumens(u_lumen, threshold=threshold)
    
    # Filter small components
    if min_area > 0:
        labeled_mask = filter_small_components(labeled_mask, min_area=min_area)
        n_lumens = len(np.unique(labeled_mask)) - 1  # Exclude background
    
    # Compute per-lumen metrics
    lumen_metrics = []
    unique_labels = np.unique(labeled_mask)
    
    for label in unique_labels:
        if label == 0:  # Skip background
            continue
        
        metrics = compute_roughness_metrics(labeled_mask, label)
        metrics['label'] = label
        lumen_metrics.append(metrics)
    
    # Aggregate statistics
    if lumen_metrics:
        areas = [m['area'] for m in lumen_metrics]
        A_tot = sum(areas)
        R_iso_values = [m['R_iso'] for m in lumen_metrics]
        R_rad_values = [m['R_rad'] for m in lumen_metrics]
    else:
        A_tot = 0.0
        R_iso_values = []
        R_rad_values = []
    
    stats = {
        'time': time,
        'N_lumen': n_lumens,
        'A_tot': A_tot,
        'lumens': lumen_metrics,
        'R_iso_mean': np.mean(R_iso_values) if R_iso_values else np.nan,
        'R_iso_std': np.std(R_iso_values) if R_iso_values else np.nan,
        'R_rad_mean': np.mean(R_rad_values) if R_rad_values else np.nan,
        'R_rad_std': np.std(R_rad_values) if R_rad_values else np.nan,
    }
    
    return stats


def compute_coarsening_stats(
    snapshots: List[np.ndarray],
    times: List[float],
    threshold: float = 0.5,
    min_area: int = 10
) -> pd.DataFrame:
    """
    Compute coarsening statistics for a time series of snapshots.
    
    Parameters
    ----------
    snapshots : list of np.ndarray, each shape (ny, nx)
        Sequence of lumen phase field snapshots.
    times : list of float
        Simulation times corresponding to each snapshot.
    threshold : float, default=0.5
        Threshold for lumen segmentation.
    min_area : int, default=10
        Minimum area for lumen components.
    
    Returns
    -------
    df : pd.DataFrame
        DataFrame with columns:
        - 'time': simulation time
        - 'N_lumen': number of lumens
        - 'A_tot': total lumen area
        - 'R_iso_mean', 'R_iso_std': mean and std of isoperimetric ratio
        - 'R_rad_mean', 'R_rad_std': mean and std of radial roughness
    """
    if len(snapshots) != len(times):
        raise ValueError("snapshots and times must have same length")
    
    results = []
    for u_lumen, time in zip(snapshots, times):
        stats = analyze_snapshot(u_lumen, time, threshold=threshold, min_area=min_area)
        results.append({
            'time': stats['time'],
            'N_lumen': stats['N_lumen'],
            'A_tot': stats['A_tot'],
            'R_iso_mean': stats['R_iso_mean'],
            'R_iso_std': stats['R_iso_std'],
            'R_rad_mean': stats['R_rad_mean'],
            'R_rad_std': stats['R_rad_std'],
        })
    
    return pd.DataFrame(results)


def track_lumen_evolution(
    snapshots: List[np.ndarray],
    times: List[float],
    threshold: float = 0.5,
    min_area: int = 10
) -> Dict:
    """
    Track evolution of individual lumens across time series.
    
    Parameters
    ----------
    snapshots : list of np.ndarray
        Sequence of lumen phase field snapshots.
    times : list of float
        Simulation times.
    threshold : float, default=0.5
        Threshold for segmentation.
    min_area : int, default=10
        Minimum area for components.
    
    Returns
    -------
    evolution : dict
        Dictionary containing per-snapshot analysis results.
    """
    evolution = {}
    
    for i, (u_lumen, time) in enumerate(zip(snapshots, times)):
        stats = analyze_snapshot(u_lumen, time, threshold=threshold, min_area=min_area)
        evolution[time] = stats
    
    return evolution

