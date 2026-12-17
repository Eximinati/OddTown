# Acting, effects, lighting

The dictionary of feelings -> face, pose, gesture, shot and sound is `performance.md`, next to this file.

**Acting:** face = emotion name (`oddtown.py assets --category expression`): intensity 0-1, gaze x5, blink, accents; body = verbs (`--category animation`),
`pose` with channel dicts for custom postures; persona offsets live in `bounce/moves/persona.py`. Show feeling with a held beat and a small action, not a
pile of faces. Student faces are small in wides: tell it with posture and a prop; use a close-up only when the face carries the beat.
**Effects** (`--category "visual effect"`): glow (aura; needs z above head, scale ~2, intensity ~1.4-2 to be visible in a wide), glyph_burst, shockwave, motes,
light_pulse, vanish_burst, appear_burst, clock, time_reset. Always check a still: an effect that cannot be seen is not an effect.
**Lighting presets** (`--category lighting`): choose per beat by mood; a preset change is a segment redraw. `night_interior` makes blue glows readable;
daylight presets wash them out.
**Signs/chalk:** `sign` text with `write` seconds; keep a word to ≤ 8 letters at the board's width; check the TEXT problem and the still (a clipped "ABSENT" is wrong).
