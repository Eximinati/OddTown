# Phase 1A classroom and school props

The production builder is [classroom.py](../../bounce/render/setlib/classroom.py).
The [layout metadata](../../bounce/render/setlib/classroom.json) records the actor stage, 22 obstacle
footprints and placement spots. The classroom still builds through sets.build("classroom", scene).

## Layout and construction

- The slate face is at Y = -9.76. The opening is at X = +11, centered on Y = -6.5, with an outward
  swinging leaf south of the entry path. Recessed bays and angled blinds sit on the -X wall, and
  the noticeboard, bag hooks and acoustic panels are on the +Y rear wall.
- The two desk aisles are each 4.15 studs between desktop edges. The nine desks and nine chairs
  each share their own component meshes. The production layout leaves the stage rectangle
  X [-8, 5], Y [-9, -2] free of floor furniture. Four interior walls, the ceiling and the visible
  exterior backing use the engine cutaways. Free-standing furniture registers with the engine's
  occluder system.
- The teacher desktop is centered at (7.8, -4.2) with a top surface at Z = 2.55. The register and mug
  are together at one end, the pen cup is at the other, and marked papers are on the supply cabinet.
  The small register leaves space for the large pizza. The chalk ghost stays below Z = 4 and outside
  the story writing area. Animate Clock_Hand_Second around its local Y axis at the dial hub.
- [school_props.py](../../blender/school_props.py) supplies the original procedural props, including
  the shared ceramic mug, the pizza carton's filled and empty states and the chalk stick. Palette and
  shader recipes come from the Style 02 school tokens. The two posters are the existing in-house
  classroom graphics from [assets/style02/posters](../../assets/style02/posters).
  The set and prop provenance entries are in [assets/manifest.json](../../assets/manifest.json).

## Reproduce the renders

Run from the repository root in PowerShell.

~~~powershell
$studioBlender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$classroomStudies = (Resolve-Path 'tools/render_classroom_studies.py').Path
& $studioBlender -b --factory-startup --python-exit-code 1 --python $classroomStudies -- all --width 1000
& $studioBlender -b --factory-startup --python-exit-code 1 --python $classroomStudies -- furniture teaching_match --old --width 1000
python make_video.py check blackboard_10s
~~~

Pass individual shot names to render selected views. --cpu selects CPU Cycles and --suffix tags
scratch output. The normal room studies use the production set's grade and lights. The room
comparison, isolated furniture and prop studies use AgX, look None, exposure 0 and a large area key
with weaker fill. The isolated studies use a neutral sweep. The matched cameras and study lights
reflect in Y for the old build. The furniture camera and lights also translate with the selected desk
anchor, which moved 0.8 studs in X and 3.0 studs in mirrored Y. The study aligns the chair for
comparison. It remains pulled out in the production set. Both old source files are preserved in
[_old_set](../../renders/phase_1a/classroom/_old_set).

## Evidence

| Coverage | Final renders |
|---|---|
| Room | [Entrance](../../renders/phase_1a/classroom/entrance.png), [teaching wall](../../renders/phase_1a/classroom/teaching.png), [reverse](../../renders/phase_1a/classroom/reverse.png), [window side](../../renders/phase_1a/classroom/windows.png), [portrait](../../renders/phase_1a/classroom/phone.png) |
| Details | [Door](../../renders/phase_1a/classroom/door.png), [teacher desk](../../renders/phase_1a/classroom/teacher.png), [student desk](../../renders/phase_1a/classroom/student.png), [storytelling](../../renders/phase_1a/classroom/story.png), [board and tray](../../renders/phase_1a/classroom/board.png), [clock](../../renders/phase_1a/classroom/clock.png) |
| Clearance | [Orthographic floor plan with annotated obstacle footprints and aisles](../../renders/phase_1a/classroom/floor_plan.png) |
| Matched classroom | [Before](../../renders/phase_1a/classroom/teaching_match_before.png), [after](../../renders/phase_1a/classroom/teaching_match.png) |
| Matched furniture | [Side-by-side comparison](../../renders/phase_1a/furniture/comparison.png), [before](../../renders/phase_1a/furniture/furniture_before.png), [after](../../renders/phase_1a/furniture/furniture.png) |
| Props | [Lineup](../../renders/phase_1a/props/lineup.png), [mug](../../renders/phase_1a/props/mug.png), [filled pizza carton](../../renders/phase_1a/props/pizza.png), [empty carton](../../renders/phase_1a/props/pizza_empty.png), [landing at contract coordinates](../../renders/phase_1a/classroom/pizza_landing.png) |

