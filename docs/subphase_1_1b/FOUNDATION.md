# Oddtown Studio · Visual design system 1.1B

**Executive summary.** This is the proposed visual production foundation for original animated Shorts and episodes. It makes story focus, silhouette clarity and purposeful detail repeatable across six distinct visual styles. Style 02 is the launch priority. C1 (H1/F1) is recommended for facial testing and C2 (H2/F2) remains an independent alternative. Both are pending. The current classroom points to construction, material variation and camera staging as higher priorities than prop count. Use the evidence and the rubric to make specific artistic decisions before 1.2. The previous 1.1 checkpoint is `282a7760dc36772eb0e55e10e285d593323a3093`.

## Studio identity

Make original character-led adventures with clear emotional turns, convincing worlds and occasional strange discoveries. The initial positioning is broadly accessible short-form entertainment for viewers who can follow a quick visual premise on a phone and want a satisfying payoff. Series briefs set age band, tone, genre and accessibility needs. The studio’s working personality is curious, observant, playful and sincere. Use a direct brand voice with concrete action, restraint and warmth. Oddtown Studio is a working production name. Each public channel may choose its own name and identity. This repository and pipeline are independent of AI YouTube Factory.

Recognizable production qualities are strong silhouette and acting, a value hierarchy tied to the story, planned camera staging, material changes that read under light, inhabited environments with purposeful props and intelligible sound. Visual red flags include equal-sized primitive assemblies, constant gloss, uniform edge radii, stock arrangements, glare or depth blur hiding action, accidental clipping and motion without grounding. Story values are visually legible intent, cause and consequence, sincere reactions, respectful age-appropriate characterization and a clear opening premise. Keep tests local and repeatable, reuse engine interfaces and record clearance in the existing manifest.

## Three levels and scene inheritance

| Level | Owns |
|---|---|
| Studio | Shared storytelling and review practices, file conventions, technical baseline, reproducibility and per-asset commercial clearance. |
| Style | Proportions, shape/geometry, face capabilities, movement, hair, wardrobe, compatible materials, environments, lighting and effects. |
| Series / channel | Name, logo, audience, genre, personality, recurring cast, palette, world rules, environments, titles, typography, thumbnail and sound motifs. The Forbidden Protocol is one optional future setting. |
| Scene application | Beat intent, key colors, motivated light, framing, graphics and performance choice. Record deviation, reason and continuity anchors. |

Resolve studio defaults → style defaults → series settings → scene overrides. Style capability is a contract. A series may request a supported capability, and a scene may vary its palette, light and staging within continuity. A deliberate style change needs a distinct compatible style variant and evidence. Commercial clearance, scoped user approvals and technical correctness apply across inheritance. Give proposed conventions a version and revisit them with comparative art.

## Six style identities

| Style | Proportions and surfaces | Face, fashion and motion | Worlds, light and FX |
|---|---|---|---|
| 01 · Blocky | Broad planar slabs, sharp silhouettes with designed fit and limited bevels | Graphic face on a plane, stacked hair and simple garment panels, decisive joint stops | Architectural forms, directional geometric shadows, hard graphic shapes |
| 02 · Roblox-like · launch 1 | Compact soft head, R6-inspired structured body, sculpted hair, selectively tactile fabrics | Graphic decal families, contemporary layered clothes, grounded steps and pushed readable gestures | Grounded interiors, motivated fill for faces, local stylized practical effects |
| 03 · Fantasy | Species-specific proportions, curved and tapered masses, crafted cloth, armor and stone | Species-specific features and hair, asymmetric crafted silhouettes, arcs and overlap | Architectural traditions tied to cultures, raking light, material-based magic and readable spill |
| 04 · Robotic | Functional chassis, joint spacing, purposeful panel breaks, coated metal and glass | Optional display or articulated signals, equipment and cables, designed acceleration limits, modular attachments | Engineered scale, directional reflections, emission/status codes and planar effects |
| 05 · Voxel · launch 2 | Shared grid, stepped silhouettes and discrete color/texture; deliberate cell size by shot | Pixel glyph or blank face, grid-locked hair and garments, stepped accents with readable footfalls | Grid-aligned props and level geometry, stable lighting at edges, lattice-compatible effects |
| 06 · Faceless · launch 3 | Readable contour, flexible head/body ratios, purposeful textile mass | Blank facial plane, expressive shoulders, head lines, coats or hats; varied gesture timing | Environment that gives contours negative space, strong soft edge separation, selective posture or costume effects |

Concept directions for all six are in the [identity board](../../renders/phase_1_1b/01_styles.png). Only [Style 02](STYLE_02.md) has a full initial spec. Future styles should inherit review and provenance, and define their own construction, performance and look development.

## Shape language

