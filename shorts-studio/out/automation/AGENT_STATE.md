# Agent state

Updated: 2026-12-22 18:38 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 1 of 3 done:
- `longer-days`: authored attempt 1 (pass A deepseek-v4.1-flash-free; pass B fell back to
  `opencode/nemotron-3.5-lightning-free` after the 07:30 free-limit 429; recovery tail completed
  at 18:22), rendered 18:24:40-18:33:35 (535.2 s stages, 29.4 s master, -14.0 LUFS / -1.44 dBTP),
  all gates PASS, QA 20/0 failed, look_variety PASS (5 looks, 27 cuts/min). Upload attempt exit 4
  `needs_reauth` (owner re-login); queue item = `needs_reauth`. Details in `out/automation/v6.md`.
- `lightning-heat`, `closest-to-space`: still `ready` (attempts 0).
Commits: `0e006cc` (longer-days data), `6bc162a` (plan.py ms captions), `8164655` (decisions).

## Last finished step
Step 7b-2: `longer-days` rendered, verified, gated, upload attempted (`needs_reauth`), documented.

## Next step
Author + render `lightning-heat`:
1. `python -X utf8 scripts/author_episode.py lightning-heat` from the repo root, in a background
   shell with a long timeout (>2400 s; the wrapper timeout must not kill a running fallback), free
   models only. If all free models hit quota: write `paused: limit` in AGENT_STATE, commit, stop.
2. Check `out/lightning-heat/authoring.json` state=ok, queue=rendering; fix storyboard frames/cameras
   in `src/episodes/lightning-heat/shots.json` if numeric or visual checks fail, then complete
   storyboard/publish tail as done for `longer-days` if the fallback was orphaned.
3. Commit authored episode + queue; update this file; run
   `python -X utf8 ..\scripts\run_episode.py lightning-heat --max-minutes 240` from `shorts-studio`
   in a background shell.
4. Confirm all gates (verify, shortscheck --publish, check_episode --require-timeline,
   visual_check, check_beats, look_variety, qa_frames) and try `upload_youtube.py lightning-heat`
   -> expected exit 4 `needs_reauth`. Append numbers to `out/automation/v6.md`, commit, update state.
5. Repeat for `closest-to-space`.

## Half-done files
- `shorts-studio/out/longer-days/`: kept (ignored): final mp4, thumbnail, storyboard, chunks, QA.
- `queue.json`: `longer-days` = needs_reauth attempts 1; `lightning-heat` and `closest-to-space`
  ready attempts 0; 4 old items needs_human. Nothing rendering.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant: Token has been expired or revoked` (see `NEEDS_OWNER.md`). Owner runs
  `python scripts/upload_youtube.py --login`, then `python scripts/upload_youtube.py <slug>`.
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap applies.
- Vision storyboard review for `longer-days`: free VL endpoint 503; `owner_review=true`.
