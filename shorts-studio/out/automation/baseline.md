# Whystle Animations — Phase 0 Baseline

Audited 2026-12-03, 13:14–13:45 UTC+08 (Singapore Standard Time).
Owner: Jelanelle Mayor. Machine: Windows 11 Home Single Language, build 26300, AMD64.
Status: **Phase 0 complete, awaiting acceptance.**

---

## 1. Paths and repository state

| Item | Path |
|---|---|
| Skill root | `C:\Users\Jelanelle Mayor\.config\opencode\skills\youtube-automated-workflow` |
| Studio | `...\youtube-automated-workflow\shorts-studio` |
| Episodes | `...\shorts-studio\src\episodes` |
| Sound library | `...\shorts-studio\library\sfx` |
| Render output | `...\shorts-studio\out` |
| Public stems | `...\shorts-studio\public` |
| References | `...\youtube-automated-workflow\references` (8 files) |
| Canonical channel brief | `...\youtube-automated-workflow\channel.json` |

- Git was initialized during Phase 0 with owner approval. Baseline commit **`0a3fc2a`** ("Baseline before automation v1") is on branch **`automation-v1`**; working tree clean.
- The studio copy of `channel.json` differs from the root copy only in the `_note` wording; the data is the same. Treat the root copy as canonical, per the studio note.
- `assets/character/mara-lock.png` exists.
- `shorts-studio/public/` has three episode folders: `moon-fingernails`, `paper-moon`, `stop-time`.
- `shorts-studio/out/` sizes: `moon-fingernails` 58.9 MB, `stop-time` 128.4 MB, `paper-moon` 46.9 MB, `cast-audition` 8.8 MB. Total free disk: **106.8 GB of 451.2 GB**.

---

## 2. Toolchain

| Tool | Version / path |
|---|---|
| Node | v26.13.0 |
| npm | 11.20.0 |
| npx | `C:\Program Files\nodejs\npx.cmd` |
| Python | 3.12.10 (`python`) |
| Python launcher | 3.13.4 (`py`) |
| ffmpeg | 9.0.2-full_build (gyan.dev) |
| ffprobe | 9.0.2-full_build (gyan.dev) |
| opencode | v2.4.4 |
| Docker server | 29.9.3 (WSL2 engine) |
| Docker Desktop | `C:\Users\Jelanelle Mayor\AppData\Local\Programs\DockerDesktop` |
| OS timezone | Singapore Standard Time, UTC+08:00 |
| OS locale | English (Republic of the Philippines) |

`npm run typecheck` in `shorts-studio`: **10.7 s, exit 0**.

---

## 3. Docker and Kokoro

- Docker Desktop was installed but **not running** at the start of the audit. It was started successfully.
- Container: **`kokoro`**, image `hangrylabs/kokorotts:v1.0`, port `0.0.0.0:7860->7860/tcp`.
- Restart policy was `no`; changed to **`unless-stopped`** with `docker update --restart unless-stopped kokoro`.
- Docker Desktop `AutoStart` was `false`; changed to **`true`** with owner approval, then Docker Desktop was restarted. Kokoro came back automatically.
- Kokoro health: `GET http://localhost:7860/tts/voices` returns **173 voices**; container status `running`.
- Docker Desktop auto-start across a real Windows reboot is **not yet verified**. Check it on the next reboot.

---

## 4. Baseline episode: `moon-fingernails`

| Field | Value |
|---|---|
| Preset | `snap` |
| Duration | 26.8 s |
| Video | 1080x1920, 30 fps, H.264 + AAC |
| Timeline | 790 frames (26.3 s) |
| Shots | 10 |
| Pace | 21 cuts/min |
| Loudness | -14.0 LUFS |
| True peak | -1.5 dBTP |
| Credits | 0 |

Gate results, run from `shorts-studio`:

