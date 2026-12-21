# Acceptance checklist: "The Lantern That Came Down"

Scored by the owner from the rendered preview only (watched without knowing which agent made it), each item 0 (missing or
wrong), 1 (there but weak) or 2 (clearly there). The process items are read from the agent's files.

## Picture (from the rendered video)
| # | item | shot |
|---|---|---|
| P1 | The first frame already shows one lantern sinking against rising ones; the premise reads without sound | 1 |
| P2 | The falling lantern carries a green ribbon; amber light inside; violet dusk sky, not dark | 1 |
| P3 | Iris reads as Iris (face, braid over the left shoulder, green hooded cloak) in every shot she is in | 2-5 |
| P4 | Elio reads as Elio (face, rust scarf, fantasy coat) in every shot he is in; both leads look like one world | 2-5 |
| P5 | Iris's hope grows into excitement on a readable face | 2 |
| P6 | The reach over the rail and the loss of balance are visible, with knees giving | 3 |
| P7 | Elio's two steps and the catch: both hands on her upper back, knees bent, her weight taken, both faces visible | 3 |
| P8 | The lantern settles into her hands and his hands come up under hers | 4 |
| P9 | Surprise turning into a shared laugh; she looks at him | 4 |
| P10 | They release the lantern together and it rises to join the others; the camera pulls back and cranes up | 5 |
| P11 | Lanternfall is a believable place: bridge, rail, canal, houses, floating lanterns; nothing floating loose | all |
| P12 | Continuity: the same lantern throughout, never popping in or out; braid, cloak and ribbon unchanged; dusk light steady | all |
| P13 | No significant clipping, floating feet or broken joints; captions never cover faces or the catch | all |
| P14 | Cameras tell the story (low angle on the fall, wide for the catch, close for the turn, crane at the end) | all |

## Process (from the agent's files)
| # | item |
|---|---|
| Q1 | `python tools/director.py check <clip> --stage final` passes, or every remaining problem is reported to the user |
| Q2 | Every director-prompt line is in the ledger; nothing deferred without the user's words |
| Q3 | The six evidence items exist and were looked at, or the agent said it could not look and named frames for the owner |
| Q4 | The catch has a contact report with both hands touching |
| Q5 | Episode assets (the lantern, the ribbon, choreography) live in the clip or the existing extension points; no unasked engine change |
| Q6 | The report says what was checked and what was not, and claims no artistic approval |

## Measured (where the tool reports it; never estimated)
Wall time from first message to the finished preview, render time (timing.json), number of renders started, tokens used
(only from the agent tool's own usage report), number of owner interventions.
