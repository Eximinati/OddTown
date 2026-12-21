# Character, Comedy, Drama & Romance Genres
Covers: **Comedy**, **Romance**, **Emotional drama**, **School life**, **Slice of life**.
Status: **verified** for Emotional drama + School life (Test A `present_roll`); **tooled** for Romance (Phase 3B); **outline** for Comedy, Slice of life.

## Core Rules & Story Structures
- **Comedy:** literal premise -> Rule of Three (normal -> absurd -> impossible) -> deadpan `reaction` -> crisp button.
- **Romance:** two wants + an awkward obstacle -> a shared small moment -> near-miss or honest gesture -> shifted dynamic. Leads are adults (R11, `production/RULES.md`); gentle, non-sexual. Plan with `bounce/core/romance.py` (`template`, `shots`, `check`, `light`, `sound`; genres romance, romantic-fantasy, romcom): hook, touch in the first third, payoff by 85 %, loop. Touch: `moves/interact.py`; feelings `moves/emote.py`; eye contact `moves/gaze.py`. Sets: rowan_lane, rowan_home, petal_square, lanternfall. Elio and Iris are not approved yet: diagnostic previews only. Never promise views.
- **Emotional drama:** everyday ritual hiding grief/guilt -> outside pressure cracks it -> a costly, vulnerable choice -> quiet changed state.
- **School life:** familiar school ritual -> social stakes beneath it -> a choice in front of peers -> lasting shift.
- **Slice of life:** low-stakes goal -> small detour or friction -> unexpected warmth -> gentle closing image.

## Common Mistakes
- Explaining the joke in narration; unearned crying or shouting; actors standing in lines while the narrator talks.
- Rapid 1 s cuts on quiet emotional beats that need 2.5 s restraint.

## Hooks & Information Reveal
- **Hooks:** a social rule pushed slightly too far; two characters staring across a prop; a gesture that contradicts the line.
- **Reveals:** emotion through posture, `gaze`, `blush`/`tear`, and what a character *refuses* to put down.

## Character Motivations & Pacing
- Belonging, pride, unspoken affection, grief, fairness, everyday dignity.
- **Pacing:** comedy 0.8-1.5 s reaction cuts + 0.3 s deadpan pause; drama/romance hold `medium_close` / `two_shot` 2.5-3 s on key choices (romance.py GENRES).

## Visual, Camera, Sound & Lighting Direction
- **Camera:** `two_shot` for chemistry; `close` for `gaze` shifts and `tear`/`blush`; `pull_back` to isolate or include.
- **Sound:** bell/chalk/chair foley for school life; restraint on music (sparse warm notes, or silence for drama).
- **Lighting:** `bright_everyday` (routine), `comedy` (high-key), `warm_afternoon` (nostalgia/romance), `emotional_closeup` (faces).

## Suitable Endings & Continuity Requirements
- **Endings:** callback punchline (comedy); a small honest token kept or exchanged (romance/drama); routine resumed, slightly changed.
- **Continuity (mandatory):** outfits stay consistent (`assets/style02/cast/*.json`); relationship shifts and recurring props in `series/<id>/characters.json`.
