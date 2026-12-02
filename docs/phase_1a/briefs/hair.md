WORKSTREAM B: HAIRSTYLE SYSTEM (owner rating of current hair: 5.5/10 — "thick glossy plastic clumps").
Notes file: docs/phase_1a/notes_hair.md
ALLOWED FILES: blender/style02_hair.py, tools/render_hair_studies.py, assets/style02/hair/**,
renders/phase_1a/hairstyles/**, docs/phase_1a/notes_hair.md.
READ ALSO: blender/style02_import.py (_make_capsule_head ring profiles H1/H2 = the real surface your cap must hug;
_head_material; _build_fluffy_hair = the OLD hair you must visibly beat). LOOK at
renders/phase_1_1/sheet_C_final_candidates.png.

BUILD (interface in CONTRACTS.md) five genuinely different hairstyles, each with its own construction logic, not one
algorithm recoloured:
 1. hair-s02-kai-layered  HERO. Boyish layered messy hair: lifted swept fringe to one side, clear crown whorl,
    unequal tapered locks in overlapping tiers, short tapered sides and nape, asymmetric silhouette, a couple of
    flyaway tufts. Build and finish this one first, to the highest quality.
 2. hair-s02-long-layered  (Nora) long, falling past the shoulders at the back (head-local z down to about -1.7 behind
    the torso; torso top is head-local z = -0.58, torso half-depth 0.5, so back locks stay at y < -0.52 below that,
    front pieces stay at y > 0.52 or above z = -0.55), face-framing front pieces, curtain fringe, one small hair
    clip, layered tips.
 3. hair-s02-teacher  (Professor Vance) mature: neat swept-back volume, receding temples, grey streak at the sides.
 4. hair-s02-short-textured  close short crop with small directional tufts, crisp hairline.
 5. hair-s02-side-part  medium length, visible part line, smooth combed sweep, tucked behind one side.
HOW IT SHOULD LOOK: a continuous scalp cap with a designed hairline (no scalp gaps from any angle, including crown and
nape) -> a few big primary volumes -> secondary tapered clumps that overlap and share a root-to-tip flow ->
tertiary grooves (cross-section ridges or a painted streak texture along UVs). Clumps must read as one hairstyle,
not separate sausages: flattened lens/triangular cross-sections with sharp-ish tips, roots buried in the cap.
Material: token family "hair" with subtle value variation root(darker)->tip(lighter) via your own streak texture
or vertex colour; broad soft highlight, never mirror-glossy. The face must stay clear: nothing in front of the face
below head-local z = +0.32 for |x| < 0.42. No floating sideburns, no helmet look. <= 30k triangles per style.
EVIDENCE in renders/phase_1a/hairstyles/ : lineup sheet (each style: front, 3/4, side, back, on head+torso block of a
neutral colour with the face assets/style02/faces_v11/F1/neutral.png using the same head material approach as
style02_import._head_material); Kai hero turnaround (8 angles incl. top); before_after.png (old _build_fluffy_hair vs
new, identical camera/light); H2 fit check for Kai's style; head tilt/turn check.
TEST: a headless script run that builds all five on H1 and H2 and raises on an unknown id.
