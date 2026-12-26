---
name: manga-to-anime-pipeline
description: >-
  Use when adapting black-and-white manga panels with halftone screentones or
  speech bubbles into faithful 16:9 theatrical 2D anime keyframes, fixing
  generic pretty-boy face drift, distorted shoulder or height proportions,
  bubble-clipped profiles, or tiny rendering artifacts, or matching film color
  grading consistently across anime stills and image-to-video clips.
---

# Manga-to-Anime Pipeline (Shiage Fidelity Workflow)

## Overview

Convert black-and-white manga panels into faithful 16:9 theatrical 2D hand-drawn anime keyframes without losing the original artist's faces, proportions, or camera language. **Core principle:** separate structural identity (original artist ink) from palette (color anchor), strip halftones cleanly before generation, and fix tiny defects surgically in local pixels instead of re-rolling whole frames.

**Violating the letter of these rules is violating the spirit of these rules.** Every shortcut below was empirically observed to cause face drift, anatomical mutation, or wasted API budget.

## When to Use

- Turning B&W manga pages (with screentones, speech bubbles, or wide/vertical panels) into 16:9 anime keyframes or animatics
- Characters drifting into generic sharp-chin "AI pretty-boy" faces when colorizing manga
- Wide `2:1+` panels turning into inflated shoulders, or hunched poses shrinking character height across matching cuts
- Tight close-up profiles clipped by speech bubbles at the lips, chin, or back of the skull
- Fixing tiny defects (10px stray earbud, cheek smudge, stray wire) on an otherwise approved frame
- Matching a film's color mood across both approved stills and downstream AI video (Kling / Seedance / Wan) with zero face drift

Do **not** use for original character illustration from scratch with no manga source panels.

## The Five-Stage Pipeline

| Stage | Goal | Tool / Script (invoke via `python`) | Mandatory Gate |
| :--- | :--- | :--- | :--- |
| **1. Page Audit & Crop** | Prevent missed panels or characters | `python scripts/make_grid_overlay.py grid` & `crop` | Audit every page with 5%/10% grid before cropping |
| **2. Local Bubble Clean** | Erase bubbles/SFX at `$0` API cost | `iopaint run --model=lama` + `make_grid_overlay.py overlay` | Inspect red-mask overlay first; **never** clip lips, eyes, chin, or fingers |
| **3. Hybrid Deep-Ink Plate** | Strip 100% halftones, keep 100% original dark ink & proportions | `python scripts/build_hybrid_plate.py` (`erika.pth` + deep ink `<78`) | Use `--mode fill-height` for wide `2:1+` panels; `--mode fit` for vertical/standard |
| **4. Three-Image Shiage** | Colorize under original ink without redrawing faces | Image edit API (`1536x864`, 3 explicit ref slots) | Zero real names/brands in prompts; `Image 3` is color swatches ONLY |
| **5. Director QC & Surgical Fix** | Catch anatomy/continuity errors; fix tiny flaws locally | Visual inspection + local `IOPaint (LaMa)` + `_archive/` backup | Archive old master before overwrite; never blind-reroll a 98%-perfect frame |

Optional **Stage 6 (Non-Destructive Satsuei Color & Video Lock)**:
- Fit a `33x33x33` `.cube` 3D LUT from film screenshots via `python scripts/color_grade_lut.py` (includes Porcelain Skin Safeguard + Pro-Mist highlight bloom), preview side-by-side before ever touching masters, and apply the identical LUT to video clips via `python scripts/grade_video_lut.py`.

## Critical Recipes (Non-Negotiable Shapes)

### 1. Hybrid Deep-Ink Formula (Never Blur Halftones, Never Use Raw `erika` Alone)
Blurring/FFT smears fine eye ink; raw `erika.pth` hollows solid black hair and softens hatched brows. Fuse them via `python scripts/build_hybrid_plate.py`:
- `deep_ink = (orig < 78) & (median3x3(orig) < 113)`
- `hybrid[deep_ink] = min(erika[deep_ink], orig[deep_ink])`

