# Staging playbook: how a line becomes real movement

For whoever turns the story bible into `plan.json` (any AI; no sub-agents needed). The bible says WHAT happens. This says
how to make the body DO it. A checked plan is not a good video: props and people being on screen is not acting.

## Version 3 bibles do most of this for you
The novelist's `performance` and `object_moves` per shot become these verbs when you run `bible plan`. Open the result, check each one in a frame strip, and add what the planner could not (camera moves, extra props). A version 2 bible has none of it: stage by hand with the recipes below.

## The test for every line
For each verb in the line (trims, counts, drags, pulls, snaps, dances, tries, swings) ask: *which body part moves, what does it
move, and can a viewer on mute see it?* If the answer is "it is just in the picture", the line is not staged yet.

## Recipes (plan.json `do` verbs; details in the `plan_story.py` docstring)
| the line says | stage it as |
|---|---|
| someone trims / tends / fixes a thing | stand BESIDE it (same depth, turned toward it, never in front of it), `trim` (arm up, snipping); swap the dead prop for the lit one with `show` / `hide` and a sparkle + click |
| someone counts things | each thing gets a big number that pops in (`num1`..`num9`, scale path 0.2 -> 1.35 -> 1) as the arm jabs at it (`count` with `points`); front-facing, never back to the lens |
| a bold rule / number | one big number, a hit sound (`thud`), the camera pushes in on it |
| someone swings / pushes a lamp, swing, door | stand beside it, turned toward it, `push_lamp`; the prop's `path` swings with a pitch |
| someone's SHADOW does something | the person stands still; the shadow is its own prop (`shadow_wall` + `shadow_kid_a/b/c` swapped every 0.3 s) |
| a hidden thing was there all along | introduce the prop on screen (held, rolling, lying) at least one beat BEFORE the line that pays it off |
| stuck / cannot move | `struggle` (shoes lift a little, torso yanks, arms flail), face going worried -> scared -> pain -> cry, plus a close shot on the feet |
| dragged | `dragged` (Finn slides to the monster, heels dust) while the monster prop shrinks back with him; `pull` for the rescuer with `contacts` for the hands |
| a creature's hand / arm | draw it as a hand: palm, four long fingers, thumb (`shadow_hand`, `shadow_hand_grip`), seen from HIGH, never as branches |
| a held thing is snapped | `hold` until the snap, an arm prop (`grab_arm`) grips it, then two `pole_half` props fly off with paths, `snap` sound, recoil / fall_back |

## Camera
Front or three-quarter faces on every feeling. A shot that sees only a back, a wall or inside a prop is a bug: look at it.
Cut every 1.5-2.5 s; the first second has something big moving.

## Before you call it done
1. `python make_video.py check <name>` until 0 problems. Zero problems is not a good picture: it cannot see acting, so:
2. `python bounce/tools/story_still.py <name> <beat> t1,t2,... --res 216x384 --samples 3 --out DIR` with 5-7 times across each beat,
   tiled into one strip. LOOK at every strip: is the action visibly happening? Fix and redraw.
3. Only then `python make_video.py preview <name>` (draws 360x640, fast). `--profile preview` = 540x960.
4. Tell the user which parts are stand-ins, and which pictures you could not look at.

## Phone first (every video is a vertical Short)
- Everything is read on a 6-inch screen: the main subject fills at least a third of the frame height; numbers, signs and props that matter are
  at least a quarter of the frame height; one idea per shot; captions stay in the middle band, never under the thumb zone.
- Bright, clear daylight sky (blue with white clouds) by default. A night is a bright moonlit night, never near black. Never neon, cyan
  or magenta light. Faces keep natural skin tones: no strong coloured light on them.
- Roblox look: smooth plastic parts, bevelled edges, bright flat colours, pitched roofs, framed windows, pavements with curbs, round-faced
  characters. Never stepped "pixel" roofs or voxel blocks.
- People differ: every character has `age`, `height` (tiny small child teen average tall giant = body size) and `build`. A little brother is
  `small`, a grandparent has a slump and slow walk, a giant towers.
- Every place has a `palette` (sky, light, main colours) in the bible; the whole video stays inside it.

## Recipes by genre (what the body, camera and sound do)
| genre | what carries it | stage it as |
|---|---|---|
| horror / suspense | the thing is seen late, the face first | slow push on a still, wrong detail in the background, a quiet sound before the reveal; the creature in a clear daylight or bright-moon setting, creepy by shape (too-wide grin, hollow eyes), never by darkness |
| comedy | timing and a reaction shot | setup, beat of silence, punch; the reaction face in close, a bounce or boing sound, exaggerated poses (`recoil`, `cheer`) |
| romance / friendship | two faces, small gestures | two-shot, then alternating close shots; a held look, a hand offered (`hold`/`give`), warm light, soft music |
| action / fight / chase | direction and impact | keep screen direction (chaser always enters from the same side), cut on the hit, `thud`/`whoosh`, camera push on the impact, a recoil for every hit, dust at the feet |
| mystery / detective | the clue is shown before it is explained | insert shot of the clue, character `look` at it, `point`; a `lean_inspect` pose; reveal in a wide shot |
| fantasy / magic | the rule is visible when it works | the magic always has a gesture (arms up, `cast`), a prop or effect that appears (`appears`), a sparkle sound, and a cost shown on a face |
| sci-fi / space | scale and one big machine | establishing wide of the place with something huge moving, tiny people at its foot, a screen or sign that says the rule in 1-3 words |
| school / slice of life | many small people | `life` extras in every beat, a bell or crowd sound, the lead in the foreground, props on desks |
| survival / adventure | the obstacle is physical | `struggle`, `dragged`, `pull` for every obstacle, a climb or jump with `jump`, the goal always in the frame |
| sports / challenge | one clear score or clock | the ball or goal always on screen, a number or timer sign that pops, a crowd cheer, slow push on the decisive moment |
| cooking / crafts / how-to | the hands and the thing | `hold` the tool, `loop` for stir/scrub, insert shots of the result, a "before / after" pair |
| mythology / history | a tall figure and a big place | giants and gods are `giant`; wide low-angle establishing, banners and architecture as set dressing, a solemn music cue |
| kids / educational | counting, colours, repetition | `count` with numbers that pop over each thing, bright primary colours, a repeated gesture, a cheerful cue |
| emotional drama | one close face and a held pause | `cry`/`slump` poses, a long close shot, no cut for two seconds, quiet music that rises |
