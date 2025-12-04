"""
Lumen segmentation from phase-field snapshots.

Provides thresholding and connected components analysis for identifying
individual lumens in 2D phase-field data.
"""

import numpy as np
from scipy import ndimage
from typing import Tuple, Optional


def segment_lumens(
    u_lumen: np.ndarray,
    threshold: float = 0.5,
    connectivity: int = 2
) -> Tuple[np.ndarray, int]:
    """
    Segment lumens from phase-field snapshot using thresholding and connected components.
    
    Parameters
    ----------
    u_lumen : np.ndarray, shape (ny, nx)
        Lumen phase field. Values typically in [0, 1] where 1 = pure lumen.
    threshold : float, default=0.5
        Threshold value for lumen identification.
    connectivity : int, default=2
        Connectivity for connected components (1=4-connected, 2=8-connected in 2D).
    
    Returns
    -------
    labeled_mask : np.ndarray, shape (ny, nx)
        Integer array where each lumen has a unique label (0 = background).
    n_lumens : int
        Number of distinct lumens found.
    """
    # Threshold to create binary mask
    lumen_mask = (u_lumen > threshold).astype(bool)
    
    # Connected components labeling
    labeled_mask, n_lumens = ndimage.label(lumen_mask, structure=ndimage.generate_binary_structure(2, connectivity))
    
    return labeled_mask, n_lumens


def filter_small_components(
    labeled_mask: np.ndarray,
    min_area: int = 10
) -> np.ndarray:
    """
    Remove small connected components below a minimum area threshold.
    
    Parameters
    ----------
    labeled_mask : np.ndarray, shape (ny, nx)
        Labeled mask from segment_lumens().
    min_area : int, default=10
        Minimum number of pixels for a component to be retained.
    
    Returns
    -------
    filtered_mask : np.ndarray, shape (ny, nx)
        Labeled mask with small components removed (set to 0).
    """
    filtered_mask = labeled_mask.copy()
    
    # Count pixels per label
    unique_labels, counts = np.unique(labeled_mask, return_counts=True)
    
    # Remove labels below threshold (excluding background label 0)
    small_labels = unique_labels[(counts < min_area) & (unique_labels > 0)]
    
    for label in small_labels:
        filtered_mask[filtered_mask == label] = 0
    
    return filtered_mask


def get_lumen_properties(
    labeled_mask: np.ndarray,
    label: int
) -> dict:
    """
    Extract geometric properties of a single labeled lumen.
    
    Parameters
    ----------
    labeled_mask : np.ndarray, shape (ny, nx)
        Labeled mask from segment_lumens().
    label : int
        Label ID of the lumen to analyze.
    
    Returns
    -------
    properties : dict
        Dictionary containing:
        - 'area': int, number of pixels
        - 'centroid': tuple (y, x), centroid coordinates
        - 'bbox': tuple (y_min, y_max, x_min, x_max), bounding box
    """
    mask = (labeled_mask == label)
    
    # Area
    area = np.sum(mask)
    
    # Centroid
    y_coords, x_coords = np.where(mask)
    centroid = (np.mean(y_coords), np.mean(x_coords))
    
    # Bounding box
    bbox = (y_coords.min(), y_coords.max(), x_coords.min(), x_coords.max())
    
    return {
        'area': area,
        'centroid': centroid,
        'bbox': bbox,
    }

