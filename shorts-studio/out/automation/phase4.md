# Phase 4 — Thumbnails

Date: 2026-12-07, UTC+08 (work started 2026-12-06).
Status: **complete; every finished Short has a 1080x1920 thumbnail.**
Branch: `automation-v1`.
Commit: `5025d09` (deterministic thumbnails, runner stage, SKILL docs).

Phase 4 gives every finished episode a thumbnail without ChatGPT, a paid image service or a new render pass.
The art is the episode's own frame; the title is drawn deterministically with Pillow.

---

## 1. What was added

| File | Change |
|---|---|
| `scripts/thumbnail.py` | New generator: board still or main-composition frame -> 1080x1920 PNG with the title in the Shorts-safe area |
| `scripts/run_episode.py` | `thumbnail` stage now calls `thumbnail.py` and checks that `thumbnail.png` exists |
| `SKILL.md` | Section 12 documents the command, sources, safe-area layout, QA and the runner stage |

No existing gate was changed.

---

## 2. How it works

```text
episode.json + timeline.json + <Id>Board composition
  -> stills.mjs <slug> <first shot> --scale 1     (caption-free key pose, 1080x1920)
  -> luma/std/edge/saturation check                (same thresholds as qa_frames.py)
  -> optional fallback: stills.mjs --frames 25/50/75% of the first shot
  -> fit to 1080x1920, two-line title on a navy panel with an amber bar
  -> out/<slug>/thumbnail.png + thumbnail.json
```

- **Default source:** the first segment's shot from the storyboard (`S1`), rendered at full size. The board
  composition is the author's key pose, already portrait, and has no burned-in captions.
- **Manual sources:** `--shot S2` picks another storyboard pose; `--frame N` renders frame `N` of the main
  composition (includes the live caption, useful for an action moment). `--no-text` leaves the frame clean.
- **Safe area:** the panel starts at y=190, below the 130 px top bar; its maximum width is 860 px from x=60, left
  of the 130 px right rail; it stays above the 420 px bottom UI. Text shrinks from 136 px to 56 px to fit.
- **QA:** the source still and the final PNG must pass the `qa_frames.py` luma/std/edge/saturation limits. If the
  board still fails, the script tries the main composition's hook frames, warns that captions will be visible, and
  only exits 1 if none pass.
- **No cost:** Pillow and the local Remotion bundle only. No model call, no external service.

The runner calls the same command, so a full pipeline writes the thumbnail after `verify`:

```bash
python ../scripts/run_episode.py <slug>
python ../scripts/run_episode.py <slug> --from thumbnail --to thumbnail
```

---

## 3. Acceptance evidence

All six finished Shorts have `out/<slug>/thumbnail.png` at 1080x1920. Each source still and each final PNG passed
the numeric QA. Text is the episode's two-line title, upper-cased.

| Episode | Source | Thumbnail text | Board QA | Final QA | Size (kB) |
|---|---|---|---|---:|---:|---:|
| `paper-moon` | board `S1` | THIS PAPER IS 42 / FOLDS FROM THE MOON | pass | pass | 557 KB |
| `stop-time` | board `S1` | WHAT IF YOU COULD STOP / TIME FOR TEN SECONDS | pass | pass | 528 KB |
| `moon-fingernails` | board `S1` | THE MOON IS / LEAVING | pass | pass | 417 KB |
| `glass-rain` | board `S1` | GLASS RAIN / SIDEWAYS | pass | pass | 445 KB |
| `cold-sun` | board `S1` | ONE DEGREE / ABOVE ZERO | pass | pass | 399 KB |
| `venus-year` | board `S1` | A DAY IS LONGER / THAN A YEAR | pass | pass | 427 KB |

`paper-moon` and `stop-time` are older finished masters that had no thumbnail; they are now covered.
`glass-rain`, `cold-sun` and `venus-year` are authored but not rendered yet, so their thumbnails come from the
storyboard stills and will still match the first shot when the videos render.

`thumbnail.json` records the source path, mode (`board`, `frame` or `frame-fallback`), chosen shot/frame, source
QA, final QA and panel layout. Example (`glass-rain`):

```json
{
  "mode": "board",
  "shot": "S1",
  "board_qa_ok": true,
  "post_qa_ok": true,
  "text": ["GLASS RAIN", "SIDEWAYS"],
  "panel": [60, 190, 842, 318],
  "thumbnail": "out\\glass-rain\\thumbnail.png"
}
```

The runner stage was exercised directly on `glass-rain` (`Run` + `stage_thumbnail`) and completed in 12.5 s; the
stage command is the same one documented above.

---

## 4. Problem found and fixed

**Live captions in main-composition frames.** The first implementation scored `stills.mjs --frames` around the
first shot. Those frames include the burned-in caption, so cold-sun, venus-year and moon-fingernails showed a
partial phrase (“DEGREE ABOVE”, “IS LONGER”, “IS LEAVING”) over the character. That looks like a screenshot, not
a designed thumbnail. The default source is now the `<Id>Board` still, which is the same art without captions.
`--frame` remains available for an action moment, with a warning in the docs.

The title panel's opacity was also raised from 202 to 236 after the first pass, so the panel stays navy over a
bright planet instead of turning olive; all six files were regenerated with the final value.

---

## 5. Known limits

- The board still is the shot's key pose, not an emotion picked by a human. `moon-fingernails` and `glass-rain`
  show the character's eyes-closed smile; `--frame` or `--shot` can be used for a different moment.
- The title comes from `episode.json` `title`, not the owner's polished `publish.json` `thumbnail_text`. The
  first-pass `thumbnail_text` values from `author_episode.py` are truncated, so the episode title is safer.
- `--frame` includes the live caption; the default board still does not.
- The thumbnail is not part of `shortscheck.py --publish`; acceptance is file existence + numeric QA + the
  owner's eye. Phase 5 will upload it with `thumbnails.set`.
- `out/` is gitignored. The PNGs are on disk now; regenerate any of them with
  `python ../scripts/thumbnail.py <slug>`.
- Shorts viewers mostly see the swipe feed, so the first second still matters more than the thumbnail (as the
  plan notes).

---

## 6. Acceptance checklist

- [x] `thumbnail.py` creates a 1080x1920 PNG without a paid tool or model.
- [x] The default frame has the key object and the face clear of the Shorts UI zones.
- [x] A short title is overlaid, large and readable.
- [x] `out/<slug>/thumbnail.png` exists for every finished Short (six episodes).
- [x] Source and final PNGs pass the `qa_frames.py` numeric thresholds.
- [x] The runner's `thumbnail` stage calls the generator and fails if the file is missing.
- [x] `SKILL.md` documents the script.
