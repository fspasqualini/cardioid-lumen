"""
Thin runner for MCPFM_for_Lumen_Fusion simulations plus a mock mode to test
the I/O and postprocessing pipeline.

Usage:
    python -m multi_cell.models.solver_mcpfm_lumen_fusion.mcpfm_fusion_runner \\
        --config configs/mcpfm_lumen_fusion_mock.yml --mock
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import numpy as np
import yaml

# Allow execution as a script without requiring `python -m ...`
if __package__ is None:  # pragma: no cover
    sys.path.append(str(Path(__file__).resolve().parents[3]))

from multi_cell.models.solver_mcpfm_lumen_fusion.mcpfm_fusion_io import (
    save_snapshot_hdf5,
    save_snapshot_npz,
)


def load_config(path: Path | str) -> Dict:
    """Load a YAML config file; returns an empty dict if the file is empty."""
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data


def _resolve_output_dir(cfg: Dict) -> Path:
    """Build the output directory path, optionally timestamped."""
    base = Path(cfg.get("output_dir", "outputs/mcpfm_lumen_fusion")).expanduser()
    if cfg.get("timestamp_output", False):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        base = base / stamp
    return base


def _normalise_command(cmd: str | Sequence[str]) -> List[str]:
    """Ensure the upstream command is a list suitable for subprocess.run."""
    if isinstance(cmd, str):
        return shlex.split(cmd)
    return list(cmd)


def generate_mock_snapshots(
    output_dir: Path,
    times: Iterable[float],
    grid: Dict,
    output_format: str = "npz",
    seed: int | None = 0,
) -> None:
    """
    Generate synthetic lumen/tissue fields to test postprocessing without MCPFM.
    """
    rng = np.random.default_rng(seed)
    nx = int(grid.get("nx", 128))
    ny = int(grid.get("ny", 128))
    dx = float(grid.get("dx", 1.0))
    dy = float(grid.get("dy", 1.0))
    radius = float(grid.get("mock_radius", min(nx, ny) * 0.18))
    interface = float(grid.get("mock_interface", 3.0))
    roughness = float(grid.get("mock_roughness", 0.12))

    x = (np.arange(nx) - 0.5 * (nx - 1)) * dx
    y = (np.arange(ny) - 0.5 * (ny - 1)) * dy
    xx, yy = np.meshgrid(x, y)

    for idx, t in enumerate(times):
        jitter = 1.0 + roughness * np.sin(0.15 * t + 2.0 * xx / (nx * dx))
        r = np.sqrt(xx**2 + yy**2)
        lumen = 0.5 * (1.0 - np.tanh((r - radius * jitter) / interface))
        tissue = np.clip(1.0 - lumen + 0.02 * rng.standard_normal(size=lumen.shape), 0.0, 1.0)

        base = output_dir / f"snapshot_{idx:04d}"
        if output_format == "h5":
            save_snapshot_hdf5(base.with_suffix(".h5"), lumen, tissue, spacing=(dx, dy), time=float(t))
        else:
            save_snapshot_npz(base.with_suffix(".npz"), lumen, tissue, spacing=(dx, dy), time=float(t))


def run_from_config(
    config_path: Path | str,
    mock: bool = False,
    dry_run: bool = False,
) -> Path:
    """
    Execute an MCPFM_for_Lumen_Fusion run described by a YAML config, or generate mock data.

    Config keys (all optional, defaults in parentheses):
      - output_dir (outputs/mcpfm_lumen_fusion)
      - timestamp_output (false): append YYYYMMDD-HHMMSS to output_dir when true
      - output_format (npz | h5)
      - snapshot_times (list of floats, defaults to [0.0])
      - upstream_command (string or list): command to launch the solver
      - workdir: working directory for the command
      - env: environment variable overrides for the command
      - grid: {nx, ny, dx, dy, mock_radius, mock_interface, mock_roughness}
      - mock: if true, force synthetic snapshot generation
      - collect_dir: optional path (relative to workdir or absolute) to copy into output_dir after run
      - clean_output_dir: if true, delete existing output_dir before copying
    """
    cfg = load_config(config_path)
    output_dir = _resolve_output_dir(cfg)
    output_format = str(cfg.get("output_format", "npz")).lower()
    times = cfg.get("snapshot_times") or [0.0]
    use_mock = mock or bool(cfg.get("mock", False))

    if use_mock:
        generate_mock_snapshots(output_dir, times=times, grid=cfg.get("grid", {}), output_format=output_format)
        return output_dir

    upstream_command = cfg.get("upstream_command")
    if upstream_command is None:
        raise ValueError("Missing `upstream_command` in config and mock mode disabled.")

    cmd = _normalise_command(upstream_command)
    env = os.environ.copy()
    env_override = cfg.get("env")
    if isinstance(env_override, dict):
        env.update({str(k): str(v) for k, v in env_override.items()})

    if dry_run:
        print(f"[dry-run] would run command: {' '.join(cmd)} in {cfg.get('workdir', os.getcwd())}")
        return output_dir

    output_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd, check=True, cwd=cfg.get("workdir"), env=env)
    collect_dir = cfg.get("collect_dir")
    if collect_dir:
        base_workdir = Path(cfg.get("workdir") or os.getcwd())
        src = Path(collect_dir)
        if not src.is_absolute():
            src = base_workdir / src
        if src.exists():
            if cfg.get("clean_output_dir", False) and output_dir.exists():
                shutil.rmtree(output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, output_dir, dirs_exist_ok=True)
        else:
            print(f"[warn] collect_dir {src} does not exist; skipping copy")
    return output_dir


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="MCPFM_for_Lumen_Fusion runner or mock generator.")
    parser.add_argument("--config", type=Path, required=True, help="Path to YAML config.")
    parser.add_argument("--mock", action="store_true", help="Force mock snapshot generation.")
    parser.add_argument("--dry-run", action="store_true", help="Print the upstream command without running it.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    output_dir = run_from_config(args.config, mock=args.mock, dry_run=args.dry_run)
    print(f"Outputs available in: {output_dir}")


if __name__ == "__main__":
    main()
