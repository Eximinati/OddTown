> **Superseded 2026-12-04** by `docs/phase_2/phase2_handoff.md` (Phase 2 stabilization). Kept for history.

# Phase 2 handoff (`/oddtown`: autonomous AI-assisted video production)

Phase 2 is NOT started. This is a map for the next agent. See `capability_inventory.md` for status of each part.

## How a production agent finds things without scanning source files
| Need | Look here |
|---|---|
| The commands | `CLAUDE.md` ("The commands"), `make_video.py --help` |
| plan.json format and verbs | docstring of `bounce/tools/plan_story.py` |
| Shot types and what `check` measures | docstring of `bounce/camera/cine.py` |
| Lighting presets | `bounce/render/lighting_presets.py` (`PRESETS`, `resolve`) |
| Effects | `bounce/render/fx.py` (`KINDS`) |
| House rules, staging pitfalls | `bounce/STORY_PIPELINE.md`, `.claude/skills/make-town-video/SKILL.md` |
| Render safety, cache, status | `bounce/core/joblock.py`, `segcache.py`, `make_video.py status` |
| Audio numbers | `tools/audio_qa.py` |
| Which Blender, why | `docs/phase_1b/notes_blender36.md`, `settings.json` |
| Rights | `docs/ASSET_LICENSES.md`, `assets/manifest.json` |
| Example stories | `bounce/clips/room204_loop` (55 s original), `bounce/clips/blackboard_1b` (30 s benchmark) |

## Minimal recommended plan
1. **Fix the hardware first.** A working modern graphics card (or a cloud machine) so Blender 5.3 runs. Re-render the
   benchmark on it and compare with the Blender 3.6 frames before anyone approves a look.
2. **Voice rights.** Decide Edge TTS rights, or install Kokoro. No public video until this is settled.
3. **One command for a story:** a wrapper that does script -> voice -> plan -> `check` -> preview -> report, stopping
   at every human approval point (look, audio, publish). The pieces already exist; the missing piece is the plan author
   (turning a script into `plan.json` unattended). Start with the proven recipe in the make-town-video skill.
4. **Automatic quality gates:** `check` = 0 problems, `tools/audio_qa.py` PASS, contact sheet written, render log has no
   driver resets. Never self-rate; a human approves.
5. **Material recipes and acting library** (Issue register G), then landscape (H).

## Hard rules carried forward
No GPU job without the user's explicit authorization of renderer, resolution, frames, quality, load, risk, stop
conditions. No publication without rights, quality approval and the user's approval. Keys only in `keys.env`.
Roblox-origin assets stay out of publishable work. Do not mix Blender versions inside one video.

## Decisions (do not confuse the three)
See the final report (`final_report.md`).
