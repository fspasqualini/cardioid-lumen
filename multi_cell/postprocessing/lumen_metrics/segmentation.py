"""
Lumen segmentation utilities that operate only on numpy arrays.

The functions avoid heavy dependencies so they can run in lightweight
postprocessing environments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Tuple

import numpy as np

Spacing = Tuple[float, float]


@dataclass
class LumenComponent:
    label: int
    pixel_count: int
    area: float
    centroid: Tuple[float, float]
    mask: np.ndarray


def threshold_lumen(u_lumen: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Boolean mask of lumen regions."""
    return u_lumen > threshold


def _component_labels(mask: np.ndarray, connectivity: int = 8) -> Tuple[np.ndarray, int]:
    """
    Simple connected component labelling with 4- or 8-neighbour connectivity.
    Returns (label_array, n_labels).
    """
    h, w = mask.shape
    labels = np.zeros_like(mask, dtype=np.int32)
    current = 0

    if connectivity == 4:
        offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    elif connectivity == 8:
        offsets = [
            (-1, 0),
            (1, 0),
            (0, -1),
            (0, 1),
            (-1, -1),
            (-1, 1),
            (1, -1),
            (1, 1),
        ]
    else:
        raise ValueError("Connectivity must be 4 or 8.")

    for y in range(h):
        for x in range(w):
            if not mask[y, x] or labels[y, x] != 0:
                continue
            current += 1
            stack = [(y, x)]
            while stack:
                yy, xx = stack.pop()
                if labels[yy, xx] != 0:
                    continue
                labels[yy, xx] = current
                for dy, dx in offsets:
                    ny, nx = yy + dy, xx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and labels[ny, nx] == 0:
                        stack.append((ny, nx))
    return labels, current


def segment_lumens(
    u_lumen: np.ndarray,
    threshold: float = 0.5,
    connectivity: int = 8,
    min_size: int = 16,
    spacing: Spacing = (1.0, 1.0),
) -> Tuple[List[LumenComponent], np.ndarray]:
    """
    Threshold and label lumen components.

    Returns a list of LumenComponent entries and the full label array (0 for background).
    """
    mask = threshold_lumen(u_lumen, threshold=threshold)
    labels, n_labels = _component_labels(mask, connectivity=connectivity)
    components: List[LumenComponent] = []

    dx, dy = spacing
    for label_id in range(1, n_labels + 1):
        comp_mask = labels == label_id
        pix = int(comp_mask.sum())
        if pix < min_size:
            labels[comp_mask] = 0  # prune small components
            continue
        ys, xs = np.nonzero(comp_mask)
        centroid = ((xs.astype(float) + 0.5) * dx).mean(), ((ys.astype(float) + 0.5) * dy).mean()
        area = pix * dx * dy
        components.append(
            LumenComponent(
                label=label_id,
                pixel_count=pix,
                area=area,
                centroid=(centroid[0], centroid[1]),
                mask=comp_mask,
            )
        )

    # re-label pruned components to keep labels compact
    if components:
        new_labels = np.zeros_like(labels)
        for new_id, comp in enumerate(components, start=1):
            new_labels[comp.mask] = new_id
            comp.label = new_id
        labels = new_labels

    return components, labels
