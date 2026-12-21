# Agent state

Updated: 2026-12-22
Branch: `automation-v1`

## Current task
Task 5 complete. Infra+task 6 progress:
1) `resume_agent.py` DONE (`8b65a3d`); task `WhystleAgentResume` registered (daily 08:00 + 3 h
   repetition for 15 h, WakeToRun; next run 08:00 today). Tests: dry-run, limit quiet exit, timeout,
   live-lock refusal passed.
2) Project `opencode.json` DONE (`fa3490b`): 5 deny-only V2 permission rules (`shell
   git push --force*`, `read *.env`, `*.env.*`, `.secrets/**`, `*/.secrets/**`). JSON valid.
3) NEXT: nightly job (`scripts/nightly.py`): next brief -> author -> render -> verify -> private
   upload -> notify, with 3/week cap, passing-gates-only, wake/lid-closed checks. Keep nightly
   scheduler UNREGISTERED until `out/automation/OWNER_APPROVED_V2` exists. Uploads remain blocked
   (`needs_reauth`, `NEEDS_OWNER.md`).

## Last finished step
Infra step 2 (`fa3490b`): added project-level `opencode.json` deny rules only; documented in
`SKILL.md` section 14; JSON validation passed. No permission loosened.

## Next step
Build/test nightly job and its wake/lid-closed checks; inspect `powercfg` settings (AC sleep never,
wake timers currently disabled=0, laptop ASUS TUF F15, Modern Standby S0, lid setting hidden).
Check whether `powercfg /setacvalueindex ... RTCWAKE 1` works from normal shell; if not, owner block.
Then notifications, weekly cap tests, state updates. After task 6 -> task 7 fresh briefs, task 8
swangle spike, task 9 hardening.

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
