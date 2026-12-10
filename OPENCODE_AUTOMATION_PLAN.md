# Whystle Animations — Free Automation Plan (handoff for opencode)

Prepared 2026-12-03 from a read-through of the repo `Whystle-YTA-Project` (`SKILL.md` + 17 scripts) and from research on the tools involved.
Anything marked **UNVERIFIED** was not confirmed and you must check it yourself before relying on it.

---

## 0. Read this first (instructions for opencode)

You are the engineer for a solo channel owner who is a student with no income. Your job is to make the Shorts pipeline run **from a written brief to an uploaded video with as little manual work as possible, at $0**.

Read in this order: this file, then `SKILL.md`, then every file in `scripts/`. Work through the phases in section 5 in order. Stop at every **HUMAN CHECKPOINT** and wait.

### Hard rules

1. **Budget is $0.** Never call a paid API, create an account, or start a subscription. If a step seems to need money, stop and report it.
2. **No paid audio by default.** ElevenLabs must never be selected automatically. `"engine": "elevenlabs"` and `SFX_PROVIDER=elevenlabs` require an explicit `--allow-paid` flag and the owner's approval. Per `SKILL.md`, never regenerate a paid take without approval.
3. **Keep old work.** Nothing is deleted. Retired files go to `legacy/`. The only exception is `out/<slug>/chunks/` after `verify.py` prints `verify OK`.
4. **Do not weaken a gate to make an episode pass.** `check_episode.py`, `shortscheck.py`, `qa_frames.py`, `master.py` and `verify.py` are the quality bar. Fix the episode data, not the gate.
5. **Secrets never leave `.env` / `.secrets/`.** Never print, log or commit keys or tokens.
6. **One episode per session.** Render in chunks, concurrency at most 2 (drop to 1 on WebGL context loss). Never try 6 tabs.
7. **Never publish publicly on your own.** Uploads are `private` (or scheduled) until the owner turns on full-auto in a later phase.
8. **Small, reversible changes.** Work on a branch (`automation-v1`). Test each change on a real episode before moving on.
9. **Document what you add.** The repo tracks only `SKILL.md` and `scripts/*.py|*.mjs` (see `.gitignore`). Every new script must be a `.py` or `.mjs` in `scripts/` and must be described in `SKILL.md`. Local data (queue files, logs, this plan) is ignored by git unless the owner adds an exception.
10. **Report honestly.** If something fails or you could not verify it, say so. Do not guess.

---

## 1. Context

- **Channel:** Whystle Animations. Faceless, original, painted-3D cartoon YouTube Shorts, 1080x1920, 30 fps, hero character Wren, burned-in word-by-word captions.
- **Owner problem:** inconsistent time management. Ideas are not generated on time and uploads get forgotten, because the pipeline takes a long time by hand.
- **Goal:** a scheduled job that turns the next brief in a queue into a finished, QA-verified Short, uploads it privately, and pings the owner.
- **Machine:** the owner's own PC. The scripts handle Windows (`npx.cmd`, PowerShell-saved `.env` files), so **assume Windows** and confirm in Phase 0.
- **Presets** (the preset owns the clock):

| Preset | Length | Words | Shots |
|---|---|---|---|
| `snap` | 24-35 s | 62-90 | 8-14 |
| `twist` | 46-57 s | 115-148 | 16-26 |
| `choice` | 46-59 s | 115-155 | 18-28 |
| `choice-long` | 75-150 s | 190-260 | 20-36 |

---

## 2. What the repo audit found

### 2.1 What is in the repo
`SKILL.md` plus 17 scripts: `board.py`, `channel-art.mjs`, `check_episode.py`, `kokoro.py`, `kokoro_timing.py`, `master.py`, `mixcheck.py`, `motiongrid.py`, `new_episode.py`, `plan.py`, `qa_frames.py`, `sfx.py`, `shortscheck.py`, `stills.mjs`, `verify.py`, `voice.py`, `wi.py`.