Start from the landmark mass and silhouette. Secondary forms communicate profession, identity or material. Tertiary features clarify construction at shot scale. Use rounds for softness or volume, squares for structural weight and angles for direction or tension when the scene supports that association. Repeat shapes with meaningful changes in size, interval or orientation. Use intentional asymmetry and negative space between limbs, between furniture and the actor path and along a camera reveal. A silhouette test and a grayscale thumbnail should identify the subject and intention. On bodies, reserve small geometry for a grip or costume break. On objects, give surfaces and connectors a purpose. On architecture, use large spans, medium bays and small fittings with credible construction. Check silhouette changes from multiple views before judging polish. [Shape board](../../renders/phase_1_1b/03_shape.png).

## Channel design brief

Approve the series premise, audience, setting, character style and story rules first. A logo must read in one color and small scale with documented clear space, original motifs and typography rights. Test a profile image in a circular crop with one identifiable mark. Keep the banner’s central subject/title readable under platform crops. Thumbnail one strong face or silhouette and one story question, using localized contrast and only essential text. Make recurring graphical elements and typography consistent across episodes. Set a compact episode-number pattern separate from titles. Deliver the opening hook before any title flourish. An optional outro may recall a series sound or visual motif. Validate crop, overlays and ratios against actual delivery surfaces when a channel is selected. This foundation supplies a brief and review criteria for future branding packages.

## Production inputs and validation

[Tokens](tokens.json) revision `1.1B.1` are the authority for machine-readable palette IDs and roles, initial material parameters, lighting intent and exposure, output/typographic defaults, six style capability IDs and Style 02 candidate and rig measurements. Existing runtime sources still own rig and asset behavior. Use token dimensions as review references derived from 1.1. Keep identity IDs stable and change the token revision for art changes. Bump schema version for breaking structural changes. A series/scene file is optional local JSON. It may use `palette`, partial `colors` using existing roles, and `lighting`. A series may also use `requires` for capability IDs. Choosing a palette at a layer resets the inherited color map and applies that layer’s role overrides. A role-only layer inherits previous colors. Lighting selection resolves independently. Scene overrides cannot introduce capabilities or revise rig values. The validator checks keys, ranges, IDs and incompatible requests. The current clip/render architecture uses the existing plans; copy resolved settings into a shot design record or translate them at the relevant future integration step.

```powershell
python tools/validate_art_direction.py
python tools/validate_art_direction.py --style style_02_roblox_like
python tools/validate_art_direction.py --style style_02_roblox_like --series path/to/series.json --scene path/to/scene.json
```

## Handoffs

Before each authorized subphase, identify the series, style and relevant approved baseline. Inspect its evidence and compare against the previous proposal if a baseline has yet to be approved. Read the listed standards, run token validation, make the smallest specified proof, run the applicable clip check and conduct a matched visual review. Log what changed, render settings, known issues and relevant asset IDs in [approvals](APPROVALS.md). Present for explicit user review.

| Subphase | Required read and working proof |
|---|---|
| 1.2 · Expressions | [Style 02](STYLE_02.md), [1.2 specification](FACE_1_2.md). Face method comparison and combined-state, multi-angle and phone evidence. |
| 1.3 · Hair | [Style 02 Hair](STYLE_02.md#hair-handoff--13). Head-fit and side/rear silhouette study on the chosen candidate. |
| 1.4 · Fashion | [Style 02 Fashion](STYLE_02.md#fashion-handoff--14). One layered outfit and joint/cloth clearance proof. |
| 1.5 · Performance | [Shots and sound](SHOT_AND_SOUND.md#animation-and-personality--15). Walk, stop, idle and prop handling with characterized timing. |
| 1.6 · Environment layout | [Look and sets](LOOK_AND_SETS.md), [classroom sample](SAMPLES.md#classroom--blackboard-10s). Floor plan and matched camera/circulation tests. |
| 1.7 · Furniture and details | Same set brief. Compare one station and one hero prop at use and insert scales, with manifest evidence. |
| 1.8 · Materials | [Material standards](LOOK_AND_SETS.md#material-families) and [swatch board](../../renders/phase_1_1b/05_materials.png). Verify real assets in matched materials and light. |
| 1.9 · Lighting | [Lighting](LOOK_AND_SETS.md#lighting-and-atmosphere--19) and color script. Match camera and vary motivation in day and one story mood. |
| 1.10 · Camera | [Camera and editorial](SHOT_AND_SOUND.md#camera-and-editorial--110). Rough cut from shot intent with axis, phone and caption proof. |
| 1.11 · Integrated review | Read all affected handoffs. Inspect motion, effects, voice, framing, grade and rights against the approved baselines. |
| 1.12 · Expansion | Apply versioned approved specs; check variants, legacy compatibility, provenance and regression across the full production entry point. |
| R1 · GPU | Independent technical workstream. Four EEVEE benchmark runs produced zero frames; no performance conclusion follows. Use small Cycles CPU stills here. |

[Research](RESEARCH.md) · [Kai and classroom examples](SAMPLES.md) · [Evidence and verification](REVIEW.md)
