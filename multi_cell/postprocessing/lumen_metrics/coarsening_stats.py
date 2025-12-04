"""
Snapshot-level lumen metrics derived from segmentation and shape descriptors.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from .roughness_2d import compute_lumen_shape_metrics
from .segmentation import LumenComponent, segment_lumens

Spacing = Tuple[float, float]


def snapshot_metrics(
    u_lumen: np.ndarray,
    threshold: float = 0.5,
    connectivity: int = 8,
    min_size: int = 16,
    spacing: Spacing = (1.0, 1.0),
) -> Dict:
    """
    Compute per-snapshot lumen statistics suitable for coarsening analysis.

    Returns a dictionary with per-lumen metrics and aggregated counts/areas.
    """
    components, labels = segment_lumens(
        u_lumen,
        threshold=threshold,
        connectivity=connectivity,
        min_size=min_size,
        spacing=spacing,
    )
    per_lumen: List[Dict] = [compute_lumen_shape_metrics(comp, spacing=spacing, connectivity=connectivity) for comp in components]
    total_area = float(sum(item["area"] for item in per_lumen))
    metrics = {
        "n_lumen": len(per_lumen),
        "total_area": total_area,
        "per_lumen": per_lumen,
        "labels": labels,
    }
    return metrics


def summarise_distribution(values: List[float]) -> Dict[str, float]:
    """Basic summary statistics for a list of values."""
    if len(values) == 0:
        return {"mean": float("nan"), "std": float("nan"), "min": float("nan"), "max": float("nan")}
    arr = np.asarray(values, dtype=float)
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
    }


def aggregate_shape_distributions(per_lumen: List[Dict]) -> Dict[str, Dict[str, float]]:
    """
    Convenience helper to compute distribution summaries for key per-lumen metrics.
    """
    return {
        "area": summarise_distribution([m["area"] for m in per_lumen]),
        "perimeter": summarise_distribution([m["perimeter"] for m in per_lumen]),
        "r_iso": summarise_distribution([m["r_iso"] for m in per_lumen]),
        "r_rad": summarise_distribution([m["r_rad"] for m in per_lumen]),
    }
