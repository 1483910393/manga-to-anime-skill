# coding: utf-8
"""Extract pure structural manga ink lineart by stripping screentones via MangaLineExtraction_PyTorch (erika.pth).

Requires cloning https://github.com/ljsabc/MangaLineExtraction_PyTorch and downloading erika.pth.
Pass --repo and --weights (or set MANGA_LINE_REPO / MANGA_LINE_WEIGHTS environment variables).

Example:
  python scripts/extract_manga_lines.py --repo ./tools/MangaLineExtraction_PyTorch \
    --input cleaned_panel.png --output panel_erika.png --scale 1.5 --contrast 1.18
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import torch


def resolve_repo_and_weights(repo_arg: Path | None, weights_arg: Path | None) -> tuple[Path, Path]:
    repo = repo_arg or (Path(os.environ["MANGA_LINE_REPO"]) if "MANGA_LINE_REPO" in os.environ else None)
    weights = weights_arg or (Path(os.environ["MANGA_LINE_WEIGHTS"]) if "MANGA_LINE_WEIGHTS" in os.environ else None)
    if repo is None and weights is not None:
        repo = weights.parent
    if repo is None:
        raise FileNotFoundError(
            "MangaLineExtraction_PyTorch repo path not specified. "
            "Pass --repo <path> or set MANGA_LINE_REPO."
        )
    if weights is None:
        weights = repo / "erika.pth"
    if not (repo / "model_torch.py").exists():
        raise FileNotFoundError(f"model_torch.py not found in {repo}")
    if not weights.exists():
        raise FileNotFoundError(f"erika.pth weights not found at {weights}")
    return repo, weights


def load_model(repo_dir: Path, weights_path: Path, device: torch.device) -> torch.nn.Module:
    if str(repo_dir) not in sys.path:
        sys.path.insert(0, str(repo_dir))
    from model_torch import res_skip  # type: ignore

    model = res_skip()
    state = torch.load(str(weights_path), map_location=device, weights_only=True)
    model.load_state_dict(state)
    model.to(device)
    model.eval()
    return model


def extract_array(
    model: torch.nn.Module,
    device: torch.device,
    img_path: Path,
    scale: float = 1.5,
    contrast: float = 1.18,
    white_thresh: int = 242,
) -> np.ndarray:
    data = np.fromfile(str(img_path), dtype=np.uint8)
    src = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if src is None:
        raise RuntimeError(f"Failed to read image: {img_path}")
    if scale != 1.0:
        src = cv2.resize(
            src,
            (int(round(src.shape[1] * scale)), int(round(src.shape[0] * scale))),
            interpolation=cv2.INTER_CUBIC,
        )
    h, w = src.shape
    rows = int(np.ceil(h / 16)) * 16
    cols = int(np.ceil(w / 16)) * 16
    patch = np.full((1, 1, rows, cols), 255.0, dtype=np.float32)
    patch[0, 0, :h, :w] = src.astype(np.float32)
    with torch.no_grad():
        y = model(torch.from_numpy(patch).to(device))
    yc = np.clip(y.cpu().numpy()[0, 0, :h, :w], 0, 255)
    yc = np.clip(255.0 - (255.0 - yc) * contrast, 0, 255).astype(np.uint8)
    yc[yc > white_thresh] = 255
    return yc


def extract_one(
    model: torch.nn.Module,
    device: torch.device,
    img_path: Path,
    out_path: Path,
    scale: float = 1.5,
    contrast: float = 1.18,
    white_thresh: int = 242,
) -> None:
    yc = extract_array(model, device, img_path, scale=scale, contrast=contrast, white_thresh=white_thresh)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", yc)
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {out_path}")
    out_path.write_bytes(buf.tobytes())


def main() -> int:
    ap = argparse.ArgumentParser(description="Strip manga screentones via MangaLineExtraction_PyTorch (erika.pth).")
    ap.add_argument("--input", type=Path, required=True, help="Input panel image or folder")
    ap.add_argument("--output", type=Path, required=True, help="Output PNG path or folder")
    ap.add_argument("--repo", type=Path, default=None, help="Path to MangaLineExtraction_PyTorch repo (or set MANGA_LINE_REPO)")
    ap.add_argument("--weights", type=Path, default=None, help="Path to erika.pth weights (default: <repo>/erika.pth)")
    ap.add_argument("--scale", type=float, default=1.5, help="Pre-extraction upscale factor (default: 1.5)")
    ap.add_argument("--contrast", type=float, default=1.18, help="Ink crispness multiplier (default: 1.18)")
    ap.add_argument("--white-thresh", type=int, default=242, help="Clamp faint halftone ghosts above this value to 255")
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    args = ap.parse_args()

    repo, weights = resolve_repo_and_weights(args.repo, args.weights)
    dev_str = ("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device
    device = torch.device(dev_str)
    model = load_model(repo, weights, device)

    if args.input.is_file():
        extract_one(model, device, args.input, args.output, args.scale, args.contrast, args.white_thresh)
        print(f"Extracted: {args.input.name} -> {args.output}")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        files = sorted(p for p in args.input.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"})
        for p in files:
            extract_one(model, device, p, args.output / f"{p.stem}.png", args.scale, args.contrast, args.white_thresh)
            print(f"Extracted: {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
