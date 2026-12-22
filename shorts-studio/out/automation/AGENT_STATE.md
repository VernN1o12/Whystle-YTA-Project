# Agent state

Updated: 2026-12-22 18:24 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). `longer-days` authored (attempt 1: pass A deepseek-v4.1-flash-free;
pass B fell back to `opencode/nemotron-3.5-lightning-free` after deepseek `provider.free-limit` 429 at
07:30; wrapper timeout orphaned the fallback files, recovery tail completed post-B at 18:22).
Record: `out/longer-days/authoring.json` state=ok, queue=rendering, attempts=1, 4 claims / 0 need review,
publish kit OK. `shots.json` cameras repaired by hand: all 11 storyboard frames numeric OK (S8 fixed,
S1 window / S2 desk / S10 stroll / S11 window echo, S9 fov 50 in range). Vision storyboard review
returned unavailable (free VL endpoint 503) -> `owner_review: true`; numeric + manual board check OK.
Remaining fresh briefs: `lightning-heat`, `closest-to-space`.

## Last finished step
Step 7b-1: `longer-days` authoring + publish kit committed (`0e006cc`); queue item `rendering`.
First render attempt failed in `plan`: caption 41 split `About one` / `point eight` because `plan.py`
lacked millisecond abbreviations, so `visual_check` failed on the number+unit rule. Fixed in `6bc162a`
(`UNIT_ABBR` gains `millisecond(s): ms`; caption is now `1.8 ms`, 47 chunks; `visual_check` PASS).

## Next step
1. Run `python -X utf8 ..\scripts\run_episode.py longer-days --max-minutes 240` from `shorts-studio`
   in a background shell with a >2400 s timeout; wait for completion (do not start another render).
2. Verify: `verify.py out/longer-days/final.mp4`, `shortscheck.py longer-days --publish`,
   `shortscheck.py longer-days`, `check_episode.py longer-days --require-timeline`, `visual_check.py`,
   `check_beats.py`, `look_variety.py`, QA frames (`qa_frames.py`).
3. Try `python -X utf8 ..\scripts\upload_youtube.py longer-days` -> expected `needs_reauth` exit 4 (owner block).
   Record timings/QA in `out/automation/v6.md`; commit, refresh state + heartbeat.
Then author/render `lightning-heat` and `closest-to-space` one at a time.

## Half-done files
- `shorts-studio/out/longer-days/`: authoring.json, publish.json, board/ (ignored; no video yet).
- `queue.json`: `longer-days` = rendering, attempts 1; `lightning-heat`, `closest-to-space` = ready.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `python scripts/upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap applies.
