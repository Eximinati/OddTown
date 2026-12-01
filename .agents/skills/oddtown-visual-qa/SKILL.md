---
name: oddtown-visual-qa
description: >-
  Perform visual quality inspection on contact sheets and keyframe renders, audit
  asset licenses in assets/manifest.json, and handle host EEVEE vs sandbox Cycles CPU
  rendering. Use before marking any video ready to publish.
---

# Oddtown Visual QA

## Steps
1. Verify `assets/manifest.json`: confirm every asset used in the clip has a cleared commercial license (`cleared-cc0`, `cleared-mit`, `cleared-original`, `cleared-ofl`, or `cleared-royalty-free-no-resale`).
2. Render preview contact sheets & host EEVEE runs:
   - On host desktop (`WinSta0\Default`): `scripts\host_render.bat <clip> preview` (and `scripts\host_eevee_benchmark.bat` for GPU verification).
   - Inside isolated agent sandbox (`exebox`): use Cycles CPU (`compositor_device='CPU'`) for keyframe visual inspection and comparison sheets.
3. Visually inspect every sheet/frame (never rely solely on `make_video.py check` returning `0 problem(s)`):
   - Character appeal, silhouette, layered clothing, hair fit, and readable 7-state expressions.
   - AgX lighting balance (no blown-out ceiling lights or muddy plastic skin).
   - Camera blocking, prop emphasis (insert shots for key reveals), and unobstructed captions.
4. Only after visual sign-off, run `python make_video.py final <clip>` on the host desktop.
