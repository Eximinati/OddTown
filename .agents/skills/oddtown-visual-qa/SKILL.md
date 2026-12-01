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
2. Render preview contact sheets:
   - On host desktop (`WinSta0\Default`): `python make_video.py preview <clip>`
   - Inside isolated agent sandbox (`exebox`): use Cycles CPU (`compositor_device='CPU'`) to render 2-3 keyframes per segment and build a captioned contact sheet.
3. Visually inspect every sheet/frame for:
   - Camera inside furniture/walls or blocked faces.
   - Readable blackboard/sign text above head height.
   - Expressive facial swaps matching story beats (`face` actions explicitly keyed).
   - No clipping, floating objects, or unreadable captions.
4. Only after visual sign-off, run `python make_video.py final <clip>` on the host desktop.
