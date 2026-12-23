# Cloud feasibility — `--gl=swangle` vs `--gl=angle` (task 8)

Date: 2026-12-23
Branch: `automation-v1`
Scope (AUTONOMY task 8, read-only): render one 288-frame chunk of a copy of `stop-time` with
`--gl=swangle` instead of `--gl=angle` at `--concurrency=2`, record wall time and CPU, compare
frames with the angle render, project full-episode times, and write this report. Budget: $0. No
pipeline file was changed.

## Bottom line

CPU-only cloud rendering with `swangle` is **~15.5x slower in wall time** and uses **~100x more
CPU** than local GPU-accelerated `angle` on this machine:

| | angle (local GPU) | swangle (CPU / SwiftShader) | ratio |
|---|---:|---:|---:|
| 288-frame chunk, wall | 72.8 s | 1,129.48 s (18.8 min) | 15.51x |
| 288-frame chunk, CPU | 77.09 CPU-s | 7,708.3 CPU-s (2.14 CPU-h) | 100.0x |
| projected full episode (1,634 frames, 6 chunks), wall | ~7.0 min | ~1.8 h (107.6 min) | 15.4x |
| projected full episode, CPU | ~0.12 CPU-h | ~12.2 CPU-h | ~100x |
| peak process RSS | 2,035 MB | 1,771 MB | — |

The two backends produce visually equivalent frames (SSIM 0.9952, PSNR 47.35 dB across the
288-frame chunk), so `swangle` is safe as a **fallback on headless machines without a GPU**, but it
is not a speed or cost win for a free CPU-only cloud VM: one Short would occupy roughly an 8-core
VM for ~1.8 hours and burn ~12 CPU-hours, versus ~7 minutes locally on the GPU. Recommendation:
keep local `--gl=angle` for the pipeline; use cloud GPU (not needed at $0 scope) if cloud rendering
is ever wanted. No pipeline change made.

## Method (read-only, no pipeline change)

- Made a temporary standalone copy of the `stop-time` episode under
  `shorts-studio/src/cloudspike/stop-time/` plus `shorts-studio/src/cloudspike/index.tsx`, which
  registers a temporary Remotion composition `StopTimeCloudSpike` (1080x1920, 30 fps, 1,634 frames,
  same `StopTime` component, importing `../engine/fonts` and `./stop-time`). The real entry points
  `src/index.ts`, `Root.tsx`, `src/episodes/index.ts` and `run_episode.py` were **not** touched.
- Commands mirror `run_episode.py`'s render invocation, changing only the entry point, output path
  and `--gl`:
  `npx.cmd remotion render src/cloudspike/index.tsx StopTimeCloudSpike out/cloud-spike/<out>.mp4 --frames=<a-b> --concurrency=2 --log=error --gl=<gl> --timeout=180000`
  (run from `shorts-studio`). Measured runs: 2 frames (`0-1`, startup baseline) and 288 frames
  (`0-287`, chunk 0) for each backend.
