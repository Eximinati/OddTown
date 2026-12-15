# Wardrobe workstream C

Three original outfits and four accessories for the Style 02 rigid cast. The wardrobe module exports the contracted IDs and part-local meshes for the lead-owned cast assembler. The first mesh is the primary part and the remaining meshes follow it.

- Kai wears a mustard fleece zip hoodie with a folded lined hood, neck roll, bound pocket openings, separate rib bands and finished cord ends. Indigo denim has an asymmetric knee wash, hip whiskers and turned hems. The sneaker has an ivory midsole, burnt-orange foxing stripe and shaped canvas upper.
- Nora wears an open plum longline cardigan with rib-knit bands, horn-toned buttons and patch pockets over a cream ribbed turtleneck. Tapered charcoal-teal trousers finish at brown boots with contrasting lace and stacked heels.
- Vance wears a pointed charcoal waistcoat over white poplin, with a standing collar, folded points, faceted burgundy knot, cuff buttons, welt pockets and a buckled belt. Pressed trousers have a modeled ridge over low black Oxfords.
- The backpack, left-hip satchel and neck headphones attach to the torso. The open rectangular glasses attach to H1, with temples at approximately |x| = 0.66 and empty apertures around the specified eye anchors.

The nine 1024 px atlases use independent front, back, left, right, top and bottom islands with density matched to the nominal garment dimensions. Blender materials take their surface response from the studio token families. Geometry and maps are original procedural Oddtown work. The existing H1/F1 placeholder and legacy hoodie atlas serve the studies. Release registration is pending lead integration.
## Critique round 1

The matched three-quarter, back, pocket and shoe views established the main garment silhouettes. The sneaker sole, boot toe and waistcoat point showed jagged join lines where overlapping meshes competed for the same surface. Nora's cream underlayer looked flat beside the knit and Kai's hood read as a smooth patch. The next pass integrates the footwear panels and waistcoat points into their parent meshes, then separates the hood facing and adds knit to the cream underlayer.
## Critique round 2

The shared shoe edges removed the broken toe and sole joins, and the waistcoat points now sit over the belt. Kai's rear lining was still buried in the hood shell. The boot laces needed eyelet anchors, and Vance's pressed finish depended heavily on the painted trouser line. The next pass opens up the hood return, sets the hardware into the boot and adds relief to the pressed trouser front.
## Critique round 3

The hood lining now reads from behind, the boot hardware has anchors, and the pressed trousers catch light at the crease. The accessory inserts exposed lenses crowding the eye anchors and a headphone band disappearing into the shoulders. The collar inserts also showed interpenetration and jagged highlights. The final pass widens the frame openings toward the bridge, routes the headphone band over the shoulders, and rebuilds the cream and white insets with controlled cross-sections.

## Final evidence

- [Matched Kai before and after](../../renders/phase_1a/wardrobe/before_after.png)
- [Front, three-quarter, side and back](../../renders/phase_1a/wardrobe/turnarounds.png)
- [Collar, cuff, pocket and shoe](../../renders/phase_1a/wardrobe/details.png)
- [Raised arms and mid-stride](../../renders/phase_1a/wardrobe/poses.png)
- [Front and alternate accessory views](../../renders/phase_1a/wardrobe/accessories_review.png)
- [Colour lineup](../../renders/phase_1a/wardrobe/lineup_colour.png), [flat black silhouette](../../renders/phase_1a/wardrobe/lineup_silhouette.png) and [phone-scale read](../../renders/phase_1a/wardrobe/phone_check.png)

The earlier sheets preserve the three critique passes. [Round 1](../../renders/phase_1a/wardrobe/round1/review.png), [round 2](../../renders/phase_1a/wardrobe/round2/review.png), [round 3](../../renders/phase_1a/wardrobe/round3/review.png), [round 3 accessories](../../renders/phase_1a/wardrobe/round3/accessories_review.png).

Final renders use Blender 5.3.0 EEVEE, 24 samples, AgX with look None, 0 EV and gamma 1. The neutral floor is lit by a 6-stud key at (-3.5, 6, 9) and a weaker 6.5-stud fill at (4, -4.7, 6.3). Kai's old and new builds use the same 660 ? 790 orthographic frame, 31? yaw and 12? elevation, rest pose, H1/F1 head material and lights. The raised-arm stills pitch the rigid shoulder parts forward about (?1, 0, 0.5) in torso-local space. The stride stills swing the legs about (?0.5, 0, -1.0). Both lineups use the same camera and positions.

## Reproduce

Run from the workspace root in PowerShell. The texture generator uses the host's NumPy and Pillow. The Blender script uses the PNGs on disk.

```powershell
python -B tools/build_wardrobe_textures.py
$wardrobeBlender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$wardrobeStudy = (Resolve-Path tools/render_wardrobe_studies.py).Path
& $wardrobeBlender -b --factory-startup --python-exit-code 1 --python $wardrobeStudy -- test
& $wardrobeBlender -b --factory-startup --python-exit-code 1 --python $wardrobeStudy -- final
python -B tools/render_wardrobe_studies.py final --compose
```

The standalone headless test passed for all seven IDs and rejected unknown outfit and accessory IDs with `ValueError`. It checks five primary parts per outfit, linked meshes with identity transforms, evaluated garment bounds and exact sole heights. Art-direction token validation returned 0 problems. The studies exercise wardrobe builders directly, with the cast's attachment offsets and no episode clip.

## Evaluated triangles

Counts include trims and evaluated bevels. Outfits exclude the placeholder head, hair and accessories.

| Asset | Torso | Both arms | Both legs | Total |
| --- | ---: | ---: | ---: | ---: |
| Kai hoodie | 7,908 | 1,256 | 7,536 | 16,700 |
| Nora cardigan | 4,900 | 1,256 | 9,120 | 15,276 |
| Vance waistcoat | 4,004 | 1,496 | 5,808 | 11,308 |
| Canvas backpack | | | | 3,160 |
| Hip satchel | | | | 2,128 |
| Rectangular glasses | | | | 1,492 |
| Neck headphones | | | | 1,956 |

## Remaining visual limits

The front silhouette differences are modest within the fixed rig envelope. At phone scale, Kai's folded cuff and sneaker sole, Nora's lapels and tapered legs, and Vance's shirt sleeves and tie carry the separation. Fine topstitching and the shallow hood return read mainly in inserts. Nora's boot shaft and Vance's shoe vamp stay broad to cover the rigid leg box. Vance's welt is a shallow visual opening. Hair and simultaneous accessory combinations were outside these isolated studies, and costume fit during a full episode remains unverified. Artistic approval is pending.
