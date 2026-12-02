# Design records · Kai and the classroom

## Kai · Style 02 study

| Field | Sample record |
|---|---|
| ID / version | `kai`, diagnostic variant `kai-style02-study`, source `282a776` |
| Style, body and axes | `style_02_roblox_like`, broad compact R6 avatar, +Y face / Z up; source dimensions and pivot conventions in [tokens](tokens.json#) |
| Head and face | Proposed C1 H1/F1; C2 H2/F2 is independent. Use the named candidate paths under `assets/style02/faces_v11` in diagnostic contexts. |
| Skin | Study importer default display hex `#C98C66`, matte shader plus graphic face texture; keep base consistent. |
| Hair | Seated, swept `layered_fluffy` from importer, default `#221E1D`; current identical baseline in Sheet C. Fit review at 1.3. |
| Signature | Mustard hoodie with navy denim contrast and near-black hair; school palette is a proposed contextual set match. |
| Wardrobe | Existing `assets/style02/outfits/kai_hoodie.png`, yellow zip hoodie, white undershirt, dark jeans and sneakers. Maintain atlas, garment order and colors across matched comparison. |
| Accessories | Sheet C shows none. Importer also supports parented headphones, an optional separate variant requiring fit review. |
| Personality & baseline | Curious, impulsive and then alarmed is a proposed direction grounded in the existing plan’s chalk test, pointing and shock. No canonical temperament assigned. |
| Movement | Plan runs, writes, points and reacts. Proposed movement directs body forward in approach, then a planted stop to draw, aim glance first, and release after a held shock. |
| Voice | Clip uses aligned narration. Actor dialogue voice and performance range pending casting; reference direction is inquisitive with quicker phrasing during discovery. |
| Capabilities | R6 body motion and full texture emotion keys exist in relevant tools; independent blink/gaze/speech/accent are Style 02 intended capabilities subject to 1.2 proof. |
| Provenance | Study original code/atlas per [progress log](../PROGRESS.md). Dedicated manifest entry and exact sources/hashes needed before a publishable cast pack. Legacy cast input files `avatars/kai.json` and `avatars_classic/kai.json` are distinct from the independent Style 02 study. Inspect actual renderer selection before claiming C1 is wired into the clip. |
| Evidence | [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png), [Style 02 board](../../renders/phase_1_1b/02_style_02.png), [importer](../../blender/style02_import.py), [plan](../../bounce/clips/blackboard_10s/plan.json) |

## Classroom · blackboard_10s

Existing location ID `classroom`, manifest `set-classroom-modern`, built by [set script](../../bounce/render/setlib/classroom.py) and exposed by [set config](../../bounce/render/setlib/classroom.json). Current room is 22 × 20 studs at envelope, with a 3 × 3 student layout, west windows/courtyard, north teaching wall, east entry, and south personal storage. Teacher desk and tray are interactive anchors. The sample below proposes visual continuity for the pizza/zero-gravity story.

**Current diagnosis.** The [entrance view](../../renders/phase_1/classroom_v2/01_entrance_establishing.png) shows useful aisle depth, clear furniture repetition and directional sun. Large color blocks, exterior tree masses and repeated window rhythms read as previsualization at wide scale. The [reverse](../../renders/phase_1/classroom_v2/03_reverse_student_desks.png) shows books, noticeboard and hooks, but broad blank wall bands and identical prop placements flatten the hierarchy. The [desk insert](../../renders/phase_1/classroom_v2/06_student_desk_detail.png) exposes a book, sheet and pencil as slabs of similar edge treatment and smooth desks as uniform wood-colored blocks. The [lighting comparison](../../renders/phase_1/classroom_v2/lighting_comparison_sheet.png) gives readable daylight and localized board hue but similar flat texture cues and broad midtone intervals. Repeated texture and furniture feel stronger when they reveal plausible construction, wear and deliberate variation.

**Layout brief for 1.6.** Preserve room identity and teacher-to-student sightlines. Make a primary travel route from entry to board, clear side aisles and seat knee/chair swing space. Use actor swept body volume plus reach and shoulder margin for aisles. Proposed main aisle starts at 5 studs clear and secondary at 3 studs for controlled single-file poses, to be validated while seating, carrying props and passing desks. Retake entrance/teaching-wall/reverse coverage and confirm board height and teacher stand spots at actor eye and hand height. Compare clip coordinates with actual mesh: plan signs use negative Y around −11.3 and board spot is positive Y. Resolve coordinate mapping, cutaway, sign attachment and reach before committing scene layout edits.

**Detail brief for 1.7.** Establish actual construction at silhouette level. Use window wall reveal/sill depth and angled blinds, frame gaskets and quieter exterior bands for distance. Build chair feet and panel attachments and rounded high-touch corners. Distinguish laminate top, edge strip and powder-coated legs. Give a few seats worn edges, a slightly shifted chair and one intentionally empty desktop. Use actionable clusters at supply storage, teacher’s desk and coat hooks. Choose one mug or chalk prop for prominent texture and use one authorable recognizable clue near the board such as a partially erased note. Vary detail and depth in the exterior without adding another world.

| Beat / intent | Palette and focal role | Motivated light and transition | Continuity |
|---|---|---|---|
| b00 setup, writing then pizza surprise | School base, story object isolated against an open floor patch | `bright_daytime` at starting exposure, warm daylight and soft fill; cut from writing to drop then reaction | Same room geometry and Kai outfit |
| b01 disbelief then levitation | School base with magic accent | `magical_discovery`; timed cyan pickup from board, drift back towards ambient after the spell | Chalkboard position, window key direction, eye route |
| b02 adult arrives, unease | Mystery family with school wood/costume anchors | `supernatural_mystery`; cool board, residual ambient and teacher still legible in entrance | Room axis held and skin base from earlier beats |

Use a wide or medium setup to establish where Kai is relative to board and delivery zone, a medium to keep writing hand and expression legible, insert for readable board result, reverse for reaction, and open vertical space for the falling box. Preserve captions outside action from setup to payoff. World text is a tracked sign and not a video overlay. Route voiceover separately from Kai’s mouth. Reuse existing scene limits and adjust only in assigned future subphases after the layout and color key reviews.
