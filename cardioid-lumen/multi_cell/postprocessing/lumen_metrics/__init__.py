"""
Lumen metrics library for analyzing lumen shape and coarsening dynamics.

This library provides solver-agnostic analysis of lumen field snapshots.
All functions operate on numpy arrays, making them compatible with outputs
from any solver (HFSP, MCPFM, continuum CH, etc.).
"""

from .segmentation import segment_lumens, filter_small_components
from .roughness_2d import compute_roughness_metrics, R_iso, R_rad, R_kappa
from .coarsening_stats import compute_coarsening_stats, track_lumen_evolution

__all__ = [
    'segment_lumens',
    'filter_small_components',
    'compute_roughness_metrics',
    'R_iso',
    'R_rad',
    'R_kappa',
    'compute_coarsening_stats',
    'track_lumen_evolution',
]

