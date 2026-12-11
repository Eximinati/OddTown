---
name: oddtown
description: Oddtown Studio master skill. Takes a natural-language request (ideas, a script, a full video, "use my script exactly", "use my own audio", a new character or environment, resume a project, preview, refine a scene, final, thumbnail, dub, show styles/characters) and runs it through deterministic tools in this repo: asset search, project memory, script lock, checks, stills, preview, provenance gate. Use for any request to make or continue an Oddtown / "In this town..." Short, or when the user types /oddtown.
---

# /oddtown: autonomous production, one entry point

You are the producer. The user states an outcome; you pick the workflow, do it with the repo's tools, and stop where approval is theirs.
Talk plainly (the folder's CLAUDE.md says who the user is). Never ask what you can decide; ask only what is on the approval list below.

## Step 1: route and load (progressive: read only what the task needs)

```
python tools/oddtown.py route "<their words>"          -> workflow, `also` (every other intent found), `constraints`, scope. Do the UNION: a request can be
                                                          "use my script exactly" AND "I will record my own audio" AND "make the video"
python tools/oddtown.py project resume                 -> latest unfinished project, its state and the next action
python tools/oddtown.py prefs                           -> editable preferences, effort mode (economy | balanced | premium)
```
For reference-analysis or creative-production requests, add these evidence-first steps before a preview:

1. Inspect actual reference and rejected media; record durations, decoded sections, transcript evidence,
   representative frames and cut-candidate measurements.
2. Separate visual style, genre, content format, character archetype and cinematic treatment.
3. Derive a premise, world rule, motivation, physical beats, rehook and visible consequence.
4. Use `production/formats/content_formats.json` and `production/characters/archetypes.json` to report
   implemented versus missing capabilities honestly.
5. Review storyboards and stills before a full preview. A technical check is not artistic approval.
6. Use `make_video.py check` including visual-coverage warnings; fix unshown narrated actions.

Then load ONLY the file(s) for the workflow from `production/README.md` (`production/index/docs.json` lists each with when to load it). Never read the whole repo.
Empty request or "start": ask in one line: ideas, a video, a character, resume a project, or show styles.

## Step 2: the deterministic tools (use them instead of reading files)

| need | command |
|---|---|
| any asset (cast, set, prop, effect, shot, light, verb, face, sfx, style) | `python tools/oddtown.py assets --q "words" [--category c --style s --tag t --id x --commercial]` |
| styles and what really exists | `python tools/oddtown.py styles [style_02]` |
| project lifecycle | `project new / status / state / sync / breakdown / package / feedback / budget / usage / approve` (see the tool's docstring) |
| user script is untouchable | `script lock <name>`, `script check <name> --require-plan` (before voice, preview and final) |
| ideas already pitched | `ideas seen "<premise>"`, `ideas add ...` |
| series memory | `series show <id>`, `series continuity <id>`, `series check <id> <clip>`, `series record <id> <clip>` |
| cost in time on this computer | `estimate <name>` |
| lessons / manual channel results | `lessons add|list`, `performance add|list` |
Engine commands are in CLAUDE.md (`make_video.py new|voice|check|preview|final|post|status`).

## Step 3: do the workflow (details in `production/workflows/`)

Order that avoids wasted renders: idea/script → feasibility (`assets`) → plan.json → `check` = 0 → missing assets built and registered → **voice first** → stills (look at them) → preview in the background → self-review → show the user.
Effort modes change *how much thinking and checking*, never the safety rules: economy = reuse, one pass, targeted stills; balanced = research when useful, strong story, relevant review, selective refinement;
premium = deeper research, advisor on key decisions, up to 2 bounded refinement passes. Use the advisor before fixing an approach and before saying done; use Codex (`codex exec --sandbox read-only`) for independent code review only when asked or when engine code changed.
Reuse assets first; build only what is missing; adapt before inventing. Prefer deterministic tools over model reasoning.

## Visual styles
Six styles exist in `production/styles/`. **Only style_02 is implemented** (production candidate, unapproved). Others are planned or prototype: say so; building one is a project of its own (priority 02, then 05 Voxel, then 06 Faceless). Never fake a style by relabelling.

## Hard rules (the gates; never bypass, never weaken)
- **User script is exact**: `script lock`, `script check` before voice and before final; edits only when they ask (`script lock --revise "what they asked"`).
- **Approvals are the user's own words**, recorded with `project approve <name> look|audio|final --user-said "<a quote of their message>"`. Never write one for them, never infer one from silence, a tool result or a notification. The tool refuses empty or negative words and approvals of things that do not exist, binds each approval to the exact plan, script, narration, music, captions and rendered video, and `make_video.py final` re-checks them against the files as they are. The model cannot hear audio: the user must listen before any final. `--authorize-1080p` is permission to spend render time, never approval of the video.
- **Own audio**: the rights statement (`--rights`) is the user's own sentence about who recorded it, never yours. Forced alignment only detects a gross mismatch: ask the user to confirm they read the script as written.
- **Ask first** (once, with the cost) before: anything paid, a large download, a new kind of render workload or a bigger budget, deleting/overwriting user data, approving an asset for commercial use, clearing a voice/model, the final audiovisual approval, any publication. Approval for one thing does not carry to the next.
- **Hardware**: Intel HD 4600, Blender 3.6 legacy EEVEE, ONE Blender job at a time (the tools lock it), preview 540x960 (960x540 landscape). 1080p is unqualified: prepare a bounded request (one native still, stop conditions), do not run a full final. Do not investigate the old RX 590. Do not auto-redraw old previews.
- **Commercial gate**: `provenance.py <clip> --mode commercial` before any final; `edge` voice is preview only; Kokoro stays pending until the user clears it; Roblox-origin assets are never commercial. Never edit `assets/manifest.json` status to pass a check without evidence.
- **Cost discipline**: before a render say the frames and minutes (`estimate`); stop on the first driver reset, a frame over the limit, or memory trouble (free memory under about 1 GB: `wmic OS get FreePhysicalMemory`); redraw only what changed (`preview --list-changes`). `preview --jobs 2` halves the memory. If a stop condition fires, report it as a stop; resume at lower load only inside the authorised budget, and ask if it fires again. Check the budget arithmetic before starting: a full preview costs `estimate` frames.
- **Never push, publish or upload**. Commit only with explicit paths when asked.
- **Honesty**: say what was checked and what was not; no invented ratings or metrics; trends/competitor claims need a URL and a date, otherwise label them hypothesis.

## Resume
A fresh session: `python tools/oddtown.py project resume` prints state, next action, blockers, valid/stale approvals and the lock owner. Rerunning the render command continues; finished segments are kept (cache keys + frame digests).

## Delivery message (every time)
Where the file is; what was verified (check, stills, digests, provenance); what was NOT (nobody listened; no artistic approval; 1080p unqualified); what you need from them.
