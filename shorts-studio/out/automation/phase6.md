# Phase 6 — nightly job, approval, notifications, wake-from-sleep (task 6)

Date: 2026-12-22. Branch `automation-v1`. All $0, no admin/UAC, no logins.

## What exists now

### 1. Resume job for the automation agent (infra)
- `scripts/resume_agent.py` (`8b65a3d`, docs `238682a`, guard `7eeb09b`): own PID lock
  `out/automation/resume.lock` (stale cleared, live second instance exits 2), 2 h child tree kill,
  lifecycle lines in `out/automation/resume.log`, free-model `opencode run --auto "Read
  shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."`, quiet exit 0
  on free-tier rate/quota text (`FreeUsageLimitError`, `rate limit`, `429`, `quota exceeded`, ...).
- Guard so the 08:00 tick never starts a second agent while work is active: skips (exit 0, logged) if
  `nightly.lock` or `run.lock` holds a live PID, or if `out/automation/agent_active.lock` was updated
  in the last 12 minutes. The active agent refreshes that heartbeat after every step.
- Task Scheduler `WhystleAgentResume`: `pythonw.exe scripts/resume_agent.py`, cwd = skill root,
  Interactive/Limited, daily 08:00 + repeat every 3 h for 15 h (08:00, 11:00, 14:00, 17:00, 20:00,
  23:00), WakeToRun, StartWhenAvailable, battery-friendly, IgnoreNew, limit 2 h 5 m. State Ready,
  next run 2026-12-22 08:00.
- Tests: `--dry-run` OK; limit text -> quiet exit 0 + `rate/quota limit detected`; timeout kills child
  (exit 124); live lock exits 2; real run with fresh heartbeat exited 0 and logged
  `skip: an interactive agent session updated agent_active.lock 0s ago`; stale heartbeat (>12 min)
  returns None; live nightly/run locks detected.

### 2. Project config deny rules
- `opencode.json` (`fa3490b`, docs `5c113a6`): exactly 5 deny-only rules in the V2 `permissions`
  array — `shell git push --force*`; `read` for `*.env`, `*.env.*`, `.secrets/**`, `*/.secrets/**`.
  No allow/ask rule and no other setting; global config had no permissions. JSON validated.
- Undo: `git revert fa3490b`.

### 3. Nightly orchestrator `scripts/nightly.py` (`7eeb09b`, test fix `7f59664`)
One episode end to end per run: next ready brief -> `author_episode.py` -> `run_episode.py` ->
independent gate confirmation -> private `upload_youtube.py` -> `notify.py`.
- Flags: `--dry-run`, `--status`, `--self-test`, `--register-task`, `--unregister-task`,
  `--max-minutes 240`, `--author-timeout 7200`.
- Locks: `out/automation/nightly.lock` (PID, stale cleared); exits 2 if another nightly is live or
  `resume.lock` / `run.lock` holds a live PID. Keep-awake via
  `SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED)` released on exit.
- Approval + cadence: while `out/automation/OWNER_APPROVED_V2` is missing, at most 3 authored
  episodes per rolling 7 days (ledger `out/automation/nightly_runs.json`, git-ignored) and
  `--register-task` refuses (exit 1) so `WhystleNightly` stays unregistered. The marker lifts the cap;
  gates and private-only uploads still apply. An episode is counted when authoring starts, so failed
  authoring counts toward the cap. No marker is created by the script.
- Order per run: weekly cap (quiet skip) -> pending upload first (`rendering`/`rendered`/
  `needs_reauth` with `status.json` ok + final mp4, not yet uploaded) -> `upload_youtube.py --check`
  (exit 4/11 = re-login needed: one notification with the exact `--login` command, exit 4, no
  authoring started; exit 10 reminder-due-but-valid is logged and continues) -> no ready brief = quiet
  exit 0 -> author -> render -> confirm gates -> upload -> notify.
- Independent gate confirmation before upload: `authoring.json` state ok and every authoring gate
  exit 0 (when present); `status.json` state ok and stages gates/plan/render/master/verify/
  look-variety/publish-kit all exit 0; re-runs `verify.py` (requires `verify OK`), `shortscheck.py
  --publish`, `shortscheck.py`, `check_episode.py --require-timeline`, `visual_check.py`,
  `check_beats.py` — any failure means no upload, queue item set `needs_human`, failure alert.
