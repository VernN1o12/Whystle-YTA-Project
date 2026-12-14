# Phase 2 — Unattended Runner

Date: 2026-12-03, UTC+08.
Status: **complete; acceptance tests passed.**
Commits: `e5394ac` (runner, stable audio order, SKILL docs), `d485cee` (status schema alignment).

Phase 2 adds `scripts/run_episode.py`, a single command that runs the post-authoring pipeline safely and
repeatably. It does not author episode data (Phase 3) and does not upload (Phase 5).

---

## 1. What was added

| File | Change |
|---|---|
| `scripts/run_episode.py` | New runner: preflight, gates, voice, plan, stills, sound, chunked render, master, verify, thumbnail, publish-kit |
| `scripts/plan.py` | Audio map is rebuilt in the canonical order `sfx.py` writes, so a rerun no longer churns `timeline.json` key order |
| `SKILL.md` | New section 10 documenting the runner, stages, lock, status, resume and exit codes |

No gate was changed. `shortscheck.py`, `check_episode.py`, `qa_frames.py`, `master.py` and `verify.py` are
called exactly as before.

---

## 2. Runner behavior

```text
python ../scripts/run_episode.py <slug> [--from STAGE] [--to STAGE] [--allow-paid]
                                  [--max-minutes 240] [--resume]
```

Stages:

```text
preflight -> gates -> voice -> plan -> stills -> sound -> render -> master -> verify -> thumbnail -> publish-kit
```

- **Preflight** always runs, even with `--from`. It starts Docker Desktop if the engine is down, starts the
  Kokoro container if stopped, waits for `/tts/voices`, checks `ffmpeg`, `ffprobe`, `node`, 10 GB free disk,
  refuses an `elevenlabs` voice or sound engine without `--allow-paid`, and takes
  `out/automation/run.lock`.
- **Lock** contains the PID, slug and start time. A live PID refuses the second run with exit 2; a dead PID is
  cleared automatically. The lock is released in a `finally` block.
- **Render** reads `timeline.total`, renders 288-frame ranges at `--concurrency=2`, retries a failed chunk once
  at `--concurrency=1`, samples start/middle/end of every chunk with the `qa_frames.py` thresholds, writes
  `parts.txt`, and joins with `ffmpeg -c copy`. `--resume` keeps only chunks that pass that QA.
- **Choice-long** additionally samples the first and last `timeline.vote` frames from the joined cut.
- **Master** runs `master.py --skip-render --remix`, then `qa_frames.py` on the final; **verify** requires
  `verify.py` to print `verify OK`.
- **Thumbnail** renders the midpoint of the opening shot at full scale to `out/<slug>/thumbnail.png`.
- **Publish-kit** requires `out/<slug>/publish.json` and runs `shortscheck.py <slug> --publish`. It validates
  the kit; it does not write one.
- **Status** is rewritten after every stage in `out/<slug>/status.json`; `out/<slug>/run.log` is appended.
  Stage entries use the Appendix C names (`name`, `start`, `end`, `exit`, `error`) plus `seconds`.
  A failure sets `needs_human: true`, keeps all partial work, and exits 1.
- **Global limit** defaults to 240 minutes; a command that overruns is killed with its process tree and the
  run stops.
- **Secrets** are never passed on a command line or logged; child scripts read `.env` themselves.

---

## 3. Acceptance evidence

### 3.1 Baseline episode, render to verify

`moon-fingernails` (790 frames, 3 chunks):

| Stage | Result | Time |
|---|---|---:|
| preflight | Docker + Kokoro ready | 0.5 s |
| render chunk 0 | killed once at concurrency 2; retried and passed at concurrency 1 | 86.9 s |
| render chunk 1 | passed at concurrency 2 | 78.7 s |
| render chunk 2 | passed at concurrency 2 | 59.6 s |
| concat | 3 chunks, raw 26.42 s | 0.1 s |
| master + qa_frames | -14.0 LUFS / -1.5 dBTP, 18/18 frames | 9.1 s |
| verify | `verify OK` | 2.6 s |
| thumbnail | frame 27, 1080x1920 | 10.8 s |
| publish-kit | 0 errors | 0.1 s |

