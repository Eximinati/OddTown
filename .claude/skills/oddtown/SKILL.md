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

## Characters and places: the script decides

The picked look is the story's home look, not a limit. Use every look and set the engine has, wherever the script calls for it.

- **Characters:** cast each role by what the script says about them. Any `sNN:id` can go in plan.json's `cast`, from any
  look, in the same video; `menu <look>` lists them all (s01 Blocky to s07 Spirit-kin, plus the s08 murim story cast).
  The older Roblox avatars are in `python make_video.py cast`.
- **Places:** each line plays in the place it names. Look first at the built-in sets (`bounce/core/setinfo.py`) and the
  saved ones (`bounce/render/setlib/*.json`).
- **Nobody fits? Make them.**
  - A Roblox-style avatar: the `new-character` skill.
  - A block character in one of the looks: copy the nearest record to `assets/style<NN>/cast/<new-id>.json`, set `id`,
    colours, hair and personality, and keep its status. For Voxel that file is all it takes. Only a new shape (hair,
    outfit, accessory, another look, a jointed design) also needs that look's builder in `blender/`
    (`bounce/core/styles.py` names it) and `assets/manifest.json` entries: CHARACTERS.md, "Characters in other looks"
    and "Storybook designs".
  - Always run `python tools/rig_check.py`, then show the user a still:
    `python tools/set_shot.py <set> --actor "sNN:<id>@0,0,0,happy"`.
- **Direct every line:** read `production/direction/performance.md` before staging any video, of any kind (feelings, gestures, poses, camera shots, sounds). `check` measures the main rules, and the preview is not shown to the user until the five questions in `make-town-video` step 6 are all yes.
- **No place fits? Build it:** `bounce/STORY_PIPELINE.md`, "0d. Making and keeping new sets".
- **Stage from the story bible with the tool, not by hand:** `python tools/oddtown.py bible plan <name> --cast ... --set ...` writes
  plan.json with the novelist's shots, faces, sounds, effects, music and lighting already in; `bible todo <name>` lists what is left to
  build (`production/workflows/story_bible.md`, section 5).
- **Building is automatic.** A missing prop, set, character, outfit or effect is ordinary work: build it without asking and say
  in one line what you made. What still needs a question is in `production/workflows/producer.md`, "Build without asking".
- Every look and set is fine for previews. Some are not yet cleared for a published final: `bounce/core/provenance.py` decides
  (`python tools/oddtown.py assets --category environment --commercial` lists the cleared sets). Say so when you pick one.
- Never swap in a stand-in without the user's yes.

## Rules that apply even before a look is picked
If your AI tool has no AskUserQuestion, ask the same question in chat with numbered options and wait for the answer.
Approvals are only the user's own words (if they explicitly tell you to approve on your own, you may record it, quoting their message); nothing is pushed or published; ask before anything paid, a large download, deleting
their data or a long new render. A script the user calls exact or final is never edited.

## Music, effects and the screen beat

- Sound is part of the script (read the Sound section of `bounce/STORY_PIPELINE.md`): name the music mood for each turn of the
  story, the sound effects, and the few moments that deserve a screen punch (`hit`). If a mood or effect is missing, ask the user
  for it; never substitute a weaker one.
- Before previewing, run `python tools/sounds.py <clip>` and clear every PROBLEM it lists.

## A script file: `/oddtown my_script.txt`

The user can hand over a rough script (a file, or pasted). Turn it into a finished video:

1. Pick the look first (Step 0). Read the file. Copy it to `bounce/clips/<name>/script_user.txt` and never change that copy
   (`script lock` keeps its own `script.original.txt`; do not create that one by hand).
2. **The novelist runs either way** (`production/workflows/story_bible.md`). If they said "use it exactly" (or "don't change it"): keep every
   word, `script lock` it, then run the novelist with `script_mode: locked`: it leaves the words alone and writes what is on screen around
   them. Otherwise run it with `script_mode: draft` and make it the house way, keeping their idea, characters and ending: tighten the hook,
   make each event cause the next, pay the ending off from something set up early, and bring it to the length below.
3. Show the new script as plain text and say in two or three lines what you changed. Wait for a yes, or their edits.
4. Ask about the narration (next section), then do everything else yourself: staging, faces, music and effects, checks,
   preview. Stop only for a missing sound or their approval.

**Length:** unless they ask otherwise, a Standard Short of 40-60 s; every format and its word budget is in
`production/formats/lengths.json` (`make_video.py voice <name> --format <name>`).
Never speed the voice up to fit; add or cut story instead.

## Where the videos go

Every preview and final is copied out of the engine to the user's own folder: `Videos/Oddtown/<name>/` in their home folder
(or `videos_folder` in settings.json). The render prints the exact path after `YOUR VIDEO:`. Give the user that path, never a
path inside `bounce/clips/`. A preview replaces the last preview; a final is never replaced. If the video uses something that needs
credit, a `... - paste in description.txt` file appears next to it: tell the user to paste that under the video when they post it.

## Ask this once: who reads it?

Use AskUserQuestion with two options.

**Edge voice (free, automatic).** Run `python make_video.py voice <name>`. Say that it is fine for previews, but its terms for
publishing are not verified, so a video meant to be posted needs the Google voice or their own recording.

**Google voice (AI Studio).** Google Flow cannot export narration by itself, so the voice is made in Google AI Studio and they
download it. Give them these steps with the final script pasted underneath, ready to copy:

1. Open https://aistudio.google.com/generate-speech and sign in.
2. Click **Create new dialog** (one speaker).
3. Model: **Gemini 3.8 Flash TTS** (the newest Flash TTS on the list).
4. Voice: click the speaker card, search **Leda** (youthful, higher pitch). For a calmer or deeper story, suggest one other voice.
5. **Style**: "Storyteller for a short video: lively, clear, quick but never rushed; a tiny pause before each twist."
6. Paste the script in the box, press **Run**, listen, then press the download arrow next to the player (a .wav file).
7. Send the file, or tell us where it saved.

When they send it: `python make_video.py voice <name> --google "<file>"`. If the words in the audio do not match the script, the
command says so; ask them to generate it again. You cannot hear it: ask them to listen.
