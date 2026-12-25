# CLAUDE.md — Automated Video Shorts & Engineering Workspace

## What I Am Building
This repository contains my custom **AI video-generation skills** and **3D/2D YouTube Shorts projects** (vertical `1080x1920`, 60fps, narrated with free local TTS + word-synced captions, built in code with Python, Three.js, Remotion, Blender, and FFmpeg).

When I share this repo with you, read this file first so you immediately understand my pipeline, style preferences, and tools.

---

## Repository Layout

### 1. `skills/` — My Custom Workflows
Each folder contains a `SKILL.md` (and supporting `scripts/`, `styles/`, `references/`):
- **`faceless-shorts`**: Narrated faceless vertical Shorts ($0 local AI voice + word-synced captions) across 6 styles:
  - *Deep Dive 3D* (Zack D. Films-style 3D "what happens if" body/science explainers)
  - *Night File 3D* (unsolved mysteries / true crime)
  - *Inside Out* (flat 2D x-ray explainers)
  - *Stick Story* (stick-figure survival explainers)
  - *Paper Atlas* (cut-paper history with maps)
  - *Tall Tale 3D* (funny true stories with 2D cartoon characters in a 3D world)
- **`style-short`**: Recreate any creator's Short style from 3 reference videos + an original story, built in Three.js + Remotion, then iteratively improved in render → measure → compare → fix rounds.
- **`reverse-video`**: Reverse-engineer any YouTube/Instagram/TikTok/X video (or local file) into a teardown, machine-readable style spec, and recreation plan (cuts, WPM, caption timing, palette, audio/SFX).
- **`cutout-cartoon-shorts`**: Vibrant 2D vertical cartoon Shorts (Danny Why / Oddsoneout cut-out style).
- **`universal-clipper`**: Turn long videos/livestreams into 9:16 vertical Shorts with auto-captions, smart framing, and viral hook scoring.
- **`gravitas` (+ `gravitas-highstakes`, `gravitas-perf`, `gravitas-python`, `gravitas-security`, `gravitas-typescript`)**: Strict engineering reliability workflow (scoped recon, adaptive planning, evidence-backed verification).

### 2. `projects/` — Active & Reference Projects
- **`projects/cry-in-space-3d/`**: 3D Short project (`script.json`, `composite.py`, `blender/`, `data/`, `fonts/`). Heavy `renders/` excluded from Git.
- **`projects/lightning-strike-3d/`**: Three.js / web-rendered 3D Short (`index.html`, `sheet.html`, `script.json`, `src/`, `tools/`, `data/`, `fonts/`). Heavy `renders/` excluded from Git.
- **`projects/f1-teardown/`**: Film project from `lemo-opuscar` (`TREATMENT.md`, `index.html`, `mix.py`, `stills/`). Heavy `out/` `.mp4` files excluded from Git.
- **`projects/lemo-opuscar-docs/`**: Style & direction docs (`MY-STYLES.md`, `DIRECTOR.md`, `TECHNIQUE.md`, `CLAUDE.md`) from `lemomo-ai/lemo-opuscar`.

---

## How to Help Me
1. **Follow the relevant `SKILL.md`** in `skills/<skill-name>/SKILL.md` whenever I ask for a Short, a style teardown, or a code change.
2. **Keep everything local & free ($0)**: Prefer local TTS, FFmpeg, Python, Three.js/Remotion, and Blender—never suggest paid video/voice APIs unless I ask.
3. **Iterate visually**: When building Shorts, focus on tight pacing, strong hooks, bold word-synced captions, and clean 9:16 framing (`1080x1920`).
4. **Heavy media & `.venv` are gitignored**: Never commit `.mp4`, `renders/`, `out/`, `.venv/`, or `node_modules/`.
