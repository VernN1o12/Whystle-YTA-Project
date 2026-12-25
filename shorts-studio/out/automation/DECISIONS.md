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

## 2026-12-18 — V4 motion implementation
- Options for speaker lip-flap: (a) precomputed voice-amplitude envelope passed to the stage,
  (b) caption-interval-driven `speech` prop without new audio assets.
- Choice: (b) caption-driven mouth flap, quantised to 5 levels at 12 fps; idle/blink sampled at 12 fps.
- Why: captions already follow the voice word clock, needs no new analysis step or assets, and the
  canvas cache still reuses poses (12 Hz sampling). An amplitude envelope can replace `speech` later.
  Idle/entrance/camera/card motion are deterministic in the shot clock and $0.
- Undo: `git revert bcbe956`.

## 2026-12-18 — V4 camera fallback
- Options: leave locked-off cameras untouched; add a small auto push-in + handheld drift.
- Choice: `camAt` adds ≤7 mm handheld drift/≤0.16° roll to every camera and a 5.5 % push-in + −2° FOV
  on shots with 0–1 keys or identical keys. Authored multi-key moves unchanged.
- Why: avoids dead static frames without editing every shot; V5+ data can still author explicit moves.
- Undo: `git revert bcbe956`.

## 2026-12-18 — queue cleanup vs re-authoring
- Options: re-author all four failing episodes now; mark them `needs_human` and continue with V4/V5.
- Choice: mark `needs_human` now, no renders; re-authoring happens through the V6 fresh-brief runs.
- Why: task 2 only accepts a re-authored episode if it passes all three gates, and V4/V5 change the
  engine and the authoring contract that those episodes would be built against. Re-authoring twice
  wastes render time on a $0 budget.
- Undo: set the statuses back in `queue.json`.

## 2026-12-18 / 2026-12-22 — V5 `moon-fingernails-v2`
- Options: edit v1 in place; snapshot v1 and build `moon-fingernails-v2` as a new episode.
- Choice: kept v1 source untouched and authored v2 by hand through the beat-sheet contract
  (`beats.json` -> `shots.json` -> `timeline.json`), reusing v1 script text, cached voice, sfx and
  4 science claims; added loop to S1, 3 sets, 4 cards (S3/S5/S7/S10) and 7 inserts; reframed
  S4/S8/S10/S12 after board review and moved the versus card out of the void look.
- Why: task 5 requires a new episode while preserving old work; reusing audio keeps cost at $0 and
  makes the before/after comparison about visuals only. Storyboard review fixed composition before
  the long render.
- Undo: `git revert 38bd289` plus the V5 commits (`bc8999e`, `fd13a78`, `7648af1`, `8e6795c`); v1
  snapshot stays in ignored `out/moon-fingernails-v1/`.

## 2026-12-22 — resume job and project deny rules
- Options for the resume job: Task Scheduler calling a PowerShell wrapper; tiny Python script with
  its own PID lock and process-tree timeout.
- Choice: `scripts/resume_agent.py` (lock `out/automation/resume.lock`, child killed at 2 h, lifecycle
  log `out/automation/resume.log`, limit regex exits 0 quietly) run by `pythonw.exe` under task
  `WhystleAgentResume` daily 08:00 + 3 h repetition for 15 h, `WakeToRun`.
- Why: one file owns the lock/timeout/limit behavior, no console window, no paid path; the script
  itself can be tested without firing a model call. Log/lock files are git-ignored.
- Undo: `Disable-ScheduledTask -TaskName WhystleAgentResume` (or unregister it) and
  `git revert 8b65a3d`.
- Project config: added `opencode.json` with 5 deny-only rules in the V2 `permissions` array
  (`shell git push --force*`, `read` for `*.env`, `*.env.*`, `.secrets/**`, `*/.secrets/**`).
  No allow/ask rule and no other setting is present; the global config had no permissions.
- Undo config: `git revert fa3490b` (delete `opencode.json`).

## 2026-12-22 — nightly job design (task 6)
- Options for the nightly orchestrator: put the chain in Task Scheduler XML as a PowerShell
  one-liner; or a Python script (`scripts/nightly.py`) that owns locks, cap, gates, upload,
  notifications and its own `--register-task`/`--unregister-task`.
- Choice: `scripts/nightly.py`. Rolling 7-day cap of 3 authored episodes while
  `out/automation/OWNER_APPROVED_V2` is missing (ledger `out/automation/nightly_runs.json`),
  marker lifts the cap; `--register-task` refuses while the marker is missing; uploads always
  private and verified from `upload.json`. Flow: cap -> pending rendered/needs_reauth upload first
  -> `upload_youtube.py --check` (stop + one notify on reauth, no wasted authoring) -> no brief
  exits 0 -> `author_episode.py` -> `run_episode.py` -> independent gate confirmation -> private
  upload -> notify. Ledger counts an episode when authoring starts, so failures count toward the
  weekly cap. Keep-awake uses `SetThreadExecutionState` for the run.
