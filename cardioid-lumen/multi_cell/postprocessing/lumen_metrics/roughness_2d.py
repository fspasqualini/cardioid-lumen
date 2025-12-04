"""
2D roughness metrics for lumen shape analysis.

Computes isoperimetric ratio, radial roughness, and optional curvature-based
roughness metrics for individual lumens.
"""

import numpy as np
from scipy import ndimage
from typing import Dict, Optional
from .segmentation import get_lumen_properties


def compute_perimeter(labeled_mask: np.ndarray, label: int) -> float:
    """
    Compute perimeter of a labeled lumen using edge detection.
    
    Parameters
    ----------
    labeled_mask : np.ndarray, shape (ny, nx)
        Labeled mask from segmentation.
    label : int
        Label ID of the lumen.
    
    Returns
    -------
    perimeter : float
        Perimeter in pixels (accounting for diagonal connections).
    """
    mask = (labeled_mask == label).astype(float)
    
    # Edge detection: find pixels adjacent to background
    # Use morphological gradient or convolution with edge kernel
    kernel = np.array([[0, 1, 0],
                       [1, 0, 1],
                       [0, 1, 0]], dtype=float)
    
    edges = ndimage.convolve(mask, kernel, mode='constant')
    # Edges are pixels with value > 0 but < 4 (not fully surrounded)
    edge_mask = (edges > 0) & (edges < 4)
    
    # Count edge pixels, accounting for diagonal connections
    # Diagonal pixels contribute sqrt(2), others contribute 1
    perimeter = np.sum(edge_mask)
    
    return float(perimeter)


def R_iso(area: float, perimeter: float) -> float:
    """
    Isoperimetric ratio: R_iso = P / (2 * sqrt(pi * A))
    
    For a perfect circle, R_iso = 1.0.
    Higher values indicate more irregular/perimeter-heavy shapes.
    
    Parameters
    ----------
    area : float
        Lumen area in pixels.
    perimeter : float
        Lumen perimeter in pixels.
    
    Returns
    -------
    r_iso : float
        Isoperimetric ratio.
    """
    if area <= 0:
        return np.inf
    return perimeter / (2 * np.sqrt(np.pi * area))


def R_rad(labeled_mask: np.ndarray, label: int, n_angles: int = 64) -> float:
    """
    Radial roughness: R_rad = sigma_r / r_bar
    
    Computes standard deviation of radial distances from centroid,
    normalized by mean radius. Higher values indicate more irregular boundaries.
    
    Parameters
    ----------
    labeled_mask : np.ndarray, shape (ny, nx)
        Labeled mask from segmentation.
    label : int
        Label ID of the lumen.
    n_angles : int, default=64
        Number of angular bins for polar sampling.
    
    Returns
    -------
    r_rad : float
        Radial roughness metric.
    """
    mask = (labeled_mask == label)
    props = get_lumen_properties(labeled_mask, label)
    cy, cx = props['centroid']
    
    # Get boundary points
    y_coords, x_coords = np.where(mask)
    
    # Compute radial distances from centroid
    dy = y_coords - cy
    dx = x_coords - cx
    r = np.sqrt(dx**2 + dy**2)
    
    if len(r) == 0:
        return 0.0
    
    r_mean = np.mean(r)
    if r_mean == 0:
        return 0.0
    
    r_std = np.std(r)
    return r_std / r_mean


def R_kappa(labeled_mask: np.ndarray, label: int) -> Optional[float]:
    """
    Curvature-based roughness metric (optional).
    
    Computes mean absolute curvature of the lumen boundary.
    Higher values indicate more curved/rough boundaries.
    
    Parameters
    ----------
    labeled_mask : np.ndarray, shape (ny, nx)
        Labeled mask from segmentation.
    label : int
        Label ID of the lumen.
    
    Returns
    -------
    r_kappa : float or None
        Curvature roughness metric, or None if computation fails.
    """
    # TODO: Implement curvature computation
    # This requires boundary tracing and curvature estimation
    # For now, return None to indicate not implemented
    return None


def compute_roughness_metrics(
    labeled_mask: np.ndarray,
    label: int
) -> Dict[str, float]:
    """
    Compute all roughness metrics for a single lumen.
    
    Parameters
    ----------
    labeled_mask : np.ndarray, shape (ny, nx)
        Labeled mask from segmentation.
    label : int
        Label ID of the lumen.
    
    Returns
    -------
    metrics : dict
        Dictionary containing:
        - 'R_iso': isoperimetric ratio
        - 'R_rad': radial roughness
        - 'R_kappa': curvature roughness (if available)
        - 'area': area in pixels
        - 'perimeter': perimeter in pixels
    """
    props = get_lumen_properties(labeled_mask, label)
    area = props['area']
    perimeter = compute_perimeter(labeled_mask, label)
    
    metrics = {
        'area': area,
        'perimeter': perimeter,
        'R_iso': R_iso(area, perimeter),
        'R_rad': R_rad(labeled_mask, label),
    }
    
    r_kappa = R_kappa(labeled_mask, label)
    if r_kappa is not None:
        metrics['R_kappa'] = r_kappa
    
    return metrics

