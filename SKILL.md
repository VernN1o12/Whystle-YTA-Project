---
name: youtube-automated-workflow
description: Make original painted-3D cartoon YouTube Shorts (1080x1920; 35 s `snap` to 150 s `choice-long`) with Mara, burned-in word-by-word captions, a free local KokoroTTS voice, Freesound CC0/CC-BY sound plus optional local AudioCraft generation, a data-driven Remotion/Three.js render, QA gates, mastering and a publish kit. Use for survival choice Shorts, story-led 90 s votes, what-if/paradox explainers, or any faceless animated Short on the Whystle Animations channel.
---

# YouTube Automated Shorts

This is the one skill for making a finished vertical Short on **Whystle Animations**. It replaces the old
two-brain workflow: there is one renderer, one data contract, one hero, one caption rule and one set of gates.

**The non-negotiables**

- **1080 x 1920, 30 fps. The preset owns the clock:** `snap` 24-35 s, `twist` 46-57 s, `choice` 46-59 s,
  `choice-long` 75-150 s. No landscape, no unplanned 90 s cut, no 120 s exception.
- **Burned-in word-by-word captions, always on.** One to three words at a time, lower-middle, hard swaps.
- **Mara is the channel hero.** No Pip, no Pip hood, no Pip assets. Mara leads the explainers and is the POV
  protagonist of `choice-long`; a survival `choice` may bill the Mars crew (Voss/Chen, with Kovic optional).
  Wren stays in the cast as support. Either way, the house rig and line style stay.
- **Original story, character and voice.** Never reuse a competitor's topic, title, script, character or voice.
- **Episodes are data.** `episode.json` + `words.json` + `timeline.json` + `shots.json` + a short `index.tsx`.
  Do not write per-episode three.js or revive the old `Bridge.tsx` episodes.
- **Every picture change gets a sound, every shot gets a storyboard still, every render gets a QA frame.**
- **Keep old work.** Broken renders, old skill files and retired templates go to `legacy/`; never delete them.

## The four formats

| Preset | Length | Words | Shots | Shape |
|---|---|---|---|---|
| `snap` | 24-35 s | 62-90 | 8-14 | hook -> setup -> twist -> loop |
| `twist` | 46-57 s | 115-148 | 16-26 | hook -> setup -> escalation -> evidence -> catch -> payoff |
| `choice` | 46-59 s | 115-155 | 18-28 | hook -> stakes -> four options -> catch -> vote -> loop |
| `choice-long` | 75-150 s | 190-260 | 20-36 | hook -> stakes -> failed fix -> four options -> catch -> decision -> judgement -> vote -> loop |

A `choice` or `choice-long` Short is **one video**, not a multi-part series. The A-D cards are drawn over live
shots; the `choice-long` cut ends on a full-screen 4-up vote card (`timeline.vote`) that repeats the question and
the four options. Part 2, if any, opens on the winning pick from the comments. `choice-long` is Mara POV: she
makes the call, the film shows the cost, and the vote judges her decision.

## The pipeline

Run every command from `shorts-studio/`. The scripts live one level up in `scripts/`.

### 0. Brief and idea

Read `channel.json`. Pick the niche and preset. Screen the idea against the rules in `references/story.md`:
original, visual, one clear promise, verifiable, advertiser-friendly, and short enough to land in its preset
clock (`snap` 24-35 s, `twist` 46-57 s, `choice` 46-59 s, `choice-long` 75-150 s). Write the wardrobe note and
the loop before writing the script.

### 1. Script

Write the script in `src/episodes/<slug>/episode.json`. Use the beats in `references/story.md`.
Every factual claim goes in `science` with a source and a status. Run:

```bash
python ../scripts/shortscheck.py <slug>
python ../scripts/check_episode.py <slug>
```

`check_episode.py` is the structural gate. It checks ids, clocks, sets, cast, captions, pacing, the vote card and
the preset's own length cap. `shortscheck.py` is the editorial gate: length, word count, hook, safety and publish
format.

### 2. Voice

```bash
python ../scripts/voice.py <slug>
```

This writes `public/<slug>/voice_raw.wav`, `public/<slug>/voice.wav` and `src/episodes/<slug>/words.json`, and
tightens pauses to the house pace. The local KokoroTTS service (`http://localhost:7860`) is only called when the
text or voice block changes. Voice costs 0 credits and is the only engine; there is no paid fallback.

