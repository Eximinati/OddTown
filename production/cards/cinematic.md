# Card: cinematic director mode

When the user gives a detailed director prompt (shots, camera, acting, light) or asks for cinematic production. Same engine,
assets and renderers; `production.md` still runs, with these steps added. Manual: `production/workflows/cinematic_director.md`.

1. **Keep the inputs** (R15, R4): `python tools/director.py init <name> --script <file> --director <file>`, then `script lock`.
   Read the whole prompt yourself and fix the drafted ledger (`bounce/clips/<name>/director/ledger.json`): one entry per
   instruction, its category and shot, each `quote` an exact piece of the prompt. The novelist gets the prompt as a fixed input; its bible may not replace a requirement.
2. **One visual world**: list `cast.major`; `python tools/director.py cast <sNN:id> ...` = 0 problems (same look, rig,
   proportions, head, face style, outfit detail). Mix only on the user's words, recorded in `cast.waivers`.
3. **Assets that fit** (R6): when a cast record, set, prop or outfit does not match the prompt, build an episode asset through
   the extension points. Never take the nearest thing and call it done.
4. **Direct every shot**: fill `shots` (what the audience must understand, action, motivation, emotion, performance, camera,
   props, light, timing). `bible plan` is a first draft, not direction: change shots, cameras and acting to match. Custom
   choreography goes in `bounce/clips/<name>/story.py` with the existing moves (manual, "Custom shots").
5. **Real contact**: every catch, hug, held hand, carry, fight or hand-over gets `python tools/contact_report.py ... --json`,
   linked in `interactions` with what bends, who takes the weight, the timing and a short motion sample. A gesture near someone is not a hug; a prop that vanishes is not a hand-over.
6. `python tools/director.py check <name>` = 0 before voice or any render.
7. **Evidence first** (R8): small stills or short samples of the hook, appearance, environment, props and effects, the hardest
   interaction and the emotional turn. Look at each and write what you saw; if you cannot see pictures, mark `owner_to_verify`
   and ask the user to look at the named frames. `check --stage evidence` = 0 before the full preview.
8. After the preview: the ten visual gates in the ledger, each with evidence and a note; `check --stage final`. Report the
   ledger's status, what failed and what nobody looked at. Never claim artistic approval (R1, R13).

Gates: R1, R4, R5, R6, R8, R13, R15.
