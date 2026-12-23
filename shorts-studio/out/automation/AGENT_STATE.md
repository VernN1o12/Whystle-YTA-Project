# Agent state

Updated: 2026-12-23 20:32 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 1 of 3 done (`longer-days`: authored, rendered, all gates PASS,
upload `needs_reauth` exit 4; see `out/automation/v6.md`, commits `0e006cc`, `6bc162a`, `20c0546`).
`lightning-heat`: authoring done (attempt 2; pass A on `opencode/deepseek-v4.1-flash-free`, pass B
recovered in temp script `resume_author_b.py` with free `opencode/nemotron-3.5-lightning-free`; 10
shots, 5 beats, 47 caption chunks, timeline 845 frames / 28.2 s). Storyboard cameras hand-repaired
(S1/S2 studio window, S3/S4 void orbs, S5/S6 stillroom photon streak/clock, S7 sit -> stand to avoid
the engine sit-pose hair bug + clipboard, S8 stroll for body action, S9 stillroom mug, S10 at the
window) and stills re-rendered: numeric 10/10 OK. Pre-render gates PASS: `check_beats --shots` 0
errors, `npm run typecheck` 0, `shortscheck` 0/0, `check_episode --require-timeline` 0 errors,
`visual_check` PASS (static looks 6, inserts 60%, max bucket 40%, cards 2, devices 7, body-action 1,
caption number+unit intact), publish kit OK. `authoring.json` state `ok`, model
`opencode/nemotron-3.5-lightning-free`, 4 claims / 0 need review, queue `rendering`. Vision
storyboard review unavailable (HTTP 429 `provider.free-limit`), `owner_review=true`.

## Last finished step
Step 7c-2: `lightning-heat` storyboard repaired, stills re-rendered (numeric 10/10 OK), all
pre-render gates PASS, `authoring.json` updated; committed with the episode data and queue change.

## Next step
1. Render from `shorts-studio`:
   `python -X utf8 ..\scripts\run_episode.py lightning-heat --max-minutes 240`
   in a background shell with timeout >= 3600 s. If the OpenCode server restarts and cancels the
   shell, verify on-disk `out/lightning-heat/status.json` / `run.log` / process list; remove a stale
   `out/automation/run.lock` only after confirming no `run_episode`/node render process is alive.
2. Confirm gates: `verify.py`, `shortscheck.py --publish`, `shortscheck.py`,
   `check_episode.py --require-timeline`, `visual_check.py`, `check_beats.py --shots`,
   `look_variety.py`, `qa_frames.py`. Commit the `timeline.json` audio rewrite.
3. Try `python -X utf8 ..\scripts\upload_youtube.py lightning-heat` -> expect exit 4
   `needs_reauth` (owner block; no login attempt).
4. Append `lightning-heat` numbers to `out/automation/v6.md`, refresh this file + heartbeat, commit.
5. Author `closest-to-space` (queue `ready`, attempts 0):
   `python -X utf8 scripts\author_episode.py closest-to-space` from the repo root in a background
   shell with a long timeout. Watch for free-tier 429 (`provider.free-limit`) or server restarts.
   If quota is exhausted and unresolvable: record `paused: limit` here, save state, commit, stop
   cleanly (never switch to a paid model/API). Otherwise repair storyboard, render, gates, upload
   attempt, document like `longer-days`.
6. After the three briefs: finalize `v6.md`, overwrite `HANDOFF.md` (<=80 lines), refresh
   `DECISIONS.md`, then task 8 (cloud spike `--gl=swangle` on a copy of `stop-time`, write
   `out/automation/cloud_feasibility.md`, no pipeline change) and task 9 (Phase 7 hardening in
   `scripts/nightly.py`: retries/backoff on network steps only, delete only `out/<slug>/chunks/` after
   verify OK, weekly summary; self-tests + docs + evidence).

## Half-done files
- None uncommitted (last commit includes `queue.json`, `shorts-studio/src/episodes/index.ts`,
  `shorts-studio/src/episodes/lightning-heat/`, automation docs).
- Ignored working files: `shorts-studio/out/lightning-heat/` (authoring.json, storyboard.jpg,
  board/, publish.json, logs) and `public/lightning-heat/voice.wav`.
- `queue.json`: `longer-days` = needs_reauth attempts 1; `lightning-heat` = rendering attempts 2;
  `closest-to-space` = ready attempts 0; 4 old items `needs_human`.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant: Token has been expired or revoked` (see `NEEDS_OWNER.md`). Owner runs
  `python scripts/upload_youtube.py --login`, then `python scripts/upload_youtube.py <slug>`.
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap applies.
- Vision storyboard review unavailable for `longer-days` (free VL endpoint 503) and `lightning-heat`
  (free-tier 429 `provider.free-limit`); numeric gate passed, `owner_review=true`.
