---
name: oddtown-scene-builder
description: LEGACY (Phase 1.1B design reviews only; not for routine production, which follows CLAUDE.md and production/cards/). Build reusable Blender environments in bounce/render/setlib with functional blocking, camera cutaways and grounded visual design.
---

> Legacy skill kept for the Phase 1.1B art-direction records it names (`docs/subphase_1_1b/`). For any current task run
> `python tools/oddtown.py route "<request>"` and follow `production/RULES.md` and the cards it lists; those win where this differs.

# Oddtown Scene Builder

1. Follow the oddtown-art-direction skill and read [Look and sets](../../../docs/subphase_1_1b/LOOK_AND_SETS.md). For the classroom, use [its design record](../../../docs/subphase_1_1b/SAMPLES.md#classroom--blackboard-10s) and match the assigned layout or detail subphase.
2. Coordinates: the story camera sits on +Y looking toward -Y, so the teaching or hero wall goes at -Y ([contracts](../../../docs/phase_1a/CONTRACTS.md)). List furniture footprints as `obstacles` in the set JSON and run `python tools/check_clearance.py <clip>`; `make_video check` only tests actors against each other.
3. Block the plan, actor paths, furniture contact, door/window positions and camera corridors. Store indoor spots and lanes in the existing set JSON. Use cutaway walls and occluder props via the existing set interfaces.
4. Apply material and geometry choices for the selected style. Check individual assets and dependencies in the existing manifest. Stage signs of use around actions; test surfaces and light at the intended shot distance.
5. Run the applicable clip check and inspect matched diagnostic stills. Document and present the change for user review.
