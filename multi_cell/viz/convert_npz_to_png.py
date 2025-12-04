"""
Quick conversion of NPZ snapshots (u_lumen/u_tissue) to PNG images.

Example:
    python multi_cell/viz/convert_npz_to_png.py --input sim-results/mcpfm_lumen_fusion_mock_*/frames/snapshot_0002.npz --outdir sim-results/png_previews
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def save_png(arr: np.ndarray, out_path: Path, cmap: str = "viridis") -> None:
    """Save a 2D array as a PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(4, 4))
    plt.axis("off")
    plt.imshow(arr, cmap=cmap, origin="lower")
    plt.tight_layout(pad=0)
    plt.savefig(out_path, bbox_inches="tight", pad_inches=0, dpi=300)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert NPZ snapshots to PNGs.")
    parser.add_argument("--input", required=True, nargs="+", help="NPZ files to convert.")
    parser.add_argument("--outdir", required=True, help="Base directory for PNG outputs.")
    parser.add_argument("--field", default="u_lumen", choices=["u_lumen", "u_tissue"], help="Which field to render.")
    args = parser.parse_args()

    out_base = Path(args.outdir)
    for npz_path in args.input:
        data = np.load(npz_path)
        if args.field not in data:
            raise KeyError(f"{args.field} not found in {npz_path}")
        img = data[args.field]
        stem = Path(npz_path).stem
        out_path = out_base / f"{stem}_{args.field}.png"
        save_png(img, out_path)
        print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
