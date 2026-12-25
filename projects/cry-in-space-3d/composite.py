"""
Caption overlay + final composite for Cry in Space short.
Reads word timing, draws captions onto rendered frames, composites with audio.
Run: python composite.py
"""
import json, os, math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

PROJ  = os.path.dirname(os.path.abspath(__file__))
W, H  = 1080, 1920
FPS   = 30

# ─── LOAD DATA ────────────────────────────────────────────────────────────────
with open(os.path.join(PROJ, 'data', 'lines.json')) as f:
    ld = json.load(f)
LINES = ld['lines']
DUR   = ld['duration']

with open(os.path.join(PROJ, 'data', 'words.json')) as f:
    WORDS = json.load(f)

with open(os.path.join(PROJ, 'script.json')) as f:
    SCRIPT = json.load(f)

# ─── PARSE CAPTION CHUNKS ────────────────────────────────────────────────────
def parse_caps(line_caps, line_idx):
    """Parse 'word *word | word *word' into timed caption groups."""
    chunks = [c.strip() for c in line_caps.split('|')]
    captions = []
    words_in_line = [w for w in WORDS if w['line'] == line_idx]
    wi = 0

    for chunk in chunks:
        cap_words = chunk.split()
        word_objs = []
        start_t = None
        end_t = None

        for cw in cap_words:
            is_hi = cw.startswith('*')
            clean = cw.lstrip('*')
            # Find matching word in timing
            while wi < len(words_in_line):
                wt = words_in_line[wi]
                wn = wt['w'].lower().strip(".,!?;:'\"")
                cn = clean.lower().strip(".,!?;:'\"")
                if wn.startswith(cn) or cn.startswith(wn):
                    if start_t is None:
                        start_t = wt['s']
                    end_t = wt['e']
                    word_objs.append({'txt': clean, 'hi': is_hi, 's': wt['s'], 'e': wt['e']})
                    wi += 1
                    break
                wi += 1

        if word_objs and start_t is not None:
            captions.append({
                'words': word_objs,
                'start': start_t,
                'end': end_t + 0.15,  # hold slightly after last word
                'text': ' '.join(w['txt'] for w in word_objs)
            })

    return captions

def build_all_captions():
    all_caps = []
    for i, line in enumerate(SCRIPT['lines']):
        caps = parse_caps(line['caps'], i)
        all_caps.extend(caps)
    return all_caps

# ─── DRAW CAPTION ─────────────────────────────────────────────────────────────
def draw_caption_on_frame(img, caption_group, t):
    """Draw a 1-3 word caption with one yellow highlight word."""
    draw = ImageDraw.Draw(img)

    # Try to load Inter font, fall back to default
    font_size = 92
    try:
        font_path = os.path.join(PROJ, 'fonts', 'Inter-Black.otf')
        if not os.path.exists(font_path):
            font_path = os.path.join(PROJ, 'fonts', 'Inter-ExtraBold.otf')
        font = ImageFont.truetype(font_path, font_size)
    except (OSError, IOError):
        font = ImageFont.load_default()
        font_size = 40

    y = 1480
    white = (255, 255, 255)
    yellow = (255, 212, 59)
    outline_color = (17, 17, 17)

    # Measure total width
    words = caption_group['words']
    space_w = font_size * 0.26
    word_widths = []
    for w in words:
        bbox = draw.textbbox((0, 0), w['txt'], font=font)
        word_widths.append(bbox[2] - bbox[0])
    total_w = sum(word_widths) + space_w * (len(words) - 1)

    x = (W - total_w) / 2

    for i, w in enumerate(words):
        color = yellow if w['hi'] else white
        # Draw outline
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                if dx*dx + dy*dy <= 20:
                    draw.text((x + dx, y + dy), w['txt'], font=font, fill=outline_color)
        # Draw text
        draw.text((x, y), w['txt'], font=font, fill=color)
        x += word_widths[i] + space_w

# ─── COMPOSITE ────────────────────────────────────────────────────────────────
def composite():
    frames_dir = os.path.join(PROJ, 'renders', 'frames')
    caption_dir = os.path.join(PROJ, 'renders', 'caption_frames')
    os.makedirs(caption_dir, exist_ok=True)

    all_caps = build_all_captions()
    total_frames = int(math.ceil(DUR * FPS)) + 1

    print(f'Overlaying captions on {total_frames} frames...')

    for f in range(1, total_frames + 1):
        t = (f - 1) / FPS
        frame_path = os.path.join(frames_dir, f'{f:04d}.png')

        if not os.path.exists(frame_path):
            # Create black frame if render frame missing
            img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        else:
            img = Image.open(frame_path).convert('RGBA')

        # Find active caption at time t
        for cap in all_caps:
            if cap['start'] <= t <= cap['end']:
                draw_caption_on_frame(img, cap, t)
                break

        # Fade in/out
        if t < 0.25:
            overlay = Image.new('RGBA', (W, H), (0, 0, 0, int(255 * (1 - t / 0.25))))
            img = Image.alpha_composite(img, overlay)
        if t > DUR - 0.4:
            fade = (t - (DUR - 0.4)) / 0.4
            overlay = Image.new('RGBA', (W, H), (0, 0, 0, int(255 * fade)))
            img = Image.alpha_composite(img, overlay)

        out_path = os.path.join(caption_dir, f'{f:04d}.png')
        img.save(out_path)

        if f % 30 == 0:
            print(f'  Frame {f}/{total_frames} ({t:.1f}s)')

    print('Caption overlay complete.')

    # FFmpeg: combine captioned frames + audio → MP4
    audio_path = os.path.join(PROJ, 'data', 'narration.wav')
    out_mp4 = os.path.join(PROJ, 'renders', 'cry-in-space.mp4')

    cmd = [
        'ffmpeg', '-y',
        '-framerate', str(FPS),
        '-i', os.path.join(caption_dir, '%04d.png'),
        '-i', audio_path,
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-crf', '18', '-preset', 'medium',
        '-c:a', 'aac', '-b:a', '192k',
        '-shortest',
        '-movflags', '+faststart',
        out_mp4
    ]
    print(f'\nRunning ffmpeg...')
    subprocess.run(cmd, check=True)
    print(f'\n✅ Final video: {out_mp4}')

if __name__ == '__main__':
    # Copy fonts from an existing project if available
    fonts_dir = os.path.join(PROJ, 'fonts')
    if not os.path.exists(fonts_dir):
        os.makedirs(fonts_dir, exist_ok=True)
        # Try to copy from an existing project
        for src in [
            os.path.expanduser(r'~\.gemini\antigravity\scratch\helium-inhalation-3d\fonts'),
            os.path.expanduser(r'~\.gemini\config\skills\faceless-shorts\styles\deep-dive\example\fonts'),
        ]:
            if os.path.exists(src):
                import shutil
                for fn in os.listdir(src):
                    shutil.copy2(os.path.join(src, fn), os.path.join(fonts_dir, fn))
                print(f'Copied fonts from {src}')
                break

    composite()