### 2. Aspect Ratio & Layout Locks
- **Wide `2:1+` panels (corridors, wide medium shots):** ALWAYS pass `--mode fill-height` (fill full `864px` height, gently crop left/right). **Never** center a wide strip with top/bottom white margins — image models fill empty bottom bars by inflating character chests and shoulders.
- **Same-camera sequences:** Always establish true standing/seated height proportions from an **upright** manga panel first, then derive hunched/slumped cuts unidirectionally (`upright -> hunched`, NEVER `hunched -> upright`).
- **Bubble-clipped close-up profiles (missing chin or back of head):** Do **not** draw crude fake chin polylines over a clipped bubble hole, and do **not** leave the cranium sliced off by a speech bubble. Pass an unobstructed original manga profile from another page plus your adjacent approved anime frame so the full skull, back of head, and natural lips reconstruct cleanly.

### 3. Three-Image Shiage Prompt Contract
Always pass references in explicit functional roles — **never** build an AI-generated turnaround sheet and feed AI faces back into every shot (causes snowball beautification):
1. **Image 1 — Structural Plate:** `1536x864` hybrid deep-ink plate (locks 100% eyes, brows, nose, mouth, jaw, hair silhouette, head-to-shoulder ratio).
2. **Image 2 — Original B&W Panel (Bubble-Cleaned):** locks solid jet-black hair/uniform fills, pen-hatching density, and light/shadow boundaries.
3. **Image 3 — Approved Film Color Anchor:** declared explicitly as `COLOR SWATCHES & FLAT 2D CEL TEXTURE ONLY — DO NOT copy faces, poses, or anatomy from Image 3`.

**Zero Proper Names Rule:** Never write real mangaka, director, studio, film title, or film-stock names in image/video API prompts (triggers `HTTP 400` similarity blocks). Translate style into concrete focal length, line texture, shadow count, and HEX color swatches. See [references/shiage-prompt-contract.md](./references/shiage-prompt-contract.md).

### 4. Local Surgical Retouch Before Any Re-Roll
When a frame is 95%+ right and only has a localized defect (stray 10px earbud, cheek smudge, dangling white wire):
1. Overlay a coordinate grid (`python scripts/make_grid_overlay.py grid`) to read exact pixel bounds.
2. Draw a tight binary mask avoiding eye/jaw ink lines, inspect via `python scripts/make_grid_overlay.py overlay`.
3. Run local `iopaint run --model=lama` (5 seconds, `$0`, 0% face drift).
4. Always copy the existing master into a sibling `_archive/` folder before any overwrite.

## Red Flags & Rationalization Table

| Rationalization (STOP if thinking this) | Reality |
| :--- | :--- |
| "I'll just blur/FFT the screentones or let the API strip them." | Raw halftones trigger generic AI pretty-boy priors; blur smears eye ink. Run `build_hybrid_plate.py`. |
| "I'll pad this 2.3:1 panel top/bottom so nothing gets cropped." | Vertical white bars cause the model to hallucinate huge bodybuilder shoulders. Use `--mode fill-height`. |
| "Let's generate an AI character sheet first and pass it to every shot." | AI-on-AI face references snowball into generic web-drama faces. Lock faces to original manga plates; use AI frames for HEX color swatches only. |
| "The speech bubble clipped the chin/back of head — I'll sketch a quick line." | Crude polylines cause double-lip beaks and clipped skulls. Anchor to an unobstructed original profile panel and explicitly frame the full back of the head. |
| "There's a tiny 10px earbud error — I'll regenerate the whole image." | Full re-rolls drift the already-approved face. Mask locally and run `IOPaint (LaMa)` in 5 seconds. |
| "I'll name the famous director/film in the prompt to match the color." | Triggers HTTP 400 similarity filters. Use HEX swatches + optical language, or extract a `.cube` LUT via `color_grade_lut.py`. |
| "I'll apply the `.cube` LUT directly over the master keyframes." | Always save to a preview folder and show side-by-side comparisons first; preserve neutral masters untouched until approved. |

## Detailed Reference Manuals (Load On Demand)

- **Prompt templates, HEX Color Bible, anti-slop word bans, profile reconstruction:** Read [references/shiage-prompt-contract.md](./references/shiage-prompt-contract.md) before writing generation prompts.
- **6-point Director QC gate, pitfall diagnostics, local `IOPaint` surgical workflow:** Read [references/director-qc-and-fixes.md](./references/director-qc-and-fixes.md) before reviewing outputs or fixing defects.
- **Film color-matching (`.cube` 3D LUT), Porcelain Skin Safeguard, FFmpeg & I2V video color locks:** Read [references/color-satsuei-and-video.md](./references/color-satsuei-and-video.md) when grading stills or generating video clips.
