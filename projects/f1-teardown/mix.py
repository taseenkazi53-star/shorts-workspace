"""
Formula 1 Teardown Audio Score & Sound Design
Synthesizes cinematic score, mechanical foley, pneumatic whooshes, telemetry chirps, and V6 turbo acoustics.
Outputs: films/f1-teardown/out/mix.wav and muxes with video.mp4 into f1_teardown_with_sound.mp4
"""
import os, sys, subprocess
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 35.0
N = int(DUR * SR)

def t_vec(dur):
    return np.arange(int(round(dur * SR))) / SR

def env_exp(dur, tau):
    return np.exp(-t_vec(dur) / tau)

def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)

def lp(x, f, o=2):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)

def hp(x, f, o=2):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)

def noise(dur, rng=None):
    if rng is None: rng = np.random.default_rng()
    return rng.standard_normal(int(round(dur * SR)))

def norm(x, peak=0.9):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x

def whoosh(dur=0.6, v=0.8, rng=None):
    n = noise(dur, rng)
    tt = t_vec(dur)
    out = np.zeros_like(n)
    block = 480
    for i in range(0, len(n), block):
        hi = min(len(n), i + block)
        f = 400 + 3200 * np.sin(np.pi * i / len(n))
        seg = bp(n[max(0, i - 1200):hi], max(100, f * 0.6), min(18000, f * 1.4))[-(hi - i):]
        out[i:hi] = seg
    window = np.sin(np.pi * tt / dur) ** 2
    return norm(out * window) * v

def carbon_clack(pitch=1.0, v=0.7, rng=None):
    d = 0.08
    tt = t_vec(d)
    tr = hp(noise(d, rng), 2400) * env_exp(d, 0.003)
    res = (0.6 * np.sin(2 * np.pi * 1400 * pitch * tt) * env_exp(d, 0.012) +
           0.4 * np.sin(2 * np.pi * 2800 * pitch * tt) * env_exp(d, 0.008) +
           0.5 * np.sin(2 * np.pi * 320 * pitch * tt) * env_exp(d, 0.025))
    return norm(tr * 0.7 + res) * v

def sub_impact(v=0.85):
    d = 0.8
    tt = t_vec(d)
    freq = 65.0 * np.exp(-tt * 4.0) + 35.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * env_exp(d, 0.22)
    thud = lp(noise(d), 200) * env_exp(d, 0.08) * 0.5
    return norm(sub + thud) * v

def telemetry_ping(freq=2400, dur=0.15, v=0.5):
    tt = t_vec(dur)
    tone = np.sin(2 * np.pi * freq * tt) * env_exp(dur, 0.03)
    harmonic = np.sin(2 * np.pi * (freq * 1.5) * tt) * env_exp(dur, 0.015) * 0.3
    return norm(tone + harmonic) * v

def synth_kick(v=0.7):
    d = 0.35
    tt = t_vec(d)
    freq = 140.0 * np.exp(-tt * 24.0) + 42.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    click = hp(noise(d), 3000) * env_exp(d, 0.002) * 0.4
    body = np.sin(phase) * env_exp(d, 0.09)
    return norm(body + click) * v

def hihat(open_hh=False, v=0.25, rng=None):
    d = 0.25 if open_hh else 0.05
    n = hp(noise(d, rng), 7000)
    env = env_exp(d, 0.06 if open_hh else 0.012)
    return norm(n * env) * v

def synth_bass(pitch_hz=55.0, dur=0.4, v=0.6):
    tt = t_vec(dur)
    saw = 2 * ((tt * pitch_hz) % 1) - 1
    sub = np.sin(2 * np.pi * pitch_hz * tt) * 0.7
    sound = lp(saw * 0.5 + sub, 450) * env_exp(dur, 0.2)
    return norm(sound) * v

# ----------------- BUILD STEREO AUDIO BUFFER -----------------
rng = np.random.default_rng(42)
mix_l = np.zeros(N, dtype=np.float32)
mix_r = np.zeros(N, dtype=np.float32)

def add_sound(snd, start_sec, pan=0.0):
    start_idx = int(start_sec * SR)
    if start_idx >= N: return
    length = min(len(snd), N - start_idx)
    left_gain = np.cos((pan + 1) * np.pi / 4)
    right_gain = np.sin((pan + 1) * np.pi / 4)
    mix_l[start_idx:start_idx + length] += snd[:length] * left_gain
    mix_r[start_idx:start_idx + length] += snd[:length] * right_gain

# 1. Continuous Ambient Bed (Wind Tunnel + 60Hz Electrical Hum)
ambient = lp(noise(DUR, rng), 250) * 0.08
tt_full = t_vec(DUR)
hum = np.sin(2 * np.pi * 55.0 * tt_full) * 0.04
inverter_whine = np.sin(2 * np.pi * 12500.0 * tt_full) * 0.012 * (1.0 + 0.3 * np.sin(2 * np.pi * 4.0 * tt_full))
add_sound(ambient + hum + inverter_whine, 0.0, pan=0.0)