### 2.2 What is NOT in the repo (it lives only on the owner's PC)
`.gitignore` excludes everything except the skill and scripts. Missing from the repo: the Remotion project `shorts-studio/` (`src/`, `src/episodes/`, `src/index.ts`, set and character code, `package.json`), the 8 `references/*.md` files that `SKILL.md` leans on, `channel.json`, `library/sfx/`, `public/`, `out/`, `legacy/`.

Consequence: **the automation must run on the PC that holds `shorts-studio/`.** It cannot run on a free cloud server. Phase 0 must record exactly where those folders are.

### 2.3 Already free and automation-friendly
- Voice: local KokoroTTS in Docker at `http://localhost:7860` (`kokoro.py`, `voice.py`). No API key. Needs Docker and a running container.
- Render: `npx remotion render` with `--gl=angle`; mastering and checks with ffmpeg/ffprobe.
- Gates are command-line programs. `shortscheck.py` exits 1 on error; `verify.py` prints `verify OK` (**check whether it also exits non-zero on failure**).

### 2.4 The paid / blocking part: sound
- `sfx.py` generates every sound clip and the music bed through **one call**: `api('/v1/sound-generation?...')` from `wi.py` to ElevenLabs. There is **no fallback**.
- Clips are cached at `library/sfx/<name>-<sha1(prompt|secs)[:8]>.mp3` (`wi.clip_path`). Any change to a prompt or duration means a new paid generation.
- `wi.api_key()` calls `SystemExit` when there is no key, so a missing key, no internet or no credits **crashes an unattended run midway**.
- ElevenLabs' free plan is about 10,000 credits a month and **has no commercial license** (audio made on it must not go into monetized videos). The commercial license starts on the paid Starter plan (about $6/month at the time of writing).
- Everything after clip generation (placing hits on frames in `put()`, tiling the music, loudness against the voice) is local numpy/ffmpeg and does not care where the clips came from. Each clip is peak-normalised in `sfx.py`, so absolute synth amplitude does not matter.
- The `"engine": "elevenlabs"` voice fallback in `voice.py` is expensive (`SKILL.md`: about 1,189 credits for one 225-word `choice-long`). It must never be selected automatically.

### 2.5 Heavy and fragile: rendering
From `SKILL.md`: the machine loses the WebGL context when too many tabs render at once, so renders run in 288-frame chunks at `--concurrency 2` and are joined with ffmpeg. An 88.7 s `choice-long` is 2,662 frames: ten chunks, about 12 min. Add 2-4 min per re-render, 5-10 min for chunk QA and join, and 20-40 min for storyboard stills and fixes. Chunked AAC drifts about 43 ms per chunk, so `master.py --remix` is required.

### 2.6 Steps that are manual today
Writing `episode.json` (script, sourced claims, cast, edit cues, sound), writing `shots.json` for every shot, reviewing every storyboard still against Shorts safe zones, typing each chunk render command, per-chunk QA frames, writing `publish.json`, and updating `channel.json`.

### 2.7 What does not exist yet
Upload code, thumbnail step, scheduler, notifications, a work queue, an unattended runner.

---

## 3. Problems to fix (prioritised)

| ID | Problem | Why it matters | Phase |
|---|---|---|---|
| P1 | Sound step is ElevenLabs-only, paid, and license-blocked for monetized use | Costs money, breaks offline/no-credit runs, license risk | 1 |
| P2 | No unattended runner; chunked render is typed by hand | Cannot be scheduled | 2 |
| P3 | Episodes are authored interactively in a chat session | Needs a headless, bounded authoring loop | 3 |
| P4 | No thumbnail step | Upload kit incomplete | 4 |
| P5 | No upload code | Last manual step | 5 |
| P6 | No scheduler, approval or notifications | Owner forgets; failures go unnoticed | 6 |
| P7 | Prerequisites can silently be off (Docker, Kokoro container, PC asleep, disk full) | Runs fail with unclear errors | 2, 6 |
| P8 | Monetization policy risk for templated AI content | Channel-wide demonetization | 7 and section 7 |
| P9 | Repo does not contain the studio | Cannot rebuild on another machine | 0 |

