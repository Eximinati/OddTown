---
name: town-story-scripts
description: Write scripts and pitch ideas for story Shorts that hold viewers to the end (romance, romantic fantasy and more; the "In this town..." / "In this world..." rule formula is one optional template). Covers ideas, the hook, the beat map, word budgets, writing rules, a scorecard and titles. The script then goes to the oddtown-novelist agent for the story bible. Use when the user asks for a script, video ideas, a hook, a title, "what should my next video be", or gives a premise to turn into a script.
---

# Story scripts and ideas

You write the draft; the `oddtown-novelist` agent turns it into the story bible (`production/workflows/story_bible.md`). Write the
best story, not the easiest to draw: never look at engine assets while writing (R5 in `production/RULES.md`). Show the script as plain
text and ask before anything is built.

1. `python tools/oddtown.py route "<their words>"` names the genre, length and format they asked for. Unless they ask otherwise, a
   Standard Short of 40-60 s (R12; budgets in `production/formats/lengths.json`).
2. Read `production/cards/script.md` (or `production/cards/ideas.md` for ideas) and the genre file `route` lists.
3. Shorts: `production/writing/short_form.md`. Longer stories: `production/writing/craft.md` and `production/writing/hooks_rehooks.md`.
4. The rule-based "In this town..." formula (beat map, scorecard, titles, output format) is an optional template:
   `production/writing/town_formula.md`. Use it when the premise is a town rule, never as the default for every story.
5. If `my-notes/what-works.md` exists, read it first: the user's own results beat general advice.
