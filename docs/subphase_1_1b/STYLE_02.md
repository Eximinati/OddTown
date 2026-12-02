# Style 02 · Avatar art direction

Proposed launch direction. The canonical comparison is [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png) at `282a776`. C1 combines H1 Refined Rounded with F1 Classic Minimalist and is recommended for testing. C2 combines H2 Soft Block with F2 Expressive Cartoon and stays available independently. Both await user review.

## Shape and construction

Keep a compact rounded head seated into a square shoulder line, a broad torso, rectangular limbs, and readable hand and sole breaks. Use big forms for head, shoulder mass and legs, medium forms for hair cap, hood and shoes, and small forms for seams and hardware. Use local radii to communicate construction: cloth edge softer than metal hardware, head volumes broader than either. Read the body first in black silhouette, then check hand–torso, chin–collar and step gaps in pose. Use asymmetric bangs or a single accessory as secondary silhouette. Repeating cuff and collar bands may establish rhythm. Assign one dominant shape treatment per category: rounded forms suggest softness, squares structure, angles direction or interruption. These associations are prompts to test in context.

Use the R6-compatible pivots and source measurements in [tokens](tokens.json) for existing candidate checks. Units are internal studs. The torso occupies z=2–4, head seat z=3.9, soles z=0. Nominal crown without hair is about 5.2 studs. The torso height is about 1.55 H1 head heights, and the whole nominal figure is about 4 H1 heads tall. Use shared anatomical landmarks for cast comparisons and vary shoulder width, stance and secondary masses deliberately. Check neutral front, profile, rear, both ¾ angles, ±25° yaw / ±18° pitch with collar and hair, and hand-to-prop contact. Check appeal at the authored age through posture, costume fit and relative masses. Avoid caricature by demographic shorthand. Use the [proportion and shape board](../../renders/phase_1_1b/03_shape.png) to flag an equal-box silhouette and inspect gaps.

## Face, surface and world

Use a crisp graphic face registered to the frontal UV region, with stable empty space around eyes and mouth. F1 anchors are dark close-set pill eyes and a curved mouth with brows available for acting. F2 can carry a more animated brow and mouth interior while preserving its own neutral read. Read each independently from side to side at shot scale. Keep the impression of graphic ink on soft stylized skin. Hair should show weight and swept clumps, with broad highlights, small local relief and a quiet nape. Clothing uses broad modern silhouettes and construction cues proportional to shot size. Use a predominantly matte, tactile set with selective harder highlights on hardware. Pair with grounded contemporary interiors or an intentionally stylized series world at matched scale and edge treatment.

Movement favors planted feet, decisive silhouettes, expressive head leading and selective pushes. Keep the source rig’s articulation limits legible and avoid pose overlap that makes limbs disappear. Light from real openings and fixtures with fill reserved for graphic faces. Use simple VFX silhouettes, tightly controlled emission spill and stable object contact cues. Check outline readability against prop colors, captions and effects at a phone-size output.

## Hair handoff · 1.3

Use a seated scalp cap, directional primary volumes, unequal tapered secondary clumps and restrained tertiary grooves. Track the hairline at the forehead, both temples, crown pivot and nape through turnarounds. Build from part to tips with curvature changes, broad root-to-tip value variation and broken highlight bands. Avoid helmet reflection, identical clumps, scalp gaps, hovering sideburns and visible self-intersection. Compare by silhouettes, including side and rear. Test swept crop, side part, soft curls, tied style and textured short cut as distinct shape categories.

Sculpted meshes suit indivisible silhouettes. Mesh clumps suit deterministic LOD and editability. Beveled curves suit sketching flow and can be baked to mesh after fit. A hybrid cap, clumps and maps is the starting proposal for Kai. Use a cleared library asset only if its identity, fit, license and memory cost pass. Parent to the head in the existing local coordinate space, document head-fit variants and rest transform, and test headset and collar clearance before adding a new hairstyle variant. Keep accessory and hair IDs separate.

## Fashion handoff · 1.4

Define layer order and bulk from base shirt to midlayer to shell and define cuff/hem intersections in arm raises and seated poses. Choose one silhouette cue and one secondary color block per outfit. Place folds at tension or compression and make pocket access plausible. Use geometry for edge thickness, silhouette, hoods, standing collars and shoes. Use color for panels and broad stitching, roughness for weave or rubbed areas, and a normal map only for close work that survives filtering. Turn seams around corners consistently. Keep sole grip and fabric response distinct. Zips and buttons require readable scale and attachment.

| Category | Starting cue |
|---|---|
| School | Character-selected cardigan, warm-up or hoodie over a common everyday base |
| Casual | Relaxed tee, open overshirt, denim with knee and cuff breaks |
| Formal | Tailored shoulder and collar, restrained cloth sheen, structured shoes |
| Sports | Motion clearance, ribbed cuffs, seam or panel directional accent |
| Worker | Practical pockets, reinforced contact areas, tools with attachment ID |
| Fantasy | Built-up cloth/leather/armor with readable closures |
| Science fiction | Panels and articulated gaps, controlled illuminated markings |

Store outfit variant, layer order, event changes, accessory attachment and damage/dirt continuity in the character record. Confirm all changes across coverage of the same scene.

## Character record contract

Require stable series-local ID, style, version, body type and proportions or rig reference, head and face IDs, skin/body material, hair ID/color, signature palette, wardrobe/accessories and attachments, personality and emotional baseline, movement and voice direction, outfit continuity, capability flags, evidence and manifest asset IDs. Record a field as pending where the sample is exploratory. A capability selects an optional path such as graphic face, gaze, blink, speech, display face, grid or equipment. The chosen style and the real asset must support it. [Kai sample](SAMPLES.md#kai--style-02-study) shows the record in use.
