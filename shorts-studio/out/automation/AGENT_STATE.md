# Agent state

Updated: 2026-12-18
Branch: `automation-v1`

## Current task
Task 5 (V5): build `moon-fingernails-v2` as a NEW episode (keep v1), hand-authored through the
V3 beat-sheet contract (`beats.json` then `shots.json`), using v1's script and 4 science claims.
Render, master, verify, run `look_variety.py`, write `out/automation/v5.md` with before/after.

## Last finished step
Task 5 step 3 (author + gates): `bc8999e feat(episode): author moon-fingernails-v2 ...`
- `src/episodes/moon-fingernails-v2/{episode.json,beats.json,shots.json,index.tsx}` plus generated
  `timeline.json` and `words.json`; `src/episodes/index.ts` registers `MoonFingernailsV2`, `shotCount: 12`.
- Voice cache reused ("Voice unchanged since the last call: reusing it"); plan: 13 segments, 12 shots,
  26.3 s (790 frames), 37 caption chunks, 27 cuts/min, median 1.9 s, loops to S1.
- Passed: `check_beats.py moon-fingernails-v2 --shots` (0 errors), `check_episode.py moon-fingernails-v2
  --require-timeline` (0 errors, 2 warns: sfx/music not built yet), `visual_check.py moon-fingernails-v2`
  (PASS: looks 10, inserts 58%, bucket 17%, cards 4, devices 12, body-action 1), `visual_check.py
  --calibrate` (stop-time pass, v1 fail), `check_author_prompt.py` ok, `npx tsc --noEmit` exit 0.
- Design: stillroom S1 medium (hook), S2 close, S7 blackout insert (versus card), S10 photon insert
  (timeline card), S11 spark insert; studio S3 desk insert (number card), S4 medium, S5 desk insert
  (ruler card), S6 tall-stack insert, S8 close, S12 stroll medium; void S9 phase 4 paper-column insert.

## Next step
1. From `shorts-studio`: `python -X utf8 ../scripts/sfx.py moon-fingernails-v2` (cached clips,
   v1 clips/events/music; check `out/moon-fingernails-v2/sfx.json` and timeline audio levels).
2. Re-run `check_episode.py moon-fingernails-v2 --require-timeline` (expect 0 errors, 0 warns) and
   `plan.py moon-fingernails-v2` only if audio keys need refresh; then the render:
   `python -X utf8 ../scripts/run_episode.py moon-fingernails-v2 --from gates`.
3. `python -X utf8 ../scripts/look_variety.py out/moon-fingernails-v2/moon-fingernails-v2-final.mp4
   --slug moon-fingernails-v2`; write `out/automation/v5.md` with before/after numbers; confirm v1
   files untouched; commit; update AGENT_STATE/HANDOFF/DECISIONS.

## Half-done files
`out/moon-fingernails-v2/` (ignored): has `voice.wav`, `voice_meta`, `words.json`, `timeline.json`
(copied by plan), `shotlist.md`; no sfx/render yet. `public/moon-fingernails-v2/voice_raw.wav` and
`public/moon-fingernails-v2/voice.wav` exist from voice.py. v1 snapshot in `out/moon-fingernails-v1/`.

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap once it exists.
