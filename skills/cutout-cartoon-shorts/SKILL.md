---
name: cutout-cartoon-shorts
description: Produce a high-energy, vibrant vertical 2D cartoon YouTube Short (1080x1920 at 60 fps) in the Danny Why / Oddsoneout cut-out style. Features bright sunny palettes (cyan skies, rolling hills), centered bold-stroke captions with yellow word pops, expressive white round-head character poses, procedural visual effects, and synchronized voiceover. Triggered whenever the user says "Make a cartoon Short...".
---

# Cut-Out Cartoon Shorts (Antigravity + Code Animation)

## Overview & Standard Defaults
- **Standard Format:** Vertical 1080x1920 at 60 fps for YouTube Shorts.
- **Trigger Command:** Starts with `"Make a cartoon Short [topic or script]"`.
- **Visual Aesthetic:** Bright, saturated, cheerful Danny Why style (never dark/moody): vibrant cyan sky (`#38BDF8`), sunny clouds, green hills (`#4ADE80`), high-contrast white cartoon character with thick black outlines, centered bold captions (76px with 14px black stroke and yellow highlights).
- **Orchestration & Code:** Antigravity agent (powered by Claude Opus 4.6 Thinking or Gemini).
- **Sprites / Cut-outs:** Clean procedural vector/SVG components ($0 free, razor-sharp) or AI cut-outs.
- **Motion & Audio:** Remotion 4 (React + TypeScript), natural conversational voiceover, and synced punchy SFX.

---

## 0. Environment & Setup

- **Antigravity Agent:** Runs reasoning, planning, code generation, and test execution.
- **Node.js & Remotion 4:** `npx create-video@latest` (select React + TypeScript). Compositions live in `src/Root.tsx`; static assets live in `public/<short>/`.
- **Python 3:** Required libraries: `pillow`, `numpy`, `opencv-python`, and `faster-whisper`.
- **FFmpeg:** Installed and on PATH (or bundled with Remotion).
- **Image Generation Backend:**
  - *Option A (Built-in):* Antigravity `image-generator` subagent.
  - *Option B (Higgsfield CLI):* `higgsfield generate create gpt_image_2_5 --background transparent`.
  - *Option C (Local / Vector / SVG):* Procedural SVG components for 100% free $0 execution.
- **Directory Structure:**
  - `images/<short>/`: Source prompts, raw generations, reference crops, QA sheets, Python scripts (`prep.py`, `key.py`).
  - `public/<short>/`: Final trimmed PNG sprites, voice MP3, SFX.
  - `src/<short>/`: Remotion components (`Main.tsx`, `sprites.ts`, `effects.tsx`, `World.tsx`).

---

## 1. Script to Beat Sheet

1. **Length:** 10–15 s Shorts = 4–6 spoken lines (~25–35 words). Natural conversational delivery ("So basically...", "Right?"). Avoid narrator hype ("Incredible!", "Shocking!").
2. **Visual Beats:** 1 visual beat per line timed to the exact syllable: "throw" = the throw release, "steam" = steam eruption, "no thanks" = the catch.
3. **Frame 0:** Centered, clear visual hook establishing character + object + setting (readable as a thumbnail).
4. **Camera:** Prefer one continuous dynamic 2.5D camera move with easings rather than jarring cuts. Cuts are reserved for dramatic close-ups or reaction gags.
5. **Gags & Fun:** Include at least one cartoon gag per beat (e.g. inanimate object opens googly eyes, anticipatory inhale stretch before explosion, squeeze `> <` eyes, sweat drop, projectile returning to sender).
6. **Output:** A Beat Sheet Table:
   `Timestamp | Spoken Words | Visual Action | Active Sprites / Effects | SFX Cue`

---

## 2. Voice & Word Timings

- **Voice Generation:**
  - *ElevenLabs:* Conversational, natural, friendly tone (e.g., "Tim Riley", "James", or "Alex"). Model: `eleven_v4` or `eleven_multilingual_v2`. Save to `public/<short>/vo/take1.mp3`.
  - *Kokoro TTS (Offline / $0):* Use local voice script (e.g. `am_michael`) for free local narration.
- **Timestamp Alignment:**
  - Extract word timestamps using `faster-whisper` (`word_timestamps=True`).
  - Refine silence and pauses by checking RMS energy (< -42 dB for >= 0.18 s).
- **Beat Constant Table:**
  Create a timing dictionary in code:
  ```ts
  export const T = {
    start: 0.1,
    turn: 1.85,
    windup: 3.1,
    release: 3.42,
    land: 4.65,
    erupt: 6.2,
    returnCatch: 8.9,
    end: 12.5
  };
  ```

---

## 3. Pictures & Cut-Out Sprites

