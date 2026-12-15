# Commercial-production gate and asset audit (2026-12-04)

Code: `bounce/core/provenance.py`. Tests: `tests/test_commercial_gate.py` (49, including one real Blender 3.6 run).
Records: `assets/manifest.json` (every cleared asset, its licence evidence and status) and `assets/provenance_lock.json`
(sha256 of the 186 cleared files that sit under a folder or wildcard entry; re-pin with `python bounce/core/provenance.py --lock`
only after a human has reviewed what changed). **Status: the gate was reviewed by Codex twice (`codex_review.md`); the fixes of
the second pass are tested but have not had a third independent look. No video has ever passed the gate end to end, because no cleared voice exists** (the
"fully cleared clip" test uses a fake manifest).

## How it works

Two modes. Both are stamped into every render record, every cache key and `out.provenance.json`.

| mode | what happens | default for |
|---|---|---|
| `commercial` | any avatar, file, font, voice or music that is unknown, restricted, uncleared or changed since clearing **stops the job** before Blender starts, and again inside Blender | `make_video.py final` |
| `diagnostic` | nothing is blocked, the problems are printed, the output is stamped `publishable_assets: false` | `preview`, `demo`, `check` |

`--mode commercial|diagnostic` overrides the default on `preview`, `final` and `post`
(`python make_video.py preview my_video --mode commercial` shows the commercial look, see "Fonts").

Where it bites (a bypass at one stage is caught by the next):

1. `story_render.py` (`provenance.preflight`) after the bake and before any render or encode, **per segment**: every avatar used
   must be `s02:<id>` with a cast record whose dependencies *and* the ids the loader builds (head, face, hair, outfit, accessories)
   are cleared; the set must be a cleared environment; **every face picture of every frame**, every `assets/models` prop id, and every
   file in `assets/sfx` and `assets/fonts` is checked; the narration must have `audio/voice_provenance.json` naming a cleared provider
   (a local model must also pin its model and voice-pack hashes: fail-closed) and `audio/vo_attest.json` binding the prepared
   `vo.wav` to the raw narration; any `audio/music.*` must match a manifest entry by sha256.
2. `blender_render.py`: a non-`s02:` avatar raises in commercial mode, and after the scene is built
   `provenance.check_blender` looks at **every image, font, sound, clip and library the scene really loaded**.
   A file passes only if a manifest entry covers it and is cleared, and if its pinned hash still matches.
3. Fonts: `sets_school.text` (3D board text) and `post.py` (captions) drop system fonts in commercial mode.
4. `make_voice.py` writes `voice_provenance.json` naming the provider that **really** made the file (the old code fell
   back from a failed first choice to another provider without saying so).
5. Cache: `mode` is part of the segment cache key and the post keys, so frames drawn in diagnostic mode are never reused
   for a commercial video. A stale `out.mp4` is re-stamped only by a run that passed the gate.

Files under a folder or wildcard entry must also be in the lock with the same bytes (so swapped artwork is caught), a
restricted/blocked entry always beats a broad grant, and face pictures generated at render time (`covers_unpinned`) are exempt.
Cleared means: status in `cleared-original, cleared-mit, cleared-cc0, cleared-ofl, cleared-cc0-verified-source,
cleared-royalty-free-no-resale, cleared-apache-2.0`, **and** a real file hash (not `pending-download`).
Source code under `bounce/ blender/ tools/ audio_tools/ docs/ tests/` is the engine (MIT upstream plus originals) and needs
no entry; every other file needs one (default-deny).

## What the Style 02 renderer really loads

Measured by running the unmodified renderer on blackboard_1b beat 6 (2 characters plus the teacher, classroom set) with
every Python `open()` and every Blender data-block recorded:

| loaded | files | provenance |
|---|---|---|
| cast records `assets/style02/cast/{kai,nora,vance}.json`, `classroom.json`, `docs/subphase_1_1b/tokens.json` | 5 | original |
| wardrobe textures `assets/style02/wardrobe/*.png` | 9 | original, drawn by `tools/build_wardrobe_textures.py` |
| face pictures `assets/style02/face_cache/<id>/*.png` | 6 | original, composed by `bounce/core/face_state.py` |
| posters `assets/style02/posters/*.png` | 2 | original, drawn by `blender/classroom_graphics.py` |
| geometry (head, hair, outfits, classroom, props) | 2187 objects, 194 materials | procedural, no file |
| fonts | Blender built-in, **`C:/Windows/Fonts/arialbd.ttf`** | built-in free; the Windows font has no record |
| anything from `assets/avatars*`, `models`, `anims`, `cache`, `stylized` | **0** | not touched |

### Findings

1. **System font in the Style 02 path (fixed).** `sets_school.text` tried `ARLRDBD.TTF` then `arialbd.ttf`
   (Microsoft fonts, not redistributable under any licence recorded here) before the bundled Montserrat. The board
   text, clock numerals and signs used Arial Bold. Commercial mode now uses only `assets/fonts/` (SIL OFL). Captions
   (`post.py`) use Fredoka (OFL) for the word and phrase styles and had system fallbacks for title/voice/scream: also fixed.
2. **Three Style 02 asset groups had no manifest coverage (fixed):** posters, the generated face art, the cast records.
   Added through `covers` patterns on the existing entries and one new entry (`posters-s02-classroom`).
