# Oddtown Studio — Development Roadmap

## Character Style Priorities
- **FIRST Launch Priority**: Style 02 — Roblox-like characters (independently designed / commercially cleared)
- **SECOND Launch Priority**: Style 05 — Voxel characters
- **THIRD Launch Priority**: Style 06 — Faceless characters
- **Future Styles**: Style 01 (Blocky), Style 03 (Fantasy), Style 04 (Robotic — *The Forbidden Protocol* is an optional future series)

## Phase 1 Recovery Subphases (Target: >= 9/10 User Approval per Component)
- **Subphase 1.1 (`subphase-1.1-head-face`, `282a776`)**: Head and face candidate evidence. C1 recommended and C2 retained for user review.
- **Subphase 1.1B (current, `subphase-1.1b-art-direction`)**: [Visual identity and production design system](subphase_1_1b/FOUNDATION.md). Review the proposed design system and character direction before starting 1.2.
- **Subphase 1.2**: [Expressions and facial animation](subphase_1_1b/FACE_1_2.md).
- **Subphase 1.3**: Hairstyles.
- **Subphase 1.4**: Clothing and accessories.
- **Subphase 1.5**: Character personality and body language.
- **Subphase 1.6**: Environment layout.
- **Subphase 1.7**: Furniture and environmental details.
- **Subphase 1.8**: Materials and textures.
- **Subphase 1.9**: Lighting and atmosphere.
- **Subphase 1.10**: Cinematography and composition.
- **Subphase 1.11**: Integrated animation and visual quality review.
- **Subphase 1.12**: Approved asset expansion and production integration.
- **R1 (independent technical workstream)**: Host desktop EEVEE rendering recovery.

## Phase 1A (`phase-1a-character-world`): Subphases 1.2 to 1.7 consolidated
Built and awaiting user review: layered faces, five hairstyles, three outfits and accessories, character movement
profiles, rebuilt classroom and props. Report: [phase_1a/REPORT.md](phase_1a/REPORT.md). Nothing is user-approved yet.

**Next (not started):**
- Phase 1B: materials and textures, lighting and atmosphere, cinematography, animation refinement.
- Idea-to-video flow (owner goal, 2026-12-02): idea, script, asset gap check, build what is missing into a reusable
  catalogue, render, with minimal model usage. Order against 1B to be decided by the owner.

## Completed Milestones
- **Phase 0 (`cd8df63`)**: Standalone repo cloned (`709befb`), hardware/Blender diagnosed, pipeline audited.
- **Phase 0.5 (`3422b5d`)**: Early Style 01 Blocky prototype (`stylized_import.py`), host EEVEE batch scripts.
- **Phase 1 Draft (`9b977db`)**: First Style 02 prototype (`style02_import.py`), floor-planned classroom & AgX lighting — user review triggered incremental 1.1–1.12 recovery.
