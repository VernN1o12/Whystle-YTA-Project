# Agent state

Updated: 2026-12-18
Branch: `automation-v1`

## Current task
Task 5 (V5): build `moon-fingernails-v2` as a NEW episode (keep v1), hand-authored through the
V3 beat-sheet contract (`beats.json` then `shots.json`), using v1's script and 4 science claims.
Render, master, verify, run `look_variety.py`, write `out/automation/v5.md` with before/after.

## Last finished step
Task 5 step 4a (sfx + stills + frame review):
- `7648af1 chore(v5): build sfx stem and audio levels...` - sfx.py: 5 clips from library, 0 fetched;
  voice -24.7 LUFS, effects -20.2, music -10.3; mix voice 0.8, sfx 0.268, music 0.0455.
- `8e6795c fix(v5): reframe studio medium and close, fit timeline card, walk loop shot left`
  - S4 now paper-moon S1 centered studio medium; S8 head-and-shoulders close; S10 timeline
    card valueAt 0.3, tick "FUTURE"; S12 strolls left 1.45 -> 0.72 with facing -1.
- Gates after edits: `check_beats.py --shots` 0 errors, `check_episode.py --require-timeline`
  0 errors 0 warnings, `visual_check.py` PASS (looks 10, inserts 58%, bucket 17%, cards 4,
  devices 12, body-action 1), `visual_check.py --calibrate` pass, `check_author_prompt.py` ok,
  `npx tsc --noEmit` exit 0.
- Stills run `--from gates --to stills` OK (stills 78 s + guides 73 s). Main-composition frames
  checked in `out/moon-fingernails-v2/frames/`: f0020, f0075, f0165, f0250, f0395, f0432, f0480,
  f0535, f0600, f0680, f0725, f0738, f0775 all read well (cards fit, captions clear, tags intact).

## Next step
1. From `shorts-studio` run the render end to end:
   `python -X utf8 ../scripts/run_episode.py moon-fingernails-v2 --from gates`
   (gates, voice, plan, stills, sound, render, master, verify, look-variety, thumbnail, publish-kit;
   about 10-15 min, 790 frames).
2. If any stage fails, read `out/moon-fingernails-v2/status.json` + `run.log`; fix episode data only
   (never gate scripts). Otherwise write `out/automation/v5.md` with before/after numbers
   (v1 snapshot in `out/moon-fingernails-v1/`: 26.8 s, -14.0 LUFS, -1.5 dBTP, 20.5 cuts/min,
   790 frames, 37 chunks, 6 failing visual rules), verify v1 files untouched, commit, update
   AGENT_STATE/HANDOFF/DECISIONS.

## Half-done files
`out/moon-fingernails-v2/` (ignored): has board/, frames/, storyboard.jpg, stills, shotlist, run.log,
status.json; no final mp4 yet. `out/moon-fingernails-v1/` snapshot untouched. Next task after V5 is
task 6 (nightly job + `scripts/resume_agent.py` + `opencode.json` deny rules).

## Resume command
```
opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

## Blocked: owner
- Uploads: `invalid_grant` (see `NEEDS_OWNER.md`). Owner runs `upload_youtube.py --login`.
- `OWNER_APPROVED_V2` missing: nightly scheduler stays unregistered; 3/week cap once it exists.
