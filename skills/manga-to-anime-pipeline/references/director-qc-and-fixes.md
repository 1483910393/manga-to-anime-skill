# Director QC Gate, Root-Cause Pitfalls & Local Surgical Fixes

Load this reference after generating keyframes, when diagnosing recurring visual defects, or when performing zero-cost local `IOPaint (LaMa)` pixel repairs.

## 1. Mandatory 6-Point Director QC Checklist

Visually inspect every generated keyframe at full resolution **before** marking it approved or pasting it into a review board:

1. **Facial & Mouth/Hand Anatomy:**
   - Are lips clean and proportional (no double-lip groove or beak caused by bubble-mask clipping)?
   - Is the cranium / back of head complete and natural (not flattened where a speech bubble sat)?
   - Are fingers, grip on phones/instruments, and background commuter torsos/arms facing consistent directions (check for "back-facing torso with front-facing arm" inversions!)?
2. **Head-to-Shoulder & Relative Height Proportions:**
   - Does a wide `2:1+` panel keep realistic slender shoulders (if inflated, regenerate plate with `--mode fill-height`)?
   - In two-shot scenes, does character height match the upright original manga panel (never derive an upright pose from a hunched/slumped pose)?
3. **Left/Right Prop & Accessory Continuity:**
   - Audit asymmetric props per shot: which ear wears an earbud, which side hairpins sit on (screen-left vs character-right), whether glasses/bags/wires match adjacent cuts.
   - Verify no phantom second wire or dangling stray white strand under the chin.
4. **Skin Cleanliness & Isolated Shadow Smudges:**
   - Check that B&W Image 2 didn't pollute character skin tones into dead grey.
   - Check for isolated mid-grey cheek shadows that read like bruises or scars (fix locally with `IOPaint` rather than re-rolling).
5. **Background Crowd Anatomy:**
   - Zoom into secondary pedestrians/classmates: check for twisted backward arms holding straps, stubby/floating legs, or fused limbs. Fix via targeted 2-image surgical edit (Ref 1 = current frame, Ref 2 = original manga pose) preserving the foreground intact.
6. **Zero Garbled Text / Alien Signage:**
   - Phone screens, street signs, and posters must use clean abstract grey UI bars/blocks unless the script explicitly mandates specific readable text.

## 2. Root-Cause Pitfall Diagnostics

| Observed Symptom | Root Cause | Proven Fix |
| :--- | :--- | :--- |
| Plain protagonist turns into generic sharp-chin anime pretty-boy | Raw halftone screentones fed to API, or AI-generated character sheet fed back into every shot | Strip screentones with `build_hybrid_plate.py` (`erika.pth` + deep ink `<78`), lock faces to original manga plates, restrict AI ref to `COLOR SWATCHES ONLY` |
| Eyes/brows look overly cartoony; solid black hair turns hollow | Pure `erika.pth` lineart used alone without fusing original dark ink | Use Hybrid Deep-Ink formula: `deep_ink = (orig < 78) & (median3x3(orig) < 113)`, `min(erika, orig)` |
| Character gains huge wide bodybuilder shoulders in corridor shot | Wide `2.3:1` panel centered on 16:9 canvas with top/bottom white bars | Rebuild plate with `python scripts/build_hybrid_plate.py --mode fill-height` |
| Character shrinks shorter than co-star in two-shot | Upright two-shot derived from hunched/crying version of same camera setup | Build upright shot first from original manga panel, then derive hunched shot unidirectionally |
| Mutated double-lip beak or flattened back of head | Bubble mask clipped >=3px into lip contour, or crude polyline bridged a clipped close-up | Verify red-mask overlay (`make_grid_overlay.py overlay`) before LaMa; for bubble-clipped close-ups, anchor to unobstructed profile from another page |
| Isolated dark smudge on cheek looks like a scar/bruise | Halftone shadow artifact carried into flat cel fill | Surgical local `IOPaint (LaMa)` mask strictly inside cheek interior (avoiding eye/jaw ink lines) |
| Background pedestrian has arm growing out of their back | Image model inverted a front-3/4 manga pedestrian into a back view while retaining the front bag-strap arm | Surgical edit passing Ref 1 = current anime frame + Ref 2 = original manga panel, explicitly changing ONLY that background commuter to natural front-3/4 posture |
| `HTTP 400` content/similarity rejection from image API | Real artist, director, film title, or film-stock brand written in prompt | Remove all proper names; rewrite as lens focal length, brush texture, and HEX swatches |

## 3. Local `IOPaint (LaMa)` Surgical Retouch Protocol (`$0` API Cost)

Use this whenever a frame is 95%+ approved and only needs a small clean removal (10px stray earbud, cheek smudge, stray chin hair, residual bubble border):

1. **Never overwrite before archiving:**
   Copy `Master/shot.png` -> `Master/_archive/shot_vN.png` first so any revert is instant.
2. **Locate exact pixels via grid:**
   ```bash
   python scripts/make_grid_overlay.py grid --in shot.png --out work/shot_grid.png --step 5
   ```
3. **Create a tight binary mask (`255` = erase, `0` = keep) and inspect red overlay:**
   ```bash
   python scripts/make_grid_overlay.py overlay --in shot.png --mask work/mask.png --out work/overlay.png
   ```
   Verify visually that the yellow mask border stays **strictly away** from eyelids, lips, nostrils, and jawline ink!
4. **Run local `IOPaint (LaMa)` with project-local cache directories (keep OS drive clean):**
   ```bash
   # POSIX
   HF_HOME=./cache/hf TORCH_HOME=./cache/torch XDG_CACHE_HOME=./cache/xdg \
     iopaint run --model=lama --device=cpu --image shot.png --mask work/mask.png --output work/out/
   ```
   ```powershell
   # Windows PowerShell
   $env:HF_HOME = ".\cache\hf"; $env:TORCH_HOME = ".\cache\torch"; $env:XDG_CACHE_HOME = ".\cache\xdg"
   iopaint run --model=lama --device=cpu --image shot.png --mask work\mask.png --output work\out
   ```
   *(Compatibility note: if `IOPaint 1.6.x` crashes inside `torch.jit.load` on newer PyTorch releases, pin `torch==2.5.1` in its dedicated `.venv`.)*
5. **Visually inspect result** at full size; if clean, promote into `Master/` while retaining `_archive/shot_vN.png`.
