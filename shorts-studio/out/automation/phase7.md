# Phase 7 hardening

Date: 2026-12-23
Branch: `automation-v1`
Scope (AUTONOMY task 9): retries with backoff on network steps (never retry paid actions), delete
only `out/<slug>/chunks/` after `verify OK`, weekly summary. Budget: $0.

## What changed

### 1. Retries with backoff (network steps only)
- `scripts/nightly.py`
  - `with_backoff(fn, what, retry_if, attempts=3, backoff=5.0)`: retries transient failures with
    exponential waits (5 s, 10 s), logging each retry and a final giving-up line.
  - Private upload (`do_upload`): retries `upload_youtube.py <slug>` up to 3 times when the exit code
    is not 0, 4 or 11. Exit 4/11 (`needs_reauth`) is never retried. `upload_youtube.py` already
    retries 5xx/network errors inside its resumable chunk loop (2^attempt) and skips a duplicate when
    `out/<slug>/upload.json` records the video id, so a process-level retry cannot duplicate a video.
  - Upload precheck (`upload_youtube.py --check`): retries transient failures (exit not in 0, 4, 10,
    11) with the same backoff.
  - `notify_owner`: retries `notify.py` only if the notifier process itself exits non-zero (the
    Telegram HTTP call itself is retried inside `notify.py` below).
  - Paid actions are never retried: the nightly pipeline has no paid path, and no retry wrapper is
    placed around authoring or rendering. Only the free upload/check and the free notifier use it.
- `scripts/notify.py`
  - `send_telegram` retries the free Telegram `sendMessage` call up to 3 times (waits 2 s, 4 s) on
    HTTP 429, HTTP 5xx and network/timeout errors. Other 4xx (bad token/chat) fail immediately. The
    bot token never appears in a returned error string.

### 2. Disk hygiene
- `scripts/run_episode.py`
  - `cleanup_chunks(slug)` deletes only `out/<slug>/chunks/` and returns the bytes freed. It refuses
    any path that is not exactly `<out>/<slug>/chunks`, not a directory, or a symlink.
  - `stage_verify` calls it only after `verify.py` exits 0 and prints `verify OK`; the log records
    `disk hygiene: removed out/<slug>/chunks/ after verify OK (<N> MB freed)`. The raw cut, master,
    frames, boards and logs stay.
  - Preflight warns below 15 GB free (`warning:` in `run.log` plus `status.json.warnings`) and keeps
    the existing hard stop below 10 GB (`MIN_FREE_GB = 10`, unchanged).
- Existing runs before this change keep their chunks (old work is not deleted).

### 3. Weekly summary
- `scripts/nightly.py`
  - `build_weekly_summary(ledger, now_dt=None, approval=None)` reports a rolling 7-day window:
    episodes started (weekly-counted slugs), episodes made (uploaded / needs_reauth / upload_failed),
    episodes uploaded (private), failures by stage, result counts, average run time in seconds
    (finished runs with `seconds`, excluding clean `no_brief` / `cap_reached` skips) and free disk GB.
  - `weekly_summary_markdown()` renders it; `write_weekly_summary()` writes
    `out/automation/weekly_summary.md` atomically. Every nightly `finish()` refreshes it.
  - New read-only mode `python ../scripts/nightly.py --weekly-summary` prints the JSON and refreshes
    the markdown.

### Docs
- `SKILL.md` sections 10, 13, 15 updated (run_episode cleanup + warning, notify retry, nightly
  Phase 7 bullets, `--weekly-summary`, self-test count 53).

## Evidence
- `python scripts/nightly.py --self-test`: `SELF-TEST PASS (53 checks; isolated temp dirs, no real
  task/queue/alerts touched)`. New checks beyond the 42 Phase 6 checks:
  - upload retried twice then succeeds on the 3rd try with sleeps `[5.0, 10.0]`, queue `uploaded`;
  - permanent upload failure gives up after 3 tries (sleeps `[5.0, 10.0]`), result
    `upload_failed`, one failure notification;
  - upload `--check` transient failure retried once (sleeps `[5.0]`) then succeeds;
  - `needs_reauth` upload (exit 4) is not retried (1 call, no sleeps);
  - `notify_owner` retries a failed notifier once (sleeps `[5.0]`);
  - weekly summary: made `[a, d]`, uploaded `[a]`, started `[a, b, c, d, e]`, failures by stage
    `{upload: 1, render: 1, author: 1, gates: 1}`, average 95.0 s over 4 timed runs (old run outside
    the window and `no_brief` skip excluded), markdown written with the same numbers;
  - a full success flow writes `weekly_summary.md` with `Episodes made: 1 (fresh-summary)`.
- `cleanup_chunks` inline test (temp dirs): freed 1,100 bytes, removed only `chunks/`, kept sibling
  `chunks-keep/` and `demo-final.mp4`, second call returns 0, refuses a plain file named `chunks`
  with `StageError: refusing to delete unexpected path`.
- `notify.send_telegram` inline test (monkeypatched urlopen, fake token/chat in env):
  - `URLError` then HTTP 502 then 200 -> `True`, 3 calls, sleeps `[2.0, 4.0]`;
  - HTTP 400 -> `False HTTP 400: chat not found`, 1 call, no sleeps, token absent from error;
  - three timeouts -> `False timed out`, 3 calls, sleeps `[1.0, 2.0]`, token absent from error.
- `python -X utf8 scripts/nightly.py --weekly-summary` (real ledger, currently empty because
  `WhystleNightly` is not registered):
  `{"window_days": 7, "approval": false, "weekly_counted": 0, "cap": 3, "runs": 0,
  "episodes_made": [], "episodes_uploaded": [], "failures_by_stage": {},
  "average_run_seconds": null, "disk_free_gb": 49.3}` and
  `out/automation/weekly_summary.md` refreshed.
- `python -m py_compile scripts/nightly.py scripts/notify.py scripts/run_episode.py`: exit 0.

## Not done / blocked
- The plan's Phase 7 items "weekly backup of the studio folder" and "review production adjustments
  with the owner" are outside the AUTONOMY task 9 list and were not started (no invented work).
- The Phase 7 acceptance "7 consecutive nightly runs with no human intervention except approving
  uploads" cannot be exercised yet: `WhystleNightly` stays unregistered until
  `out/automation/OWNER_APPROVED_V2` exists, and every upload stops at the owner re-login block
  (`needs_reauth` exit 4). The runner and self-tests are ready for when the owner unblocks those.
