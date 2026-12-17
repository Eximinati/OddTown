# Producer instructions (read only after a look is picked)

`python tools/oddtown.py menu <look>` prints this file under the chosen look. The user states an outcome; you pick the workflow,
do it with the repo's tools, and stop where approval is theirs.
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
If they only picked a look and asked for nothing yet, ask in one line: ideas, a video, their own script, a character, or resume a project.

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

Order that avoids wasted renders: idea → draft script → **story bible** (`oddtown-novelist` agent, `production/workflows/story_bible.md`) → user's yes → `script lock` → `bible needs`, build what is missing → plan.json from the bible → `check` = 0 → missing assets built and registered → **voice first** → stills (look at them) → preview in the background → self-review → show the user.
Effort modes change *how much thinking and checking*, never the safety rules: economy = reuse, one pass, targeted stills; balanced = research when useful, strong story, relevant review, selective refinement;
premium = deeper research, advisor on key decisions, up to 2 bounded refinement passes. Use the advisor before fixing an approach and before saying done; use Codex (`codex exec --sandbox read-only`) for independent code review only when asked or when engine code changed.
**The story comes first.** Ideas, scripts and the story bible are written without looking at what the engine has; never bend them to fit it.
After approval, reuse an asset only when it really matches the bible; otherwise build it. Prefer deterministic tools over model reasoning.

## Build without asking
A missing prop, set, character, outfit, effect or animation that you can make in code is ordinary work. Do not ask for permission and
do not show a list to approve: build it, check it in a still, register it, and tell the user in one line what you made.
Ask only when it is important:
- it costs money, or needs something downloaded from the internet;
- it would change or delete something they already have;
- it changes their story: a stand-in for what was written, or leaving something out (`bible covered` records their yes);
- it cannot be built.
New builds are fine in previews straight away. Before a full-size video for posting, ask once, for all of them together, whether
they are cleared to publish.

## Visual styles
Seven styles are described in `production/styles/`. `python tools/oddtown.py menu` lists the ones that are built (all still unapproved candidates).
Five have a storybook design with bending elbows and knees, each in its own place: bram (Blocky, school_courtyard), rook
(Voxel, voxel_market), vesper (Faceless, gothic_library), liora (Fantasy, fantasy_market), bolt (Robotic, robot_workshop).
Stage them with the poses fold_arms, chin_hand, hand_on_hip, or `larm.bend` / `rarm.fold` (CHARACTERS.md).
The others are planned or prototype: say so; building one is a project of its own. Never fake a style by relabelling.
The picked look is the story's home look, not a fence. A story may cast characters from any look (a spirit-kin beside a
faceless one beside a storybook human) and play in any set, whenever the story needs it: plan.json's `cast` takes any
`sNN:id`, and every body stands the same height so cameras and staging work together. Mix on purpose: who looks
different should mean something in the story.

## Hard rules (the gates; never bypass, never weaken)
- **User script is exact**: `script lock`, `script check` before voice and before final; edits only when they ask (`script lock --revise "what they asked"`).
- **Approvals are the user's own words**, recorded with `project approve <name> look|audio|final --user-said "<a quote of their message>"`. Never infer one from silence, a tool result or a notification. Exception (user's rule, 2026-12-16): if the user explicitly asks or tells you to approve something yourself, you may record that approval on your own, quoting their message in `--user-said`, and only for the things their message covers. A blanket "I approve all the scripts" covers scripts; it does not cover publishing or `--authorize-1080p`. The tool refuses empty or negative words and approvals of things that do not exist, binds each approval to the exact plan, script, narration, music, captions and rendered video, and `make_video.py final` re-checks them against the files as they are. The model cannot hear audio: the user must listen before any final. `--authorize-1080p` is permission to spend render time, never approval of the video.
- **Own audio**: the rights statement (`--rights`) is the user's own sentence about who recorded it, never yours. Forced alignment only detects a gross mismatch: ask the user to confirm they read the script as written.
- **Ask first** (once, with the cost) before: anything paid, a large download, a new kind of render workload or a bigger budget, deleting/overwriting user data, approving an asset for commercial use, clearing a voice/model, the final audiovisual approval, any publication. Approval for one thing does not carry to the next.
- **Hardware**: Intel HD 4600, Blender 3.6 legacy EEVEE, ONE Blender job at a time (the tools lock it), preview 540x960 (960x540 landscape). 1080p is unqualified: prepare a bounded request (one native still, stop conditions), do not run a full final. Do not investigate the old RX 590. Do not auto-redraw old previews.
- **Commercial gate**: `provenance.py <clip> --mode commercial` before any final; `edge` voice is preview only; Kokoro stays pending until the user clears it; Bundled Roblox avatars (`assets/avatars_classic/`) are allowed with credit by the user's decision of 2026-12-16 (their statement, not a verified licence): put the Roblox credit in the video description. Other Roblox-origin assets (converted models) stay blocked. Never edit `assets/manifest.json` status to pass a check without evidence.
- **Cost discipline**: before a render say the frames and minutes (`estimate`); stop on the first driver reset, a frame over the limit, or memory trouble (free memory under about 1 GB: `wmic OS get FreePhysicalMemory`); redraw only what changed (`preview --list-changes`). `preview --jobs 2` halves the memory. If a stop condition fires, report it as a stop; resume at lower load only inside the authorised budget, and ask if it fires again. Check the budget arithmetic before starting: a full preview costs `estimate` frames.
- **Never push, publish or upload**. Commit only with explicit paths when asked.
- **Honesty**: say what was checked and what was not; no invented ratings or metrics; trends/competitor claims need a URL and a date, otherwise label them hypothesis.

## Resume
A fresh session: `python tools/oddtown.py project resume` prints state, next action, blockers, valid/stale approvals and the lock owner. Rerunning the render command continues; finished segments are kept (cache keys + frame digests).

## Delivery message (every time)
Where the file is; what was verified (check, stills, digests, provenance); what was NOT (nobody listened; no artistic approval; 1080p unqualified); what you need from them.
