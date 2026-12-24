# Agent state

Updated: 2026-12-24 08:42 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 2 of 3 done; `closest-to-space` data is repaired and
passes every pre-render gate; authoring tail + render are next.
- `longer-days`: authored, rendered, all gates PASS, upload `needs_reauth` exit 4 (see `v6.md`).
- `lightning-heat`: authored (attempt 2, free fallback `opencode/nemotron-3.5-lightning-free`),
  storyboard repaired, rendered clean 20:30:38-20:37:08 (390 s wall; render 238.2 s, 3 chunks),
  1080x1920, 28.6 s, -14.0 LUFS / -1.5 dBTP; all gates PASS, upload exit 4 `needs_reauth`
  (commits `7455013`, `cf3a574`; numbers in `v6.md`).
- `closest-to-space`: attempt 1 pass A + pass B complete; only failure was the caption hard break
  `39: 'farthest point' / 'on land'`. Fixed in `scripts/plan.py` (DP `avoid_point_edges` keeps the
  bare word `point` off caption chunk edges; runs without `point` byte-identical) and
  `captions.maxWords` 2 -> 3; `timeline.json` regenerated (925 frames, 30.8 s, 33 chunks, no errors).
  Attempt 2 pass B was killed locally after a stall; its server-side session
  `ses_d5d050b60ffeLmjUyZhYNxkcJN` finished at 21:20:26 (error) after writing `shots.json` + key
  frames; DB shows it idle, no further writes. Stillroom S6-S8 cameras repaired (S6 on the
  LIGHT IN A ROOM wall card in the warm shaft, S7 frozen mug mid-fall + desk papers, S8 whole frozen
  study craning up); `episode.json` notes S2-S8 and `beats.json` descriptions corrected to the actual
  set dressing. Gates: check_beats --shots 0, typecheck 0, shortscheck 0 errors/4 warnings,
  check_episode --require-timeline 0 errors/3 warnings (18 cuts/min, sfx/music not yet run), visual
  PASS (6 looks, 78% inserts, 33% max bucket, 2 cards, 6 devices, 1 body-action, caption rule intact).
  `out/closest-to-space/storyboard.jpg` + `board/S1..S9.png` rebuilt; `score_frame` OK on all 9.

## Last finished step
Step 12: authoring tail for `closest-to-space` done (temp `%TEMP%\opencode\closest\tail.py`):
gates beats-shots 0.2 s, typecheck 3.6 s, shortscheck 0.1 s, check_episode 0.1 s, visual 0.1 s all
exit 0; `run_storyboard` numeric_ok true (9/9), free VL review HTTP 503 -> `vision='unavailable'`,
`owner_review=true` (log `out/closest-to-space/storyboard-review.log`); publish kit ok (3 titles,
shortscheck --publish 0/0); `authoring.json` state `ok` attempts 2 comp `ClosestToSpace` model
`opencode/deepseek-v4.1-flash-free`, 4 claims all verified / 0 need review; queue -> `rendering`
attempts 2. Committed `a2dcde6` (queue), state commit follows.

## Next step
1. Render from `shorts-studio` (background, timeout >= 3600 s, do not poll; keep heartbeat fresh):
   `python -X utf8 ..\scripts\run_episode.py closest-to-space --max-minutes 240`
   (expected: preflight, gates, voice reuse, plan 925f, stills ~145 s, sound: 0 cached clips to
   fetch Freesound, render ~7 min 6 chunks angle, master, verify -> task 9 code deletes
   `out/closest-to-space/chunks/` after `verify OK`, look-variety, thumbnail, publish-kit).
   If it fails: read `out/closest-to-space/render.log`/stage logs, repair data (no check/engine
   edits), commit, rerun; record `paused: limit` only on quota errors.
2. After render OK: confirm `verify`, `shortscheck --publish`, `shortscheck`, `check_episode
   --require-timeline`, `visual_check`, `check_beats --shots`, `look_variety`, `qa_frames`,
   `nightly.confirm_gates`; commit `timeline.json` audio rewrite + any episode data changes; run
   `python -X utf8 ..\scripts\upload_youtube.py closest-to-space` (expect exit 4 `needs_reauth`);
   append numbers to `v6.md` (3rd row, pass rate, timings, repairs, incidents), DECISIONS, state,
   heartbeat, commit.
3. Task 7 closeout: finalize `v6.md`; overwrite `HANDOFF.md` (<=80 lines: done commits, key numbers,
   blocked exact error, decisions, <=3 questions for Claude, next step); refresh `DECISIONS.md`/
   state; commit.
4. Final closeout: ensure `HANDOFF.md` <=80 lines, `DECISIONS.md` current; disable/unregister
   `WhystleAgentResume` and write `out/automation/DONE.md`; commit; refresh heartbeat.
   (`WhystleNightly` stays unregistered until `OWNER_APPROVED_V2`.)

## Half-done files
- None in code/data: `closest-to-space` episode data is committed (`de686a6`), `queue.json` is
  `rendering` (`a2dcde6`), `shots.json` restored to committed formatting after `normalize_shots`
  (semantically identical).
- `out/closest-to-space/` (ignored): `authoring.json` now state `ok` attempt 2; `publish.json` written;
  `storyboard.jpg` + `board/S1..S9.png` rebuilt 08:37; attempt-2 frames present.
- `out/automation/run.lock`: none active; keep `agent_active.lock` heartbeat fresh.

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