---

## 4. Target architecture ($0)

```
queue.json (briefs written with Claude in chat, in weekly batches)
        |
Windows Task Scheduler  (daily, overnight)   [alternative: self-hosted n8n via npm]
        |
scripts/run_episode.py
   preflight (Docker, Kokoro, ffmpeg, disk, lock file)
   -> author: opencode headless run (SKILL.md steps 0-4) with bounded repair loop
   -> gates: shortscheck, check_episode
   -> voice.py -> plan.py -> stills/board -> sfx.py (LOCAL) -> chunked render -> concat
   -> master.py --remix -> qa_frames.py -> verify.py
   -> thumbnail (stills.mjs) -> publish.json -> shortscheck --publish
        |
scripts/upload_youtube.py  (YouTube Data API, free quota) -> private upload
        |
notify owner (Telegram bot, free) -> owner reviews on phone, sets public
        |
update channel.json uploads + next action; mark queue item done
```

---

## 5. Step-by-step plan

Each phase has tasks and **acceptance criteria**. Do not start the next phase until the current one is accepted.

### Phase 0 — Baseline and audit (no code changes)

Tasks:
1. Locate `shorts-studio/` and list `src/episodes/*`, `library/`, `references/`, `channel.json`. Write findings to `out/automation/baseline.md`.
2. Check the tools and record versions: `node -v`, `npm -v`, `python --version`, `ffmpeg -version`, `ffprobe -version`, `docker ps`, `curl http://localhost:7860`. Run `npm run typecheck` in the studio.
3. Find the KokoroTTS container name and make it survive reboots: `docker update --restart unless-stopped <name>` (HUMAN CHECKPOINT if Docker Desktop settings must be changed).
4. Take one existing finished episode and re-run the gates (`shortscheck.py`, `check_episode.py --require-timeline`, `verify.py`) to prove the baseline works. Time every stage.
5. List every distinct sound clip across all `src/episodes/*/episode.json` (`name`, `prompt`, `secs`) and note which are already cached in `library/sfx/`.
6. Run `opencode run --help` and record the real headless syntax and which model/provider the owner uses. Note whether that model can read images (needed for storyboard review). **UNVERIFIED** until you check.
7. Ask the owner the questions in section 8.

Acceptance: `baseline.md` exists, the baseline episode passes the gates, and stage timings are recorded.

### Phase 1 — Free sound (fixes P1)

Goal: `sfx.py` runs with **no API key and no internet**, produces valid stems, and the rest of the pipeline is unchanged.

Tasks:
1. Create `scripts/sfx_local.py` with `make_clip(name, prompt, secs) -> numpy array` at `SR = 44100`. Use the recipes in Appendix B. Seed the random generator from `sha1(name|prompt|secs)` so the same clip always sounds the same.
2. Add a provider switch to `sfx.py`. Lookup order for each missing clip:
   a. a user-supplied file `library/free/<name>.(wav|mp3|ogg)` (owner-downloaded CC0 files),
   b. local synthesis (**default**),
   c. ElevenLabs only when `SFX_PROVIDER=elevenlabs` **and** `--allow-paid` are both set.
3. Keep clips decodable by `wi.decode` (it uses ffmpeg). Write real WAV files. Extend `clip_path` with an extension argument, or use `library/sfx-local/`, so local and ElevenLabs clips never collide in the cache.
4. Update `wi.log_cost` so a local provider prints `local: 0 credits` instead of the ElevenLabs line.
5. Make sure no code path reads the ElevenLabs key unless the paid provider was explicitly chosen.
6. Run `sfx.py --dry` and a full run on at least two existing episodes (one `snap`, one longer). Check the printed levels against the targets (`sfx_lu +1.5`, `music_lu -9.5` LU against the voice), run `mixcheck.py`, then `master.py --skip-render --remix` and confirm -14 LUFS / true peak under -1 dBTP.
7. Test with `ELEVENLABS_API_KEY` unset and the network disabled.
8. Update `SKILL.md`: sound is local by default; how to add CC0 files; how the paid fallback is guarded.