- The measurement harness (kept in `%TEMP%\opencode\cloudspike\`, not committed) recorded wall time,
  process-tree CPU user/system times, CPU-equivalent cores, peak RSS and system-wide CPU samples
  every ~0.5 s; `ffprobe` confirmed h264 1080x1920 `yuvj420p` 30 fps and 288/288 frames for both
  chunk outputs. Frame comparison used ffmpeg `ssim`/`psnr` per frame plus aggregate stats.
- Test machine: Windows laptop, Intel Core i5-11400H (6 physical / 12 logical cores), 7.7 GB RAM,
  NVIDIA GeForce RTX 3050 Laptop GPU + Intel UHD Graphics. `angle` used the hardware GL path
  (~1 CPU core busy); `swangle` used Chrome's software renderer (~6.8 CPU cores busy).
- Load caveat: `author_episode.py closest-to-space` was running in the background during the spike
  (pass A/voice/plan/pass B). During the swangle 288-frame run, system-wide CPU averaged 72.3% of 12
  logical cores (~8.7 cores), of which the renderer accounted for 6.82 cores; during the angle
  288-frame run it averaged 17.5% (~2.1 cores) vs 1.06 renderer cores. The swangle number is
  therefore a pessimistic real-world measurement under concurrent load, not an idle-machine best
  case; the ~15x gap is far larger than that noise.
- Cleanup: the temporary `src/cloudspike/` entry/copy and the gitignored `out/cloud-spike/` outputs
  were removed after measuring. The historical `out/stop-time/chunks/` files were left untouched.

## Measurements

| Run | Frames | Wall (s) | CPU user (s) | CPU sys (s) | CPU total (s) | CPU-equivalent cores | Peak RSS (MB) | Output bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| angle, startup baseline | 2 | 10.32 | 6.64 | 2.86 | 9.50 | 0.92 | 1,943.2 | 65,354 |
| swangle, startup baseline | 2 | 21.18 | 73.44 | 5.73 | 79.17 | 3.74 | 2,007.6 | 65,428 |
| angle, chunk | 288 | 72.80 | 65.61 | 11.48 | 77.09 | 1.06 | 2,035.4 | 4,558,573 |
| swangle, chunk | 288 | 1,129.48 | 7,512.50 | 195.80 | 7,708.30 | 6.82 | 1,771.0 | 4,655,363 |

All four runs exited 0; both chunk files are h264 1080x1920 `yuvj420p`, 30 fps, 288 frames
(4,558,573 and 4,655,363 bytes, ~4.35 and ~4.44 MB).

Run times: angle 2f 20:47:54-20:48:04, swangle 2f 20:48:04-20:48:25, angle 288f
20:48:26-20:49:38, swangle 288f 20:49:40-21:08:29 (+08:00, 2026-12-23).

## Frame equivalence

Compared on the fresh same-code renders (`ffmpeg ssim`/`psnr`, 288 frames):

| Pair | SSIM All | PSNR avg (dB) | PSNR min (dB) | Per-frame SSIM min | Frames SSIM < 0.99 | Frames PSNR < 30 dB |
|---|---:|---:|---:|---:|---:|---:|
| swangle chunk vs angle chunk (same code) | 0.995182 | 47.345 | 42.33 | 0.993146 (frame 113) | 0 / 288 | 0 / 288 |
| angle chunk (today) vs historical `chunk0.mp4` | 0.840328 | 18.604 | 12.78 | 0.679002 (frame 101) | 288 / 288 | 288 / 288 |
| swangle chunk vs historical `chunk0.mp4` | 0.840388 | 18.604 | 12.77 | 0.678929 (frame 101) | 288 / 288 | 288 / 288 |

- swangle vs angle same-code: per-frame median SSIM 0.9954 (p05 0.9938), median PSNR 48.75 dB,
  worst frames 113/109/117/115/111 all ~0.9935-0.9936. Every frame is far above the "visibly
  different" range; this is normal encoder-level variation between two rasterization paths.
- The historical `out/stop-time/chunks/chunk0.mp4` (mtime 2026-11-17 19:17) is **not** a valid
  same-code baseline: it predates V4 motion polish and the caption refresh (`b2b95d1` /
  `6bc162a` engine and `stop-time` data changed since). Both today's angle and today's swangle sit
  the same distance from it (SSIM ~0.840, PSNR ~18.6 dB, all 288 frames different), confirming the
  drift is engine/version drift, not the GL backend. A fresh same-code angle re-render was therefore
  required and used as the baseline; the historical chunk was not deleted.

## Projection to a full episode

`stop-time` is 1,634 frames = 6 chunks (five 288-frame chunks + one 194-frame chunk). Two estimates
agree closely:

| Estimate | angle | swangle | swangle/angle |
|---|---:|---:|---:|
| Simple scaling from the 288-frame run (`t288 * 1634/288`) | 413.0 s = 6.88 min | 6,408.2 s = 106.8 min (1.78 h) | 15.52x |
| Startup + marginal per-frame (`6*startup2 + (t288-startup2)/286 * 1634`) | 418.9 s = 6.98 min | 6,459.1 s = 107.7 min (1.79 h) | 15.42x |
| CPU, simple scaling | 437.4 CPU-s = 0.121 CPU-h | 43,737 CPU-s = 12.15 CPU-h | 100.0x |
| CPU, startup + marginal | 443.1 CPU-s = 0.123 CPU-h | 44,062 CPU-s = 12.24 CPU-h | 99.5x |

Marginal per-frame cost: angle 0.218 s/frame (0.236 CPU-s/frame), swangle 3.875 s/frame
(26.7 CPU-s/frame). Peak memory is similar (~1.8-2.0 GB) for both backends, so RAM is not the
differentiator; CPU rasterization is.

Sanity check against recent local V6 runs: `lightning-heat` (845 frames, 3 chunks, angle) rendered
in 238.2 s; `moon-fingernails-v2` (790 frames, 3 chunks, angle) in 265.7 s; historical stop-time
chunk mtimes imply ~64-106 s per 288-frame chunk. A ~7-minute full `stop-time` angle render is in
line with those, and an ~1.8-hour swangle render is consistent with the 18.8-minute single chunk.

## Recommendation

1. Keep `--gl=angle` as the pipeline default (local GPU-accelerated, ~7 min per 1,634-frame
   episode, ~0.12 CPU-h, all V6 gates and QA already pass on it).
2. Do not move production rendering to a free CPU-only cloud VM: ~1.8 h wall and ~12 CPU-h per
   Short would make a 3-Short week ~5.4 h wall / ~37 CPU-h of cloud compute (free-tier quotas are
   typically far smaller), while output is visually identical.
3. `swangle` remains a valid correctness fallback on a machine with no working GPU, at ~15x wall
   time and ~100x CPU; keep chunk cleanup (task 9) if it is ever used, since it produces the same
   size chunks.
4. If cloud rendering is revisited, the requirement is a GPU-backed GL path (or a cloud renderer
   that exposes hardware ANGLE), not `swangle`; that was out of scope for a $0 spike.
