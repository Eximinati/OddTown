"""Matched-frame colour grade comparison: columns = grade presets, rows = frames, with measured clipping/saturation.

    python tools/grade_compare.py out.jpg frame1.png frame2.png ... [--presets none_neutral,vivid,cinematic]
Writes the sheet and out.json (per frame x preset: mean luma, mean saturation, % highlights >= 250, % shadows <= 5).
Numbers support the eye; they do not replace looking at skin tones and the magic accent colours.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bounce", "tools"))
import grade  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("frames", nargs="+")
ap.add_argument("--presets", default="none_neutral,vivid,cinematic")
a = ap.parse_args()
presets = a.presets.split(",")
rows, stats = [], {}
for f in a.frames:
    im = cv2.imread(f, cv2.IMREAD_COLOR)
    rgb = im[..., ::-1].astype(np.float32) / 255
    tiles = []
    for p in presets:
        g = grade.grade(rgb, grade.PRESETS[p])
        u8 = (g * 255 + 0.5).astype(np.uint8)
        hsv = cv2.cvtColor(u8[..., ::-1], cv2.COLOR_BGR2HSV)
        luma = u8 @ np.array([0.2126, 0.7152, 0.0722])
        stats.setdefault(os.path.basename(f), {})[p] = dict(
            luma=round(float(luma.mean()), 1), sat=round(float(hsv[..., 1].mean()), 1),
            highlights_pct=round(float((u8.max(2) >= 250).mean() * 100), 2), shadows_pct=round(float((u8.max(2) <= 5).mean() * 100), 2))
        t = u8[..., ::-1].copy()
        cv2.putText(t, p, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(t, p, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
        tiles.append(t)
    rows.append(np.hstack(tiles))
cv2.imwrite(a.out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
json.dump(stats, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
print("wrote", a.out)
