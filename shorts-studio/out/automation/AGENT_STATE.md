# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 6 (Phase 6 nightly job) in progress. Done so far:
1) `resume_agent.py` + task `WhystleAgentResume` (`8b65a3d`, `238682a`); now also skips quietly
   while `nightly.lock`/`run.lock` is live or `agent_active.lock` heartbeat is < 12 min old.
   The active agent refreshes `out/automation/agent_active.lock` after every step.
2) Project `opencode.json` deny-only rules (`fa3490b`, `5c113a6`).
3) `scripts/nightly.py` built: cap 3/week until `OWNER_APPROVED_V2`; `--register-task` refuses
   without marker; pending upload first; upload `--check` preflight; author -> run_episode ->
   independent gate confirmation -> private upload -> notify; keep-awake; lock; self-test 42 checks
   PASS; `--dry-run`/`--status`/refusal verified live; `WhystleNightly` NOT registered.
4) Power AC settings changed from normal shell (`powercfg /setacvalueindex ... RTCWAKE 1` +
   `setactive`, exit 0): RTCWAKE AC=1, STANDBYIDLE AC=0, LIDACTION AC=0; DC unchanged.
5) NEXT: wake-from-sleep test + lid-closed check; write `out/automation/phase6.md`; overwrite
   `HANDOFF.md`; commit and close task 6.

## Last finished step
Step 6b: `scripts/nightly.py` + resume guard + SKILL.md section 15 + gitignore for
nightly_runs.json/agent_active.lock. Self-test: `SELF-TEST PASS (42 checks)`. Live checks:
`--dry-run` -> skip no ready briefs; `--register-task` -> exit 1 refusal, task not registered;
`--status` -> approval false, 0/3, queue all needs_human.

## Next step
Test wake-from-sleep and lid-closed behavior honestly (see phase6.md), write phase6.md + HANDOFF,
update state/decisions, commit. Then task 7 (V6): add 3 fresh briefs to queue.json and run
`python scripts/author_episode.py` + `python scripts/run_episode.py <slug>` (or `nightly.py`) for
each; upload will hit needs_reauth (owner block). Keep heartbeat fresh after each step.

## Half-done files
`scripts/nightly.py` committed with this step. `out/automation/nightly.log` (ignored) has live
dry-run/register-refusal lines. `agent_active.lock` (ignored) heartbeat.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap applies.
