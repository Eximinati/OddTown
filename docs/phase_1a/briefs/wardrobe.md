WORKSTREAM C: CLOTHING AND ACCESSORIES (owner rating 5/10 — "flat colours, simple outline graphics, rectangles").
Notes file: docs/phase_1a/notes_wardrobe.md
ALLOWED FILES: blender/style02_wardrobe.py, tools/build_wardrobe_textures.py, tools/render_wardrobe_studies.py,
assets/style02/wardrobe/**, renders/phase_1a/wardrobe/**, docs/phase_1a/notes_wardrobe.md.
READ ALSO: blender/style02_import.py (_uv_box/_build_part_uv show the old atlas approach), blender/style02_textures.py,
blender/style02_cast.py (how your parts are assembled), assets/style02/cast/*.json,
renders/phase_1_1/sheet_C_final_candidates.png. For the QUALITY BAR ONLY (never copy art) you may look at how
convincing folds/denim/seams read in renders/phase_1/character_approval/cmp_A_upstream.png.

BUILD (interface in CONTRACTS.md) three outfits that differ in SHAPE and construction, not just colour. Order: Kai,
Nora, Vance, then accessories.
 outfit-s02-kai-hoodie: mustard #DCA128 zip hoodie with real volume: folded hood lying on the upper back and a collar
   roll around the neck, ribbed hem and cuffs as separate raised bands, kangaroo pocket with real openings,
   drawstrings as small tubes with tips, white undershirt at the collar; dark blue denim with knee wear, whisker
   creases at the hip, side seams, rolled hem; chunky sneakers with sole, toe cap, laces, tongue, heel tab.
 outfit-s02-nora-cardigan: plum #7A5C9E open longline knit cardigan with ribbed lapel band and buttons over a cream
   ribbed turtleneck; slim charcoal-teal trousers with ankle cuffs; brown lace ankle boots with a heel. Cardigan hem
   may extend down over the TORSO's lower edge by at most 0.2.
 outfit-s02-vance-waistcoat: white button-down with a standing folded collar and cuffs with buttons, burgundy
   #7C2F3A tie with knot (geometry), fitted charcoal waistcoat with buttons and welt pockets, belt with buckle,
   pressed charcoal trousers with a sharp centre crease, polished black oxford shoes.
Accessories: acc-s02-backpack (Torso, teal canvas with flap, pocket, straps over the shoulders to the front),
 acc-s02-satchel (Torso, crossbody strap plus small bag at the left hip, left = -X), acc-s02-glasses (Head, thin
 rectangular frames, no opaque lenses; the eyes are at head-local x=+-0.105, z=0.0, face surface y=0.58; temple arms
 go back along the sides at |x|=0.66), acc-s02-headphones-neck (Torso, resting around the neck).
TECHNIQUE: geometry for silhouette, edge thickness, collars, hood, cuffs, hems, pocket lips, shoes; textures
(host Pillow, 1024 px) for fabric tone variation, seams, stitching, fold shading at elbow/knee/hip, denim wash;
roughness from the token family (cotton, denim, leather). Textures must not stretch on side faces or repeat the front
graphics on the back: give front, back, sides, top their own UV islands. Painted folds must be soft and
directional; no uniform noise, no black outline drawings. Arms show skin only at the hand zone (bottom 0.45),
cuff above it. The six boxes must still read as the compact rigid avatar; soften edges with bevels.
Respect the garment envelope in CONTRACTS.md (nothing penetrates the neighbouring part at rest).
EVIDENCE in renders/phase_1a/wardrobe/ : each outfit front/3-4/side/back (with a simple head+face placeholder,
face assets/style02/faces_v11/F1/neutral.png), detail closeups (collar, cuff, pocket, shoe), arms-raised and
mid-stride checks (rotate arm parts about the shoulder pivot x=+-1.0 z=+0.5 and legs about the hip), three-outfit
lineup in flat black silhouette and in colour, before_after.png against the old
assets/style02/outfits/kai_hoodie.png build, identical camera/light.
TEST: a headless run that builds every outfit and accessory and raises on an unknown id.