### Style Consistency Prompt Block
Use an identical fixed style descriptor for all character and object generations:
```text
STYLE_CHAR: "Flat 2D cartoon, simple white minimalist character with a big round head, small soft body, noodle arms with simple 4-finger hands, short legs with rounded feet. Thick smooth black ink outlines of even weight, flat white fill with subtle soft pale-grey shading on one side. Small solid black oval eyes, simple curved black eyebrows, no nose, no hair, no clothes, pink tongue when mouth is open. Clean vector-like linework, flat colors, no texture, no text. Isolated on a fully transparent background."

STYLE_OBJ: "Flat 2D cartoon prop/set piece matching the exact drawing style: thick smooth black outlines of uniform weight, flat colors with one simple soft shade, clean vector linework, no texture, no text. Isolated on a transparent background."
```

### Required Sprite Asset List
- **Poses:** Shrug/curious, looking up/anticipation, wind-up, throw follow-through (empty hands), shocked/scared (empty hands), shocked/scared (holding prop).
- **Props:** The moving object alone (e.g. trash bag, rock, ball) isolated with 1:1 aspect.
- **Set Pieces:** Background terrain, volcano, cliff, foreground dressing rocks.

### Keying & Clean-up (`key.py`)
If an image generator produces translucent edges or halos, generate on a solid flat background color (e.g. `#9BCFFD` light blue) and clean via OpenCV:
```python
import cv2, numpy as np

def clean_key(img_path, out_path):
    im = cv2.imread(img_path, cv2.IMREAD_UNCHANGED)
    bgc = np.median(np.concatenate([im[0], im[-1], im[:, 0], im[:, -1]]), axis=0)[:3]
    dist = np.sqrt(np.sum((im[:, :, :3].astype(float) - bgc[:3]) ** 2, axis=2))
    mask = (dist > 50).astype(np.uint8) * 255
    # Keep alpha clean and un-premultiplied
    im[:, :, 3] = cv2.bitwise_and(im[:, :, 3], mask)
    cv2.imwrite(out_path, im)
```

---

## 4. Prep: Measure, Trim, and Align (`prep.py`)

1. **Auto-Trim:** Crop each PNG to its bounding box + 12px padding; save to `public/<short>/sprites/`.
2. **Head Normalization:** Big-head cartoon consistency requires the head disc to have identical world radius across all poses:
   ```python
   # Inscribed circle of head via Distance Transform
   solid = (alpha > 128).astype(np.uint8)
   dt = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
   hy, hx = np.unravel_index(dt.argmax(), dt.shape)
   radius = dt[hy, hx]
   # Normalize sprite world scale factor = TARGET_HEAD_RADIUS / radius
   ```
3. **Feet Anchoring:** Full-body poses anchor at the median X of opaque pixels in the bottom 3% rows. Waist-up poses match their head coordinate to the full-body head coordinate.
4. **Pose Alignment:** For pose pairs that swap (e.g., empty hand vs. holding object), align head positions using OpenCV ECC affine warp so transitions are seamless.

---

## 5. 2.5D Multiplane World & Camera

Implement the world in Remotion using a 3D multiplane depth projection:
Every layer is placed at depth `Z`. The virtual camera is at `(cam.x, cam.y, cam.z)`.
Scale formula: `k = F / (Z - cam.z)` with focal length `F = 1000`.

```tsx
import React from 'react';
import { AbsoluteFill } from 'remotion';

interface LayerProps {
  cam: { x: number; y: number; z: number };
  z: number;
  blur?: number;
  children: React.ReactNode;
}

export const WorldLayer: React.FC<LayerProps> = ({ cam, z, blur = 0, children }) => {
  const depth = z - cam.z;
  if (depth < 250) return null; // Avoid near-plane clipping
  const scale = 1000 / depth;
  return (
    <AbsoluteFill style={{ filter: blur ? `blur(${blur}px)` : undefined, pointerEvents: 'none' }}>
      <div
        style={{
          position: 'absolute',
          transformOrigin: '0 0',
          transform: `translate(540px, 960px) scale(${scale}) translate(${-cam.x}px, ${-cam.y}px)`
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};
```

### Depth Hierarchy
- Foreground dressing (rocks, grass): `Z = 650`
- Character: `Z = 1000`
- Midground terrain: `Z = 1800`
- Far set piece (e.g. volcano, horizon): `Z = 3000`
- Sky: Static screen-space 2D gradient background.

### Camera Motion Rules
- Interpolate zoom scales in log-space (`Math.exp(interpolate(frame, [f0, f1], [Math.log(k0), Math.log(k1)]))`).
- Screen shake: Compound sine frequencies (`Math.sin(f * 0.8) * amp1 + Math.sin(f * 1.3) * amp2`) decayed exponentially. Never use random noise.

---

## 6. Pose Swapping & Squash Dynamics

- **Rule:** Never cross-fade cartoon drawings.
- **Squash-and-Swap:**
  1. *Anticipation:* 2–3 frames before swap, squash `scaleY = 0.94`, `scaleX = 1.05`.
  2. *Swap:* Switch sprite at maximum squash.
  3. *Overshoot & Settle:* Stretch `scaleY = 1.05`, `scaleX = 0.97`, then settle with spring physics.
