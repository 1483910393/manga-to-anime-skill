# coding: utf-8
"""Stage 1 & Stage 2 helper: percentage grid overlay, panel cropping, and red-mask safety preview.

Prevents missed manga panels during storyboarding and prevents inpainting masks from
accidentally clipping character lips, chins, eyes, or fingers before running IOPaint (LaMa).

Examples:
  # 1. Render 10% coordinate grid over a manga page to audit all panels
  python scripts/make_grid_overlay.py grid --in page_01.png --out page_01_grid.png

  # 2. Crop a panel using normalized coordinates (x0,y0,x1,y1 in 0.0..1.0)
  python scripts/make_grid_overlay.py crop --in page_01.png --box 0.04,0.05,0.52,0.48 --out panel_01.png

  # 3. Overlay a binary mask (255=erase) in translucent red to verify zero lip/eye clipping
  python scripts/make_grid_overlay.py overlay --in panel_01.png --mask panel_01_mask.png --out panel_01_overlay.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def read_bgr(path: Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)
    im = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if im is None:
        raise RuntimeError(f"Cannot read image: {path}")
    return im


def read_gray(path: Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)
    im = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if im is None:
        raise RuntimeError(f"Cannot read grayscale image: {path}")
    return im


def save_png(img: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {path}")
    path.write_bytes(buf.tobytes())


def cmd_grid(args: argparse.Namespace) -> int:
    im = read_bgr(args.inp)
    h, w = im.shape[:2]
    vis = im.copy()
    step = args.step
    for pct in range(step, 100, step):
        major = (pct % 10 == 0)
        color = (0, 0, 230) if major else (220, 120, 40)
        thick = 2 if major else 1
        x = int(round(w * pct / 100.0))
        y = int(round(h * pct / 100.0))
        cv2.line(vis, (x, 0), (x, h), color, thick)
        cv2.line(vis, (0, y), (w, y), color, thick)
        if major:
            lbl = f"{pct}%"
            cv2.putText(vis, lbl, (x + 3, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.putText(vis, lbl, (x + 3, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 220), 1, cv2.LINE_AA)
            cv2.putText(vis, lbl, (4, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.putText(vis, lbl, (4, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 220), 1, cv2.LINE_AA)
    save_png(vis, args.out)
    print(f"Saved coordinate grid ({w}x{h}, step={step}%) -> {args.out}")
    return 0


def cmd_crop(args: argparse.Namespace) -> int:
    im = read_bgr(args.inp)
    h, w = im.shape[:2]
    vals = [float(v.strip()) for v in args.box.split(",")]
    if len(vals) != 4:
        raise ValueError("--box must have 4 comma-separated floats: x0,y0,x1,y1 (in 0.0..1.0)")
    x0, y0, x1, y1 = vals
    px0 = max(0, min(w - 1, int(round(w * x0))))
    py0 = max(0, min(h - 1, int(round(h * y0))))
    px1 = max(px0 + 1, min(w, int(round(w * x1))))
    py1 = max(py0 + 1, min(h, int(round(h * y1))))
    cropped = im[py0:py1, px0:px1]
    save_png(cropped, args.out)
    print(f"Cropped [{px0}:{px1}, {py0}:{py1}] ({px1 - px0}x{py1 - py0}) -> {args.out}")
    return 0


def cmd_overlay(args: argparse.Namespace) -> int:
    im = read_bgr(args.inp)
    mask = read_gray(args.mask)
    if mask.shape[:2] != im.shape[:2]:
        mask = cv2.resize(mask, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
    vis = im.copy().astype(np.float32)
    sel = mask > 127
    red = np.array([30.0, 30.0, 245.0], dtype=np.float32)
    alpha = max(0.05, min(0.95, args.alpha))
    vis[sel] = vis[sel] * (1.0 - alpha) + red * alpha
    out = np.clip(vis, 0, 255).astype(np.uint8)
    # Draw crisp contour around mask so tiny 2px overlaps with lips/eyes stand out immediately
    contours, _ = cv2.findContours((sel.astype(np.uint8) * 255), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, contours, -1, (0, 255, 255), 1)
    save_png(out, args.out)
    print(f"Saved red-mask safety overlay -> {args.out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Manga page grid audit, crop, and mask safety preview tool.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_grid = sub.add_parser("grid", help="Overlay percentage coordinate grid on a manga page")
    p_grid.add_argument("--in", dest="inp", type=Path, required=True)
    p_grid.add_argument("--out", type=Path, required=True)
    p_grid.add_argument("--step", type=int, default=5, help="Grid spacing in percent (default: 5)")
    p_grid.set_defaults(func=cmd_grid)

    p_crop = sub.add_parser("crop", help="Crop a panel by normalized x0,y0,x1,y1 coordinates")
    p_crop.add_argument("--in", dest="inp", type=Path, required=True)
    p_crop.add_argument("--box", type=str, required=True, help="Normalized box x0,y0,x1,y1 (0.0..1.0)")
    p_crop.add_argument("--out", type=Path, required=True)
    p_crop.set_defaults(func=cmd_crop)

    p_ov = sub.add_parser("overlay", help="Overlay binary inpaint mask in translucent red + yellow border")
    p_ov.add_argument("--in", dest="inp", type=Path, required=True)
    p_ov.add_argument("--mask", type=Path, required=True)
    p_ov.add_argument("--out", type=Path, required=True)
    p_ov.add_argument("--alpha", type=float, default=0.45)
    p_ov.set_defaults(func=cmd_overlay)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
