# Phase 3B implementation report: romance production and original universe (21 Dec 2026)

Branch `phase3b-romance-universe` (from main 15ce73a). Draft PR; nothing merged, published or approved.

## Owner decisions still open
1. **Elio and Iris designs (iteration 2).** Not approved, not locked. Records stay `production-candidate-unapproved`;
   `assets/manifest.json` is byte-identical to main. Review renders come from the Colab notebook.
2. **Commercial assets.** Hair, outfits, the R6-10joint rig and the lead faces get manifest entries only after (1).
3. **Expensive or full-resolution renders and the pilot.** The pilot preview is planned after (1); no final render ran.
4. **Merging** the PR.

## What was built
| Area | Where | State |
|---|---|---|
| Review fixes: one commercial gate for every entry point; fixture-based tests | `core/commercial_gate.py`, `tests/test_phase3b_gate.py` | done, CI green |
| Two adult leads, registry that grows by record | `assets/style02/cast/{elio,iris}.json` | iteration 2 built, awaiting review |
| Outfits: casual, date, fantasy per lead, own geometry, signature accessories | `blender/style02_outfit_kit.py`, `assets/style02/outfit_configs/` | built; coat tails and skirts per thigh |
| Jointed elbows and knees, baked once, same in both renderers | `core/anim.py`, `blender/style02_cast.py split_limbs`, `tools/export_glb.py` | done; GLB nodes checked |
| Physical interactions (hug, hands standing/walking, head on shoulder, support, catch, give, reach after) | `core/contact.py`, `moves/interact.py` | done; contact reports below |
| 12 feelings, alive layer, SNAPPY / CINEMATIC / FANTASY profiles, eye contact | `moves/emote.py`, `alive.py`, `profiles.py`, `gaze.py` | done |
| Phone-readable faces (8 named feelings measured distinct) | `core/face_lead.py` | done |
| Environments: residential street + home, romantic square, modular fantasy town; day, sunset, night | `bounce/render/setlib/{rowan_lane,rowan_home,petal_square,lanternfall}` | built (build-checked, renders on Colab) |
| Story shape, retention checks, genre pacing, shot grammar, light and atmosphere, music and foley layers | `core/romance.py`, `tools/foley.py`, `render/fx.py` (motes `fall`) | done |
| Audio policy: Edge TTS diagnostic only; Fish Audio, ElevenLabs, Google voices need usage evidence | `core/provenance.py`, manifest (unchanged) | already enforced; Google AI Flow needs its own entry when the owner chooses it |
| Three.js: jointed leads per outfit, new sets registered | `core/glb_assets.py`, `registry.json` | exports checked; drawing unverified |
| Renders on Google Colab, Cycles GPU fallback | `tools/colab/oddtown_phase3b_colab.ipynb`, `blender/cycles_gpu.py` | ready |
| Visual validation A (hug, hands), B (catch), C (dialogue in Petal Square), portraits, duo | `bounce/scenes/p3b_interactions.py`, `p3b_showcase.py` | baked; frames from Colab |

## Measurements (this cloud workspace, no rendering)
- **Contact accuracy (studs, worst frame at full weight):** hug 0.16, catch 0.22, hands while walking 0.26, duo held hands
  0.11, shy self-touch 0.20 (was 0.73 before the cold-start retry). Floating, sinking and forearm-through-torso frames: 0.
- **Geometry budget per lead with hair (triangles / objects):** Elio casual 53.7k / 117, date 51.4k / 95, fantasy
  57.1k / 165; Iris casual 49.9k / 91, date 48.0k / 89, fantasy 52.6k / 132. Stitches and embroidery leaves are one mesh
  per line, so detail adds triangles, not draw calls. Materials are the existing token materials plus a weave bump.
- **Sets (triangles, lights at night):** rowan_lane 19.4k / 4, rowan_home 2.6k / 4, petal_square 25.9k / 9,
  lanternfall 23.2k / 12 (floating lanterns glow without lamps, for the HD 4600).
- **Instruction size (bytes an agent reads, `tools/context_budget.py`, base 15ce73a):** request A 39.9 KB (unchanged,
  under the 40 KB budget), B 42.7 KB (was 42.8), C 37.6 KB (was 37.5), D 14.4, E 15.2, F 18.0 (unchanged). The romance
  routing text was folded into the existing genre file rather than added as a new one.
- **Tests:** 676 run, 15 skipped; the only error is `test_phase_1a.GentleGpu` needing OpenCV, which this workspace does
  not install (CI has it).

## Not done yet, and why
- Rendered review images, previews A-C, Blender vs Three.js parity and per-frame timings: these run on the owner's Colab
  (the owner moved Blender rendering there on 21 Dec). The parity batch is opt-in because it installs Node and Chromium.
- PC performance on the i7-4790 / HD 4600: needs a short budgeted run on the PC with the owner's go-ahead.
- 60-80 s pilot: planned with `romance.template(...)` once the designs are approved; preview first, no final.

## Not claimed
Nothing here predicts reach or guarantees views. The retention checks catch known causes of early swipes only.
