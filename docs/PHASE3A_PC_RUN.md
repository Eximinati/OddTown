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
```

Then sections 4 and 5 as written above, with the same budget and stops (free memory above about 3 GB before starting).

## 9. Rerun after the bloom fix (2026-12-20)

Section 8's `balanced` frames 1-3 drew, but bloom washed out the whiteboard wall: Phase 3A's first bloom kept the whole colour
of everything above the threshold, measured on light that was not yet brightness-calibrated. The commit that holds this
section replaces it with EEVEE 3.6's own bloom (only light above the threshold glows, on calibrated light, Blender's level
count and knee), drops two full-screen passes when depth of field is off, and CI now fails if bloom raises a test frame's
brightness or clipped highlights beyond a small margin. Sections 1-3 are not repeated (the exports are still current).

Check out the commit the coordinator names; this section is in it, and `git log --oneline -4` lists the commit
`Phase 3A: EEVEE bloom ...`. New run names keep section 8's frames for comparison:

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -4                                       # includes "Phase 3A: EEVEE bloom ..." 
python bounce\core\glb_select.py                           # the 7 exports from section 3: current
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v2 --frames 1-3
```

Look at frames 1-3: a soft halo only around the brightest spots (windows, chalk); the whiteboard, its text and the coloured
squares stay readable; no white glow over Kai's hair. If good, run the rest of section 4 and section 5 with
`--run balanced_v2` / `--threejs-run balanced_v2` and `--run high_v2` (`high_v2_bloomoff`, `high_v2_dofoff` for the two
single-effect runs) / `--threejs-run high_v2`. Same budget and stops; free memory above about 3 GB before each run.
Send back the same files as sections 4 and 5, with these run names, plus the start-up time (`ready_s`, `first_frame_s`).

## 10. Remaining visual verification: romance scene with Kai and Nora, golden hour, moonlight (2026-12-20)

The owner named Kai (23) and Nora (22) as benchmark-only adult versions for the romance scene: canon, the character files
and their approval status stay as they are, and nothing here is for publishing. The clip is already prepared in the
commit (`bounce\clips\bench_romance_closeup`). No export is needed: Kai, Nora and the classroom for all four presets were
exported in section 3 and their keys have not changed. Budget (`python tools\phase3a_benchmark.py budget`): about 16
minutes, most of it the Blender reference of the romance scene. Free memory above about 3 GB before each run; one job at
a time; stop on any error.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git checkout -- renderers\threejs\calibration\bright_everyday.json   # the section 9 calibration, now committed with the same values
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -3                                       # includes "Phase 3A: romance benchmark with Kai and Nora ..."
python bounce\core\glb_select.py                           # the 7 exports from section 3: current (if any is stale, stop and send the output)
python tools\phase3a_benchmark.py budget
```

**10.1 Baseline with the post calibration (about 30 s).** Confirms 0.7062 brings the post path to Blender's brightness.

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v3 --frames 1-114
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run balanced_v3
python tools\phase3a_benchmark.py montage --scene baseline --threejs-runs balanced_v3,high_v2 --frames 10-37,74-90 --every 3 --name effects
```

Expected: brightness median about 1.00 on frames with no effect. Look at `out\phase2\montage_effects_*.png`: the board's
gold glow behind PIZZA, the bright frame and sparks next to Blender's.

**10.2 Romance scene, three.js first (about 1 minute).**

```powershell
python tools\phase3a_benchmark.py bake
python tools\phase3a_benchmark.py render threejs --scene romance --quality high --frames 1-3
```

Look at `out\phase3a\romance\threejs_high\frames\0001.png`-`0003.png`: Kai and Nora in the classroom, warm evening light,
both faces visible. Stop if anything is black, blank, blown out or missing. If good:

```powershell
python tools\phase3a_benchmark.py render threejs --scene romance --quality high --frames 4-131
python tools\phase3a_benchmark.py render threejs --scene romance --quality balanced --frames 1-131
```

**10.3 Romance Blender reference (about 12 minutes, stop at 30).**

```powershell
python tools\phase3a_benchmark.py render blender --scene romance --frames 1-3
python tools\phase3a_benchmark.py render blender --scene romance --frames 4-131
python tools\phase3a_benchmark.py compare --scene romance --threejs-run high
python tools\phase3a_benchmark.py compare --scene romance --threejs-run balanced
python tools\phase3a_benchmark.py calibrate --scene romance --threejs-run balanced
python tools\phase3a_benchmark.py montage --scene romance --threejs-runs balanced,high --frames 1-131 --every 8 --name all
```

