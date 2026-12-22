# Agent state

Updated: 2026-12-22 18:48 (+08:00)
Branch: `automation-v1`

## Current task
Task 7 (V6: 3 fresh briefs end to end). 1 of 3 done (`longer-days`: authored, rendered, all gates PASS,
upload `needs_reauth` exit 4; see `out/automation/v6.md`, commits `0e006cc`, `6bc162a`, `20c0546`).
Now on `lightning-heat`:
- Attempt 1 pass A (`opencode/deepseek-v4.1-flash-free`, 18:35:44-18:40:34): exit 0 but `check_beats`
  failed (6 framing/set mismatches between shots and beats); recorded in `authoring.json`.
- Attempt 2 pass A (same free model, 18:40:35-18:44:15): exit 0, `beats` + `voice` (55.4 s) + `plan`
  passed (18:44:15); pass B started 18:45:14 on deepseek-v4.1-flash-free.
- At ~18:46 the OpenCode server restarted and cancelled the background command; pid 20004 was dead,
  no opencode/node child remained, stale `out/automation/run.lock` removed. Waited 2 min: no orphan
  pass-B output was written (shots.json still the scaffold).
- Recovery: `resume_author_b.py` (in temp dir) acquires `run.lock`, runs pass B attempt 2 with the
  model fallback chain (free only), then normalize_shots, fix_shot_count, beats-shots + gate_shots,
  storyboard, publish_kit, write_record(state=ok, attempts=2), queue -> rendering. Running in
  background shell `sh_29d5d96a50014Z86gZ1aWLuI1N` since ~18:47; log `out/lightning-heat/recovery.log`.

## Last finished step
Step 7c-1: `lightning-heat` attempt 2 pass A passed all pass-A gates; pass B recovery launched.

## Next step
1. When pass B recovery finishes: read `out/lightning-heat/recovery.log` and
   `out/lightning-heat/authoring.json`. If storyboard numeric fails (or frames look wrong), repair
   cameras in `src/episodes/lightning-heat/shots.json` (see `longer-days` repairs), re-render stills
   with `node ..\scripts\stills.mjs lightning-heat --scale 0.5` from `shorts-studio`, run
   `board.py`, verify all numeric + manual look, then re-run the storyboard/publish tail and
   `write_record` (state=ok, attempts=2, comp_id=LightningHeat).
2. Commit `queue.json`, `shorts-studio/src/episodes/index.ts`, `src/episodes/lightning-heat/`;
   update this file + heartbeat.
3. Render: `python -X utf8 ..\scripts\run_episode.py lightning-heat --max-minutes 240` from
   `shorts-studio` in a background shell; confirm all gates (verify, shortscheck --publish,
   check_episode --require-timeline, visual_check, check_beats, look_variety, qa_frames) and try
   `upload_youtube.py lightning-heat` -> expect exit 4 `needs_reauth` (owner block). Append numbers
   to `out/automation/v6.md`, commit.
4. Author + render `closest-to-space` the same way (attempts counter currently 0).

## Half-done files
- `queue.json`: `lightning-heat` = authoring attempts 2; `closest-to-space` = ready attempts 0;
  `longer-days` = needs_reauth attempts 1.
- `shorts-studio/src/episodes/index.ts` + `src/episodes/lightning-heat/`: uncommitted attempt 2
  pass-A outputs (beats.json, episode.json, timeline.json, words.json, index.tsx) + scaffold
  shots.json; pass B running.
- `shorts-studio/out/lightning-heat/`: ignored working files + recovery.log.
- `out/automation/run.lock`: held by the recovery script until it exits.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant: Token has been expired or revoked` (see `NEEDS_OWNER.md`). Owner runs
  `python scripts/upload_youtube.py --login`, then `python scripts/upload_youtube.py <slug>`.
- `OWNER_APPROVED_V2` missing: `WhystleNightly` stays unregistered; 3/week cap applies.
- Vision storyboard review for `longer-days`: free VL endpoint 503; `owner_review=true`.
