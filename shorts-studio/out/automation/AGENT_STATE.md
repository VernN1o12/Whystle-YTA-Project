# Agent state

Updated: 2026-12-18
Branch: `automation-v1`

## Current task
Task 4 (finish): measure per-stage timings for the V4 motion build; then Task 5 (V5): build
`moon-fingernails-v2` as a NEW episode (keep v1), beats.json + new shots.json from the shot kit,
run all gates and `look_variety.py`, render, master, verify; write `out/automation/v5.md` with
before/after numbers.

## Last finished step
Task 4 code committed `bcbe956`: idle breathing/entrances/talk mouth/camera drift/card drift.
Docs updated (HANDOFF/DECISIONS/v4.md) in the next commit. Evidence binaries moved to
`shorts-studio/out/v4-motion/` (ignored). Stray `out/--help` removed.

## Next step
1. `python scripts/run_episode.py stop-time --from gates --to sound` to capture per-stage seconds in
   `out/stop-time/status.json` (task 4 measurement); append the timing table to `v4.md`; commit.
2. V5: copy v1 mp4/timeline/shots/episode/report/thumbnail into `out/moon-fingernails-v1/`.
   Scaffold `moon-fingernails-v2` with `new_episode.py moon-fingernails-v2 MoonFingernailsV2 --title ... --register`;
   seed episode.json with v1 script/science (fixed beats, cards, edit, sound copied from v1 clips),
   write beats.json, run `check_beats.py moon-fingernails-v2`; run voice/plan; write shots.json
   (stillroom/studio + one void look, 4 card kinds, inserts, callback loop); run gates; then
   `run_episode.py moon-fingernails-v2 --from gates` (render/master/verify/look-variety/thumbnail/publish-kit).

## Half-done files
None. `out/v4-motion/` holds ignored V4 evidence.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler not registered; 3/week cap once it exists.
