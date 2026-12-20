# Phase 3A run on the owner's PC

For the separate Claude Code session on the owner's Windows PC (i7-4790, Intel HD 4600, 16 GB, Blender 3.6.23, Node 24,
Edge), in `D:\3d_animation_videoo\oddtown-phase2`, which pulls from the remote `eximinati`. Run one numbered section at a
time and send back what each one asks for. Sections 3 onward render or export: run them only once the owner has approved
the budget in section 2 (the coordinator says which sections are approved). One job at a time; stop on any error.

Code commit for every section: `PHASE3A_CODE_COMMIT` = `f6b60aee88ec7941771195108d90111bf6669d50` or a later commit of
`phase3a-production-readiness` named by the coordinator.

## 1. Get the code and check it (no render, no export)

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase3a-production-readiness
git checkout --detach f6b60aee88ec7941771195108d90111bf6669d50
git rev-parse HEAD                                         # must print f6b60aee88ec7941771195108d90111bf6669d50
python -m unittest discover tests                          # expect OK; 0-4 skipped depending on the machine
python bounce\core\glb_select.py                           # expect every export "stale": glb_assets.py changed in Phase 3A
python tools\phase3a_benchmark.py budget
```

Send back: the test summary line, the `glb_select` output, the budget text.

## 2. Budget (the owner decides; nothing here runs)

`python tools\phase3a_benchmark.py budget` prints it. In short: one Blender export session (about 1 minute, no frames),
three.js runs of the 114-frame baseline (`balanced` and `high`, under a minute each, stop at 10 minutes), frames 1-3 with
bloom off and with depth of field off (to price each effect alone), the romance scene in three.js (`high`, about a
minute) and its Blender reference (about 12 minutes, stop at 30). About 16 minutes in all. Nothing else renders.

## 3. Export (approved budget only): one Blender session, no frames

```powershell
python tools\phase3a_benchmark.py export
python bounce\core\glb_select.py                           # expect 7 new exports current; the 4 Phase 2 exports stay listed as stale (kept, not deleted)
```

Kai, Nora, the pizza box and the classroom four times (`bright_everyday`, `emotional_closeup`, `warm_afternoon`,
`night_interior`). Send back `out\phase3a\export.json` and the `glb_select` output.

## 4. Baseline regression, `balanced` (approved budget only)

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --frames 1-3
```

Look at `out\phase2\threejs_balanced\frames\0001.png` to `0003.png`: the classroom with Kai and Nora, a soft halo only on
the brightest pixels (windows, chalk), colours close to Blender's `out\phase2\blender\frames`. Frames 10-37: the board glows
gold behind PIZZA with a thin bright frame and sparks. Stop if anything is black, blank, blown out or missing. If good:

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --frames 4-114
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run balanced
python tools\phase3a_benchmark.py calibrate --scene baseline --threejs-run balanced
```

`calibrate` stores the `post` picture path's exposure scale in `renderers\threejs\calibration\bright_everyday.json` and
keeps the Phase 2 (`plain`) scale. Send back that file, `out\phase2\results.json`, `render_threejs_balanced.json`,
`compare_balanced\frame_*.png`, and frames 20, 40 and 80 of `threejs_balanced`.

## 5. Baseline, `high` and each effect alone (approved budget only)

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality high --frames 1-3
```

Look at frames 1-3: the background behind the characters is softly blurred, the faces sharp. If good:

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality high --frames 4-114
python tools\phase3a_benchmark.py render threejs --scene baseline --quality high --effects bloom=off --frames 1-3
python tools\phase3a_benchmark.py render threejs --scene baseline --quality high --effects dof=off --frames 1-3
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run high
```

Send back `render_threejs_high.json`, `render_threejs_high_bloomoff.json`, `render_threejs_high_dofoff.json` (each run has
`gpu_use`, `page_heap_peak_mb`, `combined_mem_drop_mb`, per-frame times) and `compare_high\frame_*.png`.

## 6. Romance scene (only after the owner names two characters they confirm are adults)

The owner's words name the two characters. Then, with those ids:

```powershell
python tools\phase3a_benchmark.py prepare --cast lead_a=s02:<id>,lead_b=s02:<id> --adults-confirmed
python tools\phase3a_benchmark.py export --romance-cast
python tools\phase3a_benchmark.py bake
python tools\phase3a_benchmark.py render threejs --scene romance --quality high --frames 1-3
```

Look at frames 1-3 (warm two-shot). If good, render the rest (`--frames 4-<last>`, the bake prints the frame count), then
the Blender reference, 1-3 first, and compare:

```powershell
python tools\phase3a_benchmark.py render blender --scene romance --frames 1-3
python tools\phase3a_benchmark.py render blender --scene romance --frames 4-<last>
python tools\phase3a_benchmark.py compare --scene romance --threejs-run high
python tools\phase3a_benchmark.py calibrate --scene romance --threejs-run high
```

Send back everything under `out\phase3a\romance\` except the frames, plus `compare_high\frame_*.png` and
`renderers\threejs\calibration\emotional_closeup.json`.

## 7. Clean up (optional, only on the owner's word)

`out\` and `renderers\threejs\assets\cache\` are not committed and can be deleted to free space.

## 8. Rerun of sections 4 and 5 after the post-processing fix (2026-12-20)

The first run of section 4 stopped before frame 1 with "Cannot read properties of undefined (reading 'renderTarget')": the
`balanced` and `high` profiles could not start their post effects. Commit `64d1af55ad0b14e728c86d7841d4fba2359d626a` fixes
it, and CI now draws three frames of a test scene with every profile in a real headless browser. Sections 1 to 3 do not
need to run again: the export from the first run is still current (the fix changed no asset source).

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase3a-production-readiness
git checkout --detach 64d1af55ad0b14e728c86d7841d4fba2359d626a
git rev-parse HEAD                                         # must print 64d1af55ad0b14e728c86d7841d4fba2359d626a
python bounce\core\glb_select.py                           # the 7 exports from the first run: current
Remove-Item -Recurse out\phase2\threejs_balanced           # the failed attempt drew no frames; the tool refuses to redraw a folder's frames
```

Then sections 4 and 5 as written above, with the same budget and stops (free memory above about 3 GB before starting).
