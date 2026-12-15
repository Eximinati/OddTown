WORKSTREAMS E+F: CLASSROOM LAYOUT, ARCHITECTURE, FURNITURE, PROPS (owner ratings: layout 7/10, detail 5/10).
Notes file: docs/phase_1a/notes_classroom.md
ALLOWED FILES: bounce/render/setlib/classroom.py, bounce/render/setlib/classroom.json, blender/school_props.py,
bounce/render/lighting_presets.py (ONLY to move lights to the new coordinates; do not redesign energies, colours or
view transform), bounce/render/proplib.py (ONLY the pizza_box, pizza_box_open, mug builders and one new `chalk`
builder; keep names, footprints and origins), tools/render_classroom_studies.py, renders/phase_1a/classroom/**,
renders/phase_1a/furniture/**, renders/phase_1a/props/**, docs/phase_1a/notes_classroom.md.
READ ALSO: bounce/render/sets.py (box, plane, Batch, cutaway, occluder, build, apply_haze, update_cutaways),
bounce/render/sets_school.py (text helper), bounce/clips/blackboard_10s/plan.json (the story staged here; the lead
updates its coordinates), docs/subphase_1_1b/SAMPLES.md (classroom analysis), renders/phase_1/classroom_v2/*.png.

FIRST, before editing: copy the current classroom.py and lighting_presets.py into
renders/phase_1a/classroom/_old_set/ and make your study script able to build either, so before/after uses identical
cameras (mirrored in y for the flipped layout).

FIX THE LAYOUT BUG: the old set puts the teaching wall at +Y but the story and camera convention need it at -Y (see
CONTRACTS.md coordinates). Rebuild to the contract: teaching wall -Y, windows -X, door +X at y=-6.5 (open, leaf
swung so the walking path is clear), rear wall +Y, free actor stage, teacher desk at (7.8,-4.2) top z=2.55.
Poster/clock/text planes must face +Y and not be mirrored.
ARCHITECTURE: recessed windows with frame profile, sill, mullions, angled blind slats and cords; door with frame,
panels, vision window, lever handle, kick plate; skirting, chair rail, cornice, ceiling beams and light fixtures with
visible construction; floor with plank/tile rhythm aligned to the room; courtyard outside with depth: path, grass,
several differently shaped trees (not identical spheres), hedges, a school wing with window rows and roof line, quiet
saturation. No large empty wall bands, no random clutter.
FURNITURE: student desk = rounded laminate top with darker edge strip, bent tube legs with feet, cross braces,
under-desk wire shelf; chair = moulded seat and curved back on a tube frame with feet. Build each once and instance
(shared mesh data). Teacher desk with drawer fronts, handles, modesty panel, legs; teacher chair. Bookcase with books
as real books (covers, page block, varied heights, a few leaning), storage cabinet with boxes.
PROPS (blender/school_props.py, small reusable functions): textbook with cover+pages+spine, open notebook with ruled
lines, pencil with tip and eraser, pen, pencil case, water bottle, backpack that reads as a backpack (rounded body,
pocket, straps, handle), wall hooks, storage box, noticeboard with pinned student work (small generated drawings),
timetable, educational posters (reuse assets/style02/posters), wall clock with face, ticks and three hands (name the
second hand object "Clock_Hand_Second" for a later countdown), globe, stacked marked papers, attendance register,
pen holder, chalk sticks, felt eraser, and a coffee mug with thickness, rim, hollow interior, coffee surface and a
real D handle (hero closeup quality).
STORYTELLING: one chair pulled out, a bag under a desk, a notebook open mid-page, a partly erased chalk ghost on the
board (the centre of the board must stay clear for the story's chalk words, x -4..4, z 4.0..6.4), teacher's mug by
the register, varied desk states including one empty desk; props in functional groups with quiet space around the
stage.
HERO PIZZA: proplib pizza_box = open cardboard box with flaps and thickness and a pizza with crust, cheese and
pepperoni; readable from the front (+Y). The proplib mug matches the desk mug design. chalk = small white stick (held
item, same origin convention as `marker`).
JSON: update spots (door, blackboard, teacher_desk, windows, center, standing_left/right, student desks) and add
"obstacles" per CONTRACTS.md; keep "stage".
Register cutaways for all four walls and ceiling and occluders for free-standing furniture exactly like the current
file, so the camera can be outside any wall. Use token materials / palette "school" via style02_materials.
Performance: instancing; final scene under ~400k triangles and a 540x960 frame under ~3 s.
EVIDENCE (through the real set builder: sys.path blender/ and bounce/render/, `sets.build("classroom", scene)`, the way
bounce/render/blender_render.py does; render with the set's own colour management): entrance establishing,
teaching-wall wide, reverse view, window side, teacher desk closeup, student desk closeup, furniture before/after,
prop lineup, mug and pizza closeups, storytelling details, top-down floor plan (orthographic, ceiling hidden) with
obstacle boxes and the main aisles dimensioned.
TEST: python make_video.py check blackboard_10s (report the output; do not edit the plan).
