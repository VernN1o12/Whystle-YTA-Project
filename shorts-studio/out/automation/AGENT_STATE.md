# Agent state

Updated: 2026-12-23 20:44 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 2 of 3 done:
- `longer-days`: authored, rendered, all gates PASS, upload `needs_reauth` exit 4 (see `v6.md`).
- `lightning-heat`: authored (attempt 2, free fallback `opencode/nemotron-3.5-lightning-free`),
  storyboard repaired, rendered clean 20:30:38-20:37:08 (390 s wall; render 238.2 s, 3 chunks,
  concurrency 2, `--gl=angle`), 1080x1920, 28.6 s, -14.0 LUFS / -1.5 dBTP; `verify OK`,
  `shortscheck --publish` 0/0, `shortscheck` 0/0, `check_episode --require-timeline` 0/0,
  `visual_check` PASS, `check_beats --shots` 0 errors, `look_variety` PASS (6 looks, 31 cuts/min,
  16% near-static), `qa_frames` 19/0, `nightly.confirm_gates` []. Upload attempt exit 4
  `needs_reauth` (queue `needs_reauth`, alert appended 20:38:30). Numbers in `v6.md`.
- `closest-to-space`: still `ready`, attempts 0.

## Last finished step
Step 7c-3: `lightning-heat` rendered, independent gates confirmed, private upload attempted
(`needs_reauth` owner block), `v6.md` + `DECISIONS.md` updated, state + heartbeat committed.

## Next step
1. Author `closest-to-space` from the repo root:
   `python -X utf8 scripts\author_episode.py closest-to-space`
   in a background shell with a long timeout (per-attempt opencode timeout 1800 s, up to 3 attempts;
   fails over free text models only). Watch for free-tier HTTP 429 `provider.free-limit` or an
   OpenCode server restart (check `out/closest-to-space/authoring.log` / `authoring.json` on disk
   before assuming failure; a temp recovery tail script like `resume_author_b.py` can finish pass B
   if the wrapper dies). If the free quota is exhausted and unresolvable: record `paused: limit` in
   this file, save state, commit, stop cleanly (never switch to a paid model/API).
2. When authoring finishes: read `out/closest-to-space/authoring.json`; inspect
   `out/closest-to-space/storyboard.jpg` + `board/*.png`; repair cameras/poses in
   `src/episodes/closest-to-space/shots.json` if needed (no engine/check edits), re-render stills
   (`node ..\scripts\stills.mjs closest-to-space --scale 0.5; python ..\scripts\board.py closest-to-space`),
   run pre-render gates (`check_beats --shots`, `npm run typecheck`, `shortscheck`,
   `check_episode --require-timeline`, `visual_check`), update `authoring.json` storyboard,
   commit episode data + queue change.
3. Render from `shorts-studio`:
   `python -X utf8 ..\scripts\run_episode.py closest-to-space --max-minutes 240`
   (background shell, timeout >= 3600 s). Confirm all gates + `nightly.confirm_gates`; commit
   timeline audio rewrite; try `python -X utf8 ..\scripts\upload_youtube.py closest-to-space`
   (expect exit 4 `needs_reauth`); record numbers in `v6.md`, commit.
4. Task 7 closeout: finalize `v6.md` (pass rate 3/3, repairs, timings, needs_human, incidents),
   overwrite `HANDOFF.md` (<=80 lines), refresh `DECISIONS.md`/state, commit.
5. Task 8 (cloud spike, read-only): on a temp copy of `stop-time` render one 288-frame chunk with
   `--gl=swangle` instead of `--gl=angle` at concurrency 2; record time + CPU, compare frames with
   the angle render (`out/stop-time/chunks/chunk0.mp4`), project full-episode times; write
   `out/automation/cloud_feasibility.md`; restore/remove the temp copy; no pipeline change.
6. Task 9 (Phase 7 hardening, WIP edits already in working tree): finish low-disk warn + chunk
   cleanup in `run_episode.py` after verify OK, Telegram retry test, SKILL.md docs, `phase7.md`,
   run `nightly.py --self-test` and commit.
7. Final closeout: `HANDOFF.md` <=80 lines, `DECISIONS.md` current; when all nine done or
   blocked-owner, disable/unregister `WhystleAgentResume` and write `out/automation/DONE.md`; commit.

## Half-done files
- Task 9 WIP (uncommitted, not yet part of step 7c): `scripts/nightly.py` (retry/backoff for upload
  and upload --check, weekly summary builder + `--weekly-summary`, self-test 53 checks PASS) and
  `scripts/notify.py` (Telegram send retry/backoff). Next: `run_episode.py` chunk cleanup after
  verify OK + disk warning, test, docs, evidence.
- `queue.json`: `longer-days` = needs_reauth attempts 1; `lightning-heat` = needs_reauth attempts 2;
  `closest-to-space` = ready attempts 0; 4 old items `needs_human`.
- Ignored working files: `shorts-studio/out/lightning-heat/` (chunks/ still present because this
  render ran before the task 9 cleanup change; safe to delete via cleanup after verify OK).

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
