"""Finds the MAIN beats of a track (numpy + ffmpeg): the ones people feel as a hit, not every kick.

Tempo from the onset envelope, then a beat grid, then which beat of the bar carries the most weight (the downbeat).
Main beats are the downbeat and the half-bar beat where the hit is actually loud. Assumes 4/4, which phonk and most
beds are; a waltz would need a different bar length."""
import subprocess

import numpy as np

SR, HOP = 8000, 80                                               # 10 ms steps


def _load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def main_beats(x):
    """-> (bpm, drop time, [(t, weight 0..1)]) for mono samples at SR."""
    n = len(x) // HOP
    frames = x[:n * HOP].reshape(n, HOP)
    low = np.convolve(x, np.ones(32) / 32, "same")[:n * HOP].reshape(n, HOP)    # kicks and 808s
    energy = np.sqrt((low ** 2).mean(axis=1)) + 0.5 * np.sqrt((frames ** 2).mean(axis=1))   # plus claps and bells
    onset = np.maximum(np.diff(energy, prepend=energy[:1]), 0)
    if n < 400 or onset.max() <= 0:
        return 0.0, 0.0, []
    o = onset - onset.mean()
    lags = np.arange(30, 101)                                    # 200 .. 60 bpm
    score = np.array([np.dot(o[l:], o[:-l]) for l in lags]) * np.exp(-0.5 * (np.log2(lags / 50.0) / 0.9) ** 2)
    lag = float(lags[int(np.argmax(score))])                     # people settle near 120 bpm: prefer it on a tie
    half = int(round(lag / 2))                                   # slower than 80 bpm but the beat in between is there too:
    if lag >= 75 and np.dot(o[half:], o[:-half]) > 0.3 * np.dot(o[int(lag):], o[:-int(lag)]):     # that is the pulse felt
        lag = float(half)
    # refine the period on a fine grid so the beats do not drift over a minute
    fine = np.arange(lag - 0.9, lag + 0.91, 0.02)
    comb = []
    for p in fine:
        sums = [onset[np.round(np.arange(ph, n - 1, p)).astype(int)].mean() for ph in range(int(p))]
        comb.append((max(sums), float(p), int(np.argmax(sums))))
    _, period, phase = max(comb)
    grid = np.round(np.arange(phase, n - 1, period)).astype(int)
    hits = []
    for g in grid:                                               # snap each beat to the real onset near it
        a, b = max(g - 4, 0), min(g + 5, n)
        i = a + int(np.argmax(onset[a:b]))
        hits.append((i, float(onset[i])))
    bar = int(np.argmax([sum(s for _, s in hits[k::4]) for k in range(4)]))
    strong = [(i, s, 1.0 if (k - bar) % 4 == 0 else 0.7) for k, (i, s) in enumerate(hits) if (k - bar) % 2 == 0]
    floor = np.median([s for _, s, _ in strong])
    top = max(s for _, s, _ in strong)
    sec = np.array([np.sqrt(np.mean(x[i:i + SR] ** 2)) for i in range(0, len(x) - SR + 1, SR)])
    loud = np.flatnonzero(sec >= 0.85 * np.percentile(sec, 75))  # skip a quiet intro: the drop
    drop = float(loud[0]) if len(loud) else 0.0
    return 6000.0 / period, drop, [(i / 100.0, round(w * s / top, 3)) for i, s, w in strong if s >= floor]


def analyse(path):
    return main_beats(_load(path))