# 2. V6 Turbo Spool (Inside Core: 12.0s - 22.0s)
turbo_dur = 10.0
tt_turbo = t_vec(turbo_dur)
turbo_freq = 2800.0 + 1600.0 * np.sin(np.pi * tt_turbo / turbo_dur)
turbo_phase = 2 * np.pi * np.cumsum(turbo_freq) / SR
turbo_sound = np.sin(turbo_phase) * np.sin(np.pi * tt_turbo / turbo_dur) ** 2 * 0.06
turbo_hiss = bp(noise(turbo_dur, rng), 3000, 6000) * np.sin(np.pi * tt_turbo / turbo_dur) * 0.04
add_sound(turbo_sound + turbo_hiss, 12.0, pan=0.1)

# 3. Foley Cues
# Explosion at t = 4.5s
add_sound(whoosh(0.8, v=0.9, rng=rng), 4.3, pan=-0.2)
add_sound(sub_impact(v=1.0), 4.7, pan=0.0)
for k in range(8):
    stagger = 4.5 + k * 0.14
    add_sound(carbon_clack(pitch=0.8 + k * 0.12, v=0.6, rng=rng), stagger, pan=0.6 * ((k % 2) * 2 - 1))

# Reassembly Lock at t = 23.0s - 27.5s
add_sound(whoosh(0.7, v=0.75, rng=rng), 22.8, pan=0.2)
for k in range(6):
    stagger = 24.0 + k * 0.35
    add_sound(carbon_clack(pitch=1.4 - k * 0.1, v=0.75, rng=rng), stagger, pan=0.5 * ((k % 2) * 2 - 1))
add_sound(sub_impact(v=1.1), 26.6, pan=0.0)
add_sound(carbon_clack(pitch=0.6, v=0.9, rng=rng), 26.65, pan=0.0)

# HUD Telemetry Pings
callout_times = [(6.0, 2200), (7.5, 2600), (9.5, 3100), (11.5, 2400), (13.5, 2800), (28.8, 3300)]
for t_ping, freq in callout_times:
    add_sound(telemetry_ping(freq=freq, dur=0.18, v=0.45), t_ping, pan=0.3)

# 4. Electronic Musical Rhythm (BPM = 124, 0.4839s per beat)
BPM = 124.0
BEAT = 60.0 / BPM
# Rhythmic section from 5.0s to 14.0s, and 23.5s to 33.0s
for t_sec in np.arange(0.0, DUR, BEAT):
    if (5.0 <= t_sec <= 14.0) or (24.0 <= t_sec <= 32.5):
        # Kick on beat 0 and 2
        beat_idx = int(round(t_sec / BEAT))
        if beat_idx % 2 == 0:
            add_sound(synth_kick(v=0.65), t_sec, pan=0.0)
        # Hi-hat on every half beat
        add_sound(hihat(open_hh=(beat_idx % 4 == 2), v=0.22, rng=rng), t_sec, pan=-0.25)
        add_sound(hihat(open_hh=False, v=0.16, rng=rng), t_sec + BEAT / 2, pan=0.25)
        # Bass arpeggio
        chord_freqs = [55.0, 65.4, 73.4, 82.4]  # D, F, G, A
        freq = chord_freqs[(beat_idx // 2) % len(chord_freqs)]
        add_sound(synth_bass(freq, dur=BEAT * 0.9, v=0.55), t_sec, pan=0.0)

# Master Normalization & Soft Limiter
stereo = np.vstack([mix_l, mix_r]).T
max_peak = np.abs(stereo).max()
if max_peak > 0:
    stereo = stereo * (0.88 / max_peak)

# Fade in and Fade out
fade_in = int(0.25 * SR)
fade_out = int(0.8 * SR)
stereo[:fade_in, :] *= np.linspace(0, 1, fade_in)[:, None]
stereo[-fade_out:, :] *= np.linspace(1, 0, fade_out)[:, None]

out_wav = os.path.abspath('films/f1-teardown/out/mix.wav')
os.makedirs(os.path.dirname(out_wav), exist_ok=True)
sf.write(out_wav, stereo, SR, subtype='PCM_16')
print(f"[OK] Mix exported: {out_wav} ({len(stereo)/SR:.2f}s)")

# Mux Audio and Video with FFmpeg
video_in = os.path.abspath('films/f1-teardown/out/video.mp4')
final_out = os.path.abspath('films/f1-teardown/out/f1_teardown_with_sound.mp4')

if os.path.exists(video_in):
    cmd = [
        'ffmpeg', '-y',
        '-i', video_in,
        '-i', out_wav,
        '-c:v', 'copy',
        '-c:a', 'aac',
        '-b:a', '320k',
        '-shortest',
        final_out
    ]
    subprocess.run(cmd, check=True)
    print(f"[SUCCESS] Final muxed film ready: {final_out}")