- Why: one file, testable with `--self-test` (42 isolated checks), fewest moving parts, no paid
  path, quiet skips when there is nothing useful to do. Upload failures other than reauth leave
  the queue item `rendering`; the next nightly run finds it as a pending upload because
  `status.json` is ok and the final master exists.
- Resume guard: `resume_agent.py` now skips (exit 0) while `nightly.lock`/`run.lock` is live or
  `agent_active.lock` was updated in the last 12 minutes; the active agent refreshes that
  heartbeat after each step. Why: the 08:00 tick must not start a second agent while the current
  session or a render is still running, yet must resume within one tick after a session dies.
- Power settings (task 6 wake-from-sleep): ran `powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP
  RTCWAKE 1` then `powercfg /setactive SCHEME_CURRENT` from a normal shell (exit 0, no UAC). AC
  now: wake timers enabled, sleep never, lid close = do nothing (already 0); battery values left
  unchanged (sleep after 180 s, lid close = sleep, wake timers off).
- Wake/lid verification: wake probe task (`WhystleWakeProbe`, identical principal/settings, one-off,
  removed after) fired 06:57:10 while system was in Modern Standby (entered 06:56:47; exited 06:57:48
  on input, no timer wake event — task ran during standby). Physical lid-close test is owner-only; AC
  policy verified (LIDACTION=0, STANDBYIDLE=0, RTCWAKE=1), manual steps in `phase6.md`. Undo of the
  power change is documented above.
- Undo: `powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP RTCWAKE 0 && powercfg /setactive
  SCHEME_CURRENT`; `git revert <nightly commit>` (the task is not registered yet; if registered
  later, run `python scripts/nightly.py --unregister-task`).

## 2026-12-22 ? longer-days recovery, storyboard repair and caption units (task 7)
- Orphaned fallback output: at 07:30 pass B switched from `opencode/deepseek-v4.1-flash-free`
  (HTTP 429 `provider.free-limit`) to free `opencode/nemotron-3.5-lightning-free`; the outer wrapper
  timeout killed the parent at ~07:42 while the free fallback kept writing and finished ~07:45.
  Options: rerun authoring from pass A; or treat the written pass-B files as attempt 1 and run the
  post-B tail. Choice: recovery tail (normalize_shots, fix_shot_count, gates, storyboard, publish kit,
  write_record state=ok, queue=rendering) because the episode data already passed every static gate.
  Undo: `git revert 0e006cc` (and reset queue item to ready/attempts 0 if re-authoring).
- Storyboard cameras: hand-edited `src/episodes/longer-days/shots.json` only (no checks or thresholds):
  S1 Mara at the studio window, S2 at the desk, S3/S4 desk/shelf inserts, S5 clock + desk, S6 stillroom
  window shaft, S8/S9 void orbs (S8 failed `score_frame` edge=0.349; now 1.046), S10 stroll in front
  of the desk, S11 close echo at the window; S9 fov 51 -> 50. All 11 numeric checks pass and the
  board was inspected frame by frame.
- Vision storyboard review: `opencode/nemotron-3.5-super-vl-free` returned HTTP 503 endpoint
  unavailable after 11 retries; non-strict authoring records `vision=unavailable`, `owner_review=true`.
  No paid vision model was tried. The storyboard is left in `out/longer-days/storyboard.jpg` for the
  owner; no check was bypassed (numeric gate still enforced).
- Caption unit fix: first `run_episode` attempt failed in plan with `visual_check` hard rule
  `41: 'About one' / 'point eight'` because `plan.py` `UNIT_ABBR` lacked milliseconds, so
  "one point eight milliseconds" was not folded into one atomic caption unit. Choice: add
  `millisecond(s): ms` to `UNIT_ABBR` (caption becomes `1.8 ms`; 47 chunks; check untouched).
  Undo: `git revert 6bc162a`.

