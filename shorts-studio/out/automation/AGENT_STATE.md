# Agent state

Updated: 2026-12-23 20:47 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 2 of 3 done:
- `longer-days`: authored, rendered, all gates PASS, upload `needs_reauth` exit 4 (see `v6.md`).
- `lightning-heat`: authored (attempt 2, free fallback `opencode/nemotron-3.5-lightning-free`),
  storyboard repaired, rendered clean 20:30:38-20:37:08 (390 s wall; render 238.2 s, 3 chunks),
  1080x1920, 28.6 s, -14.0 LUFS / -1.5 dBTP; all gates PASS, upload exit 4 `needs_reauth`
  (commits `7455013`, `cf3a574`; numbers in `v6.md`).
- `closest-to-space`: queue status `authoring` (first launch at 20:40 aborted immediately because
  protected `scripts/nightly.py`/`notify.py` had uncommitted task 9 edits; it only created the
  scaffold: `src/episodes/closest-to-space/{episode.json,index.tsx,shots.json,timeline.json}`,
  registered `ClosestToSpaceEpisode` in `src/episodes/index.ts` with shotCount 1, set queue status
  `authoring`, attempts still 0, no opencode attempt ran). Task 9 edits were finished and committed
  (`6b5ecd1`), so a re-run is clean.

Task 9 (Phase 7 hardening): DONE in `6b5ecd1` — nightly retries with backoff for free upload /
upload --check / notifier (never reauth exits 4/11 or paid actions), Telegram send retry in
`notify.py`, `run_episode.py` `cleanup_chunks` after `verify OK` + low-disk warning below 15 GB,
weekly summary (`--weekly-summary`, `out/automation/weekly_summary.md`), `nightly.py --self-test`
53 checks PASS, docs in `SKILL.md`, evidence `out/automation/phase7.md`. Note: the three V6
episodes rendered before this change still keep their `out/<slug>/chunks/`.

## Last finished step
Step 9: Phase 7 hardening implemented, tested (53 self-test checks + inline cleanup/notify tests),
documented, committed `6b5ecd1`.

## Next step
1. Re-run authoring for `closest-to-space` from the repo root:
   `python -X utf8 scripts\author_episode.py closest-to-space`
   in a background shell with a long timeout (per-attempt opencode timeout 1800 s, up to 3 attempts,
   free models only). Watch for free-tier HTTP 429 `provider.free-limit` or OpenCode server restart:
   verify on-disk `out/closest-to-space/authoring.log`/`authoring.json` and the episode files before
   assuming failure; if the wrapper dies during pass B, a temp recovery tail script can finish pass B
   (see `resume_author_b.py` in the temp dir). If the free quota is exhausted and unresolvable:
   record `paused: limit` in this file, save state, commit, stop cleanly (never switch to a paid
   model/API).
2. When authoring finishes: read `out/closest-to-space/authoring.json`; inspect
   `out/closest-to-space/storyboard.jpg` + `board/*.png`; repair cameras/poses in
   `src/episodes/closest-to-space/shots.json` if needed (no engine/check edits); re-render stills
   (`node ..\scripts\stills.mjs closest-to-space --scale 0.5` then
   `python ..\scripts\board.py closest-to-space` from `shorts-studio`); run pre-render gates
   (`check_beats --shots`, `npm run typecheck`, `shortscheck`, `check_episode --require-timeline`,
   `visual_check`); update `authoring.json` storyboard; commit `queue.json`,
   `src/episodes/index.ts`, `src/episodes/closest-to-space/`.
3. Render from `shorts-studio`:
   `python -X utf8 ..\scripts\run_episode.py closest-to-space --max-minutes 240`
   (background shell, timeout >= 3600 s; new task 9 code will delete `out/closest-to-space/chunks/`
   after verify OK). Confirm all gates + `nightly.confirm_gates`; commit timeline audio rewrite;
   try `python -X utf8 ..\scripts\upload_youtube.py closest-to-space` (expect exit 4
   `needs_reauth`); record numbers in `v6.md`, commit.
4. Task 7 closeout: finalize `v6.md` (pass rate, repairs, timings, needs_human, incidents),
   overwrite `HANDOFF.md` (<=80 lines), refresh `DECISIONS.md`/state, commit.
5. Task 8 (cloud spike, read-only): on a temp copy of `stop-time` render one 288-frame chunk with
   `--gl=swangle` instead of `--gl=angle` at concurrency 2; record time + CPU, compare frames with
   the angle render (`out/stop-time/chunks/chunk0.mp4`), project full-episode times; write
   `out/automation/cloud_feasibility.md`; restore/remove the temp copy; no pipeline change.
6. Final closeout: `HANDOFF.md` <=80 lines, `DECISIONS.md` current; when all nine tasks are done or
   blocked-owner, disable/unregister `WhystleAgentResume` and write `out/automation/DONE.md`; commit.

## Half-done files
- `queue.json`: `closest-to-space` = `authoring` attempts 0 (scaffold step done; no model attempt);
  `lightning-heat` + `longer-days` = `needs_reauth`; 4 old items `needs_human`.
- `shorts-studio/src/episodes/index.ts` + `src/episodes/closest-to-space/`: scaffold from the
  aborted 20:40 launch, uncommitted; the re-run will reuse/overwrite it.
- `shorts-studio/out/closest-to-space/`: ignored working files (authoring.log).
- Task 9 is committed (`6b5ecd1`); task 8 not started.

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
