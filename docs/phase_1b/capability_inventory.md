> **Superseded 2026-12-04** by `docs/phase_2/capability_inventory.md` (Phase 2 stabilization). Kept for history.

# Phase 1B capability inventory (for the Phase 2 `/oddtown` system)

Status words: **verified** = ran and was checked on this computer; **awaiting approval** = built, needs a human decision;
**experimental** = ran once or only partly checked; **missing** = not built; **blocked** = cannot be done now.
Nothing here is "approved": no human approval has been given for any look or rating.

| Capability | Status | Where | Evidence / limit |
|---|---|---|---|
| Script -> plan.json -> animated segments -> mp4 (540x960 preview) | verified | `bounce/tools/plan_story.py`, `story_render.py` | 30 s benchmark and 55 s new story drawn on Blender 3.6 |
| Shot types by purpose + composition checks (ceiling, occlusion, text, back-of-head, exterior camera, captions) | verified | `bounce/camera/cine.py`, `bounce/tools/shot_check.py` | new story: `check` = 0 problems; 19 unit tests |
| Story lighting presets per beat | verified (3.6 look), experimental (5.3 look) | `bounce/render/lighting_presets.py` | unknown names raise errors |
| Effects library (glow, glyph_burst, shockwave, motes, light_pulse, vanish/appear_burst, clock, time_reset) | verified for frames viewed | `bounce/render/fx.py` | Blender 3.6 needed a transparency fix (done) |
| Real pointing / looking at world targets | verified (geometry), experimental (looks) | `bounce/moves/aim.py`, `act.py` | 7 unit tests; hair-clearance check |
| Caption planning (word / phrase / hybrid) + SRT, caption placement off faces | verified in code and tests, benchmark drawn in `word` mode, new story in `hybrid` | `bounce/tools/captions.py`, `post.py` | |
| Render locks, segment cache, resume, selective redraw, `status`, `--list-changes`, `--force-segs` | verified | `bounce/core/joblock.py`, `segcache.py` | 7 unit tests; real runs resumed after crashes |
| Audio QA (loudness, true peak, clipping, silence) | verified | `tools/audio_qa.py` | measures only; a person must listen |
| Voice: Edge TTS (online) | verified to run; **commercial rights NOT established** | `audio_tools/make_voice.py` | do not publish with it until rights are checked |
| Voice: Kokoro (offline, Apache-2.0 code) | missing (package not installed; ~340 MB model) | | needs permission to download |
| Blender 3.6 on the Intel HD 4600 | verified | `docs/phase_1b/notes_blender36.md` | look differs from 5.3 (legacy EEVEE) |
| Blender 5.3 on a modern GPU | blocked on this computer | | RX 590 died; HD 4600 cannot run 5.3 |
| 1080x1920 final render | blocked / awaiting approval | | not authorized; not benchmarked on 3.6 |
| Landscape (16:9) output | missing | `bounce/camera/shots.py` `ASPECT` is hard-coded 9/16 | needs a parameter |
| Hero-prop material recipes with stable IDs | missing | | only ad-hoc materials exist |
| Acting variety (many gestures per character) | experimental | `bounce/moves/act.py` | benchmark still reuses "arms up" reactions |
| Asset registry / provenance | verified for engine and set; partial for new modules | `assets/manifest.json`, `docs/ASSET_LICENSES.md` | Roblox-origin avatars remain restricted |
| Independent Codex diff review | missing for the final diff | | not run in this session |
| Public publication | blocked | | rights, quality approval and user approval all missing |