## 2026-12-23 — lightning-heat authoring recovery, storyboard repair and sit-pose workaround (task 7)
- Attempt 1 pass A (`opencode/deepseek-v4.1-flash-free`, 18:35:44-18:40:34): exit 0 but `check_beats`
  failed with 6 framing/set mismatches (`check_beats --shots`); recorded, not patched by hand because
  the beat sheet and shots disagreed structurally. Attempt 2 pass A (same free model, 18:40:35-18:44:15)
  passed `beats`, `voice` (55.4 s Kokoro cached) and `plan`; pass B started 18:45:14. At ~18:46 the
  OpenCode server restarted and cancelled the wrapper; pid dead, no orphan output. Recovery choice:
  temp script `resume_author_b.py` (in the temp dir, not committed) re-acquired `run.lock`, ran pass B
  attempt 2 with the free-only model chain, then `normalize_shots`, `fix_shot_count`, gates,
  storyboard, publish kit and `write_record(state=ok, attempts=2, comp_id=LightningHeat)`. Deepseek
  pass B hit HTTP 429 `provider.free-limit`; the chain fell back to free
  `opencode/nemotron-3.5-lightning-free`, which wrote `shots.json`; authoring finished 19:18:01.
  Undo: `git revert` the lightning-heat data commit / set queue item back to ready attempts 0.
- Vision storyboard review: free VL endpoint returned HTTP 429 `provider.free-limit` (`retryAfterMs`
  3871000) in `out/lightning-heat/storyboard-review.log`; recorded `vision=unavailable`,
  `owner_review=true` (same non-strict rule as `longer-days`). No paid vision model tried; numeric
  `score_frame` gate still enforced.
- Storyboard cameras/actors: hand-edited `src/episodes/lightning-heat/shots.json` only (no engine or
  check edits): S1/S2 framed on the left-wall studio window (`pane` at x=-4.14, y=1.85, z=0.7);
  S3 tight on the yellow void orb; S4 wide showing yellow + blue orbs with the deep-blue backdrop;
  S5/S6 keep the stillroom phase-2 photon streak/light card; S7 changed `mode: "sit"` -> `"stand"`
  because the engine `outfits.ts frameOf()` does not apply the sit torso offset, leaving Mara's hair
  and hoops detached above her head (engine is protected for `author_episode.py`, so the episode
  data was changed instead); S8 `stroll` with an x step keeps the snap body-action rule satisfied
  (1/4 actor shots = 25%); S9 stays on the stillroom mug; S10 back at the tall window. Stills
  re-rendered (`stills.mjs` + `board.py`), numeric 10/10 OK, all pre-render gates PASS.
  Undo: `git checkout <prev> -- shorts-studio/src/episodes/lightning-heat/shots.json`.
- Studio storm look: the protected `studio` set has only a bright daytime garden window backdrop, so
  the storm/flash beats are carried by narration and the cut rhythm instead of a night VFX variant.
  Options were editing the protected engine set or accepting the daylight window; choice: accept and
  flag for owner review in `v6.md` (`out/lightning-heat/storyboard.jpg`, `thumbnail.png`). Undo:
  none needed; a future engine change can add a storm phase.
- Render + upload attempt: `run_episode.py lightning-heat --max-minutes 240` wall 20:30:38-20:37:08,
  all stages exit 0; independent gates + `nightly.confirm_gates` clean; `upload_youtube.py` exit 4
  `needs_reauth` (expected owner block, no login attempted). Undo: none (queue item stays
  `needs_reauth` until owner re-login; delete nothing).

## 2026-12-23 — Phase 7 hardening (task 9)
- Retry location: options were retrying whole processes in nightly vs retrying inside each tool.
  Choice: `nightly.py` retries only the free private upload, upload `--check` and a crashed notifier
  process with exponential backoff (3 tries, 5 s / 10 s), never reauth exits 4/11 and never paid
  actions (the pipeline has no paid path; authoring/rendering are not wrapped). `upload_youtube.py`
  already retries 5xx/network inside its resumable loop and refuses duplicates via `upload.json`.
  `notify.py` retries only the Telegram HTTP call (429/5xx/network, 3 tries, 2 s / 4 s; other 4xx
  fail at once). Why: keeps ownership of network semantics in the script that knows the protocol.
  Undo: `git revert <task 9 commit>`.
- Chunk cleanup: options were deleting chunks from nightly vs from `run_episode.py`. Choice:
  `run_episode.py` `cleanup_chunks()` right after `verify.py` prints `verify OK` (only
  `<out>/<slug>/chunks`, refuses symlinks/non-dirs/other paths), because manual runs benefit too and
  the verify gate is right there. Low-disk warning added at 15 GB (status.json warnings); existing
  10 GB hard stop unchanged. Old episodes' chunks were not touched. Undo: `git revert <commit>`.
- Weekly summary: rolling 7-day window computed from `nightly_runs.json`; average run time excludes
  clean skips (`no_brief`, `cap_reached`); written to `out/automation/weekly_summary.md` on every
  nightly run and via `--weekly-summary`. Undo: delete the generated md / revert commit.
