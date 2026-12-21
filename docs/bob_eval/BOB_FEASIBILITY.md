# Bob as an optional asset generator: feasibility report

Date: 21 December 2026. Branch `bob-evaluation` (experiment only, not merged). Phase 3B was not touched.

**Recommendation: do not integrate Bob.** On the same three briefs it makes assets far faster than a fresh Blender
process, but asset creation is already sub-second and cached in OddTown, and Bob's assets do not make scenes cheaper to
render. Its real advantage is material and boolean quality on round, metal and glass props, and that is better won by
adding metallic and transmission to our own material helper (an engine change that needs your yes under R6).

All numbers below come from a **cloud machine** (4-core Xeon 2.3 GHz, Linux, Blender 4.0.2, Cycles on the CPU).
The PC numbers (i7-4790, Windows, Blender 3.6 EEVEE) need one run on your PC: `tools/bob_eval/README.md`.

## What Bob is

- A headless modeller, path tracer and GLB/STL/OBJ exporter driven by a short script language (`.pipe`), built for AI
  agents: each part comes back with checks (closed solid, pieces, holes, size, near-misses) so an agent can fix itself.
- One static 64-bit **Linux** binary of 1.1 MB, no dependencies. Written in "Rattle"; we could not rebuild it from
  source (the toolchain was not available), so in practice we trust the published binary.
- Version reviewed: 1.0.2, commit `cdb2613`, released 21 December 2026 by a single maintainer; 601 commits.

## License and risks

- **MIT**: free for commercial use. It ships no models, so everything it makes comes from our own scripts, and
  nothing changes for OddTown's commercial approval or provenance records (left untouched).
- **Pinned and checked**: the repo's `dist/` binary and the `v1.0.2` release asset are byte-identical, SHA-256
  `052839be…c711`. Under `strace` with networking disabled it only opened the script, wrote the GLB and exited: no
  network, no other programs, no other files. The optional Blender add-on runs only the Bob binary.
- **Installer risk**: `install.sh` / `install.ps1` fetch the newest build with no checksum, edit PATH and write an
  unpinned agent skill into `~/.claude/skills`. The README's manual, pinned install avoids all three.
- **Young, fast-moving project** with one maintainer: pin by hash, never "latest".

## Fit for your PC

- **Windows needs WSL.** Bob does not run natively; WSL 2 adds its own memory use on a 16 GB machine where free memory
  already falls below 1 GB during renders. Run Bob steps outside render time and `wsl --shutdown` afterwards.
- **CPU**: the binary uses AVX2, FMA and BMI (all on the i7-4790), no AVX-512. On an emulated Haswell CPU, all three
  assets came out byte-identical to the cloud build, and three of four test renders finished. One emulated render
  stopped once with an illegal-instruction error and did not happen again; confirm on the real PC.
- **Memory**: Bob peaked at 19-28 MB per asset (29 MB for all three in one process), against about 230 MB for Blender.
- The GPU is not involved: Bob's renderer is CPU-only (the CUDA build needs an NVIDIA card).

## Comparison (cloud machine)

Same briefs, sizes and layout in both systems (scripts in `tools/bob_eval/`). Renders: the GLB from each system
imported into Blender with identical camera, lights, world, 540x960 (park 960x540), Cycles 32 samples, no denoise.

| asset | measure | Bob | OddTown kits (Blender) |
|---|---|---|---|
| townhouse | cold: new process, build, GLB written (s) | 0.014 | 0.78 |
| | warm: modelling in a running process (ms) | 12 | 49 (+156 GLB export) |
| | peak RAM, cold run (MB) | 19 | 233 |
| | triangles / mesh objects / materials | 7,032 / 19 / 19 | 14,398 / 131 / 25 |
| | GLB size (KB) | 437 | 628 |
| | render 1 copy / 12 copies (s) | 5.4 / 4.6 | 5.3 / 4.5 |
| | render peak RAM, 12 copies (MB) | 280 | 332 |
| hourglass | cold (s) | 0.14 | 0.89 |
| | warm modelling (ms) | 126 | 49 (+101 export) |
| | peak RAM, cold run (MB) | 28 | 232 |
| | triangles / mesh objects / materials | 48,394 / 7 / 7 | 35,832 / 50 / 8 |
| | GLB size (KB) | 1,279 | 694 |
| | render 1 copy / 12 copies (s) | 7.7 / 8.7 | 6.1 / 7.9 |
| | render peak RAM, 12 copies (MB) | 287 | 299 |
| park set | cold (s) | 0.047 | 0.84 |
| | warm modelling (ms) | 43 | 131 (+192 export) |
| | peak RAM, cold run (MB) | 19 | 233 |
| | triangles / mesh objects / materials | 20,588 / 10 / 10 | 28,516 / 147 / 11 |
| | GLB size (KB) | 850 | 598 |
| | render 1 copy / 12 copies (s) | 5.4 / 4.9 | 5.7 / 5.4 |
| | render peak RAM, 12 copies (MB) | 283 | 346 |
| all three | script size, est. tokens (Bob / ours) | 4,179 | 3,506 |
| | instructions an agent reads first, est. tokens | 817 (`bob spec`) | about 1,500 (kit signatures), 17,000 (kit source) |
| | Bob's own path tracer, same sizes at 32 samples (s) | 2.9 to 7.9 | n/a |

