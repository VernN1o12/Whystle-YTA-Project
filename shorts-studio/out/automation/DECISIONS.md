# Decisions log

Format: date — options — choice — why — how to undo.

## 2026-12-18 — working branch
- Options: keep committing on `main`; create `automation-v1` at HEAD.
- Choice: created `automation-v1` at `6dc439a` and switched to it.
- Why: the autonomy brief and both plan files name `automation-v1`; `main` stays untouched as a
  recovery point. No history rewrite.
- Undo: `git checkout main` (branch can stay or `git branch -D automation-v1`).

## 2026-12-18 — missing shape patch
- Options: wait for the owner to supply `visual_check_shape_fix.patch`; fix the defect directly.
- Choice: fixed `scripts/visual_check.py` directly (normalise `episode.json.shots` list or dict).
- Why: the patch is absent from Downloads and the defect is reproducible: `colors-had-sounds` stores
  shots as a dict and the gate crashed before printing any rule. The fix is small and reversible and
  does not touch a protected gate.
- Undo: `git revert <task-1 commit>`.

## 2026-12-18 — colors-had-sounds not in queue
- Options: skip it; add a `needs_human` item with a brief derived from its `episode.json`.
- Choice: added queue item `colors-had-sounds` (`twist`, `needs_human`) with claims copied from
  `episode.json.science`.
- Why: task 2 names it explicitly, and `next_brief.py` requires every item to carry a brief and
  preset. Status `needs_human` means it is never picked.
- Undo: remove that item from `queue.json`.

## 2026-12-18 — uploads needs_reauth
- Options: stop all work; pause uploads only and continue.
- Choice: pause uploads only, write `NEEDS_OWNER.md`, send a toast, continue tasks 4–9.
- Why: the brief's hard stop is for login/OAuth; it explicitly says everything else continues.
  `WhystleYouTubeReauth` was left untouched.
- Undo: owner runs `upload_youtube.py --login`, then `--check` returns 0.

## 2026-12-18 — queue cleanup vs re-authoring
- Options: re-author all four failing episodes now; mark them `needs_human` and continue with V4/V5.
- Choice: mark `needs_human` now, no renders; re-authoring happens through the V6 fresh-brief runs.
- Why: task 2 only accepts a re-authored episode if it passes all three gates, and V4/V5 change the
  engine and the authoring contract that those episodes would be built against. Re-authoring twice
  wastes render time on a $0 budget.
- Undo: set the statuses back in `queue.json`.
