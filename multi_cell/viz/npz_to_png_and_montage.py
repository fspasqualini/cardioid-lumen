"""
Convert NPZ snapshots (u_lumen/u_tissue) to PNGs and make a montage.

Example:
    python multi_cell/viz/npz_to_png_and_montage.py \
        --input-dir sim-results/mcpfm_lumen_fusion_mock_20251204-002509/frames \
        --outdir sim-results/mcpfm_lumen_fusion_mock_20251204-002509 \
        --field u_lumen
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import List

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


def save_png(arr: np.ndarray, out_path: Path, cmap: str = "viridis") -> None:
    """Save a 2D array as a PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(4, 4))
    plt.axis("off")
    plt.imshow(arr, cmap=cmap, origin="lower")
    plt.tight_layout(pad=0)
    plt.savefig(out_path, bbox_inches="tight", pad_inches=0, dpi=300)
    plt.close()


def choose_indices(n: int, k: int) -> List[int]:
    """Pick k indices spaced across n items."""
    if n == 0:
        return []
    if k >= n:
        return list(range(n))
    return sorted({int(round(x)) for x in np.linspace(0, n - 1, k)})


def make_montage(png_paths: List[Path], out_path: Path, nrows: int = 3, ncols: int = 3, bg_color=(0, 0, 0)) -> None:
    """Create a grid montage from PNGs."""
    if not png_paths:
        return
    png_paths = png_paths[: nrows * ncols]
    images = [Image.open(p) for p in png_paths]
    w, h = images[0].size
    canvas = Image.new("RGB", (ncols * w, nrows * h), color=bg_color)
    for idx, img in enumerate(images):
        r, c = divmod(idx, ncols)
        canvas.paste(img, (c * w, r * h))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert NPZ snapshots to PNGs and montage.")
    parser.add_argument("--input-dir", required=True, help="Directory containing NPZ snapshots.")
    parser.add_argument("--outdir", required=True, help="Base directory to store PNGs and montage.")
    parser.add_argument("--field", default="u_lumen", choices=["u_lumen", "u_tissue"], help="Field to render.")
    parser.add_argument("--cmap", default="viridis", help="Matplotlib colormap.")
    parser.add_argument("--grid", type=int, nargs=2, default=[3, 3], help="Montage grid as rows cols.")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    outdir = Path(args.outdir)
    png_dir = outdir / "frames_png"
    montage_path = outdir / f"montage_{args.field}.png"

    npz_files = sorted(input_dir.glob("*.npz"))
    if not npz_files:
        raise FileNotFoundError(f"No NPZ files found in {input_dir}")

    for npz_path in npz_files:
        data = np.load(npz_path)
        if args.field not in data:
            raise KeyError(f"{args.field} not found in {npz_path}")
        arr = data[args.field]
        out_path = png_dir / f"{npz_path.stem}_{args.field}.png"
        save_png(arr, out_path, cmap=args.cmap)
        print(f"wrote {out_path}")

    # Montage sampling
    k = args.grid[0] * args.grid[1]
    sample_paths = [png_dir / f"{npz_files[i].stem}_{args.field}.png" for i in choose_indices(len(npz_files), k)]
    make_montage(sample_paths, montage_path, nrows=args.grid[0], ncols=args.grid[1])
    print(f"montage: {montage_path}")


if __name__ == "__main__":
    main()