- **Micro-life on Holds:** Subtle rhythmic breathing (`scaleY: 1.0 + 0.008 * Math.sin(f * 0.1)`), scared trembling (1–2px lateral oscillation).
- **Contact Shadow:** Soft dark ellipse `rgba(40, 30, 20, 0.25)` under feet scaled inversely with jumps.

---

## 7. Real Projectile Physics for Props

A thrown object flies from the character's hand (`Z = 1000`) to the target (`Z = 3000`):
- `X` and `Z` move linearly or with light air drag.
- `Y` follows exact gravitational parabola with target apex time `ta` and total flight `tf`:
  ```ts
  const g = (2 * (yStart - yTarget)) / (ta * ta - (tf - ta) * (tf - ta));
  const yApex = yStart - 0.5 * g * ta * ta;
  const getY = (t: number) => yApex + 0.5 * g * (t - ta) * (t - ta);
  ```
- Rotation: Constant spin (~1.5 to 2.5 full revolutions).
- Return Trajectory: Lands precisely on the hand coordinates of the catch pose sprite.

---

## 8. Procedural Effects in Code (Matching Ink Outline Look)

1. **Cartoon Lava / Liquid:** Flat vivid orange `#FF6A2B` with dark boundary `#E2501E` and hot core `#FFC867` — NO black outlines on liquid surfaces.
2. **Smoke & Steam:** Clustered SVGs with union outlines. Draw black ink boundary circles first with radius `r + outlineWidth`, then overlay fill circles. Puffs grow, drift, and shrink to zero.
3. **Living Objects (Faces on Set Pieces):**
   - White elliptical eyes + solid black pupil dots with white specular glints.
   - Squeeze shut as chevron shapes `> <` when bracing or reacting.
   - Anticipatory stretch before an eruption (e.g. volcano expands vertically by 6%).
4. **Cartoon Sweat Drop:** Teardrop path with cyan `#8FE2FF` fill, ink outline, and glint.

---

## 9. Sound Design & Mixing

- **Voice:** Anchored at 0 dB.
- **Mix Levels:**
  - Whooshes / Swishes: -26 dB to -30 dB.
  - Impacts / Catches: -14 dB to -18 dB.
  - Background beds (rumble, bubbling): -28 dB to -32 dB.
  - Climax explosion: -8 dB (placed strictly in a spoken pause).
- **Triggering:** Remotion `<Audio />` components synchronized to the exact event frame numbers.

---

## 10. QA & 4K Render

1. **Contact Sheet Check:** Render stills at every key beat:
   `npx remotion still src/index.ts <CompName> out/sheet-<frame>.png`
2. **Pop Check:** Scan for unwanted frame jumps or misaligned swap centers.
3. **Production 4K Render:**
   ```bash
   npx remotion render src/index.ts Main out/video-4K.mp4 --scale=2 --gl=angle --image-format=png --crf=16 --pixel-format=yuv420p
   ```
4. **Verification:** Inspect final MP4 (2160x3840, 60fps, crisp outlines, audio in sync).


---

## 11. Visual Style & Palette Rules (Vibrant Danny Why Look)

- **Palette (Never Dark or Murky):**
  - Always default to **bright, saturated, cheerful cartoon colors**:
    - **Sky:** Screen-space vivid cyan/blue gradient (`#38BDF8` to `#BAE6FD` / `#E0F2FE`) with fluffy white outlined clouds.
    - **Ground / Hills:** Flat bright green rolling hills (`#4ADE80`, `#86EFAC`) with clean black ink horizon outlines (`#1E293B`, 8–10px stroke).
    - **Props / Badges:** Vibrant primaries (bright yellow `#FACC15`, vivid red `#EF4444`, electric blue `#3B82F6`).
  - **Characters:** Clean white minimalist silhouette with thick black outlines and subtle soft grey shading. High contrast against the background so everything pops.
- **Captions (Danny Why / Viral Shorts Style):**
  - **No dark background boxes or bottom bars.**
  - **Placement:** Centered or upper-center (`top: 320–360px`).
  - **Typography:** Ultra-bold uppercase sans-serif (70–76px `Montserrat`, `Arial Black`, or `Impact`).
  - **Styling:** Pure white text with a **heavy 12–14px dark ink stroke outline** (`-webkit-text-stroke: 14px #0F172A`), drop shadow (`drop-shadow(0 12px 18px rgba(0,0,0,0.45))`).
  - **Keywords:** Active impact words styled in **bright yellow (`#FACC15`)** with a subtle scale pop (`scale(1.08)`).
- **Animation & Pacing:**
  - Fast, punchy visual beat changes every 2–4 seconds.
  - Squash-and-swap pose transitions (anticipation squash -> swap -> overshoot spring).
  - Comic badges (e.g. `50x MASS!`, `20 MPH SPEED`) with rotation angles for extra punch.
  - Sound effects (whooshes, horns, squishes, pops) precisely synced to visual contact frames.
