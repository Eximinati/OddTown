# Card: preview

1. Ready? `python make_video.py check <name>` = 0 problems, narration made (`audio.md`), `python tools/sounds.py <clip>` clean,
   `python tools/oddtown.py script check <name> --require-plan` passes, the bible passes (R4, R5).
2. Stills first (about 25 s each): the hook, every new prop or effect beat, one wide: `bounce/tools/story_still.py`. Look at them.
3. Cost and budget (R8): `python tools/oddtown.py estimate <name>`; the budget in the user's words (`project budget`).
4. Render with the renderer card `route` added (Blender: `render_blender.md`).
5. Look at the contact sheets `bounce/clips/<name>/sheet_*.jpg` line by line, from the pictures only:
   without sound, would I know what this line says? Is the camera on the person the line is about, and on a newly named person?
   Do I see speakers talk? Can I read each feeling on a visible face? Is anyone doing something senseless?
   Plus: the right place for each line, nobody tiny or cut off, no camera in a wall, the hook moves. Every "no" is a fix.
6. Give the path after `YOUR VIDEO:` (never a path inside `bounce/clips/`). Say what was and was not verified (R13).

## Where the videos go
Every preview and final is copied out of the engine to the user's own folder: `Videos/Oddtown/<name>/` in their home folder
(or `videos_folder` in settings.json). The render prints the exact path after `YOUR VIDEO:`. Give the user that path, never a
path inside `bounce/clips/`. A preview replaces the last preview; a final is never replaced. If the video uses something that needs
credit, a `... - paste in description.txt` file appears next to it: tell the user to paste that under the video when they post it.

Changes after feedback: `production/workflows/refine.md` (redraw only what changed).
Gates: R1, R4, R5, R8, R13.
