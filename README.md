# manga-to-anime-skill

[中文文档 (README.zh-CN.md)](./README.zh-CN.md)

A battle-tested **Agent Skill** (`agentskills.io` compatible) and portable Python CLI toolkit for adapting **black-and-white Japanese manga** into **faithful 16:9 theatrical 2D hand-drawn anime keyframes** (and color-locked AI video clips) — without losing the original artist's faces, anatomy, or camera language.

Works out of the box with **Antigravity**, **Codex**, **Claude Code**, **Gemini CLI**, and **Cursor**.

---

## Why This Skill Exists

Feeding raw B&W manga panels directly into modern image generation models almost always fails in the same predictable ways:
1. **Generic "AI pretty-boy" face drift:** Halftone screentone dots confuse image models into discarding the mangaka's original face and substituting a generic sharp-chin idol face.
2. **Proportion collapse:** Padding wide `2.3:1` manga panels with top/bottom white bars causes models to inflate character shoulders; deriving upright two-shots from hunched shots shrinks character height.
3. **Bubble-clipped anatomy bugs:** Speech bubbles covering lips, chins, or the back of the head lead to malformed double-lip beaks or flattened skulls.
4. **Wasted budget on tiny flaws:** Re-rolling an entire 98%-perfect frame to fix a 10px stray earbud or cheek smudge drifts the approved face.
5. **Color mismatch across stills and video:** Prompt-only color matching shifts hue between shots and breaks down when moving to image-to-video (Kling / Seedance / Wan).

This skill encodes a **five-stage *Shiage* (日本动画仕上げ) production workflow** plus an **optional non-destructive 3D `.cube` LUT *Satsuei* color pipeline** to eliminate every one of those failure modes.

---

## Pipeline Architecture

```mermaid
flowchart LR
    A["1. Page Grid Audit & Crop<br/>make_grid_overlay.py"] --> B["2. Local Bubble Clean ($0)<br/>IOPaint (LaMa) + Red-Mask Check"]
    B --> C["3. Hybrid Deep-Ink Plate<br/>min(erika.pth, orig &lt; 78) + 16:9 Lock"]
    C --> D["4. Three-Image Shiage<br/>Zero Proper Names + Color Swatches Only"]
    D --> E["5. 6-Point Director QC<br/>Local LaMa Micro-Fix + _archive Backup"]
    E -. Optional .-> F["6. Satsuei 3D .cube LUT<br/>color-matcher MKL + Skin Safeguard + FFmpeg"]
```

---

## Repository Structure

```text
manga-to-anime-skill/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── requirements.txt
└── skills/
    └── manga-to-anime-pipeline/
        ├── SKILL.md                           # Core agent runbook & discipline rules
        ├── references/
        │   ├── shiage-prompt-contract.md      # 3-image Shiage prompts, anti-slop bans, profile fixes
        │   ├── director-qc-and-fixes.md       # 6-point QC gate, pitfall table, local LaMa touch-up
        │   └── color-satsuei-and-video.md     # .cube 3D LUTs, Porcelain Skin Safeguard, video locks
        └── scripts/
            ├── make_grid_overlay.py           # 5%/10% page grid audit, crop, red-mask overlay
            ├── extract_manga_lines.py         # MangaLineExtraction_PyTorch (erika.pth) wrapper
            ├── build_hybrid_plate.py          # Hybrid deep-ink formula + 16:9 fit / fill-height
            ├── color_grade_lut.py             # color-matcher MKL + skin safeguard + .cube exporter
            └── grade_video_lut.py             # FFmpeg tetrahedral lut3d + Pro-Mist bloom + grain
```

---

## Installation

### Antigravity / Global Cross-Runtime Skills
Clone the repository and link (or copy) `skills/manga-to-anime-pipeline` into your agent's skills directory:

- **Antigravity (global):** `~/.gemini/config/skills/manga-to-anime-pipeline`
- **Codex / Gemini CLI / Cross-runtime alias:** `~/.agents/skills/manga-to-anime-pipeline`
- **Claude Code:** `~/.claude/skills/manga-to-anime-pipeline`
- **Project-local (any runtime):** `<your-project>/.agents/skills/manga-to-anime-pipeline`