### 3. Edit and timeline

```bash
python ../scripts/plan.py <slug>
python ../scripts/check_episode.py <slug> --require-timeline
```

`plan.py` resolves the edit cues against `words.json` and writes `timeline.json`: segments, captions, audio and,
for `choice-long`, the resolved `vote` window (`timeline.vote`). It prints the pace and the Shorts checks. Fix
the edit, not the renderer, if a gate fails.

### 4. Visual data

Write `src/episodes/<slug>/shots.json` for every shot id in the episode. Each shot has a set, light, duration,
camera keys, actors, optional FX, optional DOF and optional set `phase`. Read `references/shot-kit.md` for the
set/phase/prop/FX/acting/camera/card menu, `references/data-contract.md` before the first shot and
`references/sets.md` before inventing a set.

### 5. Storyboard

```bash
node ../scripts/stills.mjs <slug> --scale 0.5
node ../scripts/stills.mjs <slug> --guides --scale 0.5
python ../scripts/board.py <slug>
python ../scripts/board.py <slug> --guides
```

Review every still in `out/<slug>/board/`. Faces and the key object must clear the Shorts player's top bar,
bottom title and right rail, and must not sit in the caption band. Render a full contact sheet after the
individual fixes and read it as a board: a camera can sit inside a rover or a bioreactor and still produce a
valid-looking still. Fix the staging before rendering video.

### 6. Sound

```bash
python ../scripts/sfx.py <slug> --dry   # list clips, cached hits and Freesound candidates; downloads nothing
python ../scripts/sfx.py <slug>         # fetch/generate, mix, write levels into timeline.json
```

Sound is free: clips come from Freesound (CC0 and CC-BY only, cached in `library/sfx/`), and a clip can opt into
local AudioCraft generation with `{"engine": "audiocraft", ...}`. Every cut gets a hit; the music bed stays 5-10 dB
under the voice. Re-run `sfx.py` after any `plan.py` run because `plan.py` rewrites `timeline.json`. If a CC-BY clip
is in the mix, put the credit line from `out/<slug>/attribution.json` in the publish description.

### 7. Render in chunks

This machine loses the WebGL context when too many tabs render at once. Render 288-frame chunks at
`--concurrency 2` (drop to 1 if a chunk loses context), then join them. An 88.7 s `choice-long` picture is 2,662
frames: ten chunks, the last range `2592-2661`; the master is 89.2 s because the stems run a little longer.

```bash
npx remotion render src/index.ts <Id> out/<slug>/chunks/chunk0.mp4 --frames=0-287 --concurrency=2 --log=error --gl=angle --timeout=180000
# repeat for 288-575, 576-863, ... 2592-2661
ffmpeg -f concat -safe 0 -i out/<slug>/chunks/parts.txt -c copy out/<slug>/<slug>-raw.mp4
python ../scripts/master.py <slug> --skip-render --remix
```

QA one frame at the start, middle and end of every chunk before joining, and for a `choice-long` also render the
vote-card frames (`2440`, `2500`, `2600` here). A render can finish with white frames and still produce a
valid-looking MP4; `qa_frames.py` catches that. Chunked AAC carries about 43 ms of priming per chunk (0.34 s late
by 70 s); `--remix` rebuilds the mix from the stems so the voice stays in sync. Full details and troubleshooting:
`references/render-qa-publish.md`.

### 8. Master and verify

```bash
python ../scripts/master.py <slug> --skip-render --remix
python ../scripts/qa_frames.py out/<slug>/<slug>-final.mp4
python ../scripts/verify.py <slug>
```

`master.py` normalises to -14 LUFS, keeps true peaks under -1 dBTP, writes `report.json` (including `preset` and
`max_seconds`) and checks the Shorts spec. With `--remix` it rebuilds the mix from the three stems at the timeline
volumes before normalising. `verify.py` reads those fields and must print `verify OK` before publishing.

### 9. Publish and review

Write `out/<slug>/publish.json` with three titles, a description, tags and a pinned comment. If `sfx.py` wrote
CC-BY clips into `out/<slug>/attribution.json`, append those credit lines to the description. Check it with
`python ../scripts/shortscheck.py <slug> --publish`. For a vote Short, the pinned comment is the mechanism:
state the choice the film made and ask for A-D. Then upload privately with `upload_youtube.py` (section 13),
which adds the entry to `uploads` in `channel.json` and writes one next action. The exact publish shape and
review ritual are in `references/render-qa-publish.md`.

