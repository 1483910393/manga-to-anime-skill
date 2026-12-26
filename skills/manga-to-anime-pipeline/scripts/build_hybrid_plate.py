# coding: utf-8
"""Build proportion-locked 16:9 hybrid deep-ink plates: min(erika.pth, original_deep_ink).

Strips 100% of halftone screentone dots while preserving 100% of the artist's original
deep-black ink strokes (eyes, lashes, hatched brows, pupils, bangs, charcoal shading).

Layout modes prevent proportion distortion:
  - fit:         Preserves aspect ratio cleanly on white margins (for vertical/standard panels)
  - fill-height: Fills target height and gently crops left/right (CRITICAL for wide 2:1+ panels
                 so top/bottom white bars do not cause image models to inflate shoulder width!)

Example:
  python scripts/build_hybrid_plate.py --orig panel_clean.png --erika panel_erika.png \
    --out plate_16x9.png --mode fit --x-align 0.5 --dark-thresh 78
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def make_hybrid(
    orig_path: Path,
    erika_path: Path | None,
    dark_thresh: int,
    scale: float,
    repo_dir: Path | None,
    weights_path: Path | None,
    device_name: str = "auto",
) -> Image.Image:
    if erika_path is not None:
        if not erika_path.exists():
            raise FileNotFoundError(f"Pre-extracted erika image not found: {erika_path}")
        er = cv2.imdecode(np.fromfile(str(erika_path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if er is None:
            raise RuntimeError(f"Failed to read erika image: {erika_path}")
    else:
        import torch

        script_dir = Path(__file__).resolve().parent
        if str(script_dir) not in sys.path:
            sys.path.insert(0, str(script_dir))
        from extract_manga_lines import extract_array, load_model, resolve_repo_and_weights

        repo, weights = resolve_repo_and_weights(repo_dir, weights_path)
        dev_str = ("cuda" if torch.cuda.is_available() else "cpu") if device_name == "auto" else device_name
        device = torch.device(dev_str)
        model = load_model(repo, weights, device)
        er = extract_array(model, device, orig_path, scale=scale)

    og = cv2.imdecode(np.fromfile(str(orig_path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if og is None:
        raise RuntimeError(f"Failed to read original image: {orig_path}")
    og_rs = cv2.resize(og, (er.shape[1], er.shape[0]), interpolation=cv2.INTER_CUBIC)
    og_med = cv2.medianBlur(og_rs, 3)

    # Core Hybrid Deep-Ink Formula: reject isolated halftone dots via 3x3 median, keep solid/deep original ink
    deep_ink_mask = (og_rs < dark_thresh) & (og_med < dark_thresh + 35)
    hybrid = er.copy()
    hybrid[deep_ink_mask] = np.minimum(hybrid[deep_ink_mask], og_rs[deep_ink_mask])
    return Image.fromarray(hybrid).convert("RGB")


def compose_canvas(
    im: Image.Image,
    width: int,
    height: int,
    mode: str,
    x_align: float,
    y_align: float,
) -> Image.Image:
    if mode == "fill-height":
        sc = height / im.height
        nw = int(round(im.width * sc))
        rs = im.resize((nw, height), Image.Resampling.LANCZOS)
        if nw >= width:
            cx = int(round(nw * x_align))
            x0 = max(0, min(nw - width, cx - width // 2))
            return rs.crop((x0, 0, x0 + width, height))
        canvas = Image.new("RGB", (width, height), (255, 255, 255))
        canvas.paste(rs, (int(round((width - nw) * x_align)), 0))
        return canvas

    sc = min(width / im.width, height / im.height)
    nw, nh = int(round(im.width * sc)), int(round(im.height * sc))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (width, height), (255, 255, 255))
    x0 = int(round((width - nw) * x_align))
    y0 = int(round((height - nh) * y_align))
    canvas.paste(rs, (x0, y0))
    return canvas


def main() -> int:
    ap = argparse.ArgumentParser(description="Build proportion-locked 16:9 hybrid deep-ink manga plate.")
    ap.add_argument("--orig", type=Path, required=True, help="Bubble-cleaned B&W manga panel")
    ap.add_argument("--erika", type=Path, default=None, help="Optional pre-extracted erika.pth lineart PNG")
    ap.add_argument("--out", type=Path, required=True, help="Output 16:9 hybrid plate PNG")
    ap.add_argument("--repo", type=Path, default=None, help="MangaLineExtraction_PyTorch repo (if --erika omitted)")
    ap.add_argument("--weights", type=Path, default=None, help="Path to erika.pth (if --erika omitted)")
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--width", type=int, default=1536, help="Canvas width (default: 1536)")
    ap.add_argument("--height", type=int, default=864, help="Canvas height (default: 864)")
    ap.add_argument("--dark-thresh", type=int, default=78, help="Deep ink pixel threshold (72-84, default: 78)")
    ap.add_argument("--scale", type=float, default=1.5, help="Pre-extraction upscale factor (default: 1.5)")
    ap.add_argument("--mode", choices=["fit", "fill-height"], default="fit", help="16:9 layout mode")
    ap.add_argument("--x-align", type=float, default=0.5, help="Horizontal placement 0.0 (left) .. 1.0 (right)")
    ap.add_argument("--y-align", type=float, default=0.5, help="Vertical placement 0.0 (top) .. 1.0 (bottom)")
    args = ap.parse_args()

    hyb = make_hybrid(
        orig_path=args.orig,
        erika_path=args.erika,
        dark_thresh=args.dark_thresh,
        scale=args.scale,
        repo_dir=args.repo,
        weights_path=args.weights,
        device_name=args.device,
    )
    plate = compose_canvas(hyb, args.width, args.height, args.mode, args.x_align, args.y_align)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    plate.save(args.out)
    print(f"Saved {args.width}x{args.height} hybrid ink plate -> {args.out} (src={hyb.size}, mode={args.mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
