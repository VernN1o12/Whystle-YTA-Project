# Agent state

Updated: 2026-12-18
Branch: `automation-v1` (created at `6dc439a`, same tree as `main`)

## Current task
Task 2 — queue cleanup.

## Last finished step
Task 1 — fixed `visual_check.py` shape crash (dict-shaped `episode.json.shots`) and committed.
`--calibrate` passes; the four queued episodes now report rule failures instead of a traceback.

## Next step
Set `glass-rain`, `cold-sun`, `venus-year` (and `colors-had-sounds` if it is ever added) to
`needs_human` in `queue.json`; do not render them. Then task 3 (`upload_youtube.py --check`).

## Half-done files
None. Working tree clean after the task 1 commit.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked
- V5 owner checkpoint and any v2 publish need `out/automation/OWNER_APPROVED_V2` (does not exist).
- Nightly registration waits for V3/V4 to pass and the same owner approval.
- Uploads may stop on `needs_reauth`; everything else continues.
