# Card: scriptwriting and script review

## Writing a draft (the user has an idea, no script)
1. Length and budget from the format (R12): `python -c "import sys; sys.path.insert(0,'bounce/core'); import formats; print(formats.get('standard_short'))"`
   gives seconds and the word range (about 3 words a second).
2. Short-form craft (40-60 s): `production/writing/short_form.md`. Longer: `production/writing/craft.md` and
   `production/writing/hooks_rehooks.md`. Genre: the one file `route` named.
3. Write the best story, not the easiest to draw: do not look at engine assets (R5). Show the script as plain text, then hand it to
   the novelist (`production/workflows/story_bible.md`). Nothing is drawn before the user's yes on the bible's narration.

## The user's own script
Keep it word for word (R4): `python make_video.py new <name> --script <file>`, `python tools/oddtown.py script lock <name>`,
then the novelist with `script_mode: locked`. Weak lines are reported, never silently fixed.

## Reviewing an approved script (no video)
Scope: read and report only. No `make_video.py`, no voice, no render, no edits to a locked script.
1. `python tools/oddtown.py script check <name>` (words unchanged since the lock?).
2. Judge it with `production/qa/review_checklists.md` ("Script") and `production/writing/originality_review.md`:
   hook in the first line, a want and what can be lost, cause-and-effect turns, a meaningful choice, an ending paid off from the
   first third, every line picturable on mute, length inside the format (R12).
3. Report problems with the line and a suggested fix. Changes happen only if the user asks (R4).

Gates: R4, R5, R11, R12, R13.
