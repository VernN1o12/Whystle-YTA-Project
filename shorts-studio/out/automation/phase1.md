# Phase 1 — Free Sound Verification (re-scoped)

Date: 2026-12-03, UTC+08.
Status: **verification complete; owner listen/approval pending.**

The original Phase 1 proposed a new `scripts/sfx_local.py`. The current pipeline already uses free Freesound CC0/CC-BY clips plus optional local AudioCraft, and has no ElevenLabs path. Phase 1 was therefore re-scoped by the owner to **verify the free sound path, licensing, cache, and mix**, not to add duplicate synthesis code.

---

## 1. Code audit

| Check | Result |
|---|---|
| Default sound engine | Freesound (`sfx.py` `spec_of`: list or dict without `engine` → Freesound) |
| Optional local generation | AudioCraft only when `{"engine": "audiocraft", ...}` is explicit |
| Paid provider | **No ElevenLabs references** in `scripts/*.py`, `scripts/*.mjs`, or `SKILL.md` |
| Paid key present | `.env` has `FREESOUND_API_TOKEN` and `FREESOUND_CLIENT_ID`; no ElevenLabs key |
| License filter | `freesound.py` allows only CC0 and CC-BY; rejects NC/Sampling+ |
| Cache | `library/sfx/` + `freesound-index.json`; clips reused by name/query/id |
| Attribution | CC-BY picks written to `out/<slug>/attribution.json`; CC0 leaves it empty |
| Credits | All three finished episodes report **0 credits** in `costs.json` |
| Voice | `voice.py` is Kokoro-only; no paid fallback engine |

`SKILL.md` and `references/sound.md` already document the free sources, cache, attribution, and levels. **No documentation change was needed.**

---

## 2. Offline / no-key test

All three finished episodes were re-run with `FREESOUND_API_TOKEN=invalid-token-for-offline-test`:

- `sfx.py` found every clip in the local library and made **no network call**.
- `sfx.py` completed in 1.3–1.8 s per episode.
- Stems were rebuilt from cache, then mastered and verified.

Negative test — `cast-audition` has two missing clips (`flash`, `music`):

```text
2 clips, 0 already in the library, 2 to fetch or generate: flash, music
Freesound rejected the token: check FREESOUND_API_TOKEN in the environment or .env.
exit 1
```

This is the desired behavior: a missing clip fails clearly; there is **no paid fallback**.

---

## 3. Full pipeline results

Commands per episode:

```text
python ../scripts/sfx.py <slug>
python ../scripts/mixcheck.py <slug>
python ../scripts/master.py <slug> --skip-render --remix
python ../scripts/qa_frames.py out/<slug>/<slug>-final.mp4
python ../scripts/verify.py <slug>
python ../scripts/shortscheck.py <slug> --publish
```

| Episode | Clips cached | `sfx` | `mixcheck` | `master` | `qa_frames` | `verify` | `--publish` | Final loudness / peak |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `moon-fingernails` | 5 / 5 | 1.8 s | 0.5 s | 5.6 s | 4.5 s | 2.6 s | 0.1 s | -14.0 LUFS / -1.5 dBTP |
| `stop-time` | 9 / 9 | 1.7 s | 0.5 s | 10.0 s | 8.5 s | 4.8 s | 0.1 s | -14.0 LUFS / -1.46 dBTP |
| `paper-moon` | 6 / 6 | 1.3 s | 0.7 s | 6.0 s | 4.9 s | 2.9 s | 0.1 s | -14.2 LUFS / -1.46 dBTP |

All three printed `verify OK`. `qa_frames` scored 18/18, 37/37, and 20/20 frames with 0 failures. Stems were not clipped: `mixcheck` peak before mastering was 0.454, 0.558, and 0.649 respectively (all below 1.0).

The re-runs left **no tracked git changes**; `git status` is clean on `automation-v1`.

---

## 4. Licensing and attribution

- `moon-fingernails`: all clips CC0; `attribution.json` is `[]`.
- `paper-moon`: all clips CC0; `attribution.json` is `[]`.
- `stop-time`: two CC-BY clips, correctly written to `attribution.json`:
  - `"SUB REVERSE 02"` by SkyernAklea, freesound.org/s/436551
  - `"Suspense Ambient"` by tyops, freesound.org/s/274732
- The `stop-time` publish description already includes both CC-BY credit lines.
- No paid audio, no ElevenLabs clips, and no credits used.

---

## 5. Issues and observations

1. **Mix warnings.** `mixcheck` reports moments where effects/music come within 3 dB of the voice:
   - `moon-fingernails`: 8 moments, effects peaks up to +5.9 dB over the voice.
   - `stop-time`: 18 moments, effects peaks up to +11.6 dB over the voice.
   - `paper-moon`: 18 moments, effects peaks up to +11.0 dB over the voice.
   These are warnings, not gate failures; the final mixes still pass `verify.py`. The hits are transient impact sounds, but the owner should listen for narration masking, especially on `stop-time` and `paper-moon`.
2. **Episode-specific levels.** All three episodes set `"levels": {"sfx_lu": -5.0, "music_lu": -10.5}` in `episode.json`, overriding the `sfx.py` default `+1.5 / -9.5`. This matches the example in `references/sound.md` and is intentional. It should not be changed without listening tests.
3. **Publish kit fix.** `paper-moon` had 7 tags; the publish gate requires 8–12. Added `"moon distance explained"` to `out/paper-moon/publish.json`; `shortscheck.py paper-moon --publish` now passes with 0 errors.
4. **`cast-audition` remains incomplete** (2 missing clips, no final). It is not part of the finished set.

---

## 6. Backups / rollback

Before re-running, the previous finals, stems, reports, timelines, and publish kits were copied to:

```text
out/<slug>/legacy/phase0/
```

If a new mix is rejected, restore those files and re-run `verify.py`.

---

## 7. Acceptance

- [x] No paid sound path; no ElevenLabs code or key.
- [x] `sfx.py` succeeds offline/no-key for every finished episode.
- [x] Stems are valid and unclipped; final mixes pass `verify.py`.
- [x] CC-BY attribution is present and included in the publish description.
- [x] All finished publish kits pass `shortscheck --publish`.
- [x] No tracked code or episode-data changes were needed.
- [ ] **Owner listens to one result and approves the sound quality** (human checkpoint).
- [ ] Owner decides whether to tune the `stop-time` / `paper-moon` effects levels after listening.

Recommended listen test: `out/stop-time/stop-time-final.mp4` (54.9 s), because it has the most mix warnings and the CC-BY music bed. `out/moon-fingernails/moon-fingernails-final.mp4` is the short reference.
