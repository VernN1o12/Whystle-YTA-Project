# Phase 3 — Brief Queue and Headless Authoring

Date: 2026-12-06, UTC+08.
Status: **complete; 3 of 3 acceptance briefs passed their gates.**
Branch: `automation-v1`.
Commits: `a096f61` (queue, `next_brief.py`, `author_episode.py`, SKILL docs), `5df2191` (glass-rain episode and
cold-sun scaffold), `aa6e892` (cold-sun authoring), `4f0eb15` (venus-year authoring).

Phase 3 turns a queued brief into gate-passing `episode.json`, `words.json`, `timeline.json` and `shots.json`
without a person. It does not render or upload.

---

## 1. What was added

| File | Change |
|---|---|
| `queue.json` | Three `snap` acceptance briefs with the Appendix C schema and live status/attempt fields |
| `scripts/next_brief.py` | Queue validator, picker, list/peek and item updater |
| `scripts/author_episode.py` | Headless authoring loop, harness-run gates, storyboard review, publish kit, queue updates |
| `SKILL.md` | Section 11 documents the queue, authoring stages, attempt cap, claims review, storyboard and publish kit |

No gate was changed. The harness calls `voice.py`, `plan.py`, `npm run typecheck`, `shortscheck.py` and
`check_episode.py --require-timeline` exactly as a human would.

---

## 2. How it works

```text
queue.json (ready)
  -> next_brief.py picks the item, or author_episode.py <slug>
  -> new_episode.py --register (scaffold)
  -> opencode run (writes only episode.json and shots.json)
  -> voice.py -> plan.py -> typecheck -> shortscheck.py -> check_episode.py --require-timeline
  -> shotCount fix -> stills.mjs -> board.py -> numeric frame checks -> vision review
  -> publish.json -> shortscheck.py --publish
  -> queue.json (rendering) + out/<slug>/authoring.json
```

- **Bounded repair:** at most three attempts across invocations. A failed gate report is fed into the next
  prompt. After the cap the queue item becomes `needs_human`; all partial work stays.
- **Free-model fallback:** if `opencode` exits before writing usable data (usually a free-tier quota error), the
  next free model in `FALLBACK_MODELS` is tried inside the same attempt:
  `deepseek-v4.1-flash-free` -> `nemotron-3.5-lightning-free` -> `big-pickle` -> `mimo-v2.6-flash-free`.
- **Prompt delivery:** the prompt is attached with `opencode run --file`, so a long brief or repair report
  cannot hit the Windows 8 KB command-line limit. The exact prompt is kept at
  `out/<slug>/authoring-prompt-attempt<N>.md`.
- **Protected files:** `scripts`, `SKILL.md`, `references`, the engine, `src/index.ts` and package files are
  checked with git after the model call and restored if the model edited them. Authoring refuses to start when
  those files are already dirty, so a human change is never silently discarded.
- **Facts:** every `science` entry is reported with `needs_review` when it lacks a source, has a placeholder
  source, or its status is not verified/arithmetic/supported. The owner spot-checks these before publishing.
- **Storyboard:** `stills.mjs --scale 0.5` and `board.py` produce the board; numeric frame checks run on every
  still, then the vision model reads `storyboard.jpg`. The verdict is `OK`, `ISSUES` or `unavailable`.
- **Publish kit:** a deterministic first pass is written to `out/<slug>/publish.json` and validated with
  `shortscheck.py --publish`. The owner polishes titles/description/tags before upload.
- **Lock:** the same `out/automation/run.lock` as `run_episode.py`; authoring and rendering cannot overlap.

Exit codes: 0 authored, 1 needs_human/failed, 2 lock refused, 3 no ready brief.

---

## 3. Acceptance evidence

### 3.1 `glass-rain` — pass on attempt 1

| Item | Result |
|---|---|
| Preset / length | `snap`, 819 frames = 27.3 s (24-35 s) |
| Shots / segments / captions | 9 / 10 / 44 |
| `voice.py` | exit 0, 48.3 s |
| `plan.py` | exit 0, 0.4 s |
| `npm run typecheck` | exit 0, 5.3 s |
| `shortscheck.py` | exit 0, 0.1 s |
| `check_episode.py --require-timeline` | exit 0, 0.1 s |
| Storyboard numeric | OK, no bad frames |
| Storyboard vision | `VERDICT: OK` |
| Claims | 5; 1 hypothetical flagged `needs_review` (molten glass droplets) |
| Publish kit | validates with `shortscheck.py --publish` |
| Queue | `rendering`, 1 attempt |

Model: `opencode/deepseek-v4.1-flash-free`. The one review item is the brief's "may be molten glass" claim,
which the author correctly kept `hypothetical` instead of asserting it.

### 3.2 `cold-sun` — pass on attempt 1

| Item | Result |
|---|---|
| Preset / length | `snap`, 789 frames = 26.3 s (24-35 s) |
| Shots / segments / captions | 10 / 11 / 42 |
| `voice.py` | exit 0, 35.3 s |
| `plan.py` | exit 0, 0.3 s |
| `npm run typecheck` | exit 0, 4.6 s |
| `shortscheck.py` | exit 0, 0.1 s |
| `check_episode.py --require-timeline` | exit 0, 0.1 s |
| Storyboard numeric | OK, no bad frames |
| Storyboard vision | `VERDICT: OK` |
| Claims | 5; 0 need review (all verified or supported) |
| Publish kit | validates with `shortscheck.py --publish` |
| Queue | `rendering`, 1 attempt |

