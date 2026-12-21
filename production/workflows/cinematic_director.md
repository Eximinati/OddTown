# Cinematic director mode (reference)

The card is `production/cards/cinematic.md`; open one section of this file when a step needs it
(`python tools/oddtown.py docs production/workflows/cinematic_director.md --section "<heading words>"`).

## Why this mode exists
Two agents given the same script and director prompt made very different videos. The weak one let automatic staging decide,
reused characters and places that did not fit, squeezed the director's shots into existing templates, and stopped when the
checks passed. The strong one used OddTown as a foundation and built what each shot needed. This mode makes the second way the
written way, for every agent, on the same engine.

## The ledger
`bounce/clips/<name>/director/ledger.json`, drafted by `tools/director.py init`:

| key | what goes in it |
|---|---|
| `requirements[]` | `id`, `quote` (an exact piece of the prompt), `category` (appearance, outfit, environment, action, emotion, camera, timing, lighting, vfx, sound, continuity), `shot`, `status`, `implementation` (file and what it does), `evidence` (paths), `reason`, `user_said` |
| `notes[]` | prompt lines that are not requirements (a title, a mood summary already split into requirements), each with `why_not_a_requirement` |
| `cast` | `major` (sNN:id) and `waivers` {id: {user_said, why}}; `director.py cast` compares look, rig, proportion units, head, face style and family, outfit detail, and body scale (at most 1.25x apart). Palette and materials come from the look and each record's `palette`: compare them in the appearance stills |
| `shots[]` | one per significant shot, the fields under "Shot plan" and the requirement ids it carries |
| `interactions[]` | `name`, `kind` (catch, hug, hands, fight, carry, handover), `shot`, `contact_report` (path), `joints` (what bends, how far), `weight` (who takes whose weight), `timing` (contact start, hold, end), `motion_sample` (a short clip or sheet of it) |
| `evidence` | hook, appearance, environment, props_effects, hardest_interaction, turning_point: `paths`, `looked_at`, `note` |
| `gates` | the ten visual gates: `status` (pass, fail, owner_to_verify), `evidence`, `note` |

Statuses: `implemented` (built, with where), `verified` (seen in a rendered picture, with the file), `deferred` (left out or
replaced: only with the user's words in `user_said`), `blocked` (what blocks it and who can unblock it). `open` means not
decided yet; the plan check refuses it. There is no "approved" status: approval is the user's (R1).

A requirement the engine cannot do yet is `blocked` with the reason, reported to the user with an existing alternative that
keeps the story (R6); never quietly simplified.

## Shot plan
For every significant shot: what the audience must understand from the picture alone; what each character does; why
(motivation) and how they feel; body and face performance; camera position, framing and movement; the props and what they do;
light and environment; timing against the narration and sound. Write it before staging, from the prompt, not from what
`bible plan` produced. Then make the plan match it: `"shots"` in plan.json (`production/cards/camera.md`), performance and
object moves (`production/cards/animation.md`), and custom shots where those are not enough.

## Custom shots
A clip's `bounce/clips/<name>/story.py` is episode code (R6): it may wrap the plan and add choreography with the existing moves (`interact`,
`emote`, `gaze`, `alive`, `contact` in `bounce/moves` and `bounce/core`). Example: the catch in beat 3 done by hand.

```python
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, plan_build = plan_story.load(HERE)
import gaze  # noqa: E402  (bounce/moves is on the path once plan_story is loaded)
import interact as I  # noqa: E402


def build(index=None):
    i = int(os.environ.get("SEG", "0")) if index is None else index
    S = plan_build(i)
    if i == 2:                                     # beat 3: the catch
        cast = {a.name: a for a in S.actors}
        I.catch_fall(S, cast["elio"], cast["iris"], 1.2, hold=0.9, lean=55.0, knees=40.0, stand_off=4.0)
        gaze.eye_contact(S, cast["iris"], cast["elio"], 2.4, S.duration)
    return S
```

Worked examples of staging for faces and contact: `bounce/scenes/p3b_interactions.py` (hug, hands, catch) and
`bounce/scenes/p3b_showcase.py` (dialogue). A new verb, effect kind or camera behaviour is still engine capability (R6).

## Proof without rendering
- Faces: `python tools/p3b_framing.py <scene.py> --scene <name>` measures, per shot, whether each face turns to the camera,
  is blocked by another actor, and is in frame; a scene module may list required faces in `FACES`.
- Contact: `python tools/contact_report.py <scene.py> [--scene <name>] --json <file>` reports, for each contact, whether the
  hands reach and how far they go into the body, plus floating and sinking feet. The ledger check fails a report with no
  contacts, a contact that never touches, more than 0.06 studs into a body, or floating or sinking frames.
Both read a clip's `bounce/clips/<name>/story.py` one beat at a time: set `SEG` to the beat index first (`SEG=2 python ...`;
PowerShell `$env:SEG=2; python ...`). These are numbers, not pictures: they come before the stills, never instead of them.

## Evidence and gates
Stills and short motion samples first (`bounce/tools/story_still.py`, or `tools/p3b_preview.py <scene> --only 30,92` for
a scene module), small and few (R8). For each evidence item write what the picture shows, in a sentence, after looking at it.
After the preview, the ten gates: premise, characters_match, actions_visible, emotions, camera_tells, backgrounds,
interactions, continuity, captions, no_failures. Each gate names the frames or sheet it was judged on. A test pass, a clean
`make_video.py check` or a passing ledger is never artistic approval.

## Working across agents
- If your tool cannot open images, say so, mark the evidence `owner_to_verify`, and ask the user to look at the named files
  with the question you would have answered (for example "is Elio's face visible at frame 49?").
- Claude-only steps have stand-ins in `AGENTS.md`. Everything here is plain files and commands, so every agent can follow it.
- Keep the normal workflow fast: this mode is for director prompts and cinematic requests, not every Short.