#### Windows PowerShell Example (Symlink / Junction)
```powershell
git clone https://github.com/1483910393/manga-to-anime-skill.git D:\AIProjects\manga-to-anime-skill
New-Item -ItemType Junction `
  -Path "$env:USERPROFILE\.gemini\config\skills\manga-to-anime-pipeline" `
  -Target "D:\AIProjects\manga-to-anime-skill\skills\manga-to-anime-pipeline"
```

#### macOS / Linux Example
```bash
git clone https://github.com/1483910393/manga-to-anime-skill.git ~/manga-to-anime-skill
mkdir -p ~/.agents/skills
ln -s ~/manga-to-anime-skill/skills/manga-to-anime-pipeline ~/.agents/skills/manga-to-anime-pipeline
```

---

## Optional Script Dependencies

The `SKILL.md` workflow instructions work with any image generation/editing API out of the box. To run the bundled local preprocessing & LUT scripts:

```bash
pip install -r requirements.txt
```

- **Local Bubble Removal & Surgical Micro-Fixes:** Install [`IOPaint`](https://github.com/Sanster/IOPaint) (`lama` model; pin `torch==2.5.1` if `torch.jit.load` fails on newer PyTorch).
- **Screentone Stripping (`erika.pth`):** Clone [`ljsabc/MangaLineExtraction_PyTorch`](https://github.com/ljsabc/MangaLineExtraction_PyTorch) and download `erika.pth`, then pass `--repo` / `--weights` (or set `MANGA_LINE_REPO`).
- **Video LUT Grading:** Install [`FFmpeg`](https://ffmpeg.org/) (pass `--ffmpeg` or add to `PATH`).

### Quick CLI Examples

```bash
# 1. Audit a manga page with a 5% coordinate grid
python skills/manga-to-anime-pipeline/scripts/make_grid_overlay.py grid \
  --in page_01.png --out work/page_01_grid.png

# 2. Verify a bubble-erasure mask in translucent red before running IOPaint
python skills/manga-to-anime-pipeline/scripts/make_grid_overlay.py overlay \
  --in panel_01.png --mask work/mask.png --out work/overlay.png

# 3. Build a 16:9 hybrid deep-ink plate (use --mode fill-height for wide 2:1+ panels!)
python skills/manga-to-anime-pipeline/scripts/build_hybrid_plate.py \
  --orig panel_clean.png --repo ./MangaLineExtraction_PyTorch \
  --out work/plate_16x9.png --mode fill-height --x-align 0.5 --dark-thresh 78

# 4. Fit a film-reference 33x33x33 .cube 3D LUT with Porcelain Skin Safeguard
python skills/manga-to-anime-pipeline/scripts/color_grade_lut.py \
  --refs ./color_refs/golden_hour/ --src-samples ./Master/shot_01.png \
  --preset golden_hour --crop-ui --export-lut ./LUTs/golden_hour.cube \
  --in ./Master/ --out ./Grade_Preview/

# 5. Apply the exact same .cube LUT to a video clip via FFmpeg
python skills/manga-to-anime-pipeline/scripts/grade_video_lut.py \
  --in ./Outputs/clip.mp4 --out ./Outputs/clip_graded.mp4 \
  --lut ./LUTs/golden_hour.cube --lut-strength 1.0 --bloom 0.20
```

---

## Credits & Legal Notice

- Built on top of open-source vision tools: [`Sanster/IOPaint`](https://github.com/Sanster/IOPaint), [`ljsabc/MangaLineExtraction_PyTorch`](https://github.com/ljsabc/MangaLineExtraction_PyTorch), [`hahnec/color-matcher`](https://github.com/hahnec/color-matcher), and [`FFmpeg`](https://ffmpeg.org/).
- This repository contains **only** original workflow documentation and utility scripts under the **MIT License**. It includes no copyrighted manga scans, anime stills, model weights, or API credentials. Users are responsible for respecting copyright when adapting manga or music for public distribution.
