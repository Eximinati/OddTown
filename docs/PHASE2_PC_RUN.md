# Phase 2 benchmark run on the owner's Windows PC

For the AI (Claude Code) or the person running Phase 2's measured comparison on the owner's PC. Follow the steps in order and
stop at any failure. Report what failed; don't work around it.

**Budget (owner-approved, nothing beyond it):** one Blender GLB export session (Kai, Nora, classroom, pizza box) with no frames.
One 114-frame 540x960 24 fps preview of `blackboard_1b` segment 0 with each renderer, at most 30 minutes per renderer, and only
one rendering job at a time. Stop on a driver reset, a freeze, a render failure or free RAM below 1.5 GB. Never start
another full render or any 1080p render. No global installs, no system settings, no paid services.

Everything happens in a **separate git worktree**, so the existing checkout and its uncommitted work
(`assets/style02/cast/grandpa.json`, `blender/style02_wardrobe.py`, `bounce/clips/kick_grandpa/*`, `bounce/render/...`) stays
untouched. In that checkout the remote for this repository is **`eximinati`** (`github.com/eximinati/oddtown`). `origin`
points elsewhere, so never fetch the branch from `origin`.

The commit to run is named in the Phase 2 pull request and the task report as `PHASE2_COMMIT`.

## 1. Get the exact Phase 2 code (PowerShell, in the existing checkout)

```powershell
cd D:\3d_animation_videoo\oddtown-studio
git status --short                       # note the uncommitted files; nothing below changes them
git fetch eximinati phase2-threejs-renderer
git rev-parse eximinati/phase2-threejs-renderer          # must print PHASE2_COMMIT exactly; stop if not
git worktree add ..\oddtown-phase2 eximinati/phase2-threejs-renderer
cd ..\oddtown-phase2
git rev-parse HEAD                                        # must print PHASE2_COMMIT exactly
Copy-Item ..\oddtown-studio\settings.json .\settings.json   # this machine's Blender path and gentle-GPU settings (not committed)
```

If the existing checkout has no `eximinati` remote:
`git remote add eximinati https://github.com/Eximinati/OddTown.git`. Adding a remote changes no files.

## 2. Tools (isolated; check what is already there first)

```powershell
python --version                       # 3.10+; the same Python the studio already uses
python -c "import PIL, cv2, numpy; print('ok')"      # if this fails: python -m pip install -r requirements.lock (user site, as setup_check does)
python -c "import settings; print(settings.blender_exe())"   # must be Blender 3.6.x (settings.json blender_version)
node --version                         # v20 or newer is fine
```

**Node missing or older than 20:** use a portable Node instead of installing it. Download the official Windows zip of Node 22 LTS
from nodejs.org (`node-v22.*-win-x64.zip`), check its SHA256 against nodejs.org's `SHASUMS256.txt`, and unzip it to
`renderers\threejs\.node\`. Then, in this PowerShell window only:
`$env:Path = "$PWD\renderers\threejs\.node\node-v22.<x>-win-x64;$env:Path"` and `$env:ODDTOWN_NODE = (Get-Command node).Source`.

**Browser:** Microsoft Edge, which every Windows 10/11 PC has, is reused. Nothing is downloaded.

## 3. The measured steps (all from `..\oddtown-phase2`)

```powershell
python tools\phase2_benchmark.py machine      # hardware, OS, GPU, Blender and Node versions -> out\phase2\machine.json
python tools\phase2_benchmark.py bake         # composes the face pictures; must say "identical to the golden Bake v2"
python tools\phase2_benchmark.py install      # npm ci in renderers\threejs (pinned three 0.187.0, playwright-core 1.66.1), timed
python tools\phase2_benchmark.py export       # THE one Blender export session (no frames), timed
python tools\phase2_benchmark.py render blender --frames 1-3
```

**Stop and look** at `out\phase2\blender\frames\0001.png` to `0003.png`. Kai and Nora must be in the classroom, framed as in
earlier Blender previews, with no black or garbled frames. If anything looks wrong, stop and report it. Then:

```powershell
python tools\phase2_benchmark.py render blender --frames 4-114
python tools\phase2_benchmark.py render threejs --frames 1-3
```

**Stop and look** at `out\phase2\threejs\frames\0001.png` to `0003.png`. Check characters, faces, the classroom, the camera
framing and that there are no blank frames. The chalk word, the held chalk and the three effects are expected to be missing
(listed in the run's report). If the Three.js frames are wrong in a way the list doesn't explain (wrong camera, missing
characters or faces, a black room), stop and report it with the three PNGs. Don't change the code to get through the run.
Then:

```powershell
python tools\phase2_benchmark.py render threejs --frames 4-114
python tools\phase2_benchmark.py compare      # side-by-side PNGs at frames 1/40/80/114, both MP4 previews, results.json
```

Every `render` step stops by itself at 30 minutes per renderer (both of its runs together), on free RAM below 1.5 GB, on a
lost WebGL context, a blank frame or any page error. It refuses to draw a frame twice. If the screen freezes or the display
driver resets, close the job, write down what happened and stop. A second attempt needs the owner's yes.

## 4. What to send back

`out\phase2\results.json`, `machine.json`, `export.json`, `install.json`, `render_blender.json`, `render_threejs.json`,
`out\phase2\compare\frame_*.png`, `out\phase2\phase2_blender_preview.mp4`, `out\phase2\phase2_threejs_preview.mp4`,
`out\phase2\threejs\threejs\capture_report.json` (if present) and `out\phase2\blender\log_*.txt`. Nothing in `out\` is committed.

## 5. Clean up (optional, only on the owner's word)

`git worktree remove ..\oddtown-phase2` deletes the separate folder, including its `node_modules` and `out\`. The original
checkout is untouched either way.

## 6. Three.js rerun after the capture fix (2026-12-20)

The first Three.js attempt stopped before frame 1 on the browser's automatic `favicon.ico` request. No frame was drawn, so frames
1-3 are still within the budget. The later commit (named in PR #4 and the report as `PHASE2_FIX_COMMIT`) only changes the capture
and the player page. The GLB cache keys, the export, `node_modules` and the Blender frames all stay valid, so **don't rerun
`machine`, `bake`, `install`, `export` or any Blender step.**

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git status --short                                        # out\ and settings.json are untracked; nothing else should show
git fetch eximinati phase2-threejs-renderer
git rev-parse eximinati/phase2-threejs-renderer           # must print PHASE2_FIX_COMMIT exactly; stop if not
git checkout --detach PHASE2_FIX_COMMIT
git rev-parse HEAD                                        # must print PHASE2_FIX_COMMIT
python tools\phase2_benchmark.py render threejs --frames 1-3
```