A clean `run_episode.py moon-fingernails --from render --resume` then completed the whole chain in one run:
render 5.3 s (resumed chunks), master 9.1 s, verify 2.6 s, thumbnail 10.8 s, publish-kit 0.1 s, exit 0.
`status.json` ends with `"state": "ok"` and all six stages `exit: 0`.

### 3.2 Deliberate chunk kill

The first chunk was killed by `taskkill /F /T` while running at concurrency 2. The runner logged
`render exit 1 at concurrency 2; retrying at concurrency 1`, then re-rendered the same range at concurrency 1
and passed. This is the required failure path.

### 3.3 Lock

A lock file with a live PowerShell PID produced:

```text
! another run is active: pid 16844, slug lock-test
exit=2
```

A stale lock from an interrupted run (dead PID) was cleared automatically on the next run.

### 3.4 Preflight recovery

Kokoro was stopped with `docker stop kokoro`. Preflight logged `starting Kokoro container kokoro`, ran
`docker start kokoro`, waited 18 s, and reported `Kokoro is ready`; the container was left running.

### 3.5 Failure status

The first chunk-QA attempt failed on a sampler bug. `status.json` recorded `"state": "failed"`,
`"needs_human": true`, the render stage and the error text; the chunks and master inputs were left in place.
That is the intended failure behavior.

---

## 4. Bug found and fixed during acceptance

The chunk end-frame sampler used the container duration (video + AAC tail, 9.64 s) and sought to 9.59 s, past
the last video frame at 9.60 s. It now probes the **video stream** duration and samples at `duration - 0.1 s`.
Single-frame writes also pass `-update 1` to avoid ffmpeg's image-sequence warning. Chunk QA now passes on all
three chunks.

---

## 5. Environment note

The opencode server restarted three times during the first long runs. Each restart killed the current child
process, but the lock went stale and the next run recovered it. Work was completed by resuming at the next
stage (`--from master`, `--from verify`) and finally by the clean `--from render --resume` run. This is an
environment interruption, not a runner failure; the stage boundaries and `--resume` made it recoverable.

---

## 6. Known limits / next phase

1. **No authoring.** The runner starts from an existing `episode.json`; Phase 3 adds the brief queue and
   headless authoring.
2. **No queue update.** Failures set `status.json` `needs_human`; Phase 3 will mirror that into `queue.json`
   once the queue schema exists.
3. **No upload.** The runner stops at the validated publish kit; Phase 5 adds private upload.
4. **Thumbnail is first-pass.** It is a clean frame, not a designed thumbnail; Phase 4 can improve it.
5. **Docker Desktop start is untested from a cold boot.** The container start path is tested; the
   Docker Desktop process start path is code-reviewed only. Phase 0 already enabled auto-start.
6. **Chunk QA thresholds are duplicated** from `qa_frames.py` (luma/std/edge/saturation). If those gates
   change, update both. This is deliberate so a chunk can be rejected before the expensive concat.
7. **`--allow-paid` is a guard bypass only.** The current pipeline has no paid path; the flag does not select
   ElevenLabs.

---

## 7. Acceptance checklist

- [x] `scripts/run_episode.py` exists with all required stages and flags.
- [x] Preflight checks Docker, Kokoro, ffmpeg/ffprobe, disk and lock; starts Kokoro if stopped.
- [x] Paid engine is refused without `--allow-paid`.
- [x] Chunked render uses 288-frame ranges, concurrency 2, retry at 1, concat and per-chunk QA.
- [x] `master.py --remix`, `qa_frames.py`, `verify.py` run in order.
- [x] `status.json` and `run.log` are written; failures set `needs_human`.
- [x] Global time limit and process-tree kill are implemented.
- [x] `moon-fingernails --from render` reached `verify OK`.
- [x] A killed chunk retried at concurrency 1.
- [x] A second simultaneous run was refused (exit 2).
- [x] `SKILL.md` documents the new script.