Acceptance: `sfx.py <slug>` succeeds offline for every existing episode; stems are not clipped; the final mix passes `verify.py`; a diff of `sfx.py` is small and readable.

HUMAN CHECKPOINT: the owner listens to one result and approves the sound quality. Also ask the owner which ElevenLabs plan was active when the clips already in `library/sfx/` were generated. Clips made on the free plan should not go into monetized videos and should be replaced.

### Phase 2 — Unattended runner (fixes P2, P7)

Goal: one command runs everything after authoring, safely and repeatably.

Tasks:
1. Create `scripts/run_episode.py <slug> [--from <stage>] [--allow-paid]`. Stages in order: preflight, gates, voice, plan, stills, sound, render, master, verify, thumbnail, publish-kit.
2. **Preflight:** Docker running; Kokoro container up (start it if stopped); `ffmpeg`/`ffprobe` on PATH; at least 10 GB free disk; lock file `out/automation/run.lock` to stop overlapping runs; refuse if `voice.engine` is `elevenlabs` without `--allow-paid`.
3. **Chunked render automation** (from `SKILL.md`): read `timeline.json`, compute 288-frame ranges (`0-287`, `288-575`, ... last range ends at `total-1`; for 2,662 frames the last is `2592-2661`). Render each with `npx remotion render src/index.ts <Id> out/<slug>/chunks/chunkN.mp4 --frames=a-b --concurrency=2 --log=error --gl=angle --timeout=180000`. Use `npx.cmd` on Windows. On failure or WebGL context loss, retry the same chunk at concurrency 1, then stop with a clear error. Write `parts.txt` and join with `ffmpeg -f concat -safe 0 -i parts.txt -c copy out/<slug>/<slug>-raw.mp4`.
4. **Per-chunk QA:** sample the first, middle and last frame of each chunk and reject white/blank frames (reuse the logic in `qa_frames.py`). For `choice-long`, also render the vote-card frames from `timeline.vote`.
5. Then `master.py <slug> --skip-render --remix`, `qa_frames.py out/<slug>/<slug>-final.mp4`, `verify.py <slug>`.
6. Write `out/<slug>/status.json` after every stage (stage, start, end, exit code, error). Write a plain-text `run.log`. Never log secrets.
7. A global time limit per run; kill and report if exceeded.
8. Every non-zero exit stops the run and sets the queue item to `needs_human` with the error text.

Acceptance: re-render one existing episode with `run_episode.py --from render` and get `verify OK`; kill a chunk on purpose and see it retry at concurrency 1; a second simultaneous run is refused by the lock.

### Phase 3 — Brief queue and headless authoring (fixes P3)

Goal: turn a brief into `episode.json`, `words.json`, `timeline.json`, `shots.json` without a person.

Tasks:
1. Define `queue.json` (schema in Appendix C). The owner writes briefs with Claude in chat in weekly batches and pastes them in.
2. Create `scripts/next_brief.py` that picks the next `ready` item and marks it `authoring`.
3. Create `scripts/author_episode.py` that calls opencode headlessly (confirm the syntax from Phase 0 step 6) with the prompt template in Appendix D, in the studio folder. The agent follows `SKILL.md` steps 0-4 only (idea screen, script, voice, plan, shots) and must stop once `check_episode.py <slug> --require-timeline` and `shortscheck.py <slug>` both pass.
4. Bounded repair loop: at most 3 attempts. After that mark `needs_human` and keep all partial work. Never loop forever.
5. **Facts:** every claim must be in `science` with a source and status, per `SKILL.md`. An unattended agent can invent sources, so list unsourced or unverified claims in the notification. The owner spot-checks them before the video goes public.
6. Storyboard review (step 5 of `SKILL.md`): if the owner's model cannot view images, replace it with numeric checks (see section 6) and flag the episode for human review. Inspect `board.py`, `motiongrid.py` and `qa_frames.py` first to see what already exists.

