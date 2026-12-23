"""Analyse a track into a beat grid and band envelopes for the web visualisation. No audio is written out.

Run:  uv run --with librosa --with numpy python tools/track_envelope.py AUDIO OUT.json [--title T] [--video YOUTUBE_ID]
Output: {fps, duration, bpm, beats[], bass[], mid[], high[]} with envelopes 0..1 at `fps` frames per second.
Bands: bass 30-120 Hz (the subs), mid 200-2000 Hz, high 5-16 kHz (the treble speakers).
"""
import json, sys
import numpy as np
import librosa

args = sys.argv[1:]
src, out = args[0], args[1]
opt = lambda k: args[args.index(k) + 1] if k in args else None
FPS = 30
y, sr = librosa.load(src, sr=22050, mono=True)
hop = sr // FPS
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)

def band(lo, hi):
    e = S[(freqs >= lo) & (freqs < hi)].mean(axis=0)
    e = np.log1p(e * 50)
    lo_q, hi_q = np.percentile(e, 5), np.percentile(e, 99)
    e = np.clip((e - lo_q) / (hi_q - lo_q + 1e-9), 0, 1)
    return [round(float(v), 3) for v in e]

tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop)
beats = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
res = dict(fps=FPS, duration=round(len(y) / sr, 3), bpm=round(float(np.atleast_1d(tempo)[0]), 2),
           beats=[round(float(b), 3) for b in beats],
           bass=band(30, 120), mid=band(200, 2000), high=band(5000, 11000))
if opt("--title"): res["title"] = opt("--title")
if opt("--video"): res["video"] = opt("--video")
json.dump(res, open(out, "w"), separators=(",", ":"))
print("bpm", res["bpm"], "beats", len(beats), "duration", res["duration"], "frames", len(res["bass"]))
