---
name: oddtown-art-direction
description: LEGACY (Phase 1.1B design reviews only; not for routine production, which follows CLAUDE.md and production/cards/). Apply Oddtown Studio's visual design system when designing or reviewing animated characters, surfaces, sets, lighting, shots, effects, typography or sound.
---

> Legacy skill kept for the Phase 1.1B art-direction records it names (`docs/subphase_1_1b/`). For any current task run
> `python tools/oddtown.py route "<request>"` and follow `production/RULES.md` and the cards it lists; those win where this differs.

# Oddtown art direction

1. Open [Foundation](../../../docs/subphase_1_1b/FOUNDATION.md), the selected style specification and the assigned component handoff from the roadmap table. Check the current [approval registry](../../../docs/subphase_1_1b/APPROVALS.md) for the relevant baseline and inspect its evidence before editing.
2. Read the series brief and scene intent. Validate supported palette, light and capability overrides with the repository tool. Record the intended variation and which settings are still proposed.
3. Implement only the assigned phase. Reuse asset IDs and interfaces ([Phase 1A contracts](../../../docs/phase_1a/CONTRACTS.md): identity records in `assets/style02/cast/`, faces in `bounce/core/face_state.py`, hair/wardrobe/prop modules in `blender/`). A Style 02 actor is `"s02:<id>"` in a plan's cast; a missing asset must stay an error, never an upstream fallback. Confirm per-asset rights in the manifest for release candidates.
4. Render representative outputs and matched baseline comparisons. Read the visual-QA skill for render constraints and review evidence. Check phone-size legibility and regression against approved comparisons.
5. Report findings, limitations and evidence to the user. Update artistic status only from an explicit decision. Follow the current roadmap review gate before launching the next subphase.
