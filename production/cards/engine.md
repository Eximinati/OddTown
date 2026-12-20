# Card: engine maintenance (code, tests, tools)

Scope: the change asked for, with a test. Episode assets stay out of engine commits (R6).

1. Reproduce first: the failing command, test or still. Read the code you change, not the manuals.
2. Tests: `python -m unittest discover tests` (no Blender, no GPU, no renders) and `python tools/character_status.py --check`.
   CI runs both on Linux and Windows (`.github/workflows/tests.yml`).
3. Map of the engine: `bounce/ENGINE.md`; interfaces: `docs/phase_1a/CONTRACTS.md`; known decisions: `docs/ARCHITECTURE_AUDIT.md`.
4. Anything under `bounce/render/`, `blender/` is part of the render cache key: finish such edits before any render (R8).
5. New engine capability for a story is reported and approved first (R6); unrelated refactors are out of scope.
6. Never weaken a gate, an approval check or a licence status to make a test pass (R1, R7).

Renderer-specific problems: add `render_blender.md` or `render_threejs.md`. Machine setup: `.claude/skills/setup/SKILL.md`.
Gates: R1, R3, R6, R7, R8, R9.
