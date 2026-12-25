---
name: universal-clipper
description: Automatically turns any YouTube video/livestream or local video file into 9:16 vertical Shorts with auto-captions, smart framing, and viral hook scoring.
---

# Universal Clipper: Autonomous Viral Shorts Engine

A commercial-grade automated video production pipeline that ingests long-form videos (YouTube URLs, livestreams, local podcasts/interviews/gameplay), detects high-retention viral moments, dynamically frames subjects for 9:16 vertical viewing, and renders word-accurate karaoke captions in high-definition 1080x1920 H.264.

---

## Architecture & Workflow

```
[ Long-Form Source ] (YouTube URL or Local Video)
         │
         ▼
  1. Ingest Engine (yt-dlp with Android/Web client bypass)
         │
         ▼
  2. Transcription Engine (faster-whisper base, word timestamps, En/Hi/Hinglish)
         │
         ▼
  3. Viral Hook Scorer (Opening curiosity heuristic, WPM pacing, keyword density)
         │
         ▼
  4. Smart Framing (MediaPipe/OpenCV face tracking -> Fallback: blurred background fill)
         │
         ▼
  5. Dynamic Karaoke Subtitles (.ass active-word pop in safe lower-middle zone)
         │
         ▼
  6. FFmpeg Hardware Render (1080x1920 H.264 / AAC -> ./final_clips/)
         │
         ▼
  7. Auto Cleanup (Purge ./temp_work/)
```

---

## 4-Step Pipeline Details

### Step 1: Ingest
- **Online Ingestion**: Downloads up to 1080p MP4 via `yt-dlp` using `--extractor-args "youtube:player_client=android,web"` to bypass YouTube 403 / bot detection blocks.
- **Local Ingestion**: Accepts `.mp4`, `.mkv`, `.mov`, `.webm` source files directly.
- **Output Target**: Temporarily stored in `./temp_work/`.

### Step 2: Transcribe
- **AI Model**: `faster-whisper` (`base` model by default, or scalable to `small` / `large-v3`).
- **Language Coverage**: Seamless auto-detection and transcription for **English**, **Hindi**, and **Hinglish** (mixed Hindi-English speech).
- **Word Timestamps**: Extracts exact start/end float millisecond timestamps for each spoken word, plus speech probability.
- **Viral Hook Scoring**:
  - Scores opening 4.5 seconds for hook words (*why, how, secret, never, kya, dekho, suno, etc.*).
  - Evaluates speech cadence for viral Shorts pacing (130-180 words/min).
  - Automatically identifies the most engaging 30-58 second narrative arcs.

### Step 3: Smart Framing & Karaoke Render
- **Subject Tracking & 9:16 Framing Modes**:
  - **Stacked Split-Screen (`--mode stacked`, default for gaming streams)**: Places streamer's webcam in the upper half and main gameplay in the lower half, preventing either from being cut off. Automatically clusters face positions to isolate persistent streamer cams from moving game characters.
  - **Face-Track (`--mode face-track`)**: Follows the primary speaker with dynamic 1.32x punch cuts.
  - **Blur-Fill (`--mode blur-fill`)**: Preserves original 16:9 gameplay in center with frosted bokeh background fill.
  - Applies rolling-window smoothing to prevent jittery camera movement.
  - **Smart Fallback**: If no human face/subject is detected (e.g. gameplay, screen sharing, wide shots), seamlessly applies a **1080x1920 center-crop with blurred background fill** (`boxblur=25:5`).
- **Dynamic Karaoke-Style Captions (`.ass`)**:
  - **Font**: Bold sans-serif (`Arial Bold` / `Impact`), size 66-72.
  - **Contrast**: Crisp white primary text with heavy 5px black outline and 2px shadow.
  - **Active-Word Pop**: The active word spoken at that exact millisecond dynamically highlights in vibrant **Yellow** (`&H0000FFFF&`) with a subtle 108% scale accent.
  - **Safe Zone**: Anchored at `Alignment=2` with `MarginV=340`, keeping text strictly above YouTube Shorts / TikTok UI elements (title, like, comment, and sound buttons).
  - **Chunking**: Punchy 3 to 4 words per screen for maximum reading retention.
- **FFmpeg Render**:
  - High-performance H.264 encode (`-c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p`).
  - High fidelity AAC audio (`-c:a aac -b:a 192k`).
  - Exports directly to `./final_clips/short_<name>_<timestamp>.mp4`.

### Step 4: Cleanup
- Intermediate audio tracks (`.wav`), subtitle files (`.ass`), and raw downloaded temp segments are wiped from `./temp_work/`.
- Finished production clips remain protected in `./final_clips/`.

---

## CLI Execution Guide

The pipeline is implemented in `clipper.py` inside the workspace:

### 1. Clip a Gaming Stream / Twitch VOD (Stacked Split-Screen Layout)
```bash
python clipper.py --input temp_work/stream.mp4 --mode stacked --max-clips 5 --crazy-zoom
```
*Automatically clusters the streamer's persistent webcam into the upper half (1080x960), centers the gameplay action into the downside half (1080x960), and burns karaoke captions onto the middle dividing line.*

### 2. Clip a YouTube Video / General Livestream
```bash
python clipper.py --url "https://www.youtube.com/watch?v=EXAMPLE_ID" --mode stacked --max-clips 1
```

### 3. Clip a Local Video File
```bash
python clipper.py --input "C:/path/to/podcast.mp4" --max-clips 2
```

### 3. Force Specific Framing Mode
- **Gaming Stream Stacked Split-Screen (Streamer Top, Game Bottom)**:
  ```bash
  python clipper.py --input "stream.mp4" --mode stacked
  ```
  *(Automatically detects streamer webcam overlay; if no webcam exists in a compilation segment, cleanly falls back to Blur-Fill so nothing is cut in half).*
- **Smart Face Track**:
  ```bash
  python clipper.py --input "interview.mp4" --mode face-track
  ```
- **Blurred Background Fill (Ideal for Gaming/Landscape)**:
  ```bash
  python clipper.py --input "gameplay.mp4" --mode blur-fill
  ```

### 4. Manual Timestamp Range Override
```bash
python clipper.py --input "stream.mp4" --start 120.5 --end 175.0
```

### 5. CLI Arguments Reference
| Argument | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `--url` | String | None | Online YouTube/livestream URL |
| `--input` | String | None | Local video file path |
| `--output-dir` | String | `./final_clips` | Target directory for final rendered Shorts |
| `--temp-dir` | String | `./temp_work` | Temporary work directory |
| `--model-size` | String | `base` | `faster-whisper` model (`tiny`, `base`, `small`, `medium`, `large-v3`) |
| `--mode` | String | `auto` | `auto` (detects face or falls back to blur-fill), `face-track`, or `blur-fill` |
| `--clip-duration` | Float | `45.0` | Target viral clip duration in seconds (20 - 60s) |
| `--max-clips` | Int | `1` | Number of top-ranked clips to generate |
| `--start` / `--end` | Float | None | Manual start/end timestamps (seconds) |
| `--keep-temp` | Flag | `False` | Retain temporary `.ass` and `.wav` files |

---

## Directory Conventions

- `./final_clips/`: Production-ready 1080x1920 MP4 files ready for publication.
- `./temp_work/`: Transient scratchpad (cleared on pipeline completion).