- Phase 7 plan items "weekly backup" and "owner production review" were not in the AUTONOMY task 9
  list, so they were left out rather than invented as extra work.

## 2026-12-23 ? Cloud spike swangle vs angle (task 8)
- Options: (a) trust the historical `out/stop-time/chunks/chunk0.mp4` as the angle baseline;
  (b) use a temporary same-code angle re-render as the baseline while leaving old chunks untouched.
  Choice: (b). The historical chunk (mtime 2026-11-17) predates V4 engine motion polish and caption
  updates; both current angle and current swangle sit ~SSIM 0.840 / PSNR 18.6 dB from it, so it
  cannot isolate the GL backend. Fresh same-code angle vs swangle gives SSIM 0.9952 / PSNR 47.35 dB
  (0/288 frames below SSIM 0.99 or PSNR 30 dB) -> visually equivalent. Old chunk left in place.
- Spy entry: instead of editing `src/episodes/index.ts` or `Root.tsx`, registered a temporary
  standalone `StopTimeCloudSpike` composition under `src/cloudspike/` and rendered it with the same
  flags as `run_episode.py` (`--concurrency=2`, `--log=error`, `--timeout=180000`, `--gl=angle|swangle`).
  Removed `src/cloudspike/` and `out/cloud-spike/` after measuring; raw harness/results stay in the
  temp dir. No pipeline file changed. Undo: none needed (temp files deleted).
- Result/choice: `swangle` (CPU SwiftShader) is ~15.5x slower (1129.5 s vs 72.8 s for 288 frames;
  ~1.8 h vs ~7 min projected for the 1,634-frame episode) and ~100x CPU (~12.2 vs ~0.12 CPU-h),
  with ~1.8-2.0 GB peak RSS. Recommendation: keep local GPU `--gl=angle`; use `swangle` only as a
  headless no-GPU fallback; a free CPU-only cloud VM is not viable (~12 CPU-h/Short). Concise report
  in `out/automation/cloud_feasibility.md`; raw `measure.json`/`compare.json` in
  `%TEMP%/opencode/cloudspike/`. Undo: delete the report/entry if the spike is rerun.

## 2026-12-24 - Caption edge rule for the plain word "point" (plan.py)
- Options: (a) loosen `visual_check.caption_breaks`; (b) reword the script to avoid "point";
  (c) fix the chunker in `plan.py` so a display chunk never starts or ends on a bare `point`.
  Choice: (c); protected gates untouched, script keeps its natural wording ("farthest point on land").
- How: `_is_point`/`_edge_point` match the bare word like `visual_check.bare`. `avoid_point_edges(run, maxw, chunks)`
  only runs on punctuation runs that contain a plain `point`; it re-partitions the run with a small DP
  (chunks 1..maxw display words when possible, `limit = max(3, maxw + 2)` so maxWords=2 can hold one
  3-word chunk around `point`, no chunk starts/ends on `point`, cost = overflow words, 1-word chunks,
  chunk count; fallback to the old split if `point` sits at the run edge). `split_run` calls it on both
  branches; runs without a plain `point` are unchanged (verified: longer-days 47 chunks, lightning-heat 47,
  moon-fingernails-v2 37, stop-time 84 identical).
- `closest-to-space` `captions.maxWords` 2 -> 3 in `episode.json`, `timeline.json` regenerated via
  `python -X utf8 ..\scripts\plan.py closest-to-space` (925 frames / 30.8 s, 33 chunks, no overflow;
  with maxWords 2 the same DP also passes but leaves one over-limit chunk: `farthest point on`).
  Undo: `git revert <this commit>` (or restore maxWords 2 and rerun `plan.py closest-to-space`).

## 2026-12-24 - closest-to-space storyboard repair (stillroom S6-S8, notes/beats honesty)
- Context: attempt 1 pass B passed every gate except the caption edge; attempt 2 pass B was killed
  locally after stalling but its server-side session kept running until 21:20:26 (error) and wrote
  `shots.json` + key frames; session is idle, no further writes. S1-S5/S9 frames kept.
- Options: (a) move beat 4 off stillroom to studio/void (breaks max-bucket 55% / look variety);
  (b) keep pass A wording that the stillroom set cannot draw (CHIMBORAZO 6,263 m card, pinned Earth
  diagram, Everest inked poster, flattened pale band); (c) reframe S6-S8 on real stillroom props and
  correct notes/beats to match. Choice: (c).