### 10. One-command run (automation)

```bash
python ../scripts/run_episode.py <slug> [--from STAGE] [--to STAGE] [--allow-paid] [--max-minutes 240] [--resume]
```

`run_episode.py` runs the post-authoring pipeline in order: `preflight`, `gates`, `voice`, `plan`, `stills`,
`sound`, `render`, `master`, `verify`, `thumbnail`, `publish-kit`. Preflight always runs, even with `--from`;
`--to` stops after a stage, which is useful for testing. `--resume` keeps chunk files that already pass the
per-chunk QA. The default global limit is 240 minutes.

Preflight starts Docker Desktop if needed, starts the `kokoro` container if it is stopped (override the name with
`KOKORO_CONTAINER`), waits for `http://localhost:7860/tts/voices`, checks `ffmpeg`, `ffprobe`, `node` and at least
10 GB free (a low-disk warning is logged and added to `status.json.warnings` below 15 GB), refuses an `elevenlabs`
voice or sound engine without `--allow-paid`, and takes `out/automation/run.lock` so two runs cannot overlap. A
stale lock is cleared when its PID is gone. After `verify.py` prints `verify OK`, the runner deletes only
`out/<slug>/chunks/` (never any other file) and logs the MB freed; the raw cut, master, frames and logs stay.

The render stage cuts `timeline.json` into 288-frame ranges and renders each with
`npx remotion render src/index.ts <Id> ... --concurrency=2 --gl=angle`. A failed chunk is retried once at
concurrency 1; a chunk that still fails stops the run. Every chunk is sampled at its start, middle and end with
the `qa_frames.py` thresholds before the concat. A `choice-long` also checks the first and last vote-card frames.
`--resume` is the only mode that reuses an existing chunk.

`status.json` and `run.log` are written under `out/<slug>/`; the log never contains secrets. A failed stage sets
`needs_human: true` and leaves all partial work in place. Exit codes: 0 success, 1 failed, 2 lock refused.
The thumbnail stage renders the first shot's board still at full size and overlays the title with
`thumbnail.py` (section 12). The publish-kit stage requires
`out/<slug>/publish.json`; it validates the kit but does not write it. The current pipeline has no paid path, so
`--allow-paid` only bypasses the preflight refusal and does not select ElevenLabs.

### 11. Brief queue and headless authoring

`queue.json` at the skill root holds the briefs. Each item has `slug`, `status`, `preset`, `niche`, `brief`
(hook, premise, twist, loop, wardrobe, claims), `attempts`, `last_error`, `video` and `youtube_id`. Statuses are
`ready`, `authoring`, `rendering`, `needs_human`, `needs_reauth`, `rendered`, `uploaded` and `failed`. The schema
is Appendix C of `OPENCODE_AUTOMATION_PLAN.md`. The owner replaces the acceptance briefs with a weekly batch; the
runner takes one episode per run.

```bash
python ../scripts/next_brief.py            # pick the next ready brief and mark it authoring
python ../scripts/next_brief.py --peek     # show it without changing the queue
python ../scripts/next_brief.py --list     # slug, status, preset, attempts, last_error
python ../scripts/next_brief.py --slug <slug> --status needs_human --error "reason"
```

`next_brief.py` validates the queue before writing it. It exits 3 when no brief is `ready`, 1 on a bad queue or
argument, and writes atomically through `queue.json.tmp`.

`author_episode.py` turns one queued brief into gate-passing episode data without a person:

```bash
python ../scripts/author_episode.py [<slug>] [--attempts 3] [--timeout 1800] \
    [--model opencode/deepseek-v4.1-flash-free] [--vision-model opencode/nemotron-3.5-super-vl-free] \
    [--no-vision] [--strict-storyboard] [--no-publish] [--dry-run] [--reset-attempts]
```

It scaffolds with `new_episode.py --register` if needed, then calls `opencode run` headlessly. The model writes
only `src/episodes/<slug>/episode.json` and `shots.json`; it does not run the gates. The harness then runs
`voice.py`, `plan.py`, `npm run typecheck`, `shortscheck.py` and `check_episode.py --require-timeline` itself, so
every episode is produced by the same pipeline. A failing gate report is fed into the next attempt. Protected
files (`scripts`, `SKILL.md`, `references`, the engine, `src/index.ts`, package files) are restored from git if the
agent edits them. `shotCount` in `src/episodes/index.ts` is corrected from the timeline after the gates pass.

