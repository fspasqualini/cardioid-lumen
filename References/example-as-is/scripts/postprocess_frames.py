#!/usr/bin/env python3
import argparse
import math
import re
import subprocess
from pathlib import Path
from typing import List

_TIME_FACTORS = {
    's': 1.0,
    'sec': 1.0,
    'secs': 1.0,
    'second': 1.0,
    'seconds': 1.0,
    'ms': 1e-3,
    'min': 60.0,
    'mins': 60.0,
    'minute': 60.0,
    'minutes': 60.0,
}

def _parse_time_value(token: str) -> float:
    token = token.strip().lower()
    match = re.fullmatch(r'([0-9]*\.?[0-9]+)([a-z]+)', token)
    if not match:
        raise ValueError(f"Cannot parse time value '{token}'. Expected format like '0.1s' or '1min'.")
    value = float(match.group(1))
    unit = match.group(2)
    if unit not in _TIME_FACTORS:
        raise ValueError(f"Unsupported time unit '{unit}' in '{token}'.")
    return value * _TIME_FACTORS[unit]

def _format_time(seconds: float) -> str:
    text = f"{seconds:.6f}".rstrip('0').rstrip('.')
    if text == '':
        text = '0'
    return text

def _discover_timestep(frames_dir: Path, explicit: str | None) -> float:
    if explicit:
        return _parse_time_value(explicit)
    log_path = frames_dir / 'log.html'
    if not log_path.exists():
        raise FileNotFoundError("Could not find log.html; pass --timestep explicitly.")
    text = log_path.read_text(encoding='utf-8', errors='ignore')
    match = re.search(r'timestep=([0-9]*\.?[0-9]+[a-zA-Z]+)', text)
    if not match:
        raise ValueError("Unable to extract timestep from log.html; pass --timestep explicitly.")
    return _parse_time_value(match.group(1))

def _rename_frames(frames_dir: Path, prefix: str, timestep: float) -> List[Path]:
    frames = sorted(frames_dir.glob('*.png'), key=lambda p: (p.stat().st_mtime, p.name))
    if not frames:
        raise FileNotFoundError(f"No PNG files found in {frames_dir}.")
    renamed: List[Path] = []
    manifest_lines = ['frame_index,time_seconds,filename']
    for idx, src in enumerate(frames, start=1):
        time_seconds = idx * timestep
        time_tag = _format_time(time_seconds)
        target_name = f"{prefix}_{idx:04d}_t{time_tag}s.png"
        target_path = frames_dir / target_name
        if target_path.exists() and target_path != src:
            target_path.unlink()
        if src.name != target_name:
            src.rename(target_path)
        renamed.append(target_path)
        manifest_lines.append(f"{idx},{time_seconds:.6f},{target_name}")
    (frames_dir / 'frames_manifest.csv').write_text('\n'.join(manifest_lines) + '\n', encoding='utf-8')
    return renamed

def _pattern_for(prefix: str) -> str:
    return f"{prefix}_*.png"

def _build_movie(frames_dir: Path, prefix: str, movie_path: Path, fps: float) -> None:
    pattern = _pattern_for(prefix)
    cmd = [
        'ffmpeg', '-y',
        '-framerate', f"{fps}",
        '-pattern_type', 'glob',
        '-i', pattern,
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        str(movie_path)
    ]
    subprocess.run(cmd, cwd=str(frames_dir), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def _build_montage(frames_dir: Path, prefix: str, montage_path: Path, nframes: int) -> None:
    cols = math.ceil(math.sqrt(nframes))
    rows = math.ceil(nframes / cols)
    pattern = _pattern_for(prefix)
    vf = f"tile={cols}x{rows}:margin=4:padding=4"
    cmd = [
        'ffmpeg', '-y',
        '-pattern_type', 'glob',
        '-i', pattern,
        '-filter_complex', vf,
        '-frames:v', '1',
        str(montage_path)
    ]
    subprocess.run(cmd, cwd=str(frames_dir), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def main() -> None:
    parser = argparse.ArgumentParser(description='Rename Nutils output frames and build movie/montage.')
    parser.add_argument('frames_dir', type=Path, help='Directory containing PNG frames and log.html.')
    parser.add_argument('--timestep', help="Explicit timestep (e.g. '0.1s'). Parsed from log.html if omitted.")
    parser.add_argument('--prefix', default='frame', help='Prefix for renamed frames (default: frame).')
    parser.add_argument('--movie', type=Path, help='Optional path for generated MP4 movie.')
    parser.add_argument('--montage', type=Path, help='Optional path for generated montage PNG.')
    parser.add_argument('--fps', type=float, help='Frames per second for the movie. Defaults to 1/timestep.')
    args = parser.parse_args()

    frames_dir = args.frames_dir.resolve()
    if not frames_dir.is_dir():
        raise NotADirectoryError(f"{frames_dir} is not a directory")

    timestep = _discover_timestep(frames_dir, args.timestep)
    fps = args.fps or max(1.0, round(1.0 / timestep))

    renamed = _rename_frames(frames_dir, args.prefix, timestep)

    if args.movie:
        movie_path = args.movie.resolve()
        movie_path.parent.mkdir(parents=True, exist_ok=True)
        _build_movie(frames_dir, args.prefix, movie_path, fps)

    if args.montage:
        montage_path = args.montage.resolve()
        montage_path.parent.mkdir(parents=True, exist_ok=True)
        _build_montage(frames_dir, args.prefix, montage_path, len(renamed))

if __name__ == '__main__':
    main()