- Upload confirmation: `upload_youtube.py` exit 0 AND `upload.json` `state=uploaded`, non-empty
  `video_id`, `privacy=private`; otherwise treated as a failure and alerted.
- Alerts via `notify.py --source nightly`:
  - success: title, duration, attempts/gates, claims total + claims needing review (from
    `authoring.json.claims`, falling back to `episode.json.science`), `private` video id, Studio link
    `https://studio.youtube.com/video/<id>/edit`, watch link, weekly count while capped, and
    "Review it in YouTube Studio; set it public only when happy, then pin the comment from
    out/<slug>/publish.json."
  - failure: slug, stage, redacted error tail, where to look, "No video was published; all uploads
    stay private."
  - A reauth detected inside `upload_youtube.py` alerts there (with queue update); nightly logs and
    exits 4 without a duplicate toast.
- Secrets: every logged/notified tail passes through `redact()` (TOKEN/KEY/SECRET/PASSWORD=...,
  `sk-...`, `Bearer ...`); no transcript or token files are read.
- `--register-task` (only after marker): Task Scheduler `WhystleNightly`, `pythonw.exe
  scripts/nightly.py`, cwd = skill root, Interactive/Limited, daily 02:00, WakeToRun,
  StartWhenAvailable, AllowStartIfOnBatteries, DontStopIfGoingOnBatteries, IgnoreNew, 6 h limit.
- Exit codes: 0 uploaded or clean skip (cap, no brief), 1 failure, 2 lock refused, 4 re-login needed.

## Verification (live)

| Check | Result |
|---|---|
| `python scripts/nightly.py --self-test` | `SELF-TEST PASS (42 checks)` x3 consecutive (isolated temp dirs; stubs for children) |
| `--dry-run` | approval false, 0/3, no pending uploads, no ready brief, `skip: no ready briefs and no pending uploads`, exit 0 |
| `--status` | queue 4x `needs_human`, weekly 0/3, `registered_state: not registered`, exit 0 |
| `--register-task` without marker | refusal `OWNER_APPROVED_V2 is missing; nightly scheduler stays unregistered`, exit 1; `Get-ScheduledTask WhystleNightly` absent |
| live lock test (`resume.lock`) | real run exited 0 with heartbeat; unit: live `nightly.lock` refused, stale cleared, live `resume.lock`/`run.lock` block, release removes lock |
| deliberate failure alert (real `notify.py`) | nightly `notify_owner` + `failure_message` with `TOKEN=should_be_redacted`: `notify: log=ok toast=ok telegram=skipped`, rc 0; `alerts.jsonl` entry shows `TOKEN=[redacted]`, no secret leaked |
| Telegram | optional env `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` not set -> skipped; toast + JSONL work offline ($0) |
| `py_compile` all touched scripts | exit 0 |

Self-test scenarios (42 checks): rolling 7-day window counting, cap at 3 and 4 counted, approval lifts
cap, secret redaction, success/failure/reauth message content, task plan, live/stale lock, blocking
locks, register refusal without marker, cap reached quiet skip, reauth precheck -> exit 4 + one alert +
no authoring + not counted, full success order author -> render -> upload + ledger/queue + Studio
link/pin comment, author failure -> alert + counted + `needs_human`, render failure -> stage/error
alert + `needs_human`, pending upload first without authoring, independent gate failure -> no upload,
marker lifts cap, no ready briefs quiet exit, upload-side reauth exit 4 without duplicate alert.

## Wake-from-sleep probe (AC power)

Method: helper (`%TEMP%\opencode\wake_probe_helper.py`) checked AC online, registered one-off task
`WhystleWakeProbe` with the same principal/settings as `WhystleNightly` (pythonw, Interactive/Limited,
WakeToRun, StartWhenAvailable, battery allowed) for `now + 120 s`, then called
`SetSuspendState(hibernate=False, force=True, disableWakeEvent=False)` and waited for the probe
script's timestamp log. Probe wrote its own timestamp; helper unregistered the probe task.

Observed:
- armed 06:55:10; `SetSuspendState` called 06:55:21; probe scheduled for 06:57:10.
- Kernel-Power: 06:55:21 id 187 (SetSuspendState), 06:55:26 id 42 entering sleep (Application API),
  id 40 driver `vpcivsp` stopped the power transition, 06:55:27 id 107 resumed; Power-Troubleshooter:
  sleep 06:55:21 -> wake 06:56:47; 06:56:47 id 506 entering Modern Standby, session 1 -> 2.
