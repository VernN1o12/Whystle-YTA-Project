# Agent state

Updated: 2026-12-18
Branch: `automation-v1`

## Current task
Task 4 — V4 motion polish (idle motion, entrances, purposeful camera, mouth; measure render time/stage).

## Last finished step
- Task 3: `upload_youtube.py --check` -> `needs_reauth` (`invalid_grant`, exit 4). Hard stop for
  uploads only. Wrote `out/automation/NEEDS_OWNER.md`, toast sent (`notify: log=ok toast=ok`).
- Task 2: `queue.json` has glass-rain, cold-sun, venus-year, colors-had-sounds all `needs_human`,
  `next_brief.py --peek` exit 3 (no ready briefs). Nothing rendered.
- Task 1: visual_check shape fix committed `8753ed7`.

## Next step
V4: read `shorts-studio/src/engine` actor/camera code and the V4 items in visual_fix_plan.md;
implement idle motion, entrances, purposeful camera, voice-driven mouth; rerun all gates; measure
render time per stage on stop-time; commit; write `out/automation/v4.md`.

## Half-done files
None.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: YouTube token expired/revoked (`invalid_grant`). Owner runs
  `python scripts/upload_youtube.py --login`. See `NEEDS_OWNER.md`.
- V5 owner checkpoint / `OWNER_APPROVED_V2` / nightly registration (3/week cap applies).
