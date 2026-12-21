# Changelog

## Phase 3B — romance production and original universe (unreleased, draft PR)

### Review fixes (milestone 1)
- One commercial gate for every entry point and renderer: `bounce/core/commercial_gate.py`. `story_render.py` (make_video
  final, post, and direct `--mode commercial` runs) now checks the /oddtown project approvals, owner-approved characters
  and the asset/voice/music preflight before anything is drawn. Before, only `make_video.py final` checked the project
  approvals and only Three.js finals required an approved character. A clip without a project record, or a benchmark clip,
  is diagnostic only. An approved character record must carry the owner's quoted words and the date (`approval` block).
- Tests no longer depend on the real cast staying unapproved: made-up fixture records in temporary folders
  (`tests/test_phase3b_gate.py`, `tests/test_phase3a_final.py`); the real records are only checked to carry the owner's
  words whenever they say approved.

### Original leads and their world
- Elio Marren (25) and Iris Calder (24), adults, original designs on the new R6-10joint body: elbows and knees resolved
  in Python and baked (`core/anim.py`), so Blender and Three.js draw the same bends. Status stays
  `production-candidate-unapproved`; the commercial registry (`assets/manifest.json`) is unchanged until the owner approves.
- Design iteration 2 (owner's 15-point brief): layered hair, phone-sized faces (`core/face_lead.py`), six outfits with
  their own geometry (`blender/style02_outfit_kit.py` + `assets/style02/outfit_configs/`): coat tails and skirts built per
  thigh so they move with the legs; cloaks, shoulder guard, bracers, lantern, corset, pendants, stitching, embroidery.
- Physical interactions with contact constraints (`core/contact.py`, `moves/interact.py`), 12 feelings
  (`moves/emote.py`), an alive layer (`moves/alive.py`), SNAPPY / CINEMATIC / FANTASY profiles (`moves/profiles.py`),
  eye contact (`moves/gaze.py`).
- Environments: `rowan_lane`, `rowan_home`, `petal_square`, `lanternfall` (`blender/town_kit.py`), day, sunset and night.
- Romance genre module (`core/romance.py`): story templates, retention checks, genre pacing, shot grammar, light and
  atmosphere (new `motes` mode `fall`), music cues; contact foley in `tools/foley.py`.
- Three.js: R6-10joint characters export per outfit with elbow and knee nodes; the new sets are in the registry.
- Renders now run on the owner's Google Colab (`tools/colab/oddtown_phase3b_colab.ipynb`), with a Cycles-on-GPU fallback
  (`blender/cycles_gpu.py`, `ODDTOWN_ENGINE=gpu`) when EEVEE cannot start headless.
- Run-2 review fixes (notebook revision r3): the hug is staged side-on and both turn their faces to the camera in the
  held moment, arms soft after; the catch falls about 55 degrees with the knees giving (`catch_fall(knees=)`), Elio
  crouches under her and both faces read; Lanternfall's lane walls get ivy, window boxes, a banner, barrels, crates, a
  flower cart and string lights; Iris's fantasy tunic is a shade darker so it holds detail in sunlight; the hand-in-hand
  walk is wider with the joined hands low (`walk_hand_in_hand(lift=)`), so no arm crosses a body; dialogue lets go of
  each feeling's arm pose; turnaround sheets use a relaxed A-pose; Iris's braid sits over the front of her shoulder;
  Elio's crown locks have shallower grooves (the same hair asset everywhere).
- Cross-agent production quality (owner's addendum): cinematic director mode on the same engine (`production/cards/cinematic.md`,
  `production/workflows/cinematic_director.md`, rule R15). `tools/director.py` keeps a director prompt and script word for word
  and tracks every requirement to implemented, verified, deferred (user's words) or blocked; it checks one art direction for
  the major cast, contact reports for critical interactions, six evidence items and ten visual gates. `route` switches to it on a
  director prompt. Instructions that treated automatic staging or a clean check as finished, or invited mixing looks, were
  corrected (`docs/reports/2026-12-21-cross-agent-audit.md`). A cross-agent benchmark scene, checklist and protocol:
  `production/benchmarks/cinematic_xagent/` (not run yet: needs the owner's yes).
- Run 3 on the owner's PC (`docs/PHASE3B_PC_RUN3.md`, `tools/p3b_pc_run.py`): only the changed shots, one Blender job at
  a time, each stopped when free RAM falls below 1.5 GB (`tools/p3b_ramguard.py`, also `p3b_preview.py --min-free-gb`);
  clip MP4s no longer need ffmpeg's glob input, which Windows builds lack.

## Phase 3A — Three.js production readiness (unreleased, draft PR)

- Render profiles `fast`, `balanced` (default), `high`, plus `preview` = Phase 2's exact picture (the regression baseline);
  fixed per render, part of the cache key; `--threejs-effects bloom=off,grade=off,dof=on` per render.
- The Blender look without Blender (`blender_look.py`): bloom and the saturation/contrast/lift grade in Blender 3.6's order;
  depth of field from Blender's automatic f-stop (`high`).
- Magic effects drawn: `glow`, `motes`, `glyph_burst` (`threejs_fx.py`, fx.py's timing, curves and random sequence).
- Romantic lighting through the existing presets (`emotional_closeup`, `warm_afternoon`, `night_interior`); calibration is
  per picture path.
- Commercial safeguards for Three.js finals (`threejs_final.py`): approved characters, GLB provenance, current exports,
  final profile, nothing missing, calibration, frame sha256 record, ffprobe output check, certificate; diagnostic output is
  never certified. Today finals stay blocked (no owner-approved character).
- Asset registry as data (`renderers/threejs/assets/registry.json`); every Style 02 R6 record is exportable;
  `export_glb.py --for-bake` and several `--lighting` presets in one session. This changes every export key once.
- Romantic close-up benchmark (template, `tools/phase3a_benchmark.py`, budget) waiting for the owner's choice of two adult
  characters; capture records page heap, free-memory drop, per-frame sha256; GPU use sampled on Windows.
- Measured on the owner's PC at e257661 (one PC, one scene: blackboard_1b, 114 frames, 540x960): `balanced` and `high`
  drew 114/114 with no blank frame or stop; draw median 19.6 ms (`balanced`) and 17.7 ms (`high`), 134 ms and 208 ms with
  saving; GPU 5.5% mean, 12.7% peak (`high`). `bright_everyday` post-path calibration 0.7062 (median Blender/three.js
  ratio 1.033 at 0.6838) is stored under `by_pipeline.post`; `calibration_for` reports that path's own measurement.
- CI draws 60 frames per profile and fails if three.js GPU objects, the page heap or the browser's memory keep growing.
- Romance benchmark cast: Kai (23) and Nora (22), named by the owner as benchmark-only adult versions (recorded in the
  clip only; canon, character files and approvals unchanged). `bake --lighting` makes golden-hour and moonlight variants;
  `montage` lines up frames already drawn; PC run section 10 holds the remaining visual verification (about 16 minutes).
- Lighting model 2 (after PC section 10 found moonlight near black): three.js lights the room with the set look's flat
  ambient and uses the look's exposure, as Blender 3.6 does (`blender_look.world_light`); the preset's world colour is only
  the backdrop. Calibrations record their lighting model; older ones are flagged and block finals. `emotional_closeup`
  0.6987 committed (model 1). `calibrate --sampled` for presets Blender draws only in part; Blender references can be
  drawn without focus blur. PC re-check: section 11, about 15 minutes.
- Section 11 on the PC (lighting model 2): moonlight faces lit; calibrations committed (classroom plain 0.7752, post
  0.8045; warm evening 0.8012; golden hour 0.7661; moonlight 0.9004, its confirm 0.971). Lighting model 3: the calibration
  scales lights and ambient only, so emission (chalk, glows, sparks, sky) matches Blender's units and bloom; chalk uses the
  font Blender uses on the machine (Arial Rounded Bold on Windows in diagnostic mode, Montserrat in commercial mode). A
  calibration file whose top level is the post path stays in step with it. PC re-check: section 12, three.js only.
- Section 12 on the PC (lighting model 3): every preset within 0.2% of Blender (classroom plain 0.7778, post 0.8177; warm
  evening 0.7943; golden hour 0.7750 and moonlight 0.8852 after a second pass), committed. `measure` gives numbers for the
  chalk letters, the board glow's halo and the sparkles from frames already drawn; `montage --width/--crop` zooms. PC
  section 13 measures them (no rendering).
- Section 13 on the PC, checked against Blender 3.6.23 in the cloud: chalk is written at Blender's text size (Blender lays
  text out in units of the font's bounding-box height: Montserrat 0.762 em, Arial Bold 0.895) and shrunk by ink width;
  bloom counts its levels from the image's smaller side, as EEVEE does (the halo was one level too wide); the sparkle
  measure now counts only isolated warm spots. PC check: section 14, three.js only, about 2 minutes.
- Section 14 on the PC: brightness 1.003 without effects; motes match. `measure --crop` measures the glow on the board alone
  (wide-shot gold counted Kai's hoodie). The capture starts the page again once when software WebGL loses its context
  before frame 1 (CI, now and then); a loss during frames still stops the render.
- Section 15 on the PC (board only): three.js had about 58% of Blender's strong gold on the glowing board and almost none
  once the glow faded (frames 30-36), with a wider pale halo. Cause: the chalk colour was encoded to sRGB twice (the
  canvas style already encodes it), so the letters were drawn pale cream instead of gold (#ffd36e at 0.9 drew about
  RGB 250,230,172 instead of 243,201,105). Fixed; a browser test checks the chalk's colour. PC check: section 16, about
  1 minute.
- Section 16 on the PC: chalk letters match Blender (board strong gold f30-36 within 12%); brightness 1.003 without
  effects. Accepted as known small differences: the glowing board's gold core about a fifth less bright (spread matches)
  and a soft fringe up to 17 px wider as the glow fades (540x960).

## Phase 2 — Three.js renderer (unreleased, draft PR)

- Closeout (independent review): `bounce/core/glb_select.py` chooses each GLB export by asset id, kind, current source
  fingerprints, exporter version and the bake's lighting preset (never by file date); a set whose recorded lights belong to
  another preset is refused, as is a bake with no preset; `python bounce/core/glb_select.py` lists stale exports. The three.js
  cache key now covers each chosen export's whole sidecar, the quality level, the browser choice and the scene format, and the
  draw stops if they changed after the key was made. `--only-post` never reuses frames from the other renderer or a diagnostic
  `--allow-missing` preview the run did not accept. `girth`/`bug` are checked on every frame. Docs match the prop behaviour.
  `glb_assets.py` and `export_glb.py` are unchanged, so existing exports stay valid.

- Phase 1B closeout: the three.js camera quaternion is `C q` (was `C q C^-1`); tests on all 114 benchmark cameras.
- `tools/export_glb.py` + `bounce/core/glb_assets.py`: one Blender session exports Kai, Nora, the classroom and the pizza box as
  GLB with the existing builders, stable node names, content-keyed cache and sidecars (sources, provenance ids, lights, cutaways).
- `bounce/core/threejs_scene.py`: everything the player draws per frame, decided in Python (no animation logic in JavaScript);
  missing features are listed and need `--allow-missing`.
- `renderers/threejs/` (pinned three 0.187.0, playwright-core 1.66.1, local only): `player.js` applies frame N, with no loop;
  `capture.mjs` writes exact PNGs and fails on any page error, blank frame, lost context, memory floor or time budget.
- Renderer selection (`renderer_choice.backend`): Three.js projects preview with Three.js, Blender with Blender; Three.js finals
  are blocked; Blender segment cache keys are unchanged.
- `tools/phase2_benchmark.py` and `docs/PHASE2_PC_RUN.md`: the owner-budgeted export and the 114-frame comparison, run on the owner's PC.
  Fixes from the owner's PC runs: favicon 404 (capture), metal lit by a world environment (fix1), a shadow box covering the
  whole view with soft VSM shadows and a measured brightness match (fix2), and the pizza-box light flash and floor ring drawn
  from the bake with calibration leaving out effect frames (fix3). fix3 on the PC: brightness within 0.2% of Blender (median,
  frames without effects), best pixel match so far on all four compared frames; the remaining look gaps are the next phase's
  backlog (`docs/PHASE2_BENCHMARK_RESULTS.md`).

## Phase 1B — shared render foundation (unreleased, draft PR)

- Bake v2 (`bounce/core/bake_v2.py`, spec `docs/BAKE_V2.md`): a versioned, portable per-frame contract for Blender and Three.js,
  exported from the unchanged v1 bake and converted back to it exactly (all 258 segment bakes of the 23 clips round-trip
  byte-identical). Repo-relative file refs, a de-duplicated face texture table with structured expression state, characters with
  rig type, an asset table with manifest provenance ids, strict validation, and a tested Blender Z-up to three.js Y-up conversion.
- `bounce/render/blender_render.py` reads bakes through `bake_v2.load` (v1 untouched, v2 converted).
- Renderer metadata is read strictly by every entry point (`bounce/core/renderer_choice.py`): malformed or conflicting
  project.json / plan.json renderer values stop the run; `story_render.py` and `bounce/run.py` now refuse to draw a Three.js
  video with Blender unless the user asked for `--blender-reference` (finals never).
- `docs/RENDERER_MATRIX.md`: what each renderer supports. Three.js rendering itself is not implemented.

## Phase 1A — lean skill architecture (unreleased, draft PR)

### Instructions an agent reads
- `production/RULES.md` is the one copy of the rules (R1-R14); other files cite ids. `CLAUDE.md` and `AGENTS.md` are short entry points.
- `python tools/oddtown.py route` now names the task (13 kinds), the genre, duration and format, aspect, look and renderer the user
  stated, the gates, missing decisions, and the exact files to read: the rules plus one to three task cards (`production/cards/`).
- `python tools/oddtown.py docs <file> --section "..."` prints one section of a manual instead of the whole file.
- Routine Short production reads about 40 KB of instructions instead of about 129 KB (`docs/SKILL_ARCHITECTURE.md`,
  `tools/context_budget.py`).
- "Build without asking" is replaced by R6: assets through the existing extension points are built and reported; new engine
  capability is reported first and built only on the owner's yes. `bible todo` ends with a "Before production" block.

### Capabilities (engine)
- Short bible mode for Shorts up to 90 s (`bible_mode: short`): a compact story plan with a checked `story` block and shot intents.
- `tools/universe.py`: file-based recurring-universe lookup with a byte-budgeted context pack and an adults-only romance check.
- Final review corrections: R7 keeps legacy Roblox assets blocked commercially (a credit is not a usage right) and R3 allows only
  owner-authorized GitHub pushes; the router handles named formats, both or excluded renderers, script-only requests and
  unsupported aspects without guessing; the short story block is typed; the capability report reads the face, lighting, camera,
  act, interaction and renderer registries and lists what it cannot check; a Three.js video is never drawn with Blender unless the
  user asks for a `--blender-reference` preview.
- Exact Blender pins (`3.6.23`) are checked against the executable when the install folder only names major.minor; explicit
  durations persist when given alone and zero, negative and non-finite ones are refused.

## v2.0.0 — Town Story Engine, product version 2

### The novelist now writes the whole picture (story bible version 3)
- Every shot says who does what: `performance` (act, with, to, points, gesture, seconds) and `object_moves` (rolls, slides, falls, flies, swings, appears, vanishes, snaps).
- Every character has an age, height and build. Height becomes real body size in the video.
- Every place has a colour palette (never neon), 5+ background objects and 3+ named background people (baker, dog walker, kid on a scooter...). The checker blocks the video without them. An empty place needs a written reason.
- Stories over 45 s need two named side characters. An object that moves must be shown earlier. A verb in the words ("trims", "counts", "drags", "tries") needs a body doing it.
- `tools/novelist.py` runs the novelist as a fresh AI for tools with no helper agents (Codex, OpenCode, Antigravity, Claude). Version 2 bibles still work.

### New movement
- `struggle` (tries hard, cannot lift his shoes), `trim`, `push_lamp`, `dragged`, `pull`, `count` (arm jab and body twist per point). A shadow is its own figure, and the shadow hand is a real hand.

### Look
- Clear bright daytime sky, smooth Roblox houses and streets (pitched roofs, framed windows, shutters, flower boxes), phone-first framing. Never neon.
- New `sunset` colour grade: recolours the sky to violet, coral and orange and warms the town, without redrawing (`--only-post --grade sunset`).
- Previews are now 360x640 by default (much faster). `--profile preview` gives 540x960.

### Skills and docs
- `production/workflows/staging_playbook.md`: recipes per action and per genre (horror, comedy, romance, action, mystery, fantasy, sci-fi, school, survival, sports, cooking, mythology, kids, drama).
- The user's own sounds folder is part of the library. A "never neon" rule is in CLAUDE.md.

### Example video
- "The Ninth Streetlight" (`bounce/clips/ninth_lamp_rbx`), drawn at 1080x1920 in bright day and sunset looks.

### Known issues
- `test_commercial_gate.test_a_fully_cleared_clip_passes` fails until the new characters and sets are added to `assets/provenance_lock.json` (a rights review step).
- Finn and Mara are tinted existing outfits (stand-ins). Background people in the drawing step are still generic walkers; the named looks are not drawn yet.
- The Edge voice is flagged "rights unverified": videos are marked not cleared for publishing.
