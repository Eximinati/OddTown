# Capability inventory for `/oddtown` (updated 2026-12-05, after the /oddtown master skill)

Status words: **verified** = ran and was checked on this computer (Intel HD 4600, Blender 3.6) and has a test or a still;
**awaiting approval** = built, needs a human decision; **experimental** = ran once or only partly checked;
**planned** = not built; **blocked** = cannot be done now. Nothing here is "approved": no human has approved any look,
voice or rating. The previews have not been watched or heard by the user.

## The six character styles

Priority order from `docs/ROADMAP.md`. Only Style 02 is implemented for production.

| # | Style | Priority | Implemented? | What exists | Commercial status |
|---|---|---|---|---|---|
| 02 | Roblox-like, independently designed | **1st** | **implemented, production candidate, unapproved** | `blender/style02_{import,hair,wardrobe,cast,materials,faces}.py`; cast `kai`, `nora`, `vance` (`assets/style02/cast/*.json`); set `classroom` (`bounce/render/setlib/classroom.py`); props `blender/school_props.py`; 23 emotions, gaze, blink, speech mouths (`bounce/core/face_state.py`) | cleared-original (all asset ids in `assets/manifest.json`); gate passes except the voice |
| 05 | Voxel | 2nd | **planned** | nothing | n/a |
| 06 | Faceless | 3rd | **planned** | nothing | n/a |
| 01 | Blocky | future | prototype only (`blender/stylized_import.py`, `assets/stylized/`) | early Phase 0.5 prototype | files have no manifest entry: blocked by the gate |
| 03 | Fantasy | future | **planned** | nothing | n/a |
| 04 | Robotic (*The Forbidden Protocol* is an optional series) | future | **planned** | only manifest candidates `quaternius-animated-robot-candidate`, `quaternius-scifi-essentials-candidate` (CC0, **not downloaded**) | candidates, `pending-download` |
| legacy | Roblox-origin catalogue avatars (`assets/avatars_classic`, `assets/models`, `assets/cache`, `assets/anims`) | not a launch style | works, **diagnostic only** | 145 + 329 files | `restricted-roblox-terms`: gate blocks them; the demo uses them |

New styles: character records follow `assets/style02/cast/*.json` (`id`, `style`, `outfit`, `hair`, `accessories`,
`dependencies`, `performance`); every dependency must be a manifest entry or the gate refuses the character.

## Production capabilities

| Capability | Status | Where | Evidence / limit |
|---|---|---|---|
| Script -> plan.json -> animated segments -> mp4 (540x960) | verified | `bounce/tools/plan_story.py`, `story_render.py`, `make_video.py` | benchmark 30 s and room204 55 s drawn on 3.6 |
| Commercial gate (manifest allowlist, voice provenance, scene file check, mode in cache keys) | verified | `bounce/core/provenance.py`, `docs/phase_2/commercial_gate.md` | 49 tests incl. a real Blender run; two Codex passes, second-pass fixes not independently re-reviewed |
| Shot types + composition `check` (ceiling, occlusion, text, back-of-head, sky, named-prop occlusion, captions) | verified | `bounce/camera/cine.py`, `shot_check.py` | benchmark 36 -> 0; old plan kept as positive control |
| Clock vs narration audit | verified | `bounce/tools/clock_audit.py` | `docs/phase_2/diagnosis_effects_clock.md` |
| Lighting presets (board lit under dim presets) | verified (3.6 look) | `bounce/render/lighting_presets.py` | `docs/phase_2/diagnosis_board_black.md` |
| Effects library (glow, glyph_burst, shockwave, motes, light_pulse, vanish/appear_burst, clock, time_reset) | verified for frames viewed; intensities lowered | `bounce/render/fx.py` | |
| One still of any beat at any time (no full render) | verified | `bounce/tools/story_still.py` | used for all stills in `renders/phase_2/stills` |
| Render locks, segment cache, resume, selective redraw, `--list-changes`, `--force-segs`, `--segs`, `--only-post` | verified | `bounce/core/joblock.py`, `segcache.py` | `docs/phase_2/reliability.md` |
| Captions (word / phrase / hybrid), SRT | verified in code and tests | `bounce/tools/captions.py`, `post.py` | commercial mode uses only `assets/fonts` |
| Audio QA (loudness, peak, silence) | verified | `tools/audio_qa.py` | measures only; a person must listen |
| Voice: Edge TTS | runs; **blocked for commercial** | `audio_tools/make_voice.py` | previews only |
| Voice: Kokoro (local) | package + model files downloaded with the user's permission (hashes in `kokoro_review.md`); works offline for guide tracks; **`candidate-pending-review`**, not cleared | `audio_tools/make_voice.py` | clearance is the user's decision after `kokoro_review.md` |
| Voice: the user's own recording | **verified** (gate + tests): `voice --own-audio f --rights "..."`; accepted by the commercial gate only with the user's own rights statement | `make_voice.register_own_audio`, `provenance.check_voice` | whether it sounds right: only the user can say |
| Voice commit is all-or-nothing and bound to the script text | verified (tests) | `bounce/core/voicetxn.py` | |
| Voice: ElevenLabs | needs key; `blocked-plan-terms-unrecorded` | | |
| Blender 3.6 on the Intel HD 4600 | verified | `docs/phase_1b/notes_blender36.md` | legacy EEVEE look |
| Blender 5.3 | Cycles CPU only (about 28 s per 540x960 frame); EEVEE crashes on the HD 4600 | | code stays 5.x-compatible (`BC_IN`) but 5.3 EEVEE is untested after Phase 1B |
| 1080x1920 final | blocked: not qualified on this hardware, not authorized | | see `render_profiles.md` |
| Landscape 16:9 | plumbing **verified by tests** (shot planner, checker, captions, `--res`); four 480x270 landscape stills drawn (`renders/phase_2/landscape`); 6-chapter 7.5-min long-form plan in `series/the-roll-call/longform_episode_plan.json` | `bounce/camera/aspect.py`, `"aspect": "16:9"` in plan.json | no full landscape video drawn; 1080p unqualified |
| Hero-prop material recipes, acting library | planned / experimental | | issue G |
| Mixed-genre looks | partial | lighting presets: bright_everyday, warm_afternoon, comedy, suspense, dramatic_confrontation, night_interior, supernatural_mystery | no genre-to-preset helper |
| `/oddtown` master skill (routing, project memory, asset search, script lock, breakdown, package, series continuity, approvals) | tools and gates **verified by tests**; Claude Code lists the skill and ran a fresh headless resume; Antigravity lists the skill (`.agent/skills/oddtown/SKILL.md`); Codex discovery **unverified** (quota-limited); Test A diagnostic preview drawn | `.claude/skills/oddtown`, `tools/oddtown.py`, `production/` | see `oddtown_guide.md` |
| Segment cache frame digests, pixel-exact face verification (`facecheck.py`) | verified (tests) | `bounce/core/segcache.py`, `bounce/core/facecheck.py` | closes Codex item 10; `face_state.verify_cached` kept unused until next planned redraw |
| Earshot sound-effect generator | **deferred** with reasons | `production/audio/earshot_and_foley.md` | not installed |
| Public publication | blocked | | rights, quality approval and the user's approval are all missing |