- Cameras: S6 on the `LIGHT IN A ROOM` wall card in the warm shaft (dust in beam); S7 close on the
  frozen mug mid-fall above the desk with droplets and papers; S8 the whole frozen study craning up
  (clock, desk, chair, lamp, warm wall). `episode.json` notes S2-S8 and `beats.json` descriptions for
  beats 2-5 now name only what the sets actually show; every number stays carried by captions/cards.
- Gates after repair: check_beats --shots 0 (5 beats, 9/9 shots), typecheck 0, shortscheck 0 errors /
  4 warnings, check_episode --require-timeline 0 errors / 3 warnings (18 cuts/min, sfx/music not run),
  visual_check PASS (6 looks, 78% inserts, 33% max bucket, 2 cards, 6 devices, 1 body-action, caption
  rule intact), score_frame OK on all 9 board stills. Undo: revert the episode data commit and rerun
  `stills.mjs` / `board.py`.

## 2026-12-24 - closest-to-space completion: attempt count, upload block, render evidence
- Attempt count: attempt 1 = pass A (deepseek free, exit 0) + pass B (exit 0, failed only the
  caption edge). Attempt 2 pass B was launched by the harness, stalled, and was killed locally at
  21:13:51; its server-side session finished unattended at 21:20:26 (error) after writing
  `shots.json` + key frames. Choice: record attempts=2 (attempt 1 pass A + attempt 2 pass B output,
  repaired by hand in `de686a6` and validated by the recovery tail), no third model call, because
  the repaired data passed every gate and `run_storyboard` numeric 9/9. Undo: bump attempts and
  rerun `author_episode.py closest-to-space` if a fresh authoring pass is ever wanted.
- Render/cleanup: clean pipeline run 08:40:40-08:47:13 (393 s), 4 chunks rendered 255.2 s (angle,
  concurrency 2), 21 QA frames 0 failed, 31.3 s / 1080x1920 / -14.0 LUFS / -1.5 dBTP / 17.9 MB.
  Task 9 `cleanup_chunks` removed `out/closest-to-space/chunks/` after `verify OK` (26.1 MB freed);
  old episodes' chunks untouched. `nightly.confirm_gates` [] problems.
- Upload: `upload_youtube.py closest-to-space` exit 4 `needs_reauth`
  (`invalid_grant: Token has been expired or revoked`), queue `needs_reauth`, alert appended
  08:47:29. Same owner-only block as longer-days/lightning-heat; no login, API key, or paid path
  attempted.
- Vision review: free VL endpoint HTTP 503 after 11 retries (~135 s); recorded
  `vision=unavailable`, `owner_review=true` (same as the other two episodes); never tried paid
  vision. Storyboard/thumbnail inspected by hand.

## 2026-12-25 - private uploads under the new owner login, reminder fix, push
- Owner completed `upload_youtube.py --login`; token obtained 2026-12-25T09:29:19+08:00. No
  token, secret or client JSON was read, printed or committed.
- Uploads: `upload_youtube.py longer-days` -> `-AVmku65uqo` (09:32:01), `lightning-heat` ->
  `6YwFZg6uZIg` (09:32:18), `closest-to-space` -> `deoVmzK-rNw` (09:32:35); all exit 0, thumbnails
  set, queue `uploaded`, `channel.json` + `out/<slug>/upload.json` + `alerts.jsonl` updated.
- Privacy verification: read-only `youtube.videos().list(part='status,snippet', id=...)` returned
  all three with `privacyStatus=private` and `uploadStatus=processed` (channel `Whystle Animation`).
  Nothing was made public and no comment was posted. Undo: owner-only in YouTube Studio (delete
  the private uploads or leave them private); no public state was ever set.
- Reminder bug + fix: `reminder_at` rounded down to 09:00 on day 6; because login was 09:29:19,
  the scheduled `--remind` at 09:00 would have seen `age < 6` days and silently returned 0 with no
  toast/alert. Choice: keep 09:00 when login happened before 09:00, otherwise clamp to the first
  minute at/after the 6-day mark (here 2026-12-31T09:30:00+08:00); re-ran `--schedule-reminder`.
  `--check` now reports reminder 2026-12-31 09:30 and expiry 2027-01-01 09:29 (refresh OK, exit 0);
  `reminder_at`/`do_remind` test 8/8 PASS. Undo: revert the `scripts/upload_youtube.py` +
  `SKILL.md` change and rerun `--schedule-reminder`.
- Push: normal push of `automation-v1` to `origin` succeeded (new branch `origin/automation-v1`,
  tracking set, no force, no history rewrite; commits `989e78b` reminder fix, `ccc0745` uploads +
  docs, plus this push-status docs commit). Undo: none needed; branch push only.
