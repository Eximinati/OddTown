# Color, surfaces, sets and lighting

## Color keys and color scripts

Start with a dominant field, a supporting hue, quiet neutrals and a controlled accent. Analogous hues can unify a zone while a complementary accent can draw attention. Check value first in grayscale and at thumbnail size, then compare warm/cool and saturation. Preserve a clean face/background edge and test accent visibility in ordinary, bright and dark shots. Skin uses one base and character material ID across the sequence. Record lighting changes around it, including reflections. Check skin across the cast and avoid changing base tones to repair a lighting issue.

[Tokens](tokens.json) hold 12 roles across modern, school, residential, comedy, mystery, horror, emotional, fantasy and sci-fi families. Use foreground/background/neutral for massing, primary/secondary for set or costume groups, accent and character signature for identification, story object for a beat’s target, magic for an effect source, warning/danger for distinct states with shape/text redundancy, and environmental highlight for motivated light emphasis. School and residential are settings. Genre families can replace them for a scene when specified by the series. Keep at least one recurring material, motif or story cue continuous through a mood shift.

Use a strip of key images, one per emotional change, with sequence and beat ID, intent, palette ID and role exceptions, light motivation/preset, exposure/look, focus target, continuity anchor and transition (cut, fade or onscreen change). Use flat value blocking before polish. Approve the strip as a story progression. [Classroom example](SAMPLES.md#classroom--blackboard-10s) and [palette board](../../renders/phase_1_1b/04_palettes.png).

Treat hex as display-referred sRGB. Decode channels with the sRGB transfer function before assignment to scene-linear Base Color, only once. Blender handles sRGB decoding for color images tagged sRGB. Use Non-Color for data maps. Emission effect color and light color have separate intensities. Use an sRGB display, AgX view, None look, 0 EV and gamma 1 as the comparison baseline. Record deliberate changes and preserve the output transform when inspecting. Keep baked PNG review renders display-referred, and use linear EXR for interchange when needed. Identical inputs will yield different pixels under different light and view settings. Compare the rendered role chips with the display-referred originals and verify the initial choices again on actual actors and sets.

## Material families

[tokens.json](tokens.json) provides display color and Blender 5.3 Principled values for Roughness, Metallic, Specular IOR Level, Transmission Weight, Anisotropic and Emission Strength. Presets are calibrated starting recipes. In particular the specular control scales the dielectric response and does not set IOR. Keep default IOR near 1.5 as a comparison point. Judge reflected shape against a known soft source. Metal responds to the environment, and glass requires background/reflection anchors and closed thickness or explicit thin-wall treatment. Paint uses dielectric response even over metal, with exposed metal as a separate mask. Samples with brackets were rendered in this phase.

| Family | Material cue, scale, and lighting check |
|---|---|
| Skin [sample] | Broad smooth specular highlight; start with no bump, keep ink matte and inspect grazing/gamma |
| Hair [sample] | Broad directional highlights controlled by mesh curvature; use grain only if a close shot asks |
| Cotton [sample] | Diffuse body and subtle weave at close scale; fold silhouettes carry the read |
| Denim [sample] | Broad wear at knees and seam edges, weak directional weave, mip check for aliasing |
| Leather/alternative | Use subdued pebble grain and softly polished contact zones, fine bump only for inserts |
| Plastic | Modestly tighter sheen and clean color, molded seam or bevel creates highlights |
| Painted wood | Opaque paint, exposed edges or scratches localized near use; suppress grain under full paint |
| Natural wood [sample] | Grain follows the plank, align UV across surfaces deliberately, broad low-strength variation |
| Painted metal | Local chips on contact points, hard highlight on formed edge, restrained masks |
| Brushed metal [sample] | Metallic reflection, tangent-aligned anisotropy, inspect part rotation and softbox sweep |
| Glass [sample] | Controlled transmission, reflections and thick edges, use simple window proxy in wide shots if approved |
| Ceramic | Glaze on working surface, distinguish unglazed base, use a tight controlled lip highlight |
| Paper | Matte and nearly flat, visible thickness/stack edges in insert, broad grain only |
| Chalkboard [sample] | Quiet matte tone, erasure ghosts at board scale and low fine bump under raking light |
| Concrete [sample] | Large cloudy aggregate and restrained fine pores, reserve higher bump for foreground |
| Painted wall | Diffuse value with subtle roller mottling and trim contrast, quiet behind faces |
| Flooring | Align tile dimensions and edge detail with feet, broad highlights and contact shadow test |
| Stone | Asymmetric seams and layered relief sized to block, break repetition at architectural scale |
| Vegetation | Volume before leaf texture, group hue variation, use instances and test transparency cost |
| Emissive magic [sample] | Preserve albedo and outline, combine emission with controllable spill and expose highlight detail |

Style 01 uses planar material breaks and fitted joints. Style 02 uses the table as a starting range. Fantasy can layer patina and leather, robotics favor directional hard-surface reflections, voxels use grid-aligned materials or crisp pixel texture, and faceless styles emphasize material silhouettes. See [Foundation](FOUNDATION.md) for compatibility.

Name maps `asset_id--variant--channel--size.ext` with channels such as basecolor, roughness, normal, opacity and emission. Apply scale before baking. Use repeatable density by visible screen area, padding beyond mip boundaries and compatible atlas gutters. Check tangent-space orientation, color tags and straight/associated alpha. Use Linear interpolation with mip-aware review for regular art, Closest for crisp voxel pixels where stable in motion, and adjust resolution or filter when shrinking. Suggested tiers are 256–512 px distant, 512–1024 px interactive, 1024–2048 px for verified foreground/hero coverage. Reuse linked materials, prefer packed data masks and modest nodes, instance repeated props, keep one lighting test take in memory, and profile transparencies, volumes and texture allocation on the actual machine. A 2048 RGBA8 decoded texture is ~16 MiB before mipmaps and GPU/CPU copies. Measure before raising tiers on 16 GB RAM. Shader complexity/GPU speed remain unverified.

## Environment design · 1.6 and 1.7

Block in top view using paths, seat clearance, sightlines, entrances, scale and actor–prop contact before detail. Draft one elevation to explain exterior grade, window depth, trim and ceiling construction. Reuse architectural bays and furniture subassemblies with visible purpose. Group signs of life around activities, with clean pauses between. Frame depth with soft foreground, legible midground action, and quieter backdrop. Place focal objects against an intentional quiet field. Design view corridors for the entry, board wide, both dialogue eyelines, inserts and vertical shots. Register removable cutaway walls/ceiling and camera occluders per existing set conventions.

| Tier | Build and proof |
|---|---|
| Background | Recognizable clusters and coherent color, low-poly exterior depth, readable only at intended scale |
| Interactive | Solids at touch surfaces, functional construction, actor collision/clearance and believable contact |
| Close-up | Appropriate edge radii, fasteners, page gaps or seams where visible; surface tests near lens |
| Hero story prop | Bespoke outline/affordance, readable through effect stages and inserts, continuity record across states |

Use original or asset-specific commercially cleared furniture when it beats primitives at the same camera distance. Reuse shared instanced frames with controlled variation in occupied stations. Surface, geometry and dressing improvements are separate judgments. [Current classroom analysis and plan](SAMPLES.md#classroom--blackboard-10s) and [detail board](../../renders/phase_1_1b/06_environment.png).

## Lighting and atmosphere · 1.9

Set a motivated key, assign fill/ambient for shadow and face readability and add rim only if a character edge disappears. Check contact shadows under feet and furniture, retain ceiling and window cues, and let background fall off differently from the face. Set white balance and source temperature before adjusting exposure. Compare warm and cool via rendered interaction with the palette. Use emissive geometry plus controlled spill if it serves a practical. Add subtle atmospheric depth only after silhouettes and target visibility work. Compare histogram/clipping, grayscale hierarchy, neutral and colored skin and glass/metal highlights.

| Preset | Lighting intent and focal check |
|---|---|
| Bright daytime | Broad window key plus sky bounce; keep open shadows and directional floor pools |
| Golden hour | Low warm direction, cooler sky fill, gentle rim; check saturated fabric |
| Indoor everyday | Window/practical motivation, soft ceiling bounce and natural contact |
| Indoor nighttime | Practical pools, cool room bounce and readable face on the action route |
| Comedy | Generous facial fill and clean backgrounds; preserve reaction against nearby colors |
| Emotional drama | Side-source pool with motivated falloff; favor readable eyes and hold backgrounds |
| Supernatural mystery | Local cool source with separate soft residual fill; reveal the board first and keep faces legible |
| Horror | Narrow motivated light with negative fill off axis; readable clue and geography before concealment |
| Magical discovery | Short-lived colored spill and one focal emission, shared pickup on adjacent surfaces |
| Action | Stable motivated direction across edits, clear separation from obstructions and effects |

Store artistic intent and start exposure in tokens and set camera-specific energy from test renders. Keep the best shadow state legible without bloom or depth of field. Existing comparison frames establish classroom context. The new neutral/warm swatches are controlled probes rather than classroom lighting approval.