| Command | Time | Exit | Result |
|---|---:|---:|---|
| `python ../scripts/shortscheck.py moon-fingernails` | 0.2 s | 0 | 0 errors, 3 warnings |
| `python ../scripts/check_episode.py moon-fingernails --require-timeline` | 0.3 s | 0 | 0 errors, 1 warning |
| `python ../scripts/verify.py moon-fingernails` | 6.4 s | 0 | `verify OK` |
| `python ../scripts/sfx.py moon-fingernails --dry` | 0.5 s | 0 | 5 clips, 5 cached, 0 to fetch |
| `python ../scripts/mixcheck.py moon-fingernails` | 0.9 s | 0 | 8 moments within 3 dB of the voice |
| `npm run typecheck` | 10.7 s | 0 | clean |

Warnings (not failures):

- `shortscheck`: two sentences longer than 12 words; no hypothetical label. The episode is not a what-if, so the label warning is expected noise for this topic.
- `check_episode`: opens on S1 and ends on S9, so the loop echo is flagged. This is the intended loop.
- `mixcheck`: eight moments where SFX or music come within 3 dB of the voice (around 9.2 s and 17.0–18.2 s). Peak before mastering: 0.454. The final mix still passes `verify.py`. Owner should listen once in Phase 1.

Exit behavior confirmed:

- `shortscheck.py` → `sys.exit(1 if errors else 0)`.
- `check_episode.py` → `sys.exit(1 if errors else 0)`.
- `verify.py` → `sys.exit(1)` on failure, `verify OK` and exit 0 on success.

---

## 5. Other episodes

| Slug | Preset | Duration | Loudness | True peak | Shots/segments | Credits | State |
|---|---|---:|---:|---:|---:|---:|---|
| `moon-fingernails` | snap | 26.8 s | -14.0 LUFS | -1.5 dBTP | 10 | 0 | final + publish kit |
| `stop-time` | twist | 54.9 s | -14.0 LUFS | -1.46 dBTP | 21 | 0 | final + publish kit |
| `paper-moon` | snap | 30.4 s | -14.2 LUFS | -1.46 dBTP | 13 | 0 | final + publish kit |
| `cast-audition` | snap | — | — | — | — | — | incomplete: no timeline/final, 2 clips missing |

`cast-audition` is a test episode and is **not** a baseline candidate. It is missing `flash` and `music` in the sound cache.

---

## 6. Sound audit

Audit script: `out/automation/clips.json` (generated by a one-off script; not part of the repo).

| Episode | Clips cached |
|---|---|
| `moon-fingernails` | 5 / 5 |
| `paper-moon` | 6 / 6 |
| `stop-time` | 9 / 9 |
| `cast-audition` | 0 / 2 |

- **22 distinct clip specs** across all four episodes.
- All finished episodes are **fully cached**; `sfx.py` needs no network to re-run them.
- Library: **107 files, 7.4 MB**, plus `freesound-index.json`.
- `.env` contains `FREESOUND_API_TOKEN` and `FREESOUND_CLIENT_ID`; **no ElevenLabs key**.
- Freesound search works: `python ../scripts/freesound.py "soft whoosh" --seconds 2 --n 3` returned 15 CC0/CC-BY candidates in **2.9 s**.
- Current code has **no ElevenLabs references** in `scripts/`; `voice.py` is Kokoro-only and says there is no paid fallback engine.
- Owner confirms no finished/published episode used ElevenLabs clips.
- CC-BY clips write attribution lines to `out/<slug>/attribution.json`; keep them in the publish description.

---

## 7. Headless opencode

`opencode run` syntax confirmed:

```text
opencode run [flags] [message...]
  --model, -m provider/model#variant
  --agent string
  --format default|json
  --file, -f path
  --session, -s id
  --continue, -c
  --worktree, -w [name]
  --archived
  --title string
  --thinking
  --auto
```

Model/provider findings:

