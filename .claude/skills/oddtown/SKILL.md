---
name: oddtown
description: Oddtown Studio master skill. Takes a natural-language request (ideas, a script, a full video, "use my script exactly", "use my own audio", a new character or environment, resume a project, preview, refine a scene, final, thumbnail, dub, show styles/characters) and runs it through deterministic tools in this repo: asset search, project memory, script lock, checks, stills, preview, provenance gate. Use for any request to make or continue an Oddtown / "In this town..." Short, or when the user types /oddtown.
---

# /oddtown: pick a look, then everything else

## Step 0: the look comes first
```
python tools/oddtown.py route "<their words>"
```
- **`needs_style` is true** (new work): run `python tools/oddtown.py menu`. Show the user the pictures (send or read
  `renders/styles/all_styles.png`), list the looks in plain words, and ask which they want. AskUserQuestion holds at most 4 options:
  with more built looks, offer the four that fit best and name the rest in the question. The seven are 1 Blocky, 2 Roblox-like,
  3 Fantasy, 4 Robotic, 5 Voxel, 6 Faceless, 7 Spirit-kin (anime). 1, 3, 4, 5 and 6 have storybook designs with bending elbows
  and knees: also show `renders/styles/designs.png`. **Say and do nothing else yet:** no ideas,
  no questions about length or story. When they answer, run `python tools/oddtown.py menu <their pick>`.
- **`auto_style` is true** (they said "you choose"): pick the look that fits the story, say which and why in one line,
  then run `menu <that style>`. Never do this unless they left it to you.
- **`style` is set** (their words already name a look): run `python tools/oddtown.py menu <style>` and say which look you took.
- **An existing project** (resume, continue, refine, preview, final, thumbnail, dub): do not ask again. Read its look from
  `python tools/oddtown.py project resume` (or `project status <name>`), then `menu <that style>`.
- **"Show styles / characters"**: `menu` or `styles` answers it; stop there.

`menu <look>` prints that look's direction notes followed by all the production instructions (`production/workflows/producer.md`).
Follow those. Do not work from memory of them, and do not read them before the look is picked.

## Rules that apply even before a look is picked
Approvals are only the user's own words (if they explicitly tell you to approve on your own, you may record it, quoting their message); nothing is pushed or published; ask before anything paid, a large download, deleting
their data or a long new render. A user's own script is never edited.

## Music, effects and the screen beat

- Sound is part of the script (read the Sound section of `bounce/STORY_PIPELINE.md`): name the music mood for each turn of the
  story, the sound effects, and the few moments that deserve a screen punch (`hit`). If a mood or effect is missing, ask the user
  for it; never substitute a weaker one.
- Before previewing, run `python tools/sounds.py <clip>` and clear every PROBLEM it lists.
