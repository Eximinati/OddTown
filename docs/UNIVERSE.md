# Recurring universe: the minimum lookup (Phase 1A)

The channel's recurring cast lives as plain JSON files in one folder per universe. `tools/universe.py` reads them and gives a story
only what it needs. No database, no vector search, no AI service: a few hundred small files are read in milliseconds, and the
owner can open and edit every one. A database is worth considering only if a measured lookup gets slow or the pack cannot stay
inside its budget; neither is true at this size.

Nothing is filled in yet: the owner creates the recurring cast (names, ages, families, places). The format and the tool are ready.

## Files

See the docstring of `tools/universe.py` for every field. In short: `universe.json` (rules, story "now"), `characters/<id>.json`
(identity, birth date, voice, gestures, and `variants` pointing at asset records such as `s02:<id>`), `relationships.json`
(typed edges with `valid_from` / `valid_to` and `reality`), `places/<id>.json` (links to a set), `timeline.json` (dated events),
`episodes/<id>.json` (kind, story date, cast, outcomes).

## Use

```
python tools/universe.py check universe/<id>
python tools/universe.py context universe/<id> --cast <a>,<b> [--places <p>] [--date YYYY-MM-DD] [--reality canon]
```

`context` prints the pack for one story: the focal characters with their age on the story date, every relationship that touches
them and is valid then (family included, as one-line references), the timeline events and last three episodes that involve
them, the named places and the content rules. It is cut to 6 KB by default; anything cut is listed by id so the novelist can ask
for it. Put the pack in the novelist's brief under `## universe` (it is story facts, so the novelist stays blind to the engine).

## Rules the tool enforces

- Romance is only between adults: a romantic edge (crush, dating, romantic, married_to, engaged, partner) that is valid on the
  story date fails `check` when either person is under `romance_min_age` (18 by the owner's decision) or has no birth date.
- Every id resolves (relationships, timeline, episodes).
- Alternate realities and flashbacks see only their own reality's edges and events up to the story date.

Planned later, when episodes exist: an episode check (who knows which secret, the standalone rule) and applying an episode's
outcomes to the relationship states.
