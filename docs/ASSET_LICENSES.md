# Oddtown Studio — Asset Licensing & Commercial Clearance

## Policy
- Publishable monetized videos must use only verified CC0, public domain, permissively open-source (MIT/Apache-2.0/SIL OFL), or original studio-created assets.
- Upstream Roblox avatar meshes/clothing (`assets/avatars_classic/*`, `assets/models/*`) belong to Roblox and their respective creators; keep them strictly isolated from original Oddtown commercial IP (`Oddtown — The Forbidden Protocol`) unless explicitly operating under Roblox's applicable terms.
- No unknown-license assets may enter publishable renders.

## Verified Sources & Licenses

| Category | Source | License | Commercial Use | Attribution Required | Evidence / Notes |
|---|---|---|---|---|---|
| Engine Code & Docs | `CocajolaOffical/town-story-engine` (`709befb`) | MIT License | Yes | Keep MIT notice (`LICENSE`) | Verified in `LICENSE` & `README.md` |
| Character Pack (Planned Oddtown) | Quaternius — Animated Robot Pack (`quaternius.com/packs/animatedrobot.html`) | CC0 1.0 Universal | Yes | No | Verified on `quaternius.com` & itch.io; `.blend`/`.fbx`/`.gltf` |
| Sci-Fi Props (Planned Oddtown) | Quaternius — Sci-Fi Essentials Kit (`quaternius.com/packs/scifiessentialskit`) | CC0 1.0 Universal | Yes | No | Verified on `quaternius.com` & itch.io |
| Modular Buildings & Props | Kenney — City Kit Suburban, City Kit Commercial, Furniture Kit (`kenney.nl`) | CC0 1.0 Universal | Yes | No | Verified on `kenney.nl` |
| PBR Textures & HDRIs | Poly Haven (`polyhaven.com`) & ambientCG (`ambientcg.com`) | CC0 1.0 Universal | Yes | No | Verified official license pages; ground textures already bundled from ambientCG |
| Sound Effects (Bundled) | Kenney Impact/RPG/Interface (`assets/sfx/step_*`, `hit_*`, `punch*`, `metal*`, `ui_*`) | CC0 1.0 Universal | Yes | No | `assets/sfx/LICENSES.md` |
| Sound Effects (Bundled) | BigSoundBank (`assets/sfx/bodyfall_*`, `whoosh_*`, `door_*`, `amb_*`) | Royalty-Free Commercial | Yes (do not resell raw audio) | Not required | `assets/sfx/LICENSES.md` |
| Caption Fonts | Fredoka (`assets/fonts/Fredoka-var.ttf`), Montserrat (`Montserrat-800/900.ttf`) | SIL Open Font License 1.1 | Yes | Keep OFL notice if redistributed | Bundled in `assets/fonts/` |
| Offline TTS (Candidate) | Kokoro (`hexgrad/kokoro`, `kokoro-onnx`) | Apache-2.0 | Yes | Apache-2.0 notice | Verified GitHub `hexgrad/kokoro` |
| Forced Alignment (Candidate) | `SYSTRAN/faster-whisper` / `pocketsphinx` | MIT / BSD-style | Yes | Keep license notice | Verified GitHub `SYSTRAN/faster-whisper` |
| Blender MCP (Evaluated) | `ahujasid/mcp-for-blender` | MIT License | Yes | MIT notice | Deferred (native `bpy` CLI suffices) |
| Custom Classroom Set | Oddtown Studio (`bounce/render/setlib/classroom.py`, `lighting_presets.py`) | Original (MIT-compatible) | Yes | N/A | Procedural Blender Python geometry & AgX lighting presets |
| Style 01 Blocky Prototype (Preserved) | Oddtown Studio (`blender/stylized_import.py`, `blender/stylized_faces.py`) | Original (MIT-compatible) | Yes | N/A | Preserved early Style 01 Blocky prototype (not used as Style 02) |
| Style 02 Production Character Pack | Oddtown Studio (`blender/style02_import.py`, `style02_faces.py`, `style02_textures.py`) | Original (MIT-compatible) | Yes | N/A | Independent capsule head, curved Bezier hair, 3-family x 18 expressions, hybrid UV outfit atlas (zero Roblox IP) |
| Style 02 Classroom Graphics & Posters | Oddtown Studio (`blender/classroom_graphics.py`, `assets/style02/posters/*`) | Original (MIT-compatible) | Yes | N/A | Original procedural Science poster, daily schedule, analog clock dial |
| Edge TTS (`edge-tts` — Unofficial) | Microsoft Consumer Endpoint | Proprietary / Gray Area | **Avoid for Commercial Scale** | N/A | Prototype-only; replace with local `kokoro-onnx` (Apache-2.0) for commercial Shorts/episodes |


## Commercial gate (2026-12-04)

The manifest is now enforced by code: see `docs/phase_2/commercial_gate.md`. Edge TTS is blocked for commercial use, Kokoro is a
candidate pending review, system fonts are not allowed, and `assets/provenance_lock.json` pins every cleared file under a folder entry.
