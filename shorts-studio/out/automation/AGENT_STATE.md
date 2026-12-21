# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 5 (V5) complete. Next: infra + task 6 (Phase 6 nightly job). Need `scripts/resume_agent.py`
(lock file, 2-hour max, log `out/automation/resume.log`, quiet exit on limit error), Windows Task
Scheduler task `WhystleAgentResume` every 3 h 08:00-23:00 with wake, project-level `opencode.json`
deny rules (only ADD; never loosen), and the nightly job (next brief -> author -> render -> verify ->
private upload -> notify) with wake/lid-closed test. Until `out/automation/OWNER_APPROVED_V2` exists:
nightly scheduler stays unregistered and at most 3 episodes/week, only passing-gate briefs, private
uploads only.

## Last finished step
Task 5 complete:
- Clean rerun `python -X utf8 ../scripts/run_episode.py moon-fingernails-v2 --from gates` finished
  2026-12-22 06:36:23: state `ok`, all 12 stages exit 0, `publish-kit` passed.
- `out/automation/v5.md` written (`38bd289`): before/after table + stage timings + preservation check.
- v1 source hashes match snapshot; v1 artifacts untouched. No upload attempted.
- Earlier V5 commits: `bc8999e`, `fd13a78`, `7648af1`, `8e6795c`, `8b8df1f`, `d7d6979`.

## Next step
1. Inspect existing automation scripts (`run_episode.py`, `author_episode.py`, `next_brief.py`,
   `upload_youtube.py`, `notify.py`), `out/automation/phase2.md`, `phase3.md`, `phase4.md`, `phase5.md`,
   `baseline.md`, and `opencode run --help` / opencode config docs.
2. Add `scripts/resume_agent.py`; test lock/limit/log behavior; register `WhystleAgentResume`.
3. Add project-level `opencode.json` deny rules only (git push --force*, .secrets/**, .env files).
4. Implement/test nightly job with 3/week cap, gate-only selection, private upload, notifications;
   keep daily task unregistered while `OWNER_APPROVED_V2` missing. Run a lid-closed/wake check if
   possible in normal shell; record any owner-only block in `NEEDS_OWNER.md`.
5. Update HANDOFF/DECISIONS/state, commit after each step. Then task 7 (V6 3 fresh briefs), task 8
   (swangle spike), task 9 (Phase 7 hardening).

## Half-done files
None. `out/moon-fingernails-v2/` (ignored) holds final mp4, thumbnail, publish.json, board/, frames/,
chunks/, run.log, status.json. `out/moon-fingernails-v1/` holds v1 snapshot. No source edits pending.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap once it exists.
