# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 5 complete. Working on infra + task 6 (Phase 6 nightly job):
1) `resume_agent.py` DONE (`8b65a3d`); Windows task `WhystleAgentResume` registered (daily,
   every 3 h 08:00-23:00 via 08:00 start + 15 h repetition, WakeToRun, StartWhenAvailable,
   battery-friendly, IgnoreNew, 2 h 5 min execution limit; next run 08:00 today). Tested dry-run,
   limit detection (exit 0 quiet), timeout (kill tree, exit 124), live-lock refusal (exit 2).
2) NEXT: project `opencode.json` deny rules only (`git push --force*`, read `.secrets/**` and
   `.env` files).
3) Then nightly job (`scripts/nightly.py`): next brief -> author -> render -> verify -> private
   upload -> notify, with 3/week cap, passing-gates-only, wake/lid-closed checks. Keep nightly
   scheduler UNREGISTERED until `out/automation/OWNER_APPROVED_V2` exists. Uploads remain blocked
   (`needs_reauth`, `NEEDS_OWNER.md`).

## Last finished step
Infra step 1 (`8b65a3d`): added `scripts/resume_agent.py` (PID lock `out/automation/resume.lock`,
2 h max, log `out/automation/resume.log`, quiet exit 0 on limit errors, no paid fallback); ignored
generated automation logs/locks; documented in `SKILL.md` section 14; registered task
`WhystleAgentResume` (next run 2026-12-22 08:00 +08). `resume.log` shows timeout and limit tests.

## Next step
Add project-level `opencode.json` with ONLY deny rules (no allow/ask changes):
- shell `git push --force*` deny
- read `.secrets/**` deny (including absolute-path pattern)
- read `.env` / `.env.*` deny
Validate JSON; check opencode config parsing if possible without printing secrets. Commit, update
state/decisions. Then build/test nightly job; inspect `out/automation/phase*` docs as needed.

## Half-done files
None. `out/moon-fingernails-v2/` (ignored) holds final mp4, thumbnail, publish.json, board/, frames/,
chunks/, run.log, status.json. `out/moon-fingernails-v1/` holds v1 snapshot.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap once it exists.