- Probe task ran at **06:57:10** (timestamp file) — exactly on schedule, while the system was in
  Modern Standby (entered 06:56:47), with no user interaction.
- 06:57:48 id 507 exiting Modern Standby, reason `Input Keyboard` (after the probe had already fired;
  no 507/id 1 wake event was logged at 06:57:10, i.e. the task executed during Modern Standby rather
  than the timer lighting the display).
- `WhystleWakeProbe` removed (confirmed not registered); helper's recorded `resumed_at` 06:56:47 was
  `SetSuspendState` returning when Modern Standby began — the probe timestamp 06:57:10 is the
  authoritative evidence. No repo files were touched by the probe.

Conclusion: on this laptop (S0 Low Power Idle; no S1/S2/S3), a scheduled task with WakeToRun and the
nightly task's settings fires on time while the machine is asleep on AC. The timer did not force an
exit from Modern Standby; it does not need to for a background pythonw task. Not proven: whether
`WhystleNightly` itself keeps the machine awake for its full 6 h (keep-awake sets ES_SYSTEM_REQUIRED;
verified only as a code path, no multi-hour run yet) and behaviour on battery (left unchanged).

## Lid-closed check (policy verified; physical lid test not possible for the agent)

Power settings read with `powercfg /q` (active scheme `Turbo`):

| Setting | AC | DC (battery) |
|---|---|---|
| `SUB_BUTTONS LIDACTION` | 0 = Do nothing | 1 = Sleep |
| `SUB_SLEEP STANDBYIDLE` | 0 = never sleep | 180 s |
| `SUB_SLEEP RTCWAKE` | 1 = enabled (was 0; set 2026-12-22 from a normal shell, exit 0) | 0 = disabled |
| `SUB_ENERGYSAVER` etc. | unchanged | unchanged |

So on AC the laptop does not sleep on idle and does nothing when the lid is closed; closing the lid on
AC therefore leaves a running nightly job undisturbed, and the 02:00 task can run/wake with the lid
closed. On battery the laptop sleeps after 180 s and on lid close and wake timers are off — run on AC.

Physical lid-closed test was not performed (the agent cannot close the lid). Owner manual test
(optional, 3 min, AC power, lid closed): (1) with a scheduled task registered, temporarily set a
one-off WakeToRun task to run `pythonw -c "import datetime,pathlib;pathlib.Path(r'C:\Users\<you>\wake_test.txt').write_text(datetime.datetime.now().isoformat())"`
in 3 minutes, or wait for the real 02:00 run; (2) close the lid; (3) reopen after the time and check
the file exists. Policy values above already guarantee the lid does not sleep the machine on AC.

## Approval model and what stays unregistered

- `out/automation/OWNER_APPROVED_V2` does **not** exist. Consequences: `WhystleNightly` is not
  registered (verified absent), max 3 authored episodes per rolling 7 days is enforced, and nothing in
  this step scheduled anything new besides the already-registered `WhystleAgentResume`.
- Uploads are always `private`; the owner reviews in Studio and publishes manually, then pins the
  comment from `out/<slug>/publish.json`. Nightly never sets public/publish_at.
- Owner actions to enable the schedule: create `shorts-studio/out/automation/OWNER_APPROVED_V2`
  (any content; it is a marker), then `python scripts/nightly.py --register-task`; re-login with
  `python scripts/upload_youtube.py --login` when the YouTube token reports `invalid_grant`.
- Power change undo: `powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP RTCWAKE 0` +
  `powercfg /setactive SCHEME_CURRENT`.
- Code undo: revert `7f59664`, `7eeb09b`, `238682a`, `8b65a3d`, `fa3490b`; disable/unregister
  `WhystleAgentResume`.

## Not yet verified (expected; no extra work invented)
- Real `WhystleNightly` 02:00 fire and full live nightly run: task stays unregistered until
  `OWNER_APPROVED_V2`; the live flow is covered by the 42-check self-test and the probe task fire.
- Telegram delivery: optional free bot token is an owner-only setup; toast + JSONL alert path verified.
- The 7-consecutive-night acceptance belongs to Phase 7 (task 9), after the owner marker and re-login.
