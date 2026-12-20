# Short-form stories (40-60 s Shorts): the compact plan

For the scriptwriter and the novelist when the brief says `bible_mode: short`. The full guides stay the authority and are opened
when a story needs them: `production/writing/craft.md` (structure and dialogue), `production/writing/hooks_rehooks.md`,
`production/writing/motion_camera_pacing.md` (binding pace, body and camera rules), `production/writing/originality_review.md`.

## What every Short still needs (in any order, any shape)
- **A want and its reason**: who wants what, and why it matters to them now.
- **What can be lost**: known by the end of the first sentence.
- **An opening image that is already the story**: the wrongness, the rule, the longing or the meeting, moving in the first second.
  No fixed first line; "In this town..." is one template among many (`production/writing/town_formula.md`).
- **Causal turns**: each beat follows from the last ("but" / "therefore", never "and then"). Two or three turns fit in 50 s.
- **A feeling that changes**: name the feeling of each turn; it shows on a face and a body, not in an adjective.
- **A meaningful choice**: someone decides something that costs them.
- **An ending paid off from the first third**: no new rescuer; the last image echoes or answers the first.
- **Pictures on mute**: every line is something a viewer sees; each shot has an intent (what it tells the viewer).
- **Continuity**: names, looks, relationships and places stay what earlier shots and earlier episodes said
  (`python tools/universe.py context ...` gives the facts for a recurring cast).

Romance: the want is usually the other person; the obstacle is inside one of them or between them; the choice risks the
relationship; the payoff is a look, a touch or a line set up earlier. Leads are adults (R11 in `production/RULES.md`).

## The short bible (`bible_mode: short`)
Same files and the same production.json as the full bible, with less prose and one extra block:
- novel.md is a compact story plan in prose (at least as many words as the narration, 120 minimum), not a light novel;
- production.json gets `"story"`: `want` (`{"<character id>": "what and why"}`), `stakes`, `hook`, `turns` (two or more
  sentences linked by but / therefore / so / because), `feelings` (two or more, changing), `choice`
  (`{"who": "<character id>", "what": "the decision and its risk"}`), `ending`, `payoff` (what from the first third it pays off),
  `continuity` (facts from earlier episodes, `[]` when none);
- every shot gets `"intent"`: what this shot tells the viewer (its own, not the narration repeated).
`python tools/oddtown.py bible check <name>` checks the structure and types only; whether the story is good stays a judgement
for the producer and the user. Long-form and anything over 90 s use the full bible.