The attempt cap is three, tracked in `queue.json` across invocations. A quota-stalled model hands off to the next
free model in `FALLBACK_MODELS` (`nemotron-3.5-lightning-free`, `big-pickle`, `mimo-v2.6-flash-free`) inside the
same attempt; the model that actually finished is recorded in `authoring.json`. Use `--reset-attempts` after a
pure infrastructure failure, not after a real authoring attempt. Exit codes: 0 authored, 1 needs_human/failed,
2 lock refused, 3 no ready brief. The lock is the same `out/automation/run.lock` used by `run_episode.py`, so
authoring and rendering cannot overlap.

After the gates, the harness renders the storyboard with `stills.mjs --scale 0.5` and `board.py`, applies the
numeric frame checks, and asks the vision model to read `out/<slug>/storyboard.jpg`. The verdict is recorded as
`OK`, `ISSUES` or `unavailable`; `--strict-storyboard` stops on `ISSUES`, while the default records it for human
review, as the plan requires. `--no-vision` skips the image call.

`author_episode.py` also writes a deterministic first-pass `out/<slug>/publish.json` and validates it with
`shortscheck.py --publish`. The titles, description and tags are formulaic on purpose: the owner polishes them
before upload. The queue item becomes `rendering` only when the gates, storyboard numeric checks and publish kit
all pass; otherwise it becomes `needs_human` and the partial work stays.

`out/<slug>/authoring.json` records `state`, attempts, model, gate results, the claims list and storyboard
verdict. Every claim carries `needs_review: true` when its status is not verified/arithmetic/supported, its source
is empty, or its source is a placeholder. The owner spot-checks those claims before the Short goes public.
Per-attempt logs are `out/<slug>/authoring-attempt<N>-<model>.jsonl`; `authoring.log` is the human-readable trail,
and `authoring-prompt-attempt<N>.md` is the exact prompt. The log is redacted before it is written.

### 12. Thumbnails

```bash
python ../scripts/thumbnail.py <slug> [--shot S1] [--frame N] [--no-text]
```

`thumbnail.py` writes `out/<slug>/thumbnail.png` at 1080x1920 and `thumbnail.json` with the source, chosen
shot/frame, numeric QA and the final layout. The default source is the first shot's storyboard still from the
`<Id>Board` composition: the author's key pose, already 1080x1920 and with no burned-in captions. `--shot` picks
another storyboard shot; `--frame` renders a frame of the main composition instead (useful for an action moment,
but that frame includes the live caption). `--no-text` skips the title overlay.

The title is the episode's `title` lines, upper-cased and split or merged to two lines, drawn in white with a
dark outline on a navy panel with an amber accent bar. It sits below the 130 px top bar, left of the 130 px right
rail and above the 420 px bottom UI, so the Shorts player's own buttons do not cover it. The source frame must pass
the same luma/std/edge/saturation thresholds as `qa_frames.py`; if the board still fails, the script falls back to
the main composition's hook frames and says so. No paid model or image service is involved: the art is the
episode's own render.

The runner's `thumbnail` stage calls this script, so a full run produces the thumbnail after `verify`:

```bash
python ../scripts/run_episode.py <slug>
python ../scripts/run_episode.py <slug> --from thumbnail --to thumbnail
```

### 13. Private YouTube uploads

