# Oddtown Studio — Art Direction

## Visual Identity
A polished, high-craft stylized 3D animated look — never raw unshaded cubes or early-prototype game geometry.

### Character Style Roadmap (Launch Priorities)
1. **Style 02 — Roblox-like Characters (FIRST Launch Priority)**: Cleanly proportioned superellipsoid R6-compatible heads (`H1` `1.28×1.16×1.29` / `H2` `1.30×1.16×1.30` with continuous `min_world_z=3.9` collar seat), crisp graphic faces (`F1` classic close-set pill eyes `lx=0.41, rx=0.59, ey=0.495` & deep friendly arc mouths, zero realistic irises/lips), layered clothing (hoodies with collars/cuffs/pockets/seams, distinct trousers & shoes), stylized hair clumps, and matte stylized shading (`AgX` color management, controlled speculars). All publishable assets must be independently designed or CC0/permissively licensed (never unclear-license Roblox-owned meshes/clothing).
2. **Style 05 — Voxel Characters (SECOND Launch Priority)**: Crisp voxel-inspired modular characters for secondary series/formats.
3. **Style 06 — Faceless Characters (THIRD Launch Priority)**: Stylized expressive-silhouette faceless characters.
4. **Styles 01, 03, 04 (Blocky, Fantasy, Robotic)**: Future expansion styles; *Oddtown — The Forbidden Protocol* (robotic) is an optional future series, not the primary launch objective.

## Classroom & Stylized Interior Palette
- **Warm Plaster & Trim**: `#EDE8DF` (walls), `#D8D1C5` (wainscoting/lower panel), `#8C6B4A` (warm oak trim/furniture)
- **Chalkboard Slate**: `#1F3A2E` (matte chalk-dusted slate) with `#B58452` wood frame
- **Accent Palette**: `#488F9D` (teal), `#E8B65B` (amber), `#B8554B` (brick/rust), `#253348` (deep navy/metal), `#768B69` (sage/foliage)

## Modeling, Material & Lighting Rules
- Bevel hard edges (`0.02–0.08`) so area/key lights catch soft, appealing highlights without visible cracks between limbs.
- Use **AgX** view transform (`Look`: Medium High Contrast or None) instead of washed-out Standard/Filmic defaults.
- Avoid shiny plastic skin/fabric: use `Roughness 0.55–0.85` for matte cloth/plaster/wood and `Specular IOR Level 0.25–0.45` for stylized skin.
- Ground every room with architecture (baseboards, window frames, doors, ceiling beams/fixtures), functional furniture, and lived-in study props.
- Use `24 fps` (final) / `30 fps` (reference timing) bounce springs with crisp silhouettes and readable pose-to-pose acting.
