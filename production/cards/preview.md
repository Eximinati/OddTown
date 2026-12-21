# Card: preview

1. Ready? `python make_video.py check <name>` = 0 problems, narration made (`audio.md`), `python tools/sounds.py <clip>` clean,
   `python tools/oddtown.py script check <name> --require-plan` passes, the bible passes (R4, R5).
2. Stills first (about 25 s each, `bounce/tools/story_still.py`): the hook, every new prop or effect beat, the hardest physical
   interaction, the emotional turn and one wide. Look at them; fix before the preview.
3. Cost and budget (R8): `python tools/oddtown.py estimate <name>`; the budget in the user's words (`project budget`).
4. Render with the renderer card `route` added (Blender: `render_blender.md`).
5. Look at the contact sheets `bounce/clips/<name>/sheet_*.jpg` line by line, from the pictures only:
   without sound, would I know what this line says? Is the camera on the person the line is about, and on a newly named person?
   Do I see speakers talk? Can I read each feeling on a visible face? Is anyone doing something senseless? Does a hug or catch
   really touch? Plus: the right place for each line, nobody tiny or cut off, no camera in a wall, the hook moves. Every "no"
   is a fix. If you cannot open images, say so and ask the user to look at the named sheets (R13).
6. Give the path after `YOUR VIDEO:` and say what was and was not verified (R13).

## Where the videos go
`Videos/Oddtown/<name>/` in the user's home folder (or `videos_folder` in settings.json). A preview replaces the last one; a final
is never replaced. A `... - paste in description.txt` beside it holds credits to paste under the video when posted.

Changes after feedback: `production/workflows/refine.md` (redraw only what changed).
Gates: R1, R4, R5, R8, R13.