`calibrate` writes `renderers\threejs\calibration\emotional_closeup.json` (post path). Expressions to check in the
montage: Nora curious then happy (from about frame 40), Kai happy then nodding (from about frame 80); rising motes around
Nora (about frames 45-100) and a soft glow on Kai (about frames 75-115); push, close-ups, orbit, pull.

**10.4 Golden hour and moonlight (about 80 s each).** The same scene under `warm_afternoon` and `night_interior`; Blender
draws only the two close-ups (frames 43 and 87), for a look and brightness check, not a calibration.

```powershell
foreach ($p in "warm_afternoon", "night_interior") {
  python tools\phase3a_benchmark.py bake --lighting $p
  python tools\phase3a_benchmark.py render threejs --scene romance --lighting $p --quality high --frames 1-131
  python tools\phase3a_benchmark.py render blender --scene romance --lighting $p --frames 43-43
  python tools\phase3a_benchmark.py render blender --scene romance --lighting $p --frames 87-87
  python tools\phase3a_benchmark.py compare --scene romance --lighting $p --threejs-run high
  python tools\phase3a_benchmark.py montage --scene romance --lighting $p --threejs-runs high --frames 43,87 --name closeups
}
```

Send back: the `compare` brightness lines and timings of every run (`render_threejs_*.json`: wall, draw/save medians,
GPU use, memory), `emotional_closeup.json`, every `montage_*.png`, `compare_*\frame_*.png`, and your own look at each
montage (warmth, faces, magic, anything wrong). Do not commit on the PC.

## 11. Re-check after the lighting fix (2026-12-20)