One-time setup (the browser part is the owner's):

1. Google Cloud project with YouTube Data API v3, an OAuth consent screen, and a **Desktop** OAuth client.
2. Save the client JSON as `.secrets/client_secret.json`. The folder is git-ignored; `YOUTUBE_CLIENT_SECRET`
   overrides the path.
3. `python -m pip install -r requirements.txt`
4. `python ../scripts/upload_youtube.py --login`

```bash
python ../scripts/upload_youtube.py <slug> [--dry-run] [--force]
python ../scripts/upload_youtube.py --login [--no-reminder]
python ../scripts/upload_youtube.py --check [--notify]
python ../scripts/upload_youtube.py --remind [--force]
python ../scripts/upload_youtube.py --schedule-reminder
```

The upload uses the recommended title, description and tags from `out/<slug>/publish.json`, the verified
`out/<slug>/<slug>-final.mp4`, and `out/<slug>/thumbnail.png`. It runs `shortscheck.py --publish` and `verify.py`
again, uploads resumably with `privacyStatus: private`, sets `selfDeclaredMadeForKids` from
`channel.json` `youtube.made_for_kids`, sets the thumbnail, and reads the video back to confirm the API reports
private. It writes `out/<slug>/upload.json`, adds `youtube_id`/`upload_url` to `status.json`, updates `uploads`
and `next_action` in `channel.json`, and marks a queue item `uploaded`. It never makes a video public and never
posts a comment; the owner pins the comment manually. Re-running is a no-op when `upload.json` records the video
id; `--force` is the only way to make a duplicate.

The app stays in Testing mode, where refresh tokens expire after about 7 days. `--login` records `obtained_at` and
registers the Windows Task Scheduler task `WhystleYouTubeReauth` at 09:00 on day 6 (or the first minute at/after the
6-day mark if login was after 09:00). The task runs `--remind`, which
logs and shows a toast. `--check` forces a refresh and exits 10 from day 6, so a daily job can surface it. If a
refresh raises `RefreshError` (`invalid_grant`, revoked token, and similar), the uploader marks the queue item
`needs_reauth`, writes the reason to `out/<slug>/upload.json`, and alerts the owner. The fix is always
`--login` and retry.

`notify.py` is the free alerter: it appends to `out/automation/alerts.jsonl`, shows a Windows toast, and sends
Telegram only when `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set. The Telegram HTTP call retries with
exponential backoff (3 tries, 2 s then 4 s) on HTTP 429/5xx and network/timeout errors; other 4xx errors fail at
once. It never prints secrets. Manual alert:

```bash
python ../scripts/notify.py --title "Whystle" --message "Text" [--no-toast] [--no-telegram]
```

Exit codes: 0 uploaded/healthy/not due, 1 kit or upload failure, 4 needs_reauth, 10 day-6 reminder due, 11 no token.

### 14. Resume agent and scheduling

`resume_agent.py` is the unattended resume job for the automation work itself. It runs one bounded headless session from the skill root:

```bash
python ../scripts/resume_agent.py [--dry-run] [--max-seconds 7200]
# runs: opencode run --auto "Read shorts-studio/out/automation/AUTONOMY.md and AGENT_STATE.md, then continue the work."
```

- `out/automation/resume.lock` stores the PID; a second live instance exits 2 and a stale lock is cleared.
- It quietly skips (exit 0) when `out/automation/nightly.lock` or `out/automation/run.lock` belongs to a live process, or when `out/automation/agent_active.lock` shows an interactive agent session updated it within the last 12 minutes. The active agent writes the current timestamp to `agent_active.lock` after every step; if the session ends, the heartbeat goes stale and the next scheduled tick resumes.
- The child process tree is killed after 2 hours by default; lifecycle lines go to `out/automation/resume.log` (never the full transcript or secrets).
- Output is scanned for free-tier rate/quota errors (`FreeUsageLimitError`, `rate limit`, `429`, `quota exceeded`, ...); on a match it logs the pause and exits 0 quietly so the scheduler does not hammer a limited model. The agent records `paused: limit` in `AGENT_STATE.md`.
- It only runs the built-in free OpenCode models; no paid provider or API is selected.

Windows Task Scheduler task `WhystleAgentResume` runs `pythonw.exe scripts/resume_agent.py` daily with a 3-hour repetition from 08:00 for 15 hours (08:00, 11:00, 14:00, 17:00, 20:00, 23:00), `WakeToRun`, `StartWhenAvailable`, battery-friendly, `IgnoreNew`, 2 h 5 min execution limit. When all tasks are done, disable it (`Disable-ScheduledTask -TaskName WhystleAgentResume`) and write `out/automation/DONE.md`.

Project-level `opencode.json` adds deny-only permission rules (no allow/ask rules): shell `git push --force*` is blocked, and reads matching `*.env`, `*.env.*`, `.secrets/**` and `*/.secrets/**` are blocked. Keep it deny-only; never loosen another permission there.

### 15. Nightly job (Phase 6/7)

`nightly.py` runs one episode end to end: next ready brief -> `author_episode.py` -> `run_episode.py` -> independent gate confirmation -> private `upload_youtube.py` -> `notify.py`.

```bash
python ../scripts/nightly.py --dry-run          # show approval, weekly count, next brief/pending upload; no side effects
python ../scripts/nightly.py --status           # approval, weekly window, queue, last runs, task state
python ../scripts/nightly.py --weekly-summary   # rolling 7-day summary JSON + refresh out/automation/weekly_summary.md
python ../scripts/nightly.py --self-test        # isolated checks in temp folders (53 checks)
python ../scripts/nightly.py                    # one real run
python ../scripts/nightly.py --register-task    # refused until out/automation/OWNER_APPROVED_V2 exists
python ../scripts/nightly.py --unregister-task
```

- Locks: `out/automation/nightly.lock` stores the PID; a second nightly run exits 2, and a live `resume.lock` or `run.lock` also makes it exit 2. A Windows keep-awake (`SetThreadExecutionState`) is held for the whole run.
- Approval and cadence: until `out/automation/OWNER_APPROVED_V2` exists, at most **3 authored episodes per rolling 7 days** (ledger `out/automation/nightly_runs.json`), and `--register-task` refuses so the Task Scheduler entry stays unregistered. After the marker exists the cap is lifted. Uploads are always `private` and are confirmed from `upload.json` (`state=uploaded`, `privacy=private`).
- Gates: only episodes that pass every gate are uploaded: authoring gates (`beats.json`, script, shots, storyboard), all `run_episode.py` stages, plus an independent check of `verify.py`, `shortscheck.py --publish`, `shortscheck.py`, `check_episode.py --require-timeline`, `visual_check.py` and `check_beats.py`.
- Pending first: a queue item in `rendering`/`rendered`/`needs_reauth` whose `status.json` is `ok` with a final master is uploaded before authoring a new brief. Before any authoring, `upload_youtube.py --check` runs; `needs_reauth` stops the run (exit 4), sends one re-login notification and starts no episode.
- Alerts: `notify.py --source nightly` on success (title, duration, attempts, claims needing review, private video id, Studio link, "pin the comment", weekly count) and on failure (stage + redacted error). An upload-side `needs_reauth` is alerted by `upload_youtube.py` itself.
- Scheduled task (only after `OWNER_APPROVED_V2` exists): `--register-task` creates `WhystleNightly`, daily at 02:00, `WakeToRun`, `StartWhenAvailable`, battery-friendly, `IgnoreNew`, 6 h limit, running `pythonw.exe scripts/nightly.py` from the skill root. On AC power the laptop is configured for wake-from-sleep: wake timers enabled (RTCWAKE=1), sleep never (STANDBYIDLE=0), lid close = do nothing (LIDACTION=0). On battery those settings are unchanged (sleep after 180 s, lid close = sleep, wake timers off), so overnight runs need AC power.
- Phase 7 hardening: the free private upload, the `upload_youtube.py --check` call and the notifier process retry with exponential backoff (3 tries, 5 s then 10 s). `needs_reauth` exits (4/11) are never retried, and paid actions are never retried (the pipeline has no paid path). `upload_youtube.py` skips a duplicate if `upload.json` already records the video id. Chunk cleanup and the low-disk warning live in `run_episode.py` (section 10). Every nightly run rewrites `out/automation/weekly_summary.md` with rolling 7-day episodes made/uploaded, failures by stage, average run time, results, and free disk.
- Exit codes: 0 uploaded or clean skip (cap reached, no brief), 1 failure, 2 lock refused, 4 needs re-login.

## The data contract in one screen

```
episode.json   you write: script, science, cast, shot stubs, edit, fx, sound, vote, short metadata
words.json     voice.py: word timings after pause tightening
timeline.json  plan.py: segments (frames), captions, cards, vote window, audio paths and levels
attribution.json sfx.py: Freesound CC-BY credit lines for the publish description (written even when empty)
shots.json     you write: set, light, dur (seconds), camera keys (seconds), actors, fx, dof, phase
index.tsx      glue: timeline + shots -> SceneSpec -> ToonShort + CardLayer + Captions + Audio
```

**The clock rule that causes most bugs:** `timeline.json` segment clocks (`a`, `b`, `t0`, `t1`) and edit
`from` are **frames**; `timeline.vote.a` and `.b` are frames too. `shots.json` `dur`, camera `t` and actor key
`t` are **seconds**. The director converts. Never put seconds in `from` or frames in a camera key.

**Shot ids must agree** across `episode.json`, `plan.py`, `timeline.json` and `shots.json`. The composition
`id` in `episode.json` must match the registered composition in `src/episodes/index.ts`.

## What "good" looks like

- **Hook:** the promise and the number in the first 3 s; first word at 0.00-0.45 s; no logo, intro or "hey guys".
- **Pace:** 20-30 cuts/min, median shot 1.5-3.5 s, no shot over 5.5 s, first 10 s at about 30 cuts/min. A
  `choice-long` may hold the final vote card 7-8 s; that hold is the loop, not a pacing failure.
- **Look:** painted 3D set, 2D Mara lit by the set, thin ink outlines, soft DOF, warm key and cool shade,
  practical lights in frame, a foreground shape for depth. On a `choice-long`, keep the face above the vote card
  on the cut before it (top 780 px on a 1080x1920 frame); the vote card itself is full-screen.
- **Captions:** one to three words, white bold with a dark outline, lower-middle at `y` 0.68-0.70, accent the
  number or payoff word. Never cover a face or a readout. The vote card hides the caption band for its hold and
  carries the spoken question and options itself.
- **Loop:** the last image echoes the first; the last line lands and cuts back to the opening frame.
- **Mix:** voice forward, effects on every cut, music under the voice, -14 LUFS integrated, true peak under -1 dBTP.

## References

| File | Read it for |
|---|---|
| `references/story.md` | niches, idea screen, script beats, choice format, hooks, loops, fact rules |
| `references/voice.md` | KokoroTTS setup, voice settings, pause tightening, word timings |
| `references/visual-style.md` | painted 3D toon look, camera, vertical composition, captions, lighting, DOF |
| `references/character.md` | Mara character lock, cast table, wardrobe, helmets, props, acting keys |
| `references/data-contract.md` | exact JSON shapes, clocks, edit cues, phases, common data errors |
| `references/shot-kit.md` | set/phase menu, props, FX, modes, acting keys, camera moves, cards, insert recipes |
| `references/sets.md` | set registry, existing sets, adding a set, props, geometry rules, Mars sets |
| `references/sound.md` | Freesound and AudioCraft sources, SFX/music spec, levels, mixing, mastering |
| `references/render-qa-publish.md` | chunked render, concat, QA gates, master, verify, publish, review, troubleshooting |

## Cost and time honesty

- Voice: local KokoroTTS, 0 credits. One take per script change; re-running to retune gaps is free. A 150-word
  script is about 900-1,000 characters and roughly a minute on CPU. There is no paid voice fallback in this skill.
- Sound: free. Freesound CC0/CC-BY clips are cached in `library/sfx/` by query and picked sound id, so a repeated
  episode downloads nothing. Optional local AudioCraft runs on the RTX 3050 (small models only): a 30 s
  `musicgen-small` bed takes a few minutes and downloads ~1.2 GB of weights once. Its weights are CC-BY-NC 4.0,
  so Freesound is the default and a generated clip is a deliberate choice.
- Render: an 88.7 s `choice-long` picture is 2,662 frames, ten 288-frame chunks; the ten chunks took 12 min here.
  Add 2-4 min per framing re-render (two chunks at a time) and 5-10 min for chunk QA and join; the Mars cut was
  about 20 min including the C3 and L3 fixes. Budget 20-40 min for 31 storyboard stills and their fixes.
  If the context drops, cut the chunk size and concurrency; do not "just try again" at six tabs.
- Never promise a finished video in "a few minutes". Say what stage you are at and what is left.

## Rules that are easy to forget

- No medical, gore, graphic violence, brands, famous characters or real-person claims.
- No "subscribe", no engagement bait, no fake facts. If a claim cannot be sourced, cut it or label it as a
  hypothetical.
- Captions are part of the picture, not an option. `captions.on` must be true for every Short.
- `choice-long` is Mara POV: her decision is the story, the cost is shown, and the vote judges it. Do not write
  her out of the choice or hand the decision to the ensemble.
- The vote card is part of the film: full-screen, caption band hidden, the chosen letter highlighted, and the
  spoken question repeated on the card.
- Keep the old work: `legacy/` is an archive, not a trash can.
- One episode per session. Finish the render and the gates before starting the next story.
