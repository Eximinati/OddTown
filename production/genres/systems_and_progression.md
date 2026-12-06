# Systems, Progression & Power Genres
Covers: **System & LitRPG**, **Progression fantasy**, **Superpowers**, **Magical discoveries**. Status: **outline** (fx library verified; heavy RPG UIs or fantasy casts need custom props/styles).

## Core Rules & Story Structures
- **System & LitRPG:** Show the rule/prompt visually -> reveal a quirky limitation or hidden penalty -> protagonist exploits the loophole under pressure -> upgrade or survival triggers a higher tier of consequence.
- **Progression fantasy:** Establish a clear baseline weakness -> measurable trial -> deliberate sacrifice/discipline -> earned breakthrough (never a free gift) -> new horizon of challenge.
- **Superpowers:** Ordinary setting + one specific power with an awkward cost -> hiding or testing it -> public crisis forces use -> cost lands visibly.
- **Magical discoveries:** Sense of wonder through an ordinary object behaving impossibly -> careful experiment -> unexpected side effect -> rule discovered that changes how the world is seen.

## Common Mistakes
- Endless stat-sheet narration ("Level 2, +5 strength") that stalls visual action.
- Powers with no clear cost, limit, or visual tell.
- Generic glowing hands for every ability instead of distinct colour/motion/effect recipes.

## Hooks & Information Reveal
- **Hooks:** A warning sign or chalk prompt only one character sees; a floating counter/glow over someone's head; an ordinary prop levitating or failing physics in second 1.
- **Reveals:** Show the rule working on a small harmless target first, then reveal what it costs on a person at ~40%.

## Character Motivations & Pacing
- Curiosity, protecting an underdog, or escaping an unfair system rule.
- **Pacing:** Crisp cause-and-effect beats; escalate from small test -> risky test -> decisive commit.

## Visual, Camera, Sound & Lighting Direction
- **Visuals:** Separate world-space prompts (`sign` / chalk / prop) from narration captions; pair `glow`, `glyph_burst`, `motes`, `light_pulse`, `appear_burst`, `vanish_burst`.
- **Camera:** `low_angle` on breakthrough; `insert` on the triggered prop; `reaction` close-up on bystander faces (gaze tracking the effect).
- **Sound:** Distinct tonal cue per trigger; avoid over-stacking impacts—leave 0.3 s breathing room so the chime or pulse lands.
- **Lighting:** `magical_discovery` or `night_interior` so blue/gold glows remain legible without blowing out faces.

## Suitable Endings & Continuity Requirements
- **Endings:** New capability unlocked at a visible price; hidden tier revealed; rule broken/rewritten.
- **Continuity (mandatory):** Pin exact effect recipe (colour, intensity, target), exact power limits, and current tier/unlock state in `series/<id>/world-rules.json` and `series/<id>/continuity.json`.
