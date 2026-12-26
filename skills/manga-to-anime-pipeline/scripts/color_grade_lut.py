# coding: utf-8
"""Zero-drift anime Satsuei (compositing) color grading & .cube 3D LUT builder.

Uses hahnec/color-matcher (Monge-Kantorovich Linearization optimal transport) + a built-in
Porcelain Anime Skin Safeguard (keeps pale skin clean while deepening charcoal blacks and
enriching background tones) + linear-light Pro-Mist highlight bloom & subtle 35mm grain.

Exports standard 33x33x33 .cube 3D LUTs directly reusable across Python stills, FFmpeg,
Kdenlive, and DaVinci Resolve — preserving 100% of approved character faces and lineart!

Example:
  python scripts/color_grade_lut.py \
    --refs ./color_refs/golden_hour/ \
    --src-samples ./keyframes/shot_01.png ./keyframes/shot_02.png \
    --preset golden_hour \
    --export-lut ./luts/golden_hour.cube \
    --in ./keyframes/ \
    --out ./graded_preview/
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
from color_matcher import ColorMatcher
from color_matcher.normalizer import Normalizer

PRESETS: dict[str, dict] = {
    "overcast": dict(
        mkl_strength=0.28,
        black_anchor=0.052,
        contrast=1.09,
        gamma=1.01,
        sat_boost=1.06,
        skin_sat_scale=0.72,
        skin_hue_nudge=3.0,
        warm_hi=(1.005, 1.005, 0.995),
        cool_sh=(0.955, 0.990, 1.035),
        bloom_thresh=0.80,
        bloom_strength=0.13,
        halation_strength=0.04,
        grain=2.0,
    ),
    "warm_interior": dict(
        mkl_strength=0.34,
        black_anchor=0.060,
        contrast=1.12,
        gamma=1.00,
        sat_boost=1.13,
        skin_sat_scale=0.76,
        skin_hue_nudge=1.5,
        warm_hi=(1.040, 1.018, 0.955),
        cool_sh=(0.985, 0.975, 0.950),
        bloom_thresh=0.77,
        bloom_strength=0.20,
        halation_strength=0.08,
        grain=2.1,
    ),
    "twilight": dict(
        mkl_strength=0.42,
        black_anchor=0.050,
        contrast=1.14,
        gamma=1.03,
        sat_boost=1.18,
        skin_sat_scale=0.86,
        skin_hue_nudge=0.0,
        warm_hi=(1.030, 0.995, 0.945),
        cool_sh=(0.895, 0.955, 1.105),
        bloom_thresh=0.72,
        bloom_strength=0.18,
        halation_strength=0.07,
        grain=2.3,
    ),
    "golden_hour": dict(
        mkl_strength=0.34,
        black_anchor=0.058,
        contrast=1.12,
        gamma=0.99,
        sat_boost=1.12,
        skin_sat_scale=0.76,
        skin_hue_nudge=2.0,
        warm_hi=(1.050, 1.015, 0.940),
        cool_sh=(0.990, 0.970, 0.950),
        bloom_thresh=0.75,
        bloom_strength=0.25,
        halation_strength=0.11,
        grain=2.1,
    ),
    "neutral": dict(
        mkl_strength=0.25,
        black_anchor=0.040,
        contrast=1.06,
        gamma=1.00,
        sat_boost=1.05,
        skin_sat_scale=0.82,
        skin_hue_nudge=0.0,
        warm_hi=(1.000, 1.000, 1.000),
        cool_sh=(1.000, 1.000, 1.000),
        bloom_thresh=0.82,
        bloom_strength=0.12,
        halation_strength=0.03,
        grain=1.8,
    ),
}


def load_rgb_u8(path: Path) -> np.ndarray:
    bgr = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        raise RuntimeError(f"Failed to read image: {path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def save_rgb_u8(rgb: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {path}")
    path.write_bytes(buf.tobytes())


def collect_images(paths: list[Path]) -> list[Path]:
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    out: list[Path] = []
    for p in paths:
        if p.is_dir():
            out.extend(sorted(f for f in p.iterdir() if f.suffix.lower() in exts))
        elif p.is_file():
            out.append(p)
        else:
            raise FileNotFoundError(f"Path not found: {p}")
    if not out:
        raise RuntimeError("No images found in specified path(s).")
    return out


def build_mosaic(img_paths: list[Path], crop_ui: bool = False) -> np.ndarray:
    tiles = []
    for p in img_paths:
        im = load_rgb_u8(p)
        if crop_ui:
            h, w, _ = im.shape
            im = im[int(h * 0.08):int(h * 0.86), int(w * 0.02):int(w * 0.98)]
        tiles.append(cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA))
    return np.concatenate(tiles, axis=1)


def rgb_to_hsv_np(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    df = mx - mn
    h = np.zeros_like(mx)
    nz = df > 1e-6
    m_r = nz & (mx == r)
    m_g = nz & (mx == g) & (~m_r)
    m_b = nz & (~m_r) & (~m_g)
    h[m_r] = (60.0 * ((g[m_r] - b[m_r]) / df[m_r])) % 360.0
    h[m_g] = 60.0 * ((b[m_g] - r[m_g]) / df[m_g]) + 120.0
    h[m_b] = 60.0 * ((r[m_b] - g[m_b]) / df[m_b]) + 240.0
    s = np.where(mx > 1e-6, df / np.maximum(mx, 1e-6), 0.0)
    return h, s, mx


def hsv_to_rgb_np(h: np.ndarray, s: np.ndarray, v: np.ndarray) -> np.ndarray:
    h = np.mod(h, 360.0)
    c = v * s
    x = c * (1.0 - np.abs(np.mod(h / 60.0, 2.0) - 1.0))
    m = v - c
    sector = (h / 60.0).astype(np.int32) % 6
    r = np.choose(sector, [c, x, np.zeros_like(c), np.zeros_like(c), x, c]) + m
    g = np.choose(sector, [x, c, c, x, np.zeros_like(c), np.zeros_like(c)]) + m
    b = np.choose(sector, [np.zeros_like(c), np.zeros_like(c), x, c, c, x]) + m
    return np.stack([r, g, b], axis=-1)


def apply_filmic_curve_and_split_tone(rgb_f: np.ndarray, p: dict) -> np.ndarray:
    x = np.clip(rgb_f, 0.0, 1.0)
    ba = p["black_anchor"]
    x = np.clip((x - ba) / max(1e-4, 1.0 - ba), 0.0, 1.0)
    x = x * 0.965 + 0.035 * (x ** 0.5)

    c = p["contrast"]
    x_mid = np.where(x < 0.5, 0.5 * ((2.0 * x) ** c), 1.0 - 0.5 * ((2.0 * (1.0 - x)) ** c))
    x = 0.52 * x_mid + 0.48 * x
    x = np.clip(x, 1e-5, 1.0) ** p["gamma"]

    lum = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
    w_hi = np.clip((lum - 0.48) / 0.52, 0.0, 1.0)[..., None]
    w_sh = np.clip((0.52 - lum) / 0.52, 0.0, 1.0)[..., None]
    x = x * (1.0 - w_hi + w_hi * np.array(p["warm_hi"], dtype=np.float32))
    x = x * (1.0 - w_sh + w_sh * np.array(p["cool_sh"], dtype=np.float32))
    x = np.clip(x, 0.0, 1.0)

    lum2 = (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2])[..., None]
    sat_est = np.max(x, axis=-1, keepdims=True) - np.min(x, axis=-1, keepdims=True)
    boost = 1.0 + (p["sat_boost"] - 1.0) * (1.0 - 0.70 * sat_est)
    x = np.clip(lum2 + (x - lum2) * boost, 0.0, 1.0)

    # Porcelain Anime Skin Safeguard + soft high-chroma shoulder (baked into .cube 3D LUT)
    h, s, v = rgb_to_hsv_np(x)
    dh = np.minimum(np.abs(h - 18.0), 360.0 - np.abs(h - 18.0))
    w_skin_h = np.exp(-0.5 * (dh / 15.0) ** 2)
    w_skin_v = np.clip((v - 0.44) / 0.26, 0.0, 1.0)
    w_skin_s = np.clip((0.52 - s) / 0.28, 0.0, 1.0) * np.clip((s - 0.06) / 0.08, 0.0, 1.0)
    w_skin = w_skin_h * w_skin_v * w_skin_s

    s = s * (1.0 - w_skin + w_skin * p["skin_sat_scale"])
    if p["skin_hue_nudge"] != 0.0:
        w_pink = np.clip((22.0 - np.where(h > 330.0, h - 360.0, h)) / 22.0, 0.0, 1.0)
        h = (h + w_skin * w_pink * p["skin_hue_nudge"]) % 360.0

    excess = np.maximum(0.0, s - 0.55)
    s = np.where(s > 0.55, 0.55 + excess / (1.0 + 1.35 * excess), s)
    return np.clip(hsv_to_rgb_np(h, np.clip(s, 0.0, 1.0), v), 0.0, 1.0)


def apply_satsuei_optics(rgb_f: np.ndarray, p: dict, seed: int = 42) -> np.ndarray:
    lin = np.clip(rgb_f, 0.0, 1.0) ** 2.2
    lum = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    th = p["bloom_thresh"] ** 2.2
    hi_mask = np.clip((lum - th) / max(1e-4, 1.0 - th), 0.0, 1.0)[..., None]
    hi_lin = lin * hi_mask

    h, w, _ = hi_lin.shape
    b1 = cv2.GaussianBlur(hi_lin, (0, 0), sigmaX=8.5, sigmaY=8.5)
    hi_half = cv2.resize(hi_lin, (max(1, w // 2), max(1, h // 2)), interpolation=cv2.INTER_AREA)
    b2 = cv2.resize(cv2.GaussianBlur(hi_half, (0, 0), sigmaX=16.0, sigmaY=16.0), (w, h), interpolation=cv2.INTER_LINEAR)
    bloom = (0.55 * b1 + 0.45 * b2) * p["bloom_strength"]

    hal_blur = cv2.resize(cv2.GaussianBlur(hi_half, (0, 0), sigmaX=8.0, sigmaY=8.0), (w, h), interpolation=cv2.INTER_LINEAR)
    halation = hal_blur * np.array([1.0, 0.44, 0.18], dtype=np.float32) * p["halation_strength"]

    out_lin = lin + bloom + halation
    out_lin = out_lin / (1.0 + 0.18 * np.maximum(0.0, out_lin - 0.85))
    out = np.clip(out_lin, 0.0, 1.0) ** (1.0 / 2.2)

    if p["grain"] > 0:
        rng = np.random.default_rng(seed)
        g = rng.normal(0.0, p["grain"] / 255.0, (h, w, 1)).astype(np.float32)
        g = cv2.GaussianBlur(g, (3, 3), 0.65)[..., None]
        out = np.clip(out + g * (0.4 + 0.6 * 4.0 * out * (1.0 - out)), 0.0, 1.0)
    return out


def fit_mkl_affine(src_mosaic: np.ndarray, ref_mosaic: np.ndarray) -> np.ndarray:
    cm = ColorMatcher()
    res_mkl = Normalizer(cm.transfer(src=src_mosaic, ref=ref_mosaic, method="mkl")).uint8_norm().astype(np.float32) / 255.0
    src_f = src_mosaic.astype(np.float32) / 255.0
    X = np.concatenate([src_f.reshape(-1, 3), np.ones((src_f.shape[0] * src_f.shape[1], 1), dtype=np.float32)], axis=1)
    W, _, _, _ = np.linalg.lstsq(X, res_mkl.reshape(-1, 3), rcond=None)
    return W


def export_cube_lut(W: np.ndarray, p: dict, lut_path: Path, title: str, lut_size: int = 33) -> None:
    lut_path.parent.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0.0, 1.0, lut_size, dtype=np.float32)
    rr, gg, bb = np.meshgrid(grid, grid, grid, indexing="ij")
    pts_arr = np.stack([
        np.transpose(rr, (2, 1, 0)).ravel(),
        np.transpose(gg, (2, 1, 0)).ravel(),
        np.transpose(bb, (2, 1, 0)).ravel(),
    ], axis=-1)
    pts_aug = np.concatenate([pts_arr, np.ones((len(pts_arr), 1), dtype=np.float32)], axis=1)
    mkl_mapped = np.clip(pts_aug @ W, 0.0, 1.0)
    blended = (1.0 - p["mkl_strength"]) * pts_arr + p["mkl_strength"] * mkl_mapped
    graded = apply_filmic_curve_and_split_tone(blended.reshape(1, -1, 3), p).reshape(-1, 3)

    lines = [
        f'TITLE "{title}"',
        f"LUT_3D_SIZE {lut_size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    lines.extend(f"{r:.6f} {g:.6f} {b:.6f}" for r, g, b in graded)
    lut_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def grade_frame(rgb_u8: np.ndarray, W: np.ndarray, p: dict, seed: int = 42) -> np.ndarray:
    src_f = rgb_u8.astype(np.float32) / 255.0
    h, w, _ = src_f.shape
    aug = np.concatenate([src_f.reshape(-1, 3), np.ones((h * w, 1), dtype=np.float32)], axis=1)
    mkl_f = np.clip((aug @ W).reshape(h, w, 3), 0.0, 1.0)
    blended = (1.0 - p["mkl_strength"]) * src_f + p["mkl_strength"] * mkl_f
    curved = apply_filmic_curve_and_split_tone(blended, p)
    return np.clip(apply_satsuei_optics(curved, p, seed=seed) * 255.0, 0, 255).astype(np.uint8)


def main() -> int:
    ap = argparse.ArgumentParser(description="Fit anime color-reference 3D .cube LUT and grade keyframes with zero face drift.")
    ap.add_argument("--refs", type=Path, nargs="+", required=True, help="Color reference screenshot(s) or folder")
    ap.add_argument("--src-samples", type=Path, nargs="+", required=True, help="Representative source keyframe(s) or folder")
    ap.add_argument("--preset", choices=list(PRESETS.keys()), default="neutral")
    ap.add_argument("--crop-ui", action="store_true", help="Trim top 8%% and bottom 14%% of reference frames to exclude video player bars/subtitles")
    ap.add_argument("--export-lut", type=Path, default=None, help="Optional output path for 33x33x33 .cube 3D LUT")
    ap.add_argument("--lut-size", type=int, default=33)
    ap.add_argument("--in", dest="inp", type=Path, default=None, help="Optional keyframe image or folder to grade")
    ap.add_argument("--out", type=Path, default=None, help="Output file or folder for graded preview(s)")
    ap.add_argument("--mkl-strength", type=float, default=None)
    ap.add_argument("--black-anchor", type=float, default=None)
    ap.add_argument("--sat-boost", type=float, default=None)
    ap.add_argument("--skin-sat-scale", type=float, default=None)
    ap.add_argument("--bloom", type=float, default=None)
    ap.add_argument("--halation", type=float, default=None)
    ap.add_argument("--grain", type=float, default=None)
    args = ap.parse_args()

    p = dict(PRESETS[args.preset])
    for k, flag in [
        ("mkl_strength", args.mkl_strength),
        ("black_anchor", args.black_anchor),
        ("sat_boost", args.sat_boost),
        ("skin_sat_scale", args.skin_sat_scale),
        ("bloom_strength", args.bloom),
        ("halation_strength", args.halation),
        ("grain", args.grain),
    ]:
        if flag is not None:
            p[k] = flag

    ref_mosaic = build_mosaic(collect_images(args.refs), crop_ui=args.crop_ui)
    src_mosaic = build_mosaic(collect_images(args.src_samples), crop_ui=False)
    W = fit_mkl_affine(src_mosaic, ref_mosaic)

    if args.export_lut is not None:
        export_cube_lut(W, p, args.export_lut, title=f"AnimeSatsuei_{args.preset}", lut_size=args.lut_size)
        print(f"Exported {args.lut_size}^3 .cube 3D LUT -> {args.export_lut}")

    if args.inp is not None:
        if args.out is None:
            raise ValueError("--out is required when --in is provided.")
        if args.inp.is_file():
            graded = grade_frame(load_rgb_u8(args.inp), W, p, seed=42)
            save_rgb_u8(graded, args.out)
            print(f"Graded -> {args.out}")
        else:
            args.out.mkdir(parents=True, exist_ok=True)
            for idx, fp in enumerate(collect_images([args.inp])):
                graded = grade_frame(load_rgb_u8(fp), W, p, seed=100 + idx)
                save_rgb_u8(graded, args.out / f"{fp.stem}.png")
            print(f"Graded folder -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
