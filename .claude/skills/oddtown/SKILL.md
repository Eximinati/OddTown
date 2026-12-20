---
name: oddtown
description: Oddtown Studio master skill. Takes a natural-language request (ideas, a script, a full video, "use my script exactly", "use my own audio", a new character or environment, resume a project, preview, refine a scene, final, thumbnail, dub, show styles/characters) and runs it through deterministic tools in this repo: asset search, project memory, script lock, checks, stills, preview, provenance gate. Use for any request to make or continue an Oddtown / "In this town..." Short, or when the user types /oddtown.
---

# /oddtown: route, pick the look, then only what the task needs

## Step 0: route
```
python tools/oddtown.py route "<their words>"
```
Read the files in `read` (always `production/RULES.md` plus the task's cards) and the `story` files when there is a story to write.
Nothing else up front: manuals are opened one section at a time where a card points (`python tools/oddtown.py docs <file> --section ...`).

## The look comes first (new work)
- **`needs_style` is true**: run `python tools/oddtown.py menu`. Show the pictures (`renders/styles/all_styles.png`, and
  `renders/styles/designs.png` for the storybook designs), list the looks in plain words and ask which one. AskUserQuestion holds at
  most 4 options: offer the four that fit best and name the rest in the question. **Say and do nothing else yet.** Then
  `python tools/oddtown.py menu <their pick>`.
- **`auto_style` is true** (they left it to you, "you choose", "a suitable style"): pick the look that fits the story, say which and
  why in one line, then `menu <that style>`. Never do this unless they left it to you.
- **`style` is set**: `menu <style>` and say which look you took.
- **An existing project** (resume, refine, preview, final, thumbnail, dub): never ask again; read its look from
  `python tools/oddtown.py project resume` (or `project status <name>`).
- **"Show styles / characters"**: `menu` or `styles` answers it; stop there.
The renderer is separate from the look: `route` reports the one they named (Blender when none; Three.js is prepare-only until Phase 1B).

## A script file: `/oddtown my_script.txt`
1. The look first. Copy their file to `bounce/clips/<name>/script_user.txt` and never change that copy.
2. The novelist runs either way (`production/workflows/story_bible.md`): "use it exactly" means `script lock`, then
   `script_mode: locked` (every word kept). Otherwise `script_mode: draft`: keep their idea, characters and ending; tighten the hook,
   make each event cause the next, pay the ending off from an early setup, bring it to the length (R12).
3. Show the new script as plain text, say in two or three lines what changed, wait for a yes or their edits.
4. Ask about the narration (below), then follow `production/cards/production.md`.

## Where the videos go, and the narration question
`production/cards/preview.md` (the user's own videos folder, never a path inside `bounce/clips/`) and `production/cards/audio.md`
(ask once who reads it: the free Edge voice for previews, or the Google AI Studio steps for a posted video).