## Review passes

1. The first EEVEE renders exposed floating desk dressing from a misapplied parent transform and sky
   where the entry hall should be. The board texture was too streaky, the wall tint was mottled, and
   the desk bevel barely changed the plan silhouette. I corrected attachment coordinates, built a
   corridor, calmed the materials and rebuilt the tops with rounded plan corners.
2. The second pass exposed page edges facing out in the bookcase, overdraw between the laminate layers,
   a very regular chalk ghost and cropped studio props. I rotated the books about their depth, adjusted
   the desktop profiles, broke up the chalk strokes and reframed the props. I added absorption panels
   behind the hook rail and set the school wing back to show more depth.
3. The third pass showed a pencil poking through its cup, books wanting closer groupings, a studio
   horizon and much more mesh than needed in pizza crumbs and fat flecks. I corrected tool tilt,
   regrouped the shelves, used a neutral studio world with a larger sweep, and rebuilt small food
   details at lower resolution. I rendered the full final set again and inspected the room and props.

The images from each round are under _iterations in the classroom, furniture and props folders.

## Verification

| Element | Evaluated triangles |
|---|---:|
| Previous classroom | 8,374 |
| Final classroom including exterior, furniture and dressing | 209,294 |
| One student desk, undressed | 4,092 |
| One student chair | 4,008 |
| Hero coffee mug including handle and coffee | 5,220 |
| Filled hero carton with pizza | 18,790 |
| Empty hero carton with crumbs | 2,622 |

Blender 5.3 EEVEE rendered the 540 x 960 room frame in 1.36 seconds in the warmed study sequence
and 3.89 seconds on the first render in a fresh Blender process. Both times include PNG output and
exclude the set build and Blender launch. The timing covers the set and its built-in dressing.
The character render and full episode timing need shot integration.

~~~text
beat  0 b00             0.00- 4.76 classroom        ok
beat  1 b01             4.76- 9.51 classroom        ok
beat  2 b02             9.51-13.49 classroom        ok
beat  3 b03            13.49-17.67 classroom        ok
beat  4 b04            17.67-20.68 classroom        ok
beat  5 b05            20.68-25.02 classroom        ok
beat  6 b06            25.02-29.86 classroom        ok

0 problem(s)
~~~

## Review limits and integration handoff

- The teacher's doorway centerline is clear of the open leaf. The required desk position puts its
  near edge 1.45 studs from that centerline, which leaves less than two studs on the desk side.
  A full four-stud shoulder envelope would overlap there. Check the actual entry walk and pose
  when staging that shot.
- The square pizza carton overhangs the shallower teacher desk. The landing evidence uses
  (8, -4.4, 2.55) and yaw -35 degrees. The current clip still uses signs at Y = -11.3 and the
  original pizza path. The plan check reports valid plan syntax and timing, so review sign contact
  and prop trajectories in the lead's integrated shots.
- The portable chalk builder is registered in proplib with the same bottom origin and local +Z axis
  as the marker. The planner needs a bounce/core/propinfo.py entry to size a declared scene prop, and custom
  grip metadata would allow tuning the small stick in the character hand.
- The exterior trees, door glazing and globe are intentionally simplified. The exterior reads as
  a distant school courtyard, and the globe is stylized geography. The clock hands are visible in
  a closeup, while the second hand is small at portrait-wide scale. Owner art approval is pending.

