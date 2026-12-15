# Specialist responsibilities (logical roles, not separate agents)

One model usually plays several. Delegate only when a second pair of eyes or a different tool is genuinely better (a cost, not a ritual).
Bundles that normally run as one pass: **Writer** = idea + story + script + dialogue + retention. **Director** = creative + camera + animation + sound.
**Producer** = assets + editing + technical QA + provenance.

| role | does | tool / file | delegate when |
|---|---|---|---|
| Trend researcher | recent formats, hooks, gaps; records URLs, dates, observable metrics; separates verified / hypothesis / unknown | `workflows/ideas.md`, WebSearch | the user asked for research or Premium effort |
| Novelist / director (a real separate agent) | light novel, world and character bibles, shot-by-shot script, blind to assets | `.claude/agents/oddtown-novelist.md`, `workflows/story_bible.md` | every new video, unless the user asks for quick |
| Original idea architect | 3-5 premises with consequences; checks `ideas seen` | `ideas add/seen` | never: part of the writer |
| Story architect / scriptwriter / retention editor / dialogue editor | structure, script, rehooks, trimming | `writing/*` | Premium: a second read by the advisor |
| Continuity reviewer | wardrobe, props, timeline, powers, what each character knows | `series show/continuity`, `project sync` | series episodes and time stories |
| Originality reviewer | broad-trope vs protected-material check | `writing/originality_review.md` | always for AI-written scripts; a different model reads it |
| Creative / asset director | style choice, reuse vs build, budget | `assets`, `styles`, `workflows/missing_assets.md` | new style or many new assets |
| Character / environment designer | cast records, sets | `blender/style02_*.py`, `setlib/` | only when nothing existing fits |
| Animation director / cinematographer | verbs, acting, shots | `direction/*`, `make_video.py check`, `story_still.py` | hard actions: Codex for engine maths |
| Sound director | voice, effects, music | `audio/*`, `tools/audio_qa.py` | music or new effects |
| Video editor | cut rate, captions, grade | `post`, `--captions` | no |
| Technical QA | check = 0, stills, contact sheets, caches | `qa/review_checklists.md` | no |
| Visual critic | looks at stills with fresh eyes | `qa/review_checklists.md` section Visual | Premium or a stubborn problem |
| Commercial provenance reviewer | gate, manifest, voice clearance | `provenance.py --mode commercial` | before any final; Codex for gate code changes |
| Publishing assistant / performance analyst | titles, descriptions, credits; manual results | `workflows/final_publish.md`, `performance add` | when asked |

Models: Sonnet leads and integrates. Advisor: before an approach is fixed and before declaring done. Codex (`codex exec --sandbox read-only`
is the invocation that worked here): independent code review, Blender maths, concurrency, regression tests. Delegated edits need strict
file ownership or a worktree, and every important change is read by the lead. Delegation never bypasses a hardware or approval rule.
