"""Vivid colour grade applied to rendered frames (post, no re-render needed).

    python bounce/tools/grade.py <src_dir> <dst_dir> [--preset vivid] [--jobs N]

Target look (user references 2026-11-18): saturated, contrasty, warm-lit Roblox renders - bright colour that
reads instantly on a phone, never flat or washed. Order of operations, in display (sRGB) space:
  1. local contrast ("clarity"): luminance detail against a wide blur, so shapes separate from the background
  2. S-curve contrast pivoting on mid grey, with a slightly deeper black point
  3. vibrance: muted colours get a big chroma boost, already-strong colours a small one (no clipping skin/red)
  4. warmth on everything that is not sky-blue (warm subjects against a cool sky = complementary contrast)
"""
import argparse
import glob
import os
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

PRESETS = {
    # v2 (user 2026-11-18: "slightly brighter, slightly less contrast and saturation, don't change it a lot")
    "vivid": dict(clarity=0.35, clarity_sigma=0.022, contrast=0.30, black=0.012, gamma=0.93, vibrance=0.55,
                  sat=1.05, warm=0.04, shadow_cool=0.0, green_damp=0.3, green_warm=0.10),
    # Phase 1B "cinematic": the per-beat lighting presets already carry mood (colour, contrast, bloom), so this grade is a
    # light finishing pass: a little local contrast, a gentle S-curve, vibrance that spares skin and wood, no warm push.
    "cinematic": dict(clarity=0.22, clarity_sigma=0.022, contrast=0.16, black=0.008, gamma=0.97, vibrance=0.28,
                      sat=1.0, warm=0.0, shadow_cool=0.0, green_damp=0.0, green_warm=0.0),
    "none_neutral": dict(clarity=0.0, clarity_sigma=0.022, contrast=0.0, black=0.0, gamma=1.0, vibrance=0.0,
                         sat=1.0, warm=0.0, shadow_cool=0.0, green_damp=0.0, green_warm=0.0),
    # evening: the vivid grade, then the blue sky is recoloured to a sunset and everything else gets warm light
    "sunset": dict(clarity=0.35, clarity_sigma=0.022, contrast=0.30, black=0.012, gamma=0.93, vibrance=0.55,
                   sat=1.05, warm=0.04, shadow_cool=0.0, green_damp=0.3, green_warm=0.10, sunset=True),
    "vivid_v1": dict(clarity=0.45, clarity_sigma=0.022, contrast=0.42, black=0.025, gamma=1.0, vibrance=0.75,
                     sat=1.12, warm=0.05, shadow_cool=0.0, green_damp=0.3, green_warm=0.10),
}


def grade(rgb, p):
    """rgb float32 HxWx3 in 0..1 (sRGB) -> graded."""
    x = rgb
    L = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    # 1. clarity
    sig = p["clarity_sigma"] * x.shape[1]
    blur = cv2.GaussianBlur(L, (0, 0), sig)
    Ln = np.clip(L + p["clarity"] * (L - blur) * (1 - np.abs(2 * L - 1)), 0, 1)
    x = x * ((Ln + 1e-4) / (L + 1e-4))[..., None]
    # 2. contrast S-curve + black point
    s = x * x * (3 - 2 * x)
    x = x + p["contrast"] * (s - x)
    x = (x - p["black"]) / (1 - p["black"])
    x = np.clip(x, 0, 1) ** p.get("gamma", 1.0)          # gamma < 1 lifts the mids (brighter, no clipping)
    # 3. vibrance + saturation
    L = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    mx, mn = x.max(2, keepdims=True), x.min(2, keepdims=True)
    sat = (mx - mn) / (mx + 1e-4)
    green = np.clip((x[..., 1:2] - np.maximum(x[..., 0:1], x[..., 2:3])) * 4, 0, 1)
    k = p["sat"] * (1 + p["vibrance"] * 4 * sat * (1 - sat)) - p["green_damp"] * green
    x = L + (x - L) * k
    x[..., 0:1] += p["green_warm"] * green * x[..., 1:2]          # grass toward yellow-green, like the refs
    # 4. warm the non-sky, cool the deep shadows a touch
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    sky = np.clip((b - np.maximum(r, g)) * 5, 0, 1)
    w = p["warm"] * (1 - sky) * np.clip(L[..., 0] * 2, 0, 1)
    x[..., 0] = r * (1 + w)
    x[..., 2] = b * (1 - w)
    sh = p["shadow_cool"] * np.clip(1 - L[..., 0] * 3, 0, 1)
    x[..., 2] += sh
    x = np.clip(x, 0, 1)
    return sunset_sky(x) if p.get("sunset") else x


def sunset_sky(x):
    """Recolour the sky (blue or pale cloud, joined to the top edge) as violet at the top, coral, then orange at the horizon;
    warm and slightly darken everything else; soft dark corners. Clouds keep their shape and become pink."""
    h, w, _ = x.shape
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    blue = ((b - r > 0.12) & (b > g)).astype(np.uint8)
    pale = ((x.min(2) > 0.78) & (b >= r - 0.03)).astype(np.uint8)
    cand = blue | pale
    m = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab = cv2.connectedComponents(m)
    top = list(set(np.unique(lab[0, :]).tolist()) - {0})
    sky = np.isin(lab, top).astype(np.float32) * cand.astype(np.float32)
    sky[int(h * 0.8):] = 0
    sky = cv2.GaussianBlur(sky, (0, 0), 1.5)[..., None]
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top_c, mid_c, low_c = (np.array(c, np.float32) for c in ((0.28, 0.18, 0.42), (0.95, 0.45, 0.45), (1.0, 0.72, 0.35)))
    grad = np.where(t < 0.5, top_c + (mid_c - top_c) * (t / 0.5), mid_c + (low_c - mid_c) * ((t - 0.5) / 0.5))
    lum = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    cloud = np.clip((lum - 0.8) * 5, 0, 1)
    skycol = np.clip(grad * (0.75 + 0.5 * cloud), 0, 1)
    warm = np.clip(x * np.array([1.12, 0.92, 0.78], np.float32) * 0.95, 0, 1)
    out = warm * (1 - sky) + skycol * sky
    vy, vx = np.linspace(-1, 1, h, dtype=np.float32)[:, None], np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    out = out * (1 - 0.28 * np.clip(vx ** 2 * 0.6 + vy ** 2 * 0.5, 0, 1))[..., None]
    return np.clip(out, 0, 1)


def _one(job):
    src, dst, preset = job
    im = cv2.imread(src, cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255
    out = grade(im, PRESETS[preset])
    cv2.imwrite(dst, (out[..., ::-1] * 255 + 0.5).astype(np.uint8))


def grade_files(pairs, preset="vivid", jobs=None):
    # threads, not processes: numpy/cv2 release the GIL, and this is safe to call from any script on Windows
    jobs = jobs or (2 if PRESETS[preset].get("sunset") else max(1, (os.cpu_count() or 2) - 1))     # sunset uses more memory per frame
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(_one, [(s, d, preset) for s, d in pairs]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--preset", default="vivid")
    ap.add_argument("--jobs", type=int, default=None)
    a = ap.parse_args()
    os.makedirs(a.dst, exist_ok=True)
    fs = sorted(glob.glob(os.path.join(a.src, "*.png")))
    grade_files([(f, os.path.join(a.dst, os.path.basename(f))) for f in fs], a.preset, a.jobs)
    print("graded", len(fs))