Token counts are estimates (bytes / 3.6), not the model's tokenizer. Render times vary about ±10 % between runs on this
shared machine, and the 12-copy shots use a wider camera, so they can render faster than one copy. Raw results: `docs/bob_eval/cloud_results/`.

## What the numbers mean

1. **Creation time**: Bob is 6 to 56 times faster cold, because it skips Blender's start-up. Warm, both take well under
   0.4 s per asset including export. OddTown already caches exported GLBs by content key (`bounce/core/glb_assets.py`),
   so this saves seconds per new asset, not per video.
2. **Scene render cost**: no meaningful change. Render time stayed within noise for the house and the park; Bob's
   hourglass is slower (refractive glass, 35 % more triangles). With 12 copies Bob's GLBs used 4 to 18 % less render
   memory, from having fewer objects, which we can get ourselves by merging parts per material at export.
3. **Visual quality**: Bob is clearly better on the hourglass (real metal, clear glass, twisted posts, exact booleans);
   the house and park look much the same. Our kit adds brick detail Bob's version lacks. See the contact sheet.
4. **Tokens**: about the same. Bob's real advantage for agents is the self-checks, which caught two layout mistakes in
   our scripts before any render.

## Checks asked for

- **Material conversion**: Bob's GLB keeps metallic, roughness, emission strength, glass transmission and IOR. Its
  procedural shaders (wood, brick and so on) become flat base colours in the GLB, with their settings stored in the
  material extras; Bob's Blender add-on rebuilt the bench wood as an editable 39-node material. Our kit has no metallic
  or transmission at all, so its brass reads as painted plastic and its glass is opaque.
- **Pivots**: Bob's `group(..., pivot=)` becomes a parent node at the pivot (bench at x = -2.2 and so on); the add-on can
  move each part's origin to its base. Our kit props have one root at the origin, but the house came out as 131 loose
  objects with no root, which a reusable asset would need fixed.
- **Scale and axes**: both in metres, Z up, converted to glTF Y up the same way; the townhouse bounds match exactly.
- **Caching**: Bob's GLBs were byte-identical across 5 runs and on the emulated i7-4790, so "script hash + binary hash"
  is a safe cache key. Blender's exports differed byte-wise between runs; our cache keys on inputs, so both work.
- **Blender import**: Bob's GLBs import cleanly with Blender 4.0's standard importer and with Bob's add-on. Blender 3.6
  should read the same glTF extensions; PC step 4 confirms it.
- **three.js import**: not run here, because installing three in this machine needs your yes. The GLBs use only
  extensions three.js r187 supports (lights, emissive strength, transmission, IOR). Bob's GLBs have no UVs (neither do
  our kit's), and a `--scene` GLB carries its own camera and lights, which our loader would have to drop. PC step 5
  confirms it.
- **Characters, rigs, animation and approvals**: untouched. Bob was only used for static props and buildings.

## When this would change

Bob becomes worth a second look if we start needing many one-off hero props with real booleans, sweeps and metal or
glass (jewellery, clockwork, magic items) that the box-and-loft kits cannot do. Even then, the cheaper step is to add
`metallic` and `transmission` to `sets.mat` / `proplib._m`.

## Follow-up: metal and glass in our own kits

You chose to add metal and glass to our materials instead of using Bob. Branch `materials-metal-glass` (its own draft
PR) gives `sets.mat`, `proplib` and `set_kit` two options, `metallic=` and `glass=`, both off by default. Re-made with
them (`blender_assets.py --finish metal_glass`), our hourglass now has real brass and clear glass with the sand showing
through, close to Bob's; Bob's twisted posts and thin glass shell are still a little finer.

Hourglass render time, median of 3, cloud machine, same camera, lights and 32 samples
(`cloud_results/hourglass_metal_glass.json`):

| renderer | Bob | our kits before | our kits with metal and glass |
|---|---|---|---|
| Cycles (CPU) | 8.2 s | 7.0 s | 8.3 s (+19 %) |
| legacy EEVEE (Blender 4.0, software OpenGL) | 7.0 s | 3.7 s | 6.2 s (+67 %) |

Glass costs extra render time; metal alone costs nothing measurable. On legacy EEVEE the cost comes from screen-space
refraction, which is turned on only in scenes that contain glass. The EEVEE figure here ran without a GPU, so the PC's
own number may differ.

## Visuals

In the project folder `oddtown-bob-eval/`: `assets_side_by_side.png` (each asset from both systems, same camera and
renderer, plus Bob's own render), `scene_cost_x12.png` (12 copies of each), `hourglass_metal_glass.png` (the follow-up), `renders/` (each picture) and `evidence/`.