- The configured default is **`freellmapi/mistral-large-3`**. That model is no longer in the FreeLLMAPI catalog (the catalog now has `mistral-large-4`), and upstream calls through FreeLLMAPI returned **403 Forbidden / rate-limit** errors. **Do not use this default for automation.**
- Working text model: **`opencode/deepseek-v4.1-flash-free`**. Headless test from `shorts-studio`: `Reply with exactly OK.` → `OK`, **3.3 s, exit 0**.
- Working vision model: **`opencode/nemotron-3.5-super-vl-free`**. With `--file out/moon-fingernails/storyboard.jpg`, it described the ten-shot Mara/Moon storyboard correctly in **7 s, exit 0**.
- Other free opencode models listed: `big-pickle`, `flint-40b-free`, `hy4-flash-free`, `iceman-free`, `mimo-v2.6-flash-free`, `nemotron-3.5-lightning-free`, `seaglass-alpha-free`, `tidepool-alpha-free`.
- Headless run from a brand-new temp folder failed with `Working directory does not exist`; running from `shorts-studio` worked. Phase 3 should always run the authoring command with `shorts-studio` as the working directory.

Owner decision: use the **built-in free models** for automation — `opencode/deepseek-v4.1-flash-free` for authoring, `opencode/nemotron-3.5-super-vl-free` for storyboard review.

---

## 8. Owner decisions recorded

| Question | Decision |
|---|---|
| Automation model | Built-in free models: deepseek-v4.1-flash-free + nemotron-3.5-super-vl-free |
| Version control | `git init` in the skill folder, baseline commit, branch `automation-v1` |
| Phase 1 scope | Re-scope to verification; do not build `sfx_local.py` |
| Docker auto-start | Enabled (done; verify after reboot) |
| Upload approval | Private upload; owner reviews and publishes |
| Made for kids | No |
| Monetization | Future goal (not in YPP yet) |
| Legacy ElevenLabs | None used |
| Schedule | Run 01:00 UTC+8; publish 07:00 UTC+8 |

---

## 9. Open risks and notes

1. **Stale default model.** `freellmapi/mistral-large-3` is broken. Phase 3 must pass `--model opencode/deepseek-v4.1-flash-free` explicitly, or the config must be updated.
2. **Docker auto-start is not yet reboot-tested.** Verify on the next restart.
3. **`mixcheck` masking warnings** at 8 moments in `moon-fingernails`; owner should listen and approve the mix.
4. **`cast-audition` is incomplete** (2 missing clips, no final). Keep it out of the queue.
5. **No automation code exists yet:** no `run_episode.py`, `queue.json`, `author_episode.py`, `upload_youtube.py`, `notify.py`, scheduler, or `status.json`.
6. **YouTube OAuth and Telegram** are not set up. Those are Phase 5/6 human checkpoints.
7. **`channel.json` copies** differ only in `_note`; keep the root copy canonical.
8. **Freesound licensing:** only CC0/CC-BY is used; CC-BY credits must go in the description. No paid audio in the current pipeline.
9. **Disk hygiene:** `out/` is ~243 MB across finished episodes. Phase 2 will delete only `out/<slug>/chunks/` after `verify OK`.
10. **Git ignore:** `.env` is ignored; `node_modules/`, `out/`, `public/*/`, `legacy/` and AudioCraft WAVs are ignored. The Freesound cache (7.4 MB) is intentionally shareable and not ignored.

---

## 10. Acceptance checklist

- [x] `out/automation/baseline.md` exists.
- [x] Baseline episode `moon-fingernails` passes `shortscheck`, `check_episode --require-timeline`, and `verify`.
- [x] Stage timings recorded.
- [x] Owner questions answered.
- [x] Docker and Kokoro ready; restart policy `unless-stopped`; auto-start enabled.
- [x] Free sound path verified (Freesound token + full cache).
- [x] Headless text and vision models verified.
- [ ] Docker auto-start survives a real reboot (verify next reboot).
- [x] Git baseline commit `0a3fc2a` and `automation-v1` branch created.