Acceptance: given a `snap` brief, the system reaches passing gates on its own, or stops cleanly as `needs_human` with a useful error. Run it on at least three different briefs and report the success rate.

### Phase 4 — Thumbnail (fixes P4)

Goal: a thumbnail without ChatGPT or any paid image tool.

Tasks:
1. Use `stills.mjs <slug> --frames <n>` (renders any frame of the main composition) to pick the hook frame, ideally one with the key object and Wren's face clear of the Shorts UI zones.
2. Optional: a small Remotion still with the title text overlaid. Keep text large and short.
3. Save to `out/<slug>/thumbnail.png` (1080x1920 for Shorts; if a 16:9 version is wanted, make it a separate output).

Acceptance: a thumbnail file exists for every finished episode. Note: Shorts viewers mostly see Shorts in the swipe feed, so the first second of the video matters more than the thumbnail.

### Phase 5 — YouTube upload (fixes P5)

Goal: `scripts/upload_youtube.py <slug>` uploads the final video with the kit from `publish.json`, as private.

HUMAN CHECKPOINT (the owner does these in a browser; you cannot): create a Google Cloud project, enable YouTube Data API v3, configure the OAuth consent screen, create an OAuth client (Desktop app), add the owner as a test user, and download the client secret to `.secrets/`. In "Testing" status, refresh tokens are commonly reported to expire after about 7 days, so consider publishing the app to production (unverified apps are fine for personal use). **UNVERIFIED — check Google's current OAuth documentation.**

