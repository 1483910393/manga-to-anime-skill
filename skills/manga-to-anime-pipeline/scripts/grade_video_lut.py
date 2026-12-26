# coding: utf-8
"""Apply a .cube 3D LUT + highlight-only Pro-Mist bloom & 35mm grain to video clips via FFmpeg.

Keeps AI-generated video clips (Kling / Seedance / Wan / Animatic) 100% color-matched with
approved graded keyframes. Supports --lut-strength (use 1.0 for neutral footage, or 0.25-0.35
to gently unify video clips already generated from pre-graded keyframes).

Example:
  python scripts/grade_video_lut.py --in shot_08.mp4 --out shot_08_graded.mp4 \
    --lut ./luts/golden_hour.cube --lut-strength 1.0 --bloom 0.22
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path


def resolve_ffmpeg(explicit: Path | None) -> Path:
    if explicit is not None:
        if explicit.exists():
            return explicit
        raise FileNotFoundError(f"FFmpeg binary not found at: {explicit}")
    env_bin = os.environ.get("FFMPEG_BIN")
    if env_bin and Path(env_bin).exists():
        return Path(env_bin)
    found = shutil.which("ffmpeg")
    if found:
        return Path(found)
    raise FileNotFoundError("FFmpeg not found in PATH. Pass --ffmpeg <path/to/ffmpeg> or set FFMPEG_BIN.")


def ff_escape_path(p: Path) -> str:
    # FFmpeg lut3d filter path escaping (safe on Windows drive letters and POSIX paths)
    s = str(p.resolve()).replace("\\", "/")
    return s.replace(":", "\\:")


def main() -> int:
    ap = argparse.ArgumentParser(description="Grade video via FFmpeg tetrahedral .cube 3D LUT + Satsuei bloom & grain.")
    ap.add_argument("--in", dest="inp", type=Path, required=True, help="Input video file (.mp4/.mov)")
    ap.add_argument("--out", type=Path, required=True, help="Output graded video file")
    ap.add_argument("--lut", type=Path, required=True, help="Path to 33x33x33 .cube 3D LUT")
    ap.add_argument("--lut-strength", type=float, default=1.0, help="LUT blend opacity 0.0-1.0 (default: 1.0)")
    ap.add_argument("--bloom", type=float, default=0.18, help="Highlight-only Pro-Mist bloom opacity 0.0-0.5 (default: 0.18)")
    ap.add_argument("--grain", type=int, default=3, help="Subtle temporal film grain strength 0-8 (default: 3)")
    ap.add_argument("--crf", type=int, default=16, help="x264 CRF quality (default: 16)")
    ap.add_argument("--ffmpeg", type=Path, default=None, help="Optional explicit path to ffmpeg binary")
    ap.add_argument("--dry-run", action="store_true", help="Print FFmpeg command without executing")
    args = ap.parse_args()

    if not args.lut.exists() and not args.dry_run:
        raise FileNotFoundError(f"LUT file not found: {args.lut}")
    ffmpeg_bin = args.ffmpeg if (args.dry_run and args.ffmpeg) else (
        Path("ffmpeg") if args.dry_run else resolve_ffmpeg(args.ffmpeg)
    )

    lut_esc = ff_escape_path(args.lut)
    strength = max(0.0, min(1.0, args.lut_strength))
    bloom_op = max(0.0, min(0.5, args.bloom))

    if strength >= 0.999:
        lut_stage = f"[0:v]lut3d='{lut_esc}':interp=tetrahedral"
    else:
        lut_stage = (
            f"[0:v]split=2[orig][forlut];"
            f"[forlut]lut3d='{lut_esc}':interp=tetrahedral[luted];"
            f"[orig][luted]blend=all_mode=normal:all_opacity={strength:.2f}"
        )

    parts = []
    if bloom_op > 0.001:
        parts.append(f"{lut_stage},split=2[base][hi];")
        parts.append("[hi]lutyuv=y='if(gt(val,198),(val-198)*3.8,0)':u=120:v=136,gblur=sigma=18[glow];")
        tail = f"[base][glow]blend=all_mode=screen:all_opacity={bloom_op:.2f}"
    else:
        tail = lut_stage

    if args.grain > 0:
        tail += f",noise=alls={args.grain}:allf=t+u"
    parts.append(f"{tail}[vout]")
    vf = "".join(parts)

    cmd = [
        str(ffmpeg_bin), "-y",
        "-i", str(args.inp),
        "-filter_complex", vf,
        "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        str(args.out),
    ]

    if args.dry_run:
        print("DRY RUN:", " ".join(cmd))
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd, check=True)
    print(f"Graded video saved -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
