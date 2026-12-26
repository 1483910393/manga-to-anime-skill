# Shiage Prompt Contract & Continuity Bible

Load this reference when authoring prompts for Stage 4 (Three-Image Japanese Animation *Shiage* colorization), fixing profile anatomy, or setting up a project's HEX Color Bible.

## 1. Standard Three-Image Shiage Prompt Skeleton

Keep prompts strictly free of real person, studio, film, or film-stock brand names (they trigger HTTP 400 similarity filters on modern image APIs). Describe concrete lens focal length, ink texture, cel-shadow count, and exact HEX values instead.

```text
Change: ACT AS A JAPANESE 2D ANIME DIGITAL CEL COLORIST (SHIAGE). Colorize the hybrid
original-deep-ink key-animation lineart in Image 1 directly into a 16:9 theatrical 2D
hand-drawn anime film frame shot on a [35mm/50mm/85mm/100mm] lens, using Image 2 strictly
for solid matte jet-black hair/uniform fills, raw charcoal pen-hatching density, and
light/shadow boundary placement, and using Image 3 STRICTLY for the film's color swatches
ONLY ([list 4-6 HEX swatches]). Extend ONLY the empty white margins outside Image 1
seamlessly into [concrete background, perspective cues, and shallow depth-of-field bokeh].

Preserve:
- Image 1 & Image 2 (100% PIXEL-EXACT ORIGINAL DRAWING & PROPORTIONS — ZERO BEAUTIFICATION):
  - Paint flat 2D hand-drawn cel color DIRECTLY UNDER Image 1's EXACT black ink strokes.
  - Keep EVERY eye shape, eyebrow hatching, nose bridge, lip contour, jaw width, hair
    silhouette, and head-to-shoulder ratio 100% IDENTICAL:
    - [Character A concrete anatomy: eye spacing, lid heaviness, nose length, jaw softness,
       specific moles/freckles, exact hair texture, slender/average build]
    - [Character B concrete anatomy & accessories with explicit LEFT/RIGHT placement]
- Image 3 (COLOR SWATCHES & FLAT 2D CEL TEXTURE ONLY — DO NOT copy faces or poses from Image 3):
  - [HEX palette + 1-layer hard-edge cel shadow + subtle 35mm analog film grain].

Use Case: [Shot ID and dramatic beat / director intent].

Constraints:
- ZERO GENERIC PRETTY-BOY BEAUTIFICATION (ABSOLUTE RULE): DO NOT slim cheeks into a sharp
  V-chin, elongate the nose bridge, enlarge or add sparkles to eyes, widen shoulders, or
  smooth raw charcoal ink strokes into glossy digital lines.
- CONTINUITY LOCKS: [explicit prop/earbud/hairpin left-right locks, blush ON/OFF, clean
  abstract UI bars on screens/signage with zero garbled text].
- CLEANLINESS: zero text, zero speech bubbles, zero screentone dots, zero borders, zero watermarks.
```

## 2. Anti-Slop Banned Words

Never include these quality-booster buzzwords — they push models toward glossy 3D/web-drama plastic finishes and destroy hand-drawn pencil-ink charm:

- `stunning`, `masterpiece`, `gorgeous`, `best quality`, `8K`, `ultra-detailed`, `sharp focus`, `flawless`, `perfect`, `luminous skin`, `radiant`, `glossy`, `3D render`, `cinematic glow`

Use concrete optical/material phrasing instead:

- `dry charcoal-ink pen linework (#1C1B1E)`, `single-layer flat hard-edge cel shadow`, `matte gouache background texture`, `subtle 35mm analog film grain`, `restrained overcast daylight`, `85mm telephoto shallow depth of field`.

## 3. Reconstructing Bubble-Clipped Close-Up Profiles (Full Skull & Clean Lips)

When a key close-up panel has speech bubbles slicing across the character's chin, mouth, or back of the head:

1. **Do NOT** feed a jagged manually sketched chin/cranium patch as Image 1 — the model will faithfully trace the malformed jaw and leave the back of the head flat/missing.
2. **Switch to a 4-Image Identity-Anchored Reconstruction**:
   - **Image 1:** An unobstructed original manga profile of the same character from another page (locks exact nose tip, philtrum length, parted lips, chin roundness, eyebrow hatching).
   - **Image 2:** Immediately adjacent approved anime keyframe of that character in the same scene (locks exact hair fluffiness, ear/collar detail, and exact scene lighting/HEX colors).
   - **Image 3:** Another approved anime close-up of the same character's shocked/emotional gaze (reinforces eye shape and hair texture).
   - **Image 4:** The original bubble-clipped manga panel (referenced strictly for **lighting split and emotional staging**, NOT for its clipped borders).
3. **Explicit Framing Clauses in Prompt:**
   - Leave `12%–15%` open breathing margin in front of the nose tip so the profile is never clipped by the frame edge.
   - Explicitly specify a **full, round, unclipped cranium and back of the head** with tousled backlit hair layers.
   - Explicitly specify normal human profile anatomy: proportional thirds, short natural philtrum, **ONE clean upper lip and ONE clean lower lip** with a subtle gap, smooth rounded chin curving into a slender neck, and **zero stray threads/wires under the jaw**.

## 4. Director Camera Language (Manga Panel -> Cinema Frame)

Do not merely flat-color a square manga crop. Translate each panel into deliberate film blocking while honoring the artist's signature perspectives:

- **Dialogue Shot/Reverse-Shot:** Place solo close-ups on left/right rule-of-thirds (`--x-align 0.25` or `0.72`) and extend empty margins into 85mm shallow-DOF depth or blurred foreground over-the-shoulder (OTS) silhouettes adhering to the 180-degree axis rule.
- **Preserve Signature Odd Angles:** Never flatten extreme low-angle wide shots (24mm), Dutch-tilt (`-15°`) upside-down reveals, 90-degree overhead shots, or voyeuristic exterior-through-window framings.
- **Visual Rhyme (Locked-Off Repeat Framing):** For emotional payoff sequences in the same location (e.g., empty bench -> arrival -> seated together -> quiet finale), lock the exact camera geometry from an upright reference frame first, then derive the final posture frame unidirectionally so background pillars, sunlight shafts, and co-characters remain pixel-stable.

## 5. Project HEX Color Bible Template

Define one explicit table before generating Shot 02, and paste relevant HEX values into every prompt:

| Element | Base HEX | Shadow HEX | Continuity Notes |
| :--- | :--- | :--- | :--- |
| Character Skin | `#EED9C8` | `#CEB4A2` | Reserve blush (`#DFAFA4`) strictly for peak emotional beats |
| Hand-Drawn Ink | `#1C1B1E` | — | Warm charcoal, never harsh digital `#000000` |
| Dark Hair / Uniform | `#18191D` | `#181A20` | Matte flat fill with charcoal pen hatching; zero glossy hair halo bars |
| Exterior Overcast Wall / Sky | `#D6D3C9` | `#6B727A` | Low-saturation matte neutral daylight |
| Afternoon Backlight Window | `#F6F5EE` | `#D8D5CC` | Soft cream bloom; save warm golden hue strictly for climax/memory acts |