Tasks:
1. Use Python with `google-api-python-client` and `google-auth-oauthlib`. Store tokens in `.secrets/` (git-ignored).
2. Read `out/<slug>/publish.json`: use the title marked `"recommended": true`, the description, and the tags. Upload `out/<slug>/<slug>-final.mp4` with a resumable upload, `privacyStatus: private`.
3. Optional `publish_at` setting (private plus a scheduled time) for later full-auto. Ask the owner for their time zone and best upload time.
4. `selfDeclaredMadeForKids`: ask the owner and make it a config value. Check YouTube's current rules for disclosing altered or synthetic content and whether an API field exists for it. **UNVERIFIED.**
5. Optional: set the thumbnail with `thumbnails.set` and post the first comment with `commentThreads.insert`. Pinning a comment is not something the API is known to support (**UNVERIFIED**), so the notification should tell the owner to pin it manually. `SKILL.md` says the pinned comment is the vote mechanism for choice Shorts.
6. Quota facts (verified from Google's docs when this was written): the default quota is 100 `videos.insert` calls per day and 10,000 units per day for other methods, and uploads from unverified projects are documented as no longer forced to private. Do a test private upload to confirm real behavior.
7. After a successful upload, add the entry to `uploads` in `channel.json` and write one next action (step 9 of `SKILL.md`).
8. Testing-mode resilience: `--login` re-runs the browser flow, a day-6 Task Scheduler reminder runs `--remind`, and a `RefreshError`/`invalid_grant` marks the queue item `needs_reauth`, records the reason in `out/<slug>/upload.json`, and alerts the owner with `notify.py`. The uploader never prints tokens.

Acceptance: a test video appears in YouTube Studio as private with the right title, description and tags; re-running does not upload a duplicate (record the video id in `status.json`).

### Phase 6 — Scheduling, approval, notifications (fixes P6, P7)

Primary option (simplest): **Windows Task Scheduler** running `python scripts/run_episode.py` or a small `daily.py` that calls `next_brief.py`, `author_episode.py`, `run_episode.py`, then `upload_youtube.py`.

Tasks:
1. Create a Task Scheduler task at a night-time slot with "Wake the computer to run this task". Keep Docker Desktop starting at login. Disable sleep during the run (power plan or a keep-awake call in the runner).
2. Create `scripts/notify.py` using a Telegram bot (free; created via BotFather by the owner). Send: episode title, duration, result of the gates, unsourced-claims list, the Studio link, and "pin the comment". Never send secrets. Telegram bot uploads have a size limit (reported as 50 MB — **UNVERIFIED**), so send a link or a short preview instead of the full file if needed.
3. **Approval model (default):** the upload is private; the owner watches it on their phone and sets it to public. That needs no extra infrastructure. A later mode can set `publish_at` automatically.
4. Failures also send a Telegram message with the stage and error.

Alternative option: **self-hosted n8n**, installed with npm and run on the PC (not in Docker). The n8n Community Edition is free for personal use when self-hosted. Gotchas: since n8n 2.0 the Execute Command node is disabled by default (enable it by setting `NODES_EXCLUDE` to `[]`), and it runs commands inside the container it lives in, so a Docker install cannot see opencode or the studio folder. n8n needs a supported Node version (reported as 20.19-24.x). In n8n the flow is: Schedule Trigger, Execute Command (`python scripts/run_episode.py ...`), an IF node on the exit code, the YouTube or HTTP node, Telegram. Task Scheduler plus Python needs fewer moving parts, so prefer it unless the owner wants the visual editor.

Acceptance: the task fires on its own at the scheduled time with the owner not touching the PC; a deliberate failure sends a Telegram alert.

### Phase 7 — Hardening and tuning

Tasks:
1. Retry with backoff on network steps (upload, Telegram). Never retry a paid action.
2. Disk hygiene: delete only `out/<slug>/chunks/` after `verify OK`; warn when free disk is low.
3. Weekly backup of the studio folder (it is not in git), excluding `node_modules` and `out/`.
4. A weekly summary: episodes made, failures by stage, average run time.
5. Review the production adjustments in section 6 with the owner using real numbers from `status.json`.

Acceptance: 7 consecutive nightly runs with no human intervention except approving uploads, or a clear list of what blocked them.

---

## 6. Production adjustments to consider (use real timing data from Phase 0/2)

**Speed and reliability**
- Start with `snap` (24-35 s, 8-14 shots) and `twist` for the scheduled runs. They render and author far faster than `choice-long`. Keep `choice-long` for weekend or manual runs.
- Tune chunk size and concurrency (288 frames, concurrency 2, fall back to 1). Measure before changing.
- Reuse existing sets, props and shot patterns (`references/sets.md`) instead of inventing new sets each episode. New sets are the biggest authoring and render risk.
- Run overnight; schedule one episode per night, never parallel episodes.
- Lower the storyboard still scale (`--scale 0.5`) as the skill already does.

**Quality control**
- Automate checks that are countable: white/blank frames, Shorts spec (1080x1920, length cap per preset), loudness (-14 LUFS, true peak under -1 dBTP), caption on, vote-card hold, pacing (20-30 cuts/min, no shot over 5.5 s).
- Safe-zone check for faces and key objects (top bar, bottom title, right rail, caption band): use a vision-capable model if available; otherwise compute from `shots.json` camera/actor positions, and flag for human review when unsure.
- Keep the human in the loop for factual claims and the final public decision.

**Sound**
- Build a reusable library: keep clip names stable across episodes so cached clips are reused.
- Keep every cut-with-a-hit rule from `SKILL.md`. Keep the music bed 5-10 dB under the voice.
- Let the owner drop in CC0 files for any clip they prefer over the synthesized one.

**Voice**
- Keep Kokoro (`am_liam`, speed 0.9) for consistency and zero cost. Add a pronunciation list for words it mispronounces.

**Content strategy and policy**
- YouTube's monetization rules target mass-produced, template-based or repetitive content. Four fixed formats are fine, but vary the stories, hooks, characters and twists; keep each script original with real insight, and keep the owner's approval step.
- Do not repeat the same hook structure daily; rotate niches and presets.
- Keep the skill's own rules: no gore or medical claims, no brands or real people, no "subscribe", no fake facts.

**Cadence**
- Realistic target: 3-5 uploads a week, not daily, until the pipeline is proven.
- Ask the owner for their audience's best time slot and test it over a few weeks.

---

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| WebGL context loss during render | Chunks of 288 frames, concurrency 2 then 1, per-chunk QA, retries |
| PC asleep or off at run time | Wake-to-run task, keep-awake during runs, Telegram alert if no run started |
| Docker or Kokoro container not running | Preflight starts it; restart policy `unless-stopped` |
| Unattended agent writes bad or unsourced facts | Bounded repair loop, source list in the notification, human check before public |
| Free model too weak for authoring or shots | Fall back to `snap`, mark `needs_human`, keep partial work |
| YouTube OAuth token expiry | Publish the OAuth app to production (verify current rules); alert on auth failure |
| API quota | Default 100 uploads/day is far above need; one upload per run |
| Monetization policy (inauthentic/templated content) | Variety, originality, human approval, not full-auto at first |
| Paid API used by accident | Provider guard and `--allow-paid`, preflight check, no keys in the automation environment |
| Disk fills up | Delete only chunk intermediates after verify, warn at low disk |
| Secrets leak | `.env` and `.secrets/` git-ignored, never logged |

---

## 8. Human checkpoints and open questions

Ask the owner (answers go in `out/automation/baseline.md`):

1. Which OS? (Assumed Windows.)
2. Which opencode provider and model are used, and can it read images?
3. Where is `shorts-studio/`, and what is the Kokoro container name?
4. Can you paste the `"sound"` block of one `episode.json`? (Needed to match synth recipes to real clip names.)
5. Which ElevenLabs plan was active when `library/sfx/` was filled?
6. Time zone and best upload time? Is the channel's "made for kids" setting false?
7. Is the channel already in the YouTube Partner Program, or is monetization a future goal?
8. Approval: private-and-review (recommended), or scheduled publish?

Things only the owner can do: create the Google Cloud project and OAuth client, create the Telegram bot, change Docker Desktop settings, listen to and approve sound quality, pin comments, and decide when to go public.

---

## 9. Definition of done

- [ ] `sfx.py` works offline with no key; guarded paid fallback only.
- [ ] `run_episode.py` takes an authored episode to `verify OK` unattended, with retries and a lock.
- [ ] A queue brief becomes a passing episode via headless opencode, or stops cleanly as `needs_human`.
- [ ] Thumbnail is produced for each episode.
- [ ] Upload creates a private video with the recommended title, description and tags, with no duplicates.
- [ ] Task Scheduler runs the whole chain overnight; Telegram reports success and failure.
- [ ] `SKILL.md` documents every new script and default.
- [ ] 7 nightly runs completed, with a written report of failures and timings.

---

## Appendix A — Current manual sequence (from `SKILL.md`, run from `shorts-studio/`)

```bash
python ../scripts/shortscheck.py <slug>
python ../scripts/check_episode.py <slug>
python ../scripts/voice.py <slug>
python ../scripts/plan.py <slug>
python ../scripts/check_episode.py <slug> --require-timeline
node ../scripts/stills.mjs <slug> --scale 0.5          # and with --guides
python ../scripts/board.py <slug>                      # and with --guides
python ../scripts/sfx.py <slug> --dry
python ../scripts/sfx.py <slug>                        # re-run after any plan.py run
npx remotion render src/index.ts <Id> out/<slug>/chunks/chunk0.mp4 --frames=0-287 --concurrency=2 --log=error --gl=angle --timeout=180000
ffmpeg -f concat -safe 0 -i out/<slug>/chunks/parts.txt -c copy out/<slug>/<slug>-raw.mp4
python ../scripts/master.py <slug> --skip-render --remix
python ../scripts/qa_frames.py out/<slug>/<slug>-final.mp4
python ../scripts/verify.py <slug>                     # must print: verify OK
python ../scripts/shortscheck.py <slug> --publish
```

Clock rule: `timeline.json` segment clocks and edit `from` are **frames**; `shots.json` `dur`, camera `t` and actor key `t` are **seconds**.

## Appendix B — Local sound recipes (match by keywords in the clip name or prompt)

| Keywords | Recipe |
|---|---|
| whoosh, swish, sweep | Band-passed white noise, centre frequency sweeping 200 to 4000 Hz (or reverse), fast attack, smooth decay |
| hit, impact, thud, slam | Sine with exponential pitch drop (about 120 to 45 Hz) plus a very short noise burst, decay 0.3-1.0 s |
| boom, rumble-hit | Low-passed noise plus sub sine, long decay |
| click, tick, tap | 2-5 ms high-passed noise burst, 30 ms decay |
| pop | Sine 800 to 200 Hz over about 60 ms |
| ding, chime, ping | Sines at ratios 1 / 2.76 / 5.4 with exponential decay, about 1 s |
| riser, build, swell | Noise plus rising sine sweep, crescendo to the end |
| rumble, drone, hum | Low-passed noise or 40-80 Hz sines with a slow LFO |
| beep, alarm, warning | Square-wave pulses around 880 Hz |
| static, glitch | Stepped random noise bursts |
| rewind | Fast descending sweep with chatter |
| music, bed, ambient | Loopable pad: 3-4 detuned sines on a minor chord, slow LFO, soft pulse, 60-90 BPM, length an integer number of bars (`sfx.py` already tiles and softens the seams) |
| (unknown) | Filtered noise burst of the requested length |

All clips: mono, 44.1 kHz, no hard clipping, deterministic from `sha1(name|prompt|secs)`.

## Appendix C — Schemas

`queue.json`:
```json
{
  "items": [
    {
      "slug": "example-slug",
      "status": "ready",
      "preset": "snap",
      "niche": "",
      "brief": {
        "hook": "", "premise": "", "twist": "", "loop": "", "wardrobe": "",
        "claims": [{ "claim": "", "source": "", "status": "" }]
      },
      "attempts": 0,
      "last_error": "",
      "video": "",
      "youtube_id": ""
    }
  ]
}
```
Statuses: `ready`, `authoring`, `rendering`, `needs_human`, `needs_reauth`, `rendered`, `uploaded`, `failed`.
`needs_reauth` keeps the previous status in `status_before_reauth`; clear it by running `upload_youtube.py --login`
and retrying the upload.

`out/<slug>/status.json`:
```json
{ "slug": "", "stages": [{ "name": "", "start": "", "end": "", "exit": 0, "error": "" }], "youtube_id": "" }
```

## Appendix D — Prompt template for headless authoring

```
You are working in shorts-studio/ for the Whystle Animations channel.
Follow SKILL.md steps 0-4 only for this brief. Do not render video.
Slug: {slug}   Preset: {preset}
Brief: {brief_json}
Rules: original story; Wren is the hero; every factual claim goes in "science" with a source and status;
no brands, gore, medical claims or real people; no "subscribe" or engagement bait.
Run shortscheck.py and check_episode.py after writing, and repair the data (never the gates).
Stop as soon as check_episode.py <slug> --require-timeline and shortscheck.py <slug> both pass,
and print the list of any claims you could not source. Maximum 3 repair attempts.
```

## Appendix E — Sources checked (December 2026)

- YouTube Data API quota and compliance audits: https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits
- YouTube Data API revision history: https://developers.google.cn/youtube/data/revision_history.md.txt
- YouTube Partner Program policies (inauthentic content): https://support.google.com/youtube/answer/1311392
- ElevenLabs pricing and licensing: https://www.elevenlabs.io/pricing
- n8n license FAQ: https://docs.n8n.io/n8n-community-license/community-license/license-faq
- n8n Execute Command disabled by default: https://community.n8n.io/t/cant-enable-execute-command-node/268110
