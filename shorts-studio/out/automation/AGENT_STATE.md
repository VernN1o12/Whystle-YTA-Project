# Agent state

Updated: 2026-12-23 21:22 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 2 of 3 done:
- `longer-days`: authored, rendered, all gates PASS, upload `needs_reauth` exit 4 (see `v6.md`).
- `lightning-heat`: authored (attempt 2, free fallback `opencode/nemotron-3.5-lightning-free`),
  storyboard repaired, rendered clean 20:30:38-20:37:08 (390 s wall; render 238.2 s, 3 chunks),
  1080x1920, 28.6 s, -14.0 LUFS / -1.5 dBTP; all gates PASS, upload exit 4 `needs_reauth`
  (commits `7455013`, `cf3a574`; numbers in `v6.md`).
- `closest-to-space`: authoring attempt 1 pass A 20:44:29-20:50:29 (exit 0), voice 116.4 s, plan
  0.8 s, pass B 20:52:27-20:57:56 (exit 0, deepseek free). Gates: beats-shots 0, typecheck 0,
  shortscheck 0 errors/4 warnings, check_episode 0 errors/3 warnings (18 cuts/min, sfx/music
  missing), visual FAIL on one caption break: `39: 'farthest point' / 'on land'`. Attempt 2 pass B
  started 20:58:04, wrote `shots.json` at 21:07:54 and rendered frames at 21:08-21:09, then was
  stopped manually at 21:13:51 (killed authoring tree, wrapper exit 1) after it stalled without
  finishing gates. `authoring.json` still shows attempt 1 gates/state `authoring`; queue item is
  `authoring` attempts 2. Stale `run.lock` (dead pid 15960) removed. Current data (attempt 1 pass A +
  attempt 2 pass B `shots.json`) passes beats-shots, shortscheck, check_episode; only the visual
  caption rule still fails.

Task 8 (cloud spike): DONE `64c8114` — report `out/automation/cloud_feasibility.md` (swangle vs
angle; 288 frames 1129.48 s vs 72.8 s; 7708.3 vs 77.09 CPU-s; SSIM 0.9952 / PSNR 47.35 dB; ~1.8 h
vs ~7 min projected; keep local angle). Temp `src/cloudspike/` and `out/cloud-spike/` removed; raw
harness in `%TEMP%/opencode/cloudspike/`.

Task 9 (Phase 7 hardening): DONE `6b5ecd1` — nightly retries with backoff for free upload/check/
notifier (never reauth exits 4/11 or paid actions), Telegram send retry, `cleanup_chunks` after
`verify OK`, low-disk warning <15 GB, weekly summary, self-test 53 PASS, evidence `phase7.md`.

## Last finished step
Step 10: Task 8 report written, DECISIONS appended, temp spike dirs removed, committed `64c8114`.

## Next step
1. Fix captions for `closest-to-space` (do not edit `visual_check.py`):
   - `scripts/plan.py` `caption_chunks`/`split_run` must never leave the plain word `point` at a
     caption chunk edge. With `maxWords=2` a chunk containing `point` must have >=3 words to keep
     `point` interior, so generic fix: rebalance the run so `point` is interior (e.g. 11-word run
     becomes 2+2+3+2+2), and set `closest-to-space` `captions.maxWords` to 3 in `episode.json` so
     no check_episode maxWords warning appears. Test all episodes' words with `caption_chunks` +
     `visual_check.caption_breaks`; verify longer-days / lightning-heat captions unchanged.
   - Re-run `python -X utf8 ..\scripts\plan.py closest-to-space` from `shorts-studio`, confirm
     `visual_check.py closest-to-space` PASS (47 chunks expected if only that run rebalanced, or
     fewer with maxWords 3), then run all pre-render gates.
   - Run authoring tail functions (temp script or direct import) to set `authoring.json` state `ok`
     attempts 2 / model deepseek free, storyboard numeric check, publish kit; update queue status
     `rendering`; commit plan.py + episode data + queue + index.ts.
2. Inspect `out/closest-to-space/frames/*.png` (attempt 2 shots) + run
   `node ..\scripts\stills.mjs closest-to-space --scale 0.5`, `python ..\scripts\board.py
   closest-to-space`; repair cameras/poses in `src/episodes/closest-to-space/shots.json` if needed
   (no engine/check edits); update `authoring.json` storyboard fields.
3. Render from `shorts-studio`:
   `python -X utf8 ..\scripts\run_episode.py closest-to-space --max-minutes 240`
   (background shell, timeout >= 3600 s; task 9 code deletes `out/closest-to-space/chunks/` after
   verify OK). Confirm all gates + `nightly.confirm_gates`; commit timeline audio rewrite; try
   `python -X utf8 ..\scripts\upload_youtube.py closest-to-space` (expect exit 4 `needs_reauth`);
   record numbers in `v6.md`, commit.
4. Task 7 closeout: finalize `v6.md` (pass rate, repairs, timings, needs_human, incidents),
   overwrite `HANDOFF.md` (<=80 lines), refresh `DECISIONS.md`/state, commit.
5. Final closeout: ensure `HANDOFF.md` <=80 lines, `DECISIONS.md` current; disable/unregister
   `WhystleAgentResume` and write `out/automation/DONE.md`; commit; refresh heartbeat.
   (`WhystleNightly` stays unregistered until `OWNER_APPROVED_V2`.)

## Half-done files
- `shorts-studio/src/episodes/closest-to-space/` (untracked; episode.json/beats.json/words.json/
  timeline.json/shots.json/index.tsx) and `shorts-studio/src/episodes/index.ts` (ClosestToSpace
  registered, shotCount may need sync) — uncommitted.
- `queue.json`: `closest-to-space` = `authoring` attempts 2; others unchanged.
- `shorts-studio/src/cloudspike/` and `out/cloud-spike/`: removed. `out/automation/run.lock`:
  stale, remove before any new run.
- `out/closest-to-space/`: ignored working dir (authoring.log, authoring.json, frames, prompts,
  jsonl logs; no storyboard/board yet for attempt 2).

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
