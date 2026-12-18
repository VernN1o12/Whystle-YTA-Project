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

## 2026-12-18 — queue cleanup vs re-authoring
- Options: re-author all four failing episodes now; mark them `needs_human` and continue with V4/V5.
- Choice: mark `needs_human` now, no renders; re-authoring happens through the V6 fresh-brief runs.
- Why: task 2 only accepts a re-authored episode if it passes all three gates, and V4/V5 change the
  engine and the authoring contract that those episodes would be built against. Re-authoring twice
  wastes render time on a $0 budget.
- Undo: set the statuses back in `queue.json`.