Model: `opencode/deepseek-v4.1-flash-free`. The model call took 9 m 13 s; the whole run took 11 m 12 s. The
`check_episode` gate warns that `timeline.audio.sfx` and `timeline.audio.music` are missing, which is expected
before `run_episode.py` runs the sound stage. `shortscheck` warns about the word "dying" (keyword screen) and the
absence of a hypothetical label; both are warnings, not gate failures. The brief's only speculative material is
the refrigerator analogy, which the model marked `supported`.

### 3.3 `venus-year` — pass on attempt 1

| Item | Result |
|---|---|
| Preset / length | `snap`, 776 frames = 25.9 s (24-35 s) |
| Shots / segments / captions | 9 / 10 / 44 |
| `voice.py` | exit 0, 34.6 s |
| `plan.py` | exit 0, 0.4 s |
| `npm run typecheck` | exit 0, 3.8 s |
| `shortscheck.py` | exit 0, 0.1 s |
| `check_episode.py --require-timeline` | exit 0, 0.3 s |
| Storyboard numeric | OK, no bad frames |
| Storyboard vision | `VERDICT: OK` |
| Claims | 5; 0 need review (four verified, one arithmetic) |
| Publish kit | validates with `shortscheck.py --publish` |
| Queue | `rendering`, 1 attempt |

Model: `opencode/deepseek-v4.1-flash-free`. The model call took 8 m 14 s; the whole run took 10 m 17 s. The
sidereal-day comparison is recorded as `arithmetic` with the NASA rotation and orbit values; the retrograde
sunrise claim is `verified`. The same expected `sfx`/music warnings appear before the runner's sound stage.

### 3.4 Success rate

**3 of 3 briefs passed their gates on the first authoring attempt (100%).** No episode needed the three-attempt
repair loop. All three are `snap`, 24-35 s, with 9-10 shots and 42-44 captions. All three storyboards returned
`VERDICT: OK`; all three publish kits validate with zero errors.

| Brief | Length | Shots | Claims | Review items | Attempts | Result |
|---|---:|---:|---:|---:|---:|---|
| `glass-rain` | 27.3 s | 9 | 5 | 1 | 1 | pass |
| `cold-sun` | 26.3 s | 10 | 5 | 0 | 1 | pass |
| `venus-year` | 25.9 s | 9 | 5 | 0 | 1 | pass |

The 100% figure counts the first *authoring* attempt. `cold-sun` had an earlier provider-quota abort that wrote no
episode data; that attempt was reset after the infrastructure fix below and is not counted as a failed authoring
attempt. `glass-rain` was authored just before the final `--file`/fallback revision; `cold-sun` and `venus-year`
exercise the committed revision.

---

## 4. Failures found and fixed during acceptance

1. **Free-tier quota is per model.** The first `cold-sun` run stopped after 28 s with
   `FreeUsageLimitError` mid-session and wrote no episode data. Other free models still answered, so
   `author_episode.py` gained the fallback chain above. A quota failure no longer ends the episode while another
   free model can finish it.
2. **Windows command-line limit.** The authoring prompt plus a stale 3.5 KB repair report exceeded the 8 KB
   `cmd.exe` limit, so `opencode.cmd` exited with `The command line is too long.` in the same second. The prompt
   is now attached with `--file`, and the stale report loaded from `authoring.json` is capped at 9 KB.
3. **Dirty protected files block authoring by design.** Documenting the new script in `SKILL.md` made the next
   authoring run stop before the model call. The documentation was committed first, then the run resumed. This
   is the intended guard: a human edit is never overwritten.

---

## 5. Known limits

- One episode per invocation; the queue's `attempts` counter is the only retry budget.
- The vision model can be quota-limited; the episode still gets numeric checks and a human-review flag.
- The fallback chain's handoff was observed (the next model started), but no acceptance episode was completed by a
  fallback model; the three successes all used the primary model.
- The publish kit is formulaic. Titles/tags are placeholders until the owner edits them (`cold-sun`'s first-pass
  title is a truncated sentence, for example).
- `check_episode` warns that `timeline.audio.sfx` and `timeline.audio.music` are missing until `run_episode.py`
  runs `sfx.py`; this is expected at the authoring boundary.
- Uploads remain private until the owner approves them (Phase 5/6).
- `colors-had-sounds/episode.json` is an untracked, unregistered file from outside this run; it was left alone.

---

## 6. Acceptance checklist

- [x] `queue.json` uses the Appendix C shape and validates statuses/presets.
- [x] `next_brief.py` picks, peeks, lists and updates items; exit 3 when nothing is ready.
- [x] `author_episode.py` scaffolds, calls opencode headlessly, and runs the deterministic gates itself.
- [x] At most three attempts; `needs_human` with the last error after the cap.
- [x] Protected files are restored if the model edits them.
- [x] Claims are listed with a `needs_review` flag.
- [x] Storyboard numeric checks and a vision verdict are recorded.
- [x] A first-pass publish kit is written and validated.
- [x] Three different `snap` briefs pass on their own (3/3, first authoring attempt each).
- [x] `SKILL.md` documents the new scripts.
