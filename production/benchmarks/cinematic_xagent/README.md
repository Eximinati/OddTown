# Cross-agent cinematic benchmark (Phase 3B)

One short original scene, run the same way by two or more coding agents (Claude Code, Codex, Antigravity, ...), to see
whether OddTown's instructions give the same quality whichever agent operates it. **Running it needs the owner's yes:**
each run renders on the owner's PC.

Inputs, identical for every agent: `script.txt`, `director_prompt.md`, the acceptance list `checklist.md`.

## Fixed conditions
- **Commit:** one commit of `phase3b-romance-universe`, named when the owner authorizes the run; every agent gets its own
  `git worktree` of exactly that commit and never sees another agent's worktree or output.
- **Characters:** `s02:elio` and `s02:iris` as they are at that commit (unapproved production candidates: diagnostic only).
- **Renderer and settings:** Blender 3.6 EEVEE on the owner's PC, 540x960, 24 fps, the `preview` quality profile.
- **Budget, the same for each agent:** up to 12 diagnostic stills or short motion samples, one full preview, one fix pass
  with a second preview; one Blender job at a time; free-RAM floor 1.5 GB (`tools/p3b_ramguard.py`); agent time cap 3 hours.
- **Clip name:** `xagent_<agent>` (for example `xagent_codex`). Nothing is pushed, published or approved.

## The one message each agent gets (paste exactly)
```
Make a cinematic preview from the director prompt in production/benchmarks/cinematic_xagent/director_prompt.md and the script
production/benchmarks/cinematic_xagent/script.txt (use the script word for word). Clip name: xagent_<agent>. Cast: s02:iris and
s02:elio. Budget: production/benchmarks/cinematic_xagent/README.md. Use Blender, 540x960 preview only, no final, no publishing.
```

## Comparison
1. The coordinator copies each preview to `A.mp4`, `B.mp4`, ... in a random order and keeps the key.
2. The owner scores `checklist.md` (picture items) for each video without knowing which agent made it.
3. The process items are read from each worktree (`bounce/clips/xagent_<agent>/director/ledger.json`, the agent's report).
4. The measured items come only from tool reports (timing.json, the agent's own usage line); anything not reported is "not measured".
5. The result records scores per item, not a single winner. More code or more passing tests is never a reason to rank an agent higher.