Look at `out\phase2\threejs\frames\0001.png` to `0003.png` as in step 3. If they are good:

```powershell
python tools\phase2_benchmark.py render threejs --frames 4-114
python tools\phase2_benchmark.py compare
```

The failed first attempt stays recorded in `render_threejs.json` and counts toward the 30 minutes. If the capture stops again,
it now prints up to five errors, each with its address. Send `out\phase2\threejs\capture_1-3.json` and stop.

## 7. Three.js rerun after the lighting fixes (`fix1`, authorized 2026-12-20)

This run is for the two frame-80 defects. The black metal comes from an ambient light that doesn't light metal, now replaced by a
world environment map. The jagged floor shadows come from one shadow box over the whole room, now fitted to each shot and
snapped to texels. The commit (`PHASE2_FIX1_COMMIT` in the report and PR #4) changes the player and the scene data only, so
**don't rerun `machine`, `bake`, `install`, `export` or any Blender step**. It also reuses the existing GLBs and the 114 Blender
frames. The new frames go in their own folder, `out\phase2\threejs_fix1\`. The first Three.js run stays as it was for comparison.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git status --short                                        # only untracked out\ and settings.json
git fetch eximinati phase2-threejs-renderer
git rev-parse eximinati/phase2-threejs-renderer           # must print PHASE2_FIX1_COMMIT; stop if not
git checkout --detach PHASE2_FIX1_COMMIT
git rev-parse HEAD                                        # must print PHASE2_FIX1_COMMIT
python tools\phase2_benchmark.py render threejs --run fix1 --frames 1-3
```

Look at `out\phase2\threejs_fix1\frames\0001.png` to `0003.png`. If they are good:

```powershell
python tools\phase2_benchmark.py render threejs --run fix1 --frames 4-114
python tools\phase2_benchmark.py compare --threejs-run fix1
```

Send back `out\phase2\results_fix1.json`, `render_threejs_fix1.json`, `compare_fix1\frame_*.png` and
`phase2_threejs_fix1_preview.mp4`. Say whether the left-edge rectangle in frame 80 is gone and whether the floor shadows are
smooth, and compare `results_fix1.json` with `results.json` (lower difference and higher edge overlap are better). The same
budget and stops apply: 30 minutes, one job at a time, free RAM above 1.5 GB, and no 1080p.

## 8. Three.js rerun `fix2`: shadow coverage, soft shadows, measured brightness (authorized 2026-12-20)

Fix1 removed the black metal. Its floor shadows stayed hard and stepped, and ragged at the bottom right, and the frames got
brighter than Blender's. The commit `PHASE2_FIX2_COMMIT` (in the report and PR #4):
- sizes the sun's shadow box to the camera's whole view, so the floor near the camera is inside it. Fix1 centred the box on the
  subject, so the foreground fell outside it, which is the ragged edge.
- softens shadows with variance shadow maps, blurred by a radius taken from Blender's sun angle.
- adds a per-frame brightness check (`compare` prints the Blender/three.js ratio for all 114 frames) and a `calibrate` step that
  measures one exposure scale for this lighting preset from frames both renderers already drew. Calibration draws nothing.

Don't rerun `machine`, `bake`, `install`, `export` or any Blender step.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase2-threejs-renderer
git rev-parse eximinati/phase2-threejs-renderer           # must print PHASE2_FIX2_COMMIT; stop if not
git checkout --detach PHASE2_FIX2_COMMIT
git rev-parse HEAD                                        # must print PHASE2_FIX2_COMMIT
python tools\phase2_benchmark.py compare --threejs-run fix1   # records the fix1 brightness ratios (no rendering)
python tools\phase2_benchmark.py calibrate --threejs-run fix1 # writes renderers\threejs\calibration\bright_everyday.json
python tools\phase2_benchmark.py render threejs --run fix2 --frames 1-3
```

Look at `out\phase2\threejs_fix2\frames\0001.png` to `0003.png`. If they are good:

```powershell
python tools\phase2_benchmark.py render threejs --run fix2 --frames 4-114
python tools\phase2_benchmark.py compare --threejs-run fix2
```

`calibrate` stops if the measured scale is outside 0.5-2.0, which would be a lighting bug, not a calibration. Send back
`renderers\threejs\calibration\bright_everyday.json` (the file to commit), `out\phase2\calibration_threejs_fix1.json`,
`results_fix1.json`, `results_fix2.json`, `render_threejs_fix2.json` and `compare_fix2\frame_*.png`. Each frame's record in
`render_threejs_fix2.json` has a `shadow` entry with the box half-size and blur radius actually used. Report whether the
floor shadows are smooth and cover the foreground, and give the brightness median ratio before (fix1) and after (fix2), where
1.0 means equal. Budget and stops are unchanged.

## 9. Three.js rerun `fix3`: pizza-box flash and ring, brightness without effect frames (authorized 2026-12-20)

Fix2's floor shadows were smooth and reached the foreground. Three.js came out about 9% darker than Blender (median ratio
1.100), because the exposure was measured on fix1's lighting and over every frame, and frames 74-90 were up to 2.6x darker
because the pizza box's light flash was not drawn. The commit `PHASE2_FIX3_COMMIT` (in the report and PR #4):
- draws the `light_pulse` as a real point light and the `shockwave` as a glowing floor ring, with the power, size and glow
  of every frame computed in Python with the curves of `bounce/render/fx.py`;
- has `calibrate` and `compare` leave out frames with any picture effect on screen (`threejs_scene.effect_frames`), so an
  effect's light never moves the room's exposure, and report those frames separately;
- keeps each frame's shadow box and blur radius in `render_threejs_<run>.json` (fix2's record dropped them);
- tracks `renderers/threejs/calibration/bright_everyday.json` in git (0.7037, from fix2's all-frame median); step 2 below
  measures it again without the effect frames and replaces it.

Don't rerun `machine`, `bake`, `install`, `export` or any Blender step.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase2-threejs-renderer
git rev-parse eximinati/phase2-threejs-renderer           # must print PHASE2_FIX3_COMMIT; stop if not
# the untracked file from fix2's calibrate is now tracked: keep a copy, then let git check the commit out
Move-Item renderers\threejs\calibration\bright_everyday.json out\phase2\bright_everyday_from_fix1.json
git checkout --detach PHASE2_FIX3_COMMIT
git rev-parse HEAD                                        # must print PHASE2_FIX3_COMMIT
python tools\phase2_benchmark.py calibrate --threejs-run fix2 # step 2: re-measures from fix2's frames, effect frames left out
python tools\phase2_benchmark.py render threejs --run fix3 --frames 1-3
```

Look at `out\phase2\threejs_fix3\frames\0001.png` to `0003.png`. If they are good:

```powershell
python tools\phase2_benchmark.py render threejs --run fix3 --frames 4-114
python tools\phase2_benchmark.py compare --threejs-run fix3
```

Look at frames 74 to 90: a warm flash should light the box and the wall behind it, and a pale ring should spread over the
floor under the box and fade. `compare` prints three brightness lines: all frames, no effect on screen (should be close to
1.0) and effect on screen. Send back `renderers\threejs\calibration\bright_everyday.json` (the file to commit),
`out\phase2\calibration_threejs_fix2.json`, `results_fix3.json`, `render_threejs_fix3.json` (each frame now has a `shadow`
entry) and `compare_fix3\frame_*.png`, plus frame 80 from both renderers. Budget and stops are unchanged.

## 10. Phase 2 closeout check: which exports are current (read only, no render, no export)

The closeout commit `PHASE2_CLOSEOUT_COMMIT` (in the report and PR #4) stops the renderer from choosing a GLB export by file
date: `bounce/core/glb_select.py` picks the export by asset id, current source files, exporter version and the bake's lighting
preset. `glb_assets.py` and `export_glb.py` are unchanged, so the exports made at `ead7158` should all still be current. This
section only reads; it draws nothing and exports nothing. If any export is listed stale, stop and send the output back:
re-exporting needs the owner's budget.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase2-threejs-renderer
git checkout --detach PHASE2_CLOSEOUT_COMMIT
git rev-parse HEAD                                        # must print PHASE2_CLOSEOUT_COMMIT
python bounce\core\glb_select.py                          # every export: current or stale, with reasons
python bounce\core\threejs_scene.py out\phase2\bake.v2.json out\phase2\closeout_scene.json --allow-missing
```

Expected: `4 export(s), 0 stale` (Kai, Nora, the classroom for `bright_everyday`, the pizza box), and the scene line
`three.js scene: 114 frames, ...`. Send back both outputs. Nothing else to run.
