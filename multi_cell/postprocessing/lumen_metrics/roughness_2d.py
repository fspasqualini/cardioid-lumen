"""
Shape and roughness metrics for segmented lumen components in 2D.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple

import numpy as np

from .segmentation import LumenComponent

Spacing = Tuple[float, float]


def boundary_mask(mask: np.ndarray, connectivity: int = 8) -> np.ndarray:
    """Return a boolean mask marking boundary pixels of a component."""
    padded = np.pad(mask, 1, mode="constant", constant_values=False)
    center = padded[1:-1, 1:-1]

    if connectivity == 4:
        interior = (
            center
            & padded[:-2, 1:-1]
            & padded[2:, 1:-1]
            & padded[1:-1, :-2]
            & padded[1:-1, 2:]
        )
    elif connectivity == 8:
        interior = (
            center
            & padded[:-2, 1:-1]
            & padded[2:, 1:-1]
            & padded[1:-1, :-2]
            & padded[1:-1, 2:]
            & padded[:-2, :-2]
            & padded[:-2, 2:]
            & padded[2:, :-2]
            & padded[2:, 2:]
        )
    else:
        raise ValueError("Connectivity must be 4 or 8.")

    return mask & (~interior)


def perimeter_from_mask(mask: np.ndarray, spacing: Spacing = (1.0, 1.0)) -> float:
    """
    Estimate perimeter from a binary mask using grid spacing.
    """
    dx, dy = spacing
    padded = np.pad(mask.astype(np.uint8), 1, constant_values=0)
    vertical_edges = np.count_nonzero(padded[1:, :] != padded[:-1, :])
    horizontal_edges = np.count_nonzero(padded[:, 1:] != padded[:, :-1])
    # vertical_edges correspond to horizontal segments (length dx), and vice versa
    return vertical_edges * dx + horizontal_edges * dy


def radial_roughness(
    boundary: np.ndarray,
    centroid: Tuple[float, float],
    spacing: Spacing = (1.0, 1.0),
) -> float:
    """
    Radial roughness defined as std(radius) / mean(radius) of boundary pixels.
    Returns NaN if the boundary is empty or the mean radius is zero.
    """
    ys, xs = np.nonzero(boundary)
    if len(xs) == 0:
        return float("nan")
    dx, dy = spacing
    cx, cy = centroid
    x_phys = (xs.astype(float) + 0.5) * dx
    y_phys = (ys.astype(float) + 0.5) * dy
    radii = np.sqrt((x_phys - cx) ** 2 + (y_phys - cy) ** 2)
    mean_r = radii.mean()
    if mean_r <= 0.0:
        return float("nan")
    return radii.std() / mean_r


def compute_lumen_shape_metrics(
    component: LumenComponent,
    spacing: Spacing = (1.0, 1.0),
    connectivity: int = 8,
) -> Dict[str, float]:
    """
    Compute per-lumen metrics: area, perimeter, isoperimetric ratio, radial roughness.
    """
    perim = perimeter_from_mask(component.mask, spacing=spacing)
    area = component.area
    iso = perim / (2.0 * math.sqrt(math.pi * area)) if area > 0 else float("nan")
    bmask = boundary_mask(component.mask, connectivity=connectivity)
    r_rad = radial_roughness(bmask, centroid=component.centroid, spacing=spacing)
    return {
        "label": float(component.label),
        "area": float(area),
        "pixel_count": float(component.pixel_count),
        "perimeter": float(perim),
        "r_iso": float(iso),
        "r_rad": float(r_rad),
        "cx": float(component.centroid[0]),
        "cy": float(component.centroid[1]),
    }