Section 10 found moonlight near black in three.js. Cause: `sets.sky` gives the world two backgrounds, one the camera sees
and a flat ambient (the set's look, "room" for the classroom) that lights everything else; the lighting preset recolours
only the camera's. three.js used the preset's world colour as its ambient (dark blue at night) and the preset's exposure,
while Blender 3.6 uses the look's ambient and the look's exposure. three.js now does the same (`blender_look.world_light`,
lighting model 2). Every calibration measured before is marked model 1 and is measured again here; Blender's frames from
sections 9 and 10 are reused. Budget (`python tools\phase3a_benchmark.py budget`): about 15 minutes. Free memory above
about 3 GB before each run; one job at a time; stop on any error.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
Remove-Item renderers\threejs\calibration\emotional_closeup.json  # section 10's file, now committed (same 0.6987, marked model 1)
git checkout -- renderers\threejs\calibration\bright_everyday.json
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -3                                       # includes "Phase 3A: three.js lights the room like Blender ..."
python bounce\core\glb_select.py                           # the 7 exports: current
python tools\phase3a_benchmark.py budget
```

**11.1 Baseline (about 2 minutes of three.js, 3 of Blender).**

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality preview --run preview_v4 --frames 1-114
python tools\phase3a_benchmark.py calibrate --scene baseline --threejs-run preview_v4
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v4 --frames 1-114
python tools\phase3a_benchmark.py calibrate --scene baseline --threejs-run balanced_v4
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v5 --frames 1-114
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run balanced_v5
python tools\phase3a_benchmark.py render threejs --scene baseline --quality high --run high_v4 --frames 1-114
python tools\phase3a_benchmark.py render blender --scene baseline --effects dof=off --frames 10-37
python tools\phase3a_benchmark.py montage --scene baseline --blender-runs blender,blender_dofoff --threejs-runs balanced_v5,high_v4 --frames 10-37 --every 3 --name glow
```

Expected: `balanced_v5` brightness median about 1.00 without effects. In `montage_glow_*.png`, compare the board glow of
`blender_dofoff` with `balanced_v5` (both without focus blur) and of `blender` with `high_v4` (both with it).

**11.2 Romance, warm evening (about 2 minutes).**

```powershell
python tools\phase3a_benchmark.py render threejs --scene romance --quality balanced --run balanced_v2 --frames 1-131
python tools\phase3a_benchmark.py calibrate --scene romance --threejs-run balanced_v2
python tools\phase3a_benchmark.py render threejs --scene romance --quality balanced --run balanced_v3 --frames 1-131
python tools\phase3a_benchmark.py compare --scene romance --threejs-run balanced_v3
python tools\phase3a_benchmark.py render threejs --scene romance --quality high --run high_v2 --frames 1-131
python tools\phase3a_benchmark.py montage --scene romance --threejs-runs balanced_v3,high_v2 --frames 40-120 --every 4 --name magic
```

Expected: brightness about 1.00 without effects. `montage_magic_*.png`: rising motes around Nora (about frames 50-110),
the soft glow on Kai (about 80-125).

**11.3 Golden hour and moonlight (about 4.5 minutes each).**

```powershell
foreach ($p in "warm_afternoon", "night_interior") {
  python tools\phase3a_benchmark.py render blender --scene romance --lighting $p --frames 1-24
  python tools\phase3a_benchmark.py render blender --scene romance --lighting $p --frames 44-49
  python tools\phase3a_benchmark.py render threejs --scene romance --lighting $p --quality high --run high_v2 --frames 1-131
  python tools\phase3a_benchmark.py calibrate --scene romance --lighting $p --threejs-run high_v2 --sampled
  python tools\phase3a_benchmark.py render threejs --scene romance --lighting $p --quality high --run high_v3 --frames 1-131
  python tools\phase3a_benchmark.py compare --scene romance --lighting $p --threejs-run high_v3
  python tools\phase3a_benchmark.py montage --scene romance --lighting $p --threejs-runs high,high_v3 --frames 1,24,43,87 --name closeups
}
```

Expected: moonlight faces clearly lit and cool, like Blender; brightness about 1.00 on the sampled frames. Stop the
moonlight part if `high_v2` frame 43 is still almost black and send it back.

Send back: every `compare` brightness line and run timing, the four calibration files under
`renderers\threejs\calibration\`, every new `montage_*.png`, and your own look at each montage (warmth, faces, magic,
anything wrong). Do not commit on the PC.

## 12. Re-check with lighting model 3 (2026-12-20): three.js only, about 6-9 minutes

Section 11 confirmed the ambient fix (moonlight faces lit) and measured every preset under lighting model 2; those values
are now committed. Two things changed since, so they are measured once more, with no Blender rendering:

- The brightness calibration now scales the lights and the ambient only. Emission (chalk, the board glow, sparks, the sky
  the camera sees) stays in Blender's units, as Blender draws it, and blooms the same (section 11: three.js's board glow was
  thinner than Blender's soft halo, with or without Blender's focus blur, because the calibration also dimmed the glow).
- Chalk is written in the font Blender uses on this machine (`sets_school.text`: Arial Rounded Bold on Windows in
  diagnostic mode, Montserrat in commercial mode; section 11: three.js letters looked bigger and bolder). A system font is
  copied under `renderers\threejs\out\fonts\` for local renders only.

A calibration is accepted when its confirm run's median without effects is within 0.99-1.01. If not (moonlight was 0.971
in section 11), calibrate again on the confirm run and redraw once more.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git checkout -- renderers\threejs\calibration\bright_everyday.json renderers\threejs\calibration\emotional_closeup.json
Remove-Item renderers\threejs\calibration\warm_afternoon.json, renderers\threejs\calibration\night_interior.json   # now committed with the same values
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -3                                       # includes "Phase 3A: calibration scales the lights, not emission ..."
python bounce\core\glb_select.py                           # the 7 exports: current
python tools\phase3a_benchmark.py budget
```

**12.1 Baseline.**

```powershell
python tools\phase3a_benchmark.py render threejs --scene baseline --quality preview --run preview_v5 --frames 1-114
python tools\phase3a_benchmark.py calibrate --scene baseline --threejs-run preview_v5
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v6 --frames 1-114
python tools\phase3a_benchmark.py calibrate --scene baseline --threejs-run balanced_v6
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v7 --frames 1-114
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run balanced_v7
python tools\phase3a_benchmark.py montage --scene baseline --blender-runs blender,blender_dofoff --threejs-runs balanced_v4,balanced_v7 --frames 10-37 --every 2 --name glow_v3
```

In `montage_glow_v3_*.png`: the board glow's halo and the letters of `balanced_v7` against `blender_dofoff`, with the
section 11 run `balanced_v4` beside them; the glyph burst's sparks.

**12.2 Romance, warm evening.**

```powershell
python tools\phase3a_benchmark.py render threejs --scene romance --quality balanced --run balanced_v4 --frames 1-131
python tools\phase3a_benchmark.py calibrate --scene romance --threejs-run balanced_v4
python tools\phase3a_benchmark.py render threejs --scene romance --quality balanced --run balanced_v5 --frames 1-131
python tools\phase3a_benchmark.py compare --scene romance --threejs-run balanced_v5
python tools\phase3a_benchmark.py render threejs --scene romance --quality high --run high_v3 --frames 1-131
python tools\phase3a_benchmark.py montage --scene romance --threejs-runs balanced_v5,high_v3 --frames 48-112 --every 4 --name motes
```

In `montage_motes_*.png`: rising motes around Nora (from about frame 50) and the glow on Kai (from about frame 80).

**12.3 Golden hour and moonlight.**

```powershell
foreach ($p in "warm_afternoon", "night_interior") {
  python tools\phase3a_benchmark.py render threejs --scene romance --lighting $p --quality high --run high_v4 --frames 1-131
  python tools\phase3a_benchmark.py calibrate --scene romance --lighting $p --threejs-run high_v4 --sampled
  python tools\phase3a_benchmark.py render threejs --scene romance --lighting $p --quality high --run high_v5 --frames 1-131
  python tools\phase3a_benchmark.py compare --scene romance --lighting $p --threejs-run high_v5
  python tools\phase3a_benchmark.py montage --scene romance --lighting $p --threejs-runs high_v3,high_v5 --frames 1,24,43,87 --name closeups_v2
}
```

Send back: every `compare` brightness line (all, without effects, with effects) and run timing, the four calibration
files, every new `montage_*.png`, and your own look at each montage (glow halo and letters, warmth, faces, motes, anything
wrong). Do not commit on the PC.

## 13. Measure the remaining look gaps (2026-12-20): no rendering, about a minute

Section 12 matched every preset's brightness to Blender's within 0.2%. Three things are still judged by eye from small
montages: the chalk letters (bigger and wider in three.js), the board glow's halo (wider and softer in Blender), and the
sparkles in the romance scene (Blender shows one at frame 80 that three.js does not; rising motes not seen). This section
measures them on frames already drawn and makes full-size pictures. It renders nothing and changes no file in the repository.

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git checkout -- renderers\threejs\calibration                # section 12's values, now committed
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -3                                       # includes "Phase 3A: measure the look gaps ..."
python -c "import json; print(json.load(open(r'out\phase2\threejs_balanced_v7\threejs\scene.json')).get('chalk_font'))"
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender_dofoff --threejs-run balanced_v7 --what gold --frames 12-36
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender --threejs-run balanced_v7 --what gold --frames 40-48
python tools\phase3a_benchmark.py montage --scene baseline --blender-runs blender_dofoff --threejs-runs balanced_v7 --frames 16,24,32 --width 540 --name glow_full
python tools\phase3a_benchmark.py measure --scene romance --threejs-run balanced_v5 --what sparkle --frames 50-125
python tools\phase3a_benchmark.py montage --scene romance --threejs-runs balanced_v5 --frames 60,72,80,84,96,108 --width 540 --name sparkles_full
```

The first line prints the font three.js wrote the chalk with: Arial Rounded Bold where it is installed, otherwise Arial
Bold (`arialbd.ttf`), the same one Blender falls back to.
`measure` prints, per frame, Blender against three.js: for `gold`, the size of the strong gold (letters, frame bars) and of
the soft gold (the halo) with its spread in pixels; for `sparkle`, how many small bright spots. Send back all printed lines
(or the `measure_*.json` files they write), your look at the two full-size montages, and your look at the golden-hour
`montage_closeups_v2_*.png` from section 12.

## 14. Confirm the chalk, glow and sparkle fixes (2026-12-20): three.js only, about 2 minutes

Section 13 measured three things; each was checked here against Blender 3.6.23 in the cloud workspace and fixed:

- Chalk letters 10-13% wider in three.js: Blender lays text out in units of the font's bounding-box height, not its em
  (a size-1 Montserrat curve is 0.762 em tall; Arial Bold 0.895), so three.js now writes the chalk that much smaller, and
  shrinks it to `max_width` by its ink width as Blender does. The PC used Arial Bold (Arial Rounded is not installed), as
  Blender does there.
- Board-glow halo 40% wider in three.js: EEVEE counts bloom levels from the smaller side of the image (a 540x960 frame
  blooms like 540x540 in Blender 3.6), three.js used the larger side, one level too many.
- Sparkles: section 13's count was wrong, not three.js. It counted ragged edges of the bright wall and faces (20 "spots"
  on frame 50, before any mote exists). `measure --what sparkle` now counts only small warm spots much brighter than all
  around them: Blender frame 50 has 0, frame 66 3 (one mote in the close-up), frame 104 12.

Bloom also brightens bright windows a little less now, so the baseline brightness is checked once. Run only these, one
at a time; no Blender:

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -3                                       # includes "Phase 3A: chalk at Blender's text size, EEVEE's bloom level count ..."
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v8 --frames 1-114
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run balanced_v8
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender_dofoff --threejs-run balanced_v8 --what gold --frames 12-36
python tools\phase3a_benchmark.py render threejs --scene romance --quality balanced --run balanced_v6 --frames 1-131
python tools\phase3a_benchmark.py measure --scene romance --threejs-run balanced_v6 --what sparkle --frames 50-125
```

Send back: the `compare` brightness lines, and the `measure` output (or its JSON files). If the baseline median without
effects is outside 0.99-1.01, also run `calibrate --scene baseline --threejs-run balanced_v8` and send its line; nothing
else. No montages need to be looked at.

## 15. Re-measure the board glow on the board only (2026-12-21): no rendering, under a minute

Section 14 confirmed the brightness (1.003 without effects). Its gold numbers for frames 24-36 are not about the glow:
in those wide shots most "soft gold" pixels are Kai's golden hoodie, a mug and a poster (checked on Blender's frame 30 in
the cloud workspace, `evidence/blender_spots_f80_and_gold_f30.png` in the reports). Likewise the sparkle gap at frames
71-98 and 119-121 is not the magic: in Blender those spots are glints on Kai's zipper and drawstrings in his close-up and
on lamp edges and a shoe in the wide shot; the motes themselves matched (frames 61, 70, 99, 110, 125 within one spot).
This section measures the glow on the board alone, on frames already drawn. Run only:

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender_dofoff --threejs-run balanced_v8 --what gold --frames 20-23 --crop 0.0,0.25,0.97,0.6
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender_dofoff --threejs-run balanced_v8 --what gold --frames 24-36 --crop 0.15,0.38,0.62,0.58
```

Send back the printed lines (or the two JSON files). Nothing else.

## 16. Confirm the chalk colour fix (2026-12-21): three.js only, about 1 minute

Section 15 measured the board alone: three.js had about 58% of Blender's strong gold while the board glows (frames
20-23) and almost none once the glow fades (frames 30-36: 313, 1, 0 strong-gold pixels against Blender's 1512, 1232,
1274), while its soft gold spread 10-35 px wider. Once the glow fades, the strong gold left in Blender is the chalk
letters themselves. The cause is in the player, not the bloom: the chalk colour was converted to sRGB twice (the canvas
style string already does that conversion), so the letters were drawn pale cream instead of gold, and pale letters
count as wide "soft" gold. Fixed; a browser test now checks the chalk's colour. Chalk is emission, so the calibrations
do not change. Run only these, one at a time; no Blender:

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch eximinati phase3a-production-readiness
git checkout --detach <commit named by the coordinator>
git log --oneline -3                                       # includes "Phase 3A: chalk colour encoded to sRGB once ..."
python tools\phase3a_benchmark.py render threejs --scene baseline --quality balanced --run balanced_v9 --frames 1-114
python tools\phase3a_benchmark.py compare --scene baseline --threejs-run balanced_v9
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender_dofoff --threejs-run balanced_v9 --what gold --frames 20-23 --crop 0.0,0.25,0.97,0.6
python tools\phase3a_benchmark.py measure --scene baseline --blender-run blender_dofoff --threejs-run balanced_v9 --what gold --frames 24-36 --crop 0.15,0.38,0.62,0.58
```

Send back the `compare` brightness lines and the two `measure` outputs (or their JSON files). Nothing else.
