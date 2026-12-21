# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 6 (Phase 6 nightly job) COMPLETE (commit of this state = task 6 closeout).
Task 7 (V6: 3 fresh briefs end to end) is next.

## Last finished step
Step 6c: wake-from-sleep probe + deliberate alert test + `out/automation/phase6.md` + `HANDOFF.md`
overwritten. Probe task fired 06:57:10 during Modern Standby (06:56:47 entry), removed after test;
alert test `notify: log=ok toast=ok telegram=skipped`, redaction verified. `WhystleNightly` NOT
registered (marker missing); `WhystleAgentResume` Ready.

## Next step
Task 7 (V6): read `queue.json` schema; append 3 fresh ready briefs (new slugs, distinct hooks/niches,
wardrobe lock text, 3+ science claims each with sources); for each slug:
`python -X utf8 scripts/author_episode.py <slug>` -> `python -X utf8 scripts/run_episode.py <slug>`
-> confirm gates -> try `python -X utf8 scripts/upload_youtube.py <slug>` (expected `needs_reauth`);
record pass rate, repairs, render time, `needs_human` items in `out/automation/v6.md`.
Before any long render: write state + commit. Refresh `out/automation/agent_active.lock` after each
step (resume task at 08:00 skips while heartbeat < 12 min old).

## Half-done files
None. `out/automation/nightly.log`, `alerts.jsonl` test line, `nightly_runs.json` (not created yet),
`agent_active.lock` (ignored heartbeat).

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `python scripts/upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap applies.
