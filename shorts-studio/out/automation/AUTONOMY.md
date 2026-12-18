# AUTONOMY BRIEF

MISSION
Finish the Whystle Shorts automation and visual-quality work. The sources of truth are
OPENCODE_AUTOMATION_PLAN.md and OPENCODE_VISUAL_FIX_PLAN.md. I am a student with a $0 budget and will
not answer questions during the run. Work on your own.

STANDING PERMISSION
Anything free and reversible inside this repo and studio folder is allowed: edit code and data, run
scripts, render, commit on automation-v1, install free npm/pip packages into the project, create
scheduled tasks for this project. Never ask me to choose. When a decision is needed, pick in this order:
1) what the two plan files say, 2) the most reliable option (fewest moving parts, already used in this
repo), 3) free, 4) reversible. Log every decision in out/automation/DECISIONS.md (date, options, choice,
why, how to undo).

HARD STOPS (only these need me)
Write each one to out/automation/NEEDS_OWNER.md and show a Windows toast with notify.py. Then CONTINUE
with every task that does not depend on it. Mark the blocked task "blocked: owner" and move on.
- Anything needing my login, browser sign-in, 2FA, OAuth consent, a new account, API key or password
  (for example the weekly YouTube re-login: upload_youtube.py --login).
- Anything that costs money or needs a card or a paid plan.
- Admin/UAC rights, or Windows/Docker/power settings you cannot change from a normal shell.
- Making any video public, or any upload that is not private.
- Deleting old work (legacy/, moon-fingernails-v1, private upload M42nT-qXMUc), force pushes,
  rewriting git history.
- Editing or weakening shortscheck.py, check_episode.py, qa_frames.py, master.py or verify.py.
- Reading, printing or committing secrets (.secrets/, .env, tokens, client secrets).

LIMITS AND RESUMING
- Your session can end at any moment. Work in small steps (20-30 minutes). After every step: commit on
  automation-v1, then update out/automation/AGENT_STATE.md (current task, last finished step, next step,
  half-done files, exact command to resume). Write the state BEFORE any long render.
- On a rate-limit or quota error: record "paused: limit" in AGENT_STATE.md, save state, stop cleanly.
  Do not loop, and never switch to a paid model or API.
- At the start of every session: read AUTONOMY.md, AGENT_STATE.md, DECISIONS.md and HANDOFF.md; run
  git status and git log -5; verify the last step really finished; then continue.
- Create the resume job now: scripts/resume_agent.py (lock file so only one instance runs; 2-hour max;
  log to out/automation/resume.log; exit quietly on a limit error). It runs:
  opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue
  the work." (confirm the flags with opencode run --help). Register Windows Task Scheduler task
  "WhystleAgentResume" to run it every 3 hours from 08:00 to 23:00 with "wake the computer to run this
  task". When all tasks are DONE, disable the task and write out/automation/DONE.md.
- Project-level opencode.json: only ADD deny rules (git push --force*, read of .secrets/** and .env
  files). Never loosen permissions otherwise.

TASKS (in order; verify and skip any already done)
1. git apply visual_check_shape_fix.patch (it is in my Downloads folder); commit.
2. Queue cleanup: set glass-rain, cold-sun, venus-year and colors-had-sounds to needs_human in
   queue.json and do not render them. Re-author each through the beat-sheet workflow only if it then
   passes visual_check.py, check_beats.py and check_episode.py --require-timeline.
3. Run python scripts/upload_youtube.py --check. If it reports needs_reauth: hard stop for uploads only;
   everything else continues.
4. V4 motion polish (idle motion, entrances, purposeful camera). Measure render time per stage.
5. V5: build moon-fingernails-v2 as a NEW episode (keep v1). Run all gates and look_variety.py, render,
   master, verify. Write out/automation/v5.md with before/after numbers. Do not wait for my review.
6. Phase 6 nightly job: next brief, author, render, verify, private upload, notify, with wake-from-sleep
   and a lid-closed test. Until out/automation/OWNER_APPROVED_V2 exists: at most 3 episodes per week,
   only from briefs that pass every gate, all uploads private.
7. V6: run 3 fresh briefs end to end; report pass rate, repairs, render time and needs_human items.
8. Cloud spike (read-only): on a copy of stop-time render one 288-frame chunk with --gl=swangle instead
   of --gl=angle (concurrency 2); record time and CPU, compare frames with the angle render, project
   full-episode times; write out/automation/cloud_feasibility.md. Do not change the pipeline.
9. Phase 7 hardening: retries with backoff (never retry paid actions), delete only
   out/<slug>/chunks/ after verify OK, weekly summary.

REPORTING
After each task overwrite out/automation/HANDOFF.md (max 80 lines): Done (commit ids), key numbers,
Blocked (exact error, no secrets), Decisions made, up to 3 Questions for Claude, Next step.

DONE MEANS: all nine tasks done or "blocked: owner", HANDOFF.md current, resume task disabled.
Do not invent extra work. Start now with task 1.
