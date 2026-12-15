---
name: oddtown-visual-qa
description: Review animation stills and contact sheets, compare visual regressions, audit asset clearance and prepare evidence for Oddtown approval.
---

# Oddtown visual QA

1. Use [the approval registry and review rubric](../../../docs/subphase_1_1b/APPROVALS.md); inspect the last relevant approved or documented baseline. Match camera, pose, lighting, exposure, grade and resolution in evidence comparisons, and state controlled differences.
2. EEVEE renders where the shell has a real desktop GPU session (verify with one frame). Antigravity's sandbox cannot; use Cycles CPU there. Count frames actually written, never frames requested. Each render folder gets `render_record.json` (commit, view transform, assets): keep it with the evidence. Run `python -m unittest discover tests` before reviewing.
3. Inspect the assigned component at shot scale, at phone size and from angles that expose likely failures. For production animation also check frame timing, sound/voice alignment, foot contact and captions. Run the clip check where applicable and verify asset and dependency rights in the manifest.
4. Report technical results and visual findings with paths, unresolved issues and comparison settings. Only record approval after a scoped user decision.
