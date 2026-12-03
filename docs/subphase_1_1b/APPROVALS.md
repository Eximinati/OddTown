# Visual review and artistic approval

Studio quality target is user-approved 9–10/10 per component. Technical validation and artistic approval are independent. Earlier ratings below apply to components during prior assessment. The evidence identifies the available baselines. The user supplied no separate C1/C2 score.

| Component | Version / commit | Earlier rating | Evidence | Status and required improvement |
|---|---|---:|---|---|
| C1 head + face | H1/F1, `282a776` | Head 7.5/10, face 7.5/10 overall | [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png) | Pending. Review rounded profile, neck seat, graphic identity and phone-size read. |
| C2 head + face | H2/F2, `282a776` | — | [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png) | Pending. Compare cheek/face treatment and preserve alternate. |
| Expression | 1.1 set, `282a776` | 7/10 | [Sheet D](../../renders/phase_1_1/sheet_D_expression_compat.png) | Pending. Add intensity distinctions and test composed states in 1.2. |
| Hairstyle | 1.1 study, `282a776` | 5.5/10 | [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png) | Pending. Separate clumps and ensure temple, nape and rear fit. |
| Clothing | 1.1 study, `282a776` | 5/10 | [Sheet C](../../renders/phase_1_1/sheet_C_final_candidates.png) | Pending. Improve construction cues and material response. |
| Personality | Phase 1, `9b977db` | 6/10 | [Integrated motion sheet](../../renders/phase_1/integrated/integrated_motion_sheet.png) | Pending. Clarify specific posture, timing and prop handling. |
| Classroom layout | Phase 1, `9b977db` | 7/10 | [Floor plan](../../renders/phase_1/classroom_v2/floor_plan.png) | Pending. Check usable clearances and board coordinates. |
| Environment detail | Phase 1, `9b977db` | 5/10 | [Desk insert](../../renders/phase_1/classroom_v2/06_student_desk_detail.png) | Pending. Add credible joins and differentiated signs of use. |
| Materials and textures | 1.1B.1, this delivery | 4.5/10 prior assets | [Material board](../../renders/phase_1_1b/05_materials.png) | Pending. Extend calibration onto asset geometry in 1.8. |
| Lighting | Phase 1, `9b977db` | 5.5/10 | [Comparison](../../renders/phase_1/classroom_v2/lighting_comparison_sheet.png) | Pending. Improve motivated contrast and face/prop separation. |
| Cinematography | Phase 1, `9b977db` | 5/10 | [Coverage study](../../renders/phase_1_1b/07_camera.png) | Pending. Resolve portrait clipping and object occlusion in 1.10. |
| Design system | 1.1B.1, this delivery | — | [Review index](REVIEW.md) | Pending. Approve direction and identify revisions. |
| GPU | R1, independent | — | [Benchmarks](../BENCHMARKS.md) | Unstable. EEVEE rendered the clips on 2026-12-03, then crashed (access violation) the same day. User reports screen lines and stops on this card. |

## Phase 1A candidates (awaiting user review, no ratings supplied)

| Component | Evidence | Status |
|---|---|---|
| Faces and facial animation | [expressions](../../renders/phase_1a/expressions) | Improved but unapproved |
| Hairstyles | [hairstyles](../../renders/phase_1a/hairstyles) | Improved but unapproved |
| Clothing and accessories | [wardrobe](../../renders/phase_1a/wardrobe) | Improved but unapproved |
| Cast identity and movement | [cast](../../renders/phase_1a/cast), [performance](../../renders/phase_1a/performance) | Improved but unapproved |
| Classroom layout, furniture, props | [classroom](../../renders/phase_1a/classroom), [furniture](../../renders/phase_1a/furniture), [props](../../renders/phase_1a/props) | Improved but unapproved |

For future entries record component, asset/version, relevant commit, test/evidence paths, named approving user and date if granted, exact scope, limitations, next action, and rating only if supplied. Grades are component-specific. Optional unsigned states are technical-only observations.

| Stage | Meaning |
|---|---|
| Unacceptable | Broken, unreadable, inconsistent with core brief, visibly regressed or unsuitable for the intended release |
| Prototype | Intent visible. Major evidence or refinement gaps remain |
| Improved but unapproved | Comparative change solves some known issues and awaits reviews |
| Production candidate | Required evidence, technical and source checks pass. Artistic review pending |
| User-approved production quality | User explicitly accepts the scoped version and conditions of use |

## Review rubric and evidence

| Area | Pass evidence for its assigned scope |
|---|---|
| Character appeal, silhouette, proportions, style | Visible intent at thumbnail, meaningful masses, readable joint/sole and coherent variants in lineup and turnaround |
| Face and expressions | Stable placement and neutral read, distinguishable moments and intensities, mobile/angle checks, independent dialogue ownership |
| Hair and wardrobe | Directional silhouette and credible attachment, dressed layer/fabric read, no visible clipping over representative pose envelope |
| Materials and textures | Material family apparent from context, reflectance and scale; clean filtering, UV and color-tag checks |
| Environment layout and detail | Believable access, sightlines and contact; story focus with evidence of use at each coverage tier |
| Lighting and composition | Motivated separation, controlled exposure, coherent axes/cuts and useful caption space by format |
| Animation and story | Readable weight, emotion and consequence; play timing/contact/eyelines and clarity with muted picture or spoken audio as appropriate |
| Technical and provenance | Clip check, stable IDs, reproducible render settings, versions/hashes and independent dependency rights |

Compare before and after at the same lens, framing, pose/time, light, look, exposure, grade and output scale except the tested variable. When angle or lighting itself is tested, specify the change and hold the others. Save camera transform, model/material IDs, sample count and Blender version. View stills at native and phone scale and inspect action in a targeted sequence when needed. Preserve prior approved assets by comparing directly against their recorded evidence and retaining the last approved version if a change regresses it.

## Provenance

`assets/manifest.json` stays authoritative. New or revised entries use stable category-prefixed `asset_id`, creator, original `source_url`, license name/text/dated evidence, commercial status, source and local version, local path, SHA-256 or code commit, and modification history. Add style IDs, dependency asset IDs, source/target units and scale, attachment/pivot metadata, compatible material families and approval status when relevant. Use separate rows for files that have different rights. Snapshot the download record and checksum for the exact asset or procedural revision used. Include attribution and share-alike obligations in the release record if applicable. Evidence images and publishable asset paths have independent eligibility. Candidate libraries listed with missing files, hashes or dependencies require an exact downloaded-file review before use.

Restricted, unclear or diagnostic source material stays separate from publishable sets and cast. License eligibility does not approve art. Audit all layers of bundled assets, including maps, voice weights, speaker permissions, fonts, music and foley. The legacy classroom entry is procedural original. Its legacy hash/version markers and the Style 02 study’s dedicated manifest record require a release-specific audit. The phase uses existing assets only in review and adds original test geometry from script.
