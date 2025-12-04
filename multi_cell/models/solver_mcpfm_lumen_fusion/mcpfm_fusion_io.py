"""
I/O helpers for MCPFM_for_Lumen_Fusion snapshots, kept solver-agnostic.

Uses lightweight dependencies so postprocessing can run without the solver stack.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np

Spacing = Tuple[float, float]


def save_snapshot_npz(
    path: Path | str,
    u_lumen: np.ndarray,
    u_tissue: np.ndarray,
    spacing: Spacing = (1.0, 1.0),
    time: float = 0.0,
    meta: Dict[str, Any] | None = None,
) -> Path:
    """Save a snapshot to compressed NPZ with standard field names."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "u_lumen": u_lumen.astype(np.float32),
        "u_tissue": u_tissue.astype(np.float32),
        "dx": float(spacing[0]),
        "dy": float(spacing[1]),
        "time": float(time),
    }
    if meta is not None:
        payload["meta_json"] = json.dumps(meta)
    np.savez_compressed(path, **payload)
    return path


def load_snapshot_npz(path: Path | str) -> Dict[str, Any]:
    """Load a snapshot saved by `save_snapshot_npz`."""
    arrs = np.load(Path(path), allow_pickle=False)
    meta = None
    if "meta_json" in arrs:
        try:
            meta = json.loads(str(arrs["meta_json"]))
        except (json.JSONDecodeError, TypeError):
            meta = None
    return {
        "u_lumen": arrs["u_lumen"],
        "u_tissue": arrs["u_tissue"],
        "dx": float(arrs["dx"]),
        "dy": float(arrs["dy"]),
        "time": float(arrs["time"]),
        "meta": meta,
    }


def save_snapshot_hdf5(
    path: Path | str,
    u_lumen: np.ndarray,
    u_tissue: np.ndarray,
    spacing: Spacing = (1.0, 1.0),
    time: float = 0.0,
    meta: Dict[str, Any] | None = None,
) -> Path:
    """Save a snapshot to HDF5; requires h5py."""
    try:
        import h5py  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise ImportError("h5py is required for save_snapshot_hdf5") from exc

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with h5py.File(path, "w") as h5:
        h5.create_dataset("u_lumen", data=u_lumen.astype(np.float32))
        h5.create_dataset("u_tissue", data=u_tissue.astype(np.float32))
        h5.attrs["dx"] = float(spacing[0])
        h5.attrs["dy"] = float(spacing[1])
        h5.attrs["time"] = float(time)
        if meta is not None:
            h5.attrs["meta_json"] = json.dumps(meta)
    return path


def load_snapshot_hdf5(path: Path | str) -> Dict[str, Any]:
    """Load a snapshot written by `save_snapshot_hdf5`."""
    try:
        import h5py  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise ImportError("h5py is required for load_snapshot_hdf5") from exc

    with h5py.File(Path(path), "r") as h5:
        meta = None
        if "meta_json" in h5.attrs:
            try:
                meta = json.loads(h5.attrs["meta_json"])
            except (json.JSONDecodeError, TypeError):
                meta = None
        return {
            "u_lumen": h5["u_lumen"][()],
            "u_tissue": h5["u_tissue"][()],
            "dx": float(h5.attrs["dx"]),
            "dy": float(h5.attrs["dy"]),
            "time": float(h5.attrs["time"]),
            "meta": meta,
        }
