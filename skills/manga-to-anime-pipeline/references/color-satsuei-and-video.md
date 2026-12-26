# Film Color-Science (Satsuei), `.cube` 3D LUTs & Video Color Lock

Load this reference when the user wants keyframes and/or AI-generated video clips (Kling, Seedance, Wan, or animatics) to adopt a specific theatrical anime film's color mood **without regenerating or drifting approved character faces**.

## 1. Non-Destructive Rule (Preview First, Never Overwrite Masters)

Always grade into a separate preview directory (e.g., `Grade_Preview/`) and build **Act-by-Act side-by-side comparison boards** (`Left: Original Approved Master | Right: Graded Preview`) so the user can approve all, cherry-pick specific shots, or decide to keep the original neutral look untouched.

## 2. Why `color-matcher` MKL + Porcelain Skin Safeguard Beats Prompt-Only Re-Lighting

- **0% Face & Proportion Drift:** Pixel-space optimal transport (`hahnec/color-matcher`, Monge-Kantorovich Linearization) preserves 100% of hand-tuned eyes, lips, hairlines, and anatomy.
- **One `.cube` LUT Unifies Stills & Video:** Exporting a standard `33x33x33` `.cube` 3D LUT lets Python stills, FFmpeg, Kdenlive, DaVinci Resolve, and Premiere share identical color science.
- **Porcelain Anime Skin Safeguard (Critical!):** Naive MKL transfer from film screenshots containing red sweaters, backpacks, or orange wooden desks tints pale anime skin salmon-pink or sunburned orange. `scripts/color_grade_lut.py` bakes an HSV skin-hue chroma restraint (`H ~ 18°`, `V > 0.44`, moderate `S`) and a high-chroma watercolor shoulder directly into the `.cube` LUT so **faces stay clean pale porcelain while shadows anchor to velvety charcoal-umber and backgrounds stay rich**.

## 3. Mood-Segmented Grading Workflow

Group film color references into 3–4 emotional moods rather than forcing one filter across the whole film. Use `--crop-ui` if reference screenshots contain video player scrub bars or subtitles (trims top 8% and bottom 14% automatically):

| Preset | Best For | Key Visual Characteristics |
| :--- | :--- | :--- |
| `overcast` | Confessions, rainy hallways, lonely platforms | Velvety charcoal darks, crisp cool slate-grey shadows, pure porcelain skin |
| `warm_interior` | Sunlit classrooms, bedrooms, nostalgic memories | Butter-cream window highlights, deep warm-umber blacks, honey wood & lush green foliage |
| `twilight` | Night paranoia, phone screens, dusk exteriors | Deep Prussian/cobalt blue shadows contrasted with warm tungsten accents |
| `golden_hour` | Emotional climax, afternoon train/sunset reunions | Luminous golden-cream backlight wrapping hair rims, velvety dark uniforms |

### Export `.cube` LUT & Grade Preview Stills
```bash
python scripts/color_grade_lut.py \
  --refs ./color_refs/golden_hour/ \
  --src-samples ./Master/S10A.png ./Master/S05.png \
  --preset golden_hour \
  --crop-ui \
  --export-lut ./Assets/LUTs/golden_hour.cube \
  --in ./Master/train_shots/ \
  --out ./Grade_Preview/train_shots/
```

*(Windows Pillow note: if an `IOPaint` virtualenv has a broken FreeType `_imagingft` wheel when rendering Chinese/CJK comparison board labels, run board-rendering scripts with a clean Pillow 12+/13+ virtualenv or OpenCV ASCII labels.)*

## 4. Three-Layer Video Color Lock (Kling / Seedance / Wan / Animatic)

### Layer 1 — Visual Anchor
Feed the approved 16:9 keyframe directly as `first_frame` (and `last_frame` when bridging two cuts). Modern I2V models inherit exposure and palette strongly from Frame 0.

### Layer 2 — Zero-Proper-Name Video Prompt Optical Clauses
Append a neutral, zero-proper-name cinematography tail to motion prompts so the video model avoids glossy 3D shading or 60fps plastic interpolation:

- **Universal 2D Anime Tail:**
  ```text
  Japanese theatrical 2D hand-drawn cel animation, 12fps on-twos limited animation cadence,
  dry charcoal-ink lineart with delicate shading, grounded velvety charcoal shadows, pale
  porcelain anime skin tones without oversaturation, painterly gouache background texture,
  gentle Pro-Mist highlight halation around bright windows, subtle 35mm analog film grain,
  locked exposure and color grading from first frame, no glossy 3D shading, no neon bloom,
  no plastic smoothness.
  ```
- **Mood Clauses (append 1 matching the shot):**
  - `overcast`: `Overcast rainy-day diffused skylight, crisp cool slate-grey shadows, muted sage-green foliage outside.`
  - `warm_interior`: `Warm butter-cream sunlight streaming through windows, deep warm-umber ink shadows, rich honey-oak wood and sunlit green trees outside.`
  - `twilight`: `Deep Prussian-blue twilight atmosphere, shadowed indigo interior contrasted against a single warm tungsten doorway glow or pale phone rim light.`
  - `golden_hour`: `Luminous golden-cream late-afternoon window backlight, gentle warm amber halation wrapping black hair edges, deep velvety charcoal uniform blacks.`

### Layer 3 — Unified FFmpeg / NLE `.cube` Post-Grade (Avoid Double-LUT!)
Apply the exact same `.cube` 3D LUT via FFmpeg tetrahedral interpolation:

```bash
# For neutral/ungraded footage or animatics (full 1.0 LUT strength):
python scripts/grade_video_lut.py \
  --in ./Outputs/animatic_clip.mp4 \
  --out ./Outputs/animatic_clip_graded.mp4 \
  --lut ./Assets/LUTs/golden_hour.cube \
  --lut-strength 1.0 --bloom 0.22 --grain 3

# For AI video clips generated FROM already-graded keyframes (avoid double-stacking LUT!):
python scripts/grade_video_lut.py \
  --in ./Outputs/kling_clip.mp4 \
  --out ./Outputs/kling_clip_unified.mp4 \
  --lut ./Assets/LUTs/golden_hour.cube \
  --lut-strength 0.30 --bloom 0.10 --grain 2
```

In **Kdenlive / DaVinci Resolve**, import the same `.cube` files (`Apply LUT` -> `Tetrahedral` interpolation) to grade timelines non-destructively.
