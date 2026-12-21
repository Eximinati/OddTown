# Phase 3B addendum: cross-agent production quality, audit and changes

Owner's brief: the "CRITICAL PHASE 3B ADDENDUM" (12:24 UTC on 2026-12-21). Two agents given the same skill, script and
director prompt made very different videos. This audit read every active entry point for the instructions that produced the
weak one, and records what changed. No engine code changed; nothing was rendered, approved or merged.

## Entry points read
`CLAUDE.md`, `AGENTS.md`, `.claude/skills/*`, `.agents/skills/*`, `.agent/skills/*`, `skills/oddtown-studio/SKILL.md`,
`production/RULES.md`, every task card, the routing (`tools/oddtown.py`, `tools/task_router.py`), the story bible workflow,
`bible_to_plan.md`, `staging_playbook.md`, `producer.md`, `production/qa/review_checklists.md`.

## Findings and fixes
| # | where | what it told agents | why it hurt | change |
|---|---|---|---|---|
| 1 | `production/cards/animation.md` | "Most of it is automatic ... your part is the hands" | automatic staging read as finished direction | the plan is a first draft; make each body do what its shot needs; real contact for hugs and catches; custom choreography pointer |
| 2 | `production/cards/camera.md` | "Shots are automatic ... add shots only to fix a problem" | the director's shots got squeezed into the auto shot list | add shots wherever the story or a director prompt needs them |
| 3 | `production/workflows/story_bible.md` | "`bible plan` places every shot ... Do not retype those" | agents never changed the generated shots | "drafts every shot ... keep what works; change any shot, camera or performance the story needs" |
| 4 | `tools/oddtown.py` menu and `producer.md` | "not a fence ... mix on purpose"; a list of every other look's cast | incompatible styles in one episode (e.g. Elio beside the simpler Kai) | major characters share one art direction (`director.py cast`); another look only for a story reason, with the user's yes |
| 5 | `story_bible.md`, `skills/oddtown-studio/SKILL.md` | "the cast can mix characters from any look"; "mix looks when the story needs it" | same as 4 | same as 4 |
| 6 | `skills/oddtown-studio/SKILL.md` | no novelist agent: "do that job yourself" | contradicted `AGENTS.md` ("never write the story in this chat"), so agents behaved differently | points to `AGENTS.md`'s stand-in |
| 7 | `production.md`, `staging_playbook.md` | "`check` until 0 problems" as the end of staging | a technical pass read as visual success | "zero problems is not a good picture"; look at the pictures |
| 8 | `AGENTS.md` | "Read the image": "or give the user the path" | an agent that cannot see images could still report them as checked | say so, give the path and the exact question, never report it as checked |
| 9 | `production/RULES.md` R6 | "any other change under `bounce/`" is engine capability | a clip's own choreography (`bounce/clips/<name>/`) looked like engine work, so agents avoided custom shots | a clip's own code is an episode asset; engine capability still needs the owner's yes |
| 10 | `production/RULES.md` R13 | honesty about checks | no rule that a pass is not artistic success | "A technical pass is not artistic success: look at the pictures, or say you could not." |
| 11 | routing | a director prompt was routed like any script | nothing told an agent to keep the prompt or track it | `route` sets `mode: cinematic` (a director prompt named, cinematic production asked for, or three shot headings) and adds `cinematic.md` and R15 |
| 12 | `preview.md` | stills of the hook, props and a wide | the hardest interaction and the emotional turn were never looked at before the full render | both added; ask the user to look when you cannot open images |
| 13 | `.agents/skills/oddtown-*` (three legacy skills) | Phase 1.1B review steps, visible only to Codex and Antigravity | a second, older set of steps for some agents only | already marked LEGACY and pointing to `route` (kept, as the owner decided in Phase 1A); noted here |

## Added
- **R15** in `production/RULES.md`: the director prompt and the approved script are kept word for word and tracked.
- **`production/cards/cinematic.md`** (2.4 KB) and **`production/workflows/cinematic_director.md`** (the reference, opened by
  section): ledger, shot plan, custom shots in a clip's `story.py`, proof without rendering, evidence and gates, working
  across agents.
- **`tools/director.py`**: `init` (inputs copied word for word, a draft ledger that loses no line), `check --stage
  plan|evidence|final`, `status`, `cast` (one art direction: look, rig, face style, face family, outfit detail).
- **Benchmark** `production/benchmarks/cinematic_xagent/`: script, director prompt (5 shots, about 25 s), acceptance
  checklist (14 picture items scored blind by the owner, 6 process items), protocol (same commit, assets, renderer, budget;
  separate worktrees; blind A/B review; measured items only from tool reports).
- Tests: `tests/test_phase3b_director.py` (17). The routine request A stays under the 40 KB reading budget (39,977 bytes).

## Limits
- The draft ledger splits the prompt by lines and sentences and guesses a category; the agent still has to read the prompt
  and merge, split and correct. The check proves coverage and honesty, not good direction.
- No validator can judge a picture. The evidence and gate checks prove that pictures exist and that someone wrote what they
  show, or said nobody could look.
- Contact and framing are numeric checks of the animation (`tools/contact_report.py`, `tools/p3b_framing.py`), one beat at
  a time; they do not see clothing clipping or lighting.
- The benchmark has not been run. It needs the owner's yes, because each agent's run renders on the owner's PC.