3. **Legacy and Roblox-origin assets are default-denied.** Gate run over `assets/`:
   `avatars_classic` 145 files `restricted-roblox-terms`; `cache` 256, `models` 71, `anims` 2, `stylized` 7,
   `generated` 14, `textures` 7: no manifest entry, therefore blocked. Cleared: `style02` 436, `sfx` 142, `fonts` 3,
   `generated` 24 (face art).
   `assets/textures/*` is documented as ambientCG CC0 in `LICENSES.md` only; it is not used by the classroom and stays
   blocked until someone verifies the source pages.
4. **Procedural code from the upstream engine** (built-in sets, `blender/props.py`) is MIT and creates no files, so it is
   not a file-licence risk. It is still Roblox-*styled*. The gate only allows sets that have their own environment entry
   (today only `classroom`), which keeps Roblox-style upstream sets out of commercial work until someone decides they
   are original enough. (Cleared environment entries now include `classroom`, `school_library`, and `guild_rooftop`.)
5. **SFX.** Kenney is CC0. BigSoundBank is "free for commercial use, no raw resale": fine inside a mixed video, not
   fine in a sound pack. Every file in `assets/sfx` is pinned by the lock, so a stray or swapped sound is caught; attribution per
   file is by folder entry only (limit: `LICENSES.md` lists by pattern).
6. **Music.** The built-in bed (`mix.py`) is synthesised and original. Any `audio/music.*` file must be recorded by hash.
7. **Diagnostic assets stay usable.** `make_video.py demo` and anything with `--mode diagnostic` still render the Roblox
   cast; their output says `publishable_assets: false`.

## Designs modelled on the owner's pictures

The storybook designs (bram, liora, bolt, rook, vesper) and their places (school_courtyard, fantasy_market,
robot_workshop, voxel_market, gothic_library) are built by this repository's own code, but they copy the look of the
pictures in `production/styles/reference/`. Who holds the rights to those pictures is not recorded, so their manifest
entries are `candidate-pending-review` and `final` refuses any video that uses one (an unused one does not block
other videos). The pictures themselves are only targets to compare
against; nothing draws with them. Clearing them is the owner's call: they say the pictures are theirs to use, and that
statement goes in each entry's `license_evidence`.

## Narration providers

| provider | status here | why |
|---|---|---|
| Edge TTS (`edge-tts` package -> Microsoft Edge Read Aloud) | `blocked-unverified-rights`. **Previews and prototypes only.** | The package README gives no terms for the audio. The Microsoft terms page we tried (learn.microsoft.com ... tts-terms-of-use) returned HTTP 404, so nothing was verified. The package is an unofficial route into a browser feature, not a licensed API. |
| Kokoro-82M via `kokoro-onnx` | `candidate-pending-review` (the best local candidate) | Model card: Apache-2.0 weights, "welcome the deployment of the model in real use cases", no stated limits on audio. `kokoro-onnx` is MIT, `misaki` Apache-2.0. **Not cleared yet:** the two `v1.0` model files (`kokoro-v1.0.onnx` and `voices-v1.0.bin`) were downloaded on 2026-12-05 with user permission and hashed in `docs/phase_2/kokoro_review.md`, and remain unpinned in `voice_files` pending the user's clearance decision; the chosen voice's credit status (`am_michael` is not marked CC BY in VOICES.md) and `espeak-ng` phonemiser fallback licence remain unverified. The model card also lists CC BY 3.0 (Koniwa) and CC BY 4.0 (SIWIS) training data and "synthetic audio generated by closed TTS models from large providers". |
| ElevenLabs | `blocked-plan-terms-unrecorded` | Commercial rights depend on the subscription tier; none is recorded. |
| User's own recording (`--own-audio`) | `user-attested-own-recording` | Accepted by the commercial gate when `voice_provenance.json` carries a valid `rights_attestation` in the user's own words bound to the recording's SHA-256 (`make_video.py voice <clip> --own-audio <file> --rights "..."`). |

To clear Kokoro: review `docs/phase_2/kokoro_review.md`, confirm the user's explicit clearance decision, then set `voice-provider-kokoro` to `cleared-apache-2.0` and pin the two verified `sha256` values in `voice_files` before re-locking.
Providers stay interchangeable: `settings.json -> voice.provider`; the gate only reads the sidecar.

## Limits (not bugs, but not covered)

* The gate proves the **assets** are cleared. It does not prove the story, characters or voice are legally unique, and it
  never publishes: publishing needs the user's explicit approval.
* Procedural look-alikes: a Style 02 original that happens to resemble a Roblox item is a judgement call the gate cannot make.
* The Blender-side check sees file-backed data-blocks. Anything generated in code is trusted to be covered by the engine entries.
* Per-file SFX attribution is by folder.
* The voice sidecar (`voice_provenance.json`) and `vo_attest.json` are honesty records written by our own code, not tamper-proof evidence: anyone with write access to the clip can edit them (Codex finding 5, accepted).
* Segment frame integrity (Codex finding 10, closed): `bounce/core/segcache.py` now records and verifies per-frame SHA-256 `frame_digests` in `cache_key.json`, `bounce/run.py` discards leftover partial frames in commercial mode (`discard_untrusted_work`), and `bounce/core/facecheck.py` verifies `face_cache` PNGs pixel-by-pixel against fresh drawings. Accidental mixing of diagnostic and commercial frames is also blocked by `mode` in every cache key and `post_keys`.
* Fonts: board text in commercial mode is Montserrat, not Arial Bold. Preview in commercial mode to see what ships.
