# Setup notes

Installed 2026-11-14 from `VernN1o12/Whystle-YTA-Project`, branch
`backup/pre-skill-only-2026-11-13` (the only branch that contains the full skill).

## Location

```
C:\Users\Jelanelle Mayor\.config\opencode\skills\youtube-automated-workflow\
```

This is a global OpenCode skill source (`~/.config/opencode/skills`). It is discovered
automatically and is available in every project. The skill ID is
`youtube-automated-workflow`; mention `@youtube-automated-workflow` or let the model load it.

## Layout

```
youtube-automated-workflow/
├─ SKILL.md
├─ references/          8 docs (story, voice, visual style, character, data contract,
│                       sets, sound, render/QA/publish)
├─ scripts/             20 Python/Node helpers (the pipeline; audio is Freesound + optional AudioCraft)
├─ assets/              episode templates + mara-lock.png (Wren's frame kept as wren-lock.png)
├─ shortcuts/, channel.json, LICENSE, README.md
├─ .env                 FREESOUND_API_TOKEN=<your token>   (gitignored)
├─ requirements.txt     numpy, Pillow
└─ shorts-studio/       Remotion 4.0.530 + React 19 + Three.js project
   ├─ src/engine/       ToonShort renderer, sets, cast, captions
   ├─ src/episodes/     episode data + the composition registry
   ├─ public/           per-episode audio (empty on a clean install)
   ├─ library/sfx/      cached SFX clips (4 MB, reused for free)
   └─ node_modules/     281 packages installed
```

Every command runs **from `shorts-studio/`**. The scripts live one level up in
`../scripts/`, and `wi.py` resolves paths from the current working directory.

## Environment verified

| Tool | Version |
|---|---|
| Node / npm | 26.13.0 / 11.20.0 |
| Python | 3.12.10 |
| numpy / Pillow | 2.5.4 / 13.0.0 (system-wide) |
| FFmpeg | 9.0.2 |
| Docker | 29.9.3 |
| Remotion | 4.0.530 (pinned) |

Python dependencies were already present system-wide, so no virtualenv was created.

## Changes made to the shipped project

1. `shorts-studio/src/episodes/index.ts` — the published file imported three episode
   folders that do not exist (`color-sounds`, `invisible-1600`, `mars-colony-survival`),
   so it could not compile. Replaced with a typed, empty `EPISODES` registry.
2. `scripts/new_episode.py --register` — the append regex produced `[, X]` for an empty
   catalogue and only matched the untyped `EPISODES = [`. It now handles both empty and
   typed registries (`EPISODES: EpisodeEntry[]`).
3. `legacy/` and `shorts-studio/public/*` were not copied (about 120 MB of old renders and
   audio). The `library/sfx` cache was kept so the old clips stay reusable.
4. Added `.env` (placeholder), `.gitignore`, `requirements.txt`, and this file.

## Freesound key

`wi.py` reads `FREESOUND_API_TOKEN` from the environment or the nearest `.env` above `shorts-studio`, so the
token belongs at the skill root:

```
FREESOUND_API_TOKEN=...
FREESOUND_CLIENT_ID=...       # kept for a future OAuth2 flow; not used by the preview downloader
```

The token is only used for search and metadata; audio comes from the public HQ MP3 preview URL. Only CC0 and
CC-BY clips are fetched, and CC-BY credits land in `out/<slug>/attribution.json`. Rotate the token if it was ever
pasted into a chat or committed. Voice via Kokoro, Freesound clips and local AudioCraft generation all cost
nothing.

## AudioCraft (optional, free, local)

Only needed for a clip with `"engine": "audiocraft"`. Its own venv keeps torch and `numpy<2` away from the
system Python:

**Status on this machine:** not installed yet. C: had about 5.6 GB free, and the CUDA install plus
`musicgen-small` weights is tight; Freesound needs no install and is fully functional. Until the venv exists,
`sfx.py` refuses an `audiocraft` clip with the setup command instead of falling back silently.

```powershell
python scripts/setup_audiocraft.py            # CUDA wheels for the RTX 3050 (about 3.5-4 GB)
python scripts/setup_audiocraft.py --cpu      # CPU-only wheels (about 1 GB, slower)
python scripts/setup_audiocraft.py --check    # verify an existing install
```

The script clones `facebookresearch/audiocraft` into `third_party/audiocraft`, installs torch/torchaudio/xformers
from the PyTorch CUDA index, then installs AudioCraft with `--no-deps` plus the inference-only dependencies (the
repo's `requirements.txt` pins torch 2.1, which has no Python 3.12 wheels). Small models only on 4 GB VRAM:
`musicgen-small` is the default; `audiogen-medium` does not fit. Model weights download on first use
(`musicgen-small` is about 1.2 GB) into the Hugging Face cache; set `AUDIOCRAFT_CACHE_DIR` to move them.

**License:** the code is MIT, the model weights are **CC-BY-NC 4.0 (non-commercial)**. Freesound stays the
default source in `sfx.py`; a generated clip is a deliberate choice for an unmonetised channel or a test.

## KokoroTTS (free voice)

```powershell
docker run -d --name kokoro -p 7860:7860 -v kokorotts_data:/app/persistent hangrylabs/kokorotts:v1.0
```

`voice.py` finds the container through `docker ps --filter publish=7860`.
Overrides: `KOKORO_URL`, `KOKORO_CONTAINER`. The voice has no paid fallback; if the container is down,
`voice.py` stops with the command to start it.

## First run

```powershell
cd C:\Users\Jelanelle Mayor\.config\opencode\skills\youtube-automated-workflow\shorts-studio

python ../scripts/new_episode.py my-episode MyEpisode --title "MY EPISODE" --register
npm run typecheck
# write the script in src/episodes/my-episode/episode.json, then:
python ../scripts/voice.py my-episode
python ../scripts/plan.py my-episode
python ../scripts/check_episode.py my-episode --require-timeline
node ../scripts/stills.mjs my-episode --scale 0.5
python ../scripts/board.py my-episode
```

The first Remotion render downloads Chrome Headless Shell.

## Clock rule

- `timeline.json` — `a`, `b`, `t0`, `t1`, `edit.from`, `vote.a/b` are **frames**.
- `shots.json` — `dur`, camera `t`, actor key `t` are **seconds**.
- Shot ids must agree across `episode.json`, `timeline.json`, and `shots.json`.

## Hero

The hero is **Mara** (night-shift astronomer; midnight jacket, cream knit, olive trousers, puff, brass
spyglass and hoops) - a full redesign made on 2026-11-14, replacing Wren, who stays in the cast as support.
`channel.json` names Mara as hero, with `assets/character/mara-lock.png` as the lock (rendered from the studio
set at full scale; replace with a frame from the first finished Mara film). `wren-lock.png` is kept for the
support cast. See `references/character.md`.

## Smoke test

A throwaway `smoke-test` episode verified the whole install path on 2026-11-14:

- `new_episode.py --register` scaffolded the episode and edited the registry.
- `npm run typecheck` passed with the scaffolded episode.
- `check_episode.py` ran and correctly reported the skeleton's missing voice and captions.
- `stills.mjs` bundled the project, downloaded Chrome Headless Shell (113 MB), and rendered
  `S1.png` at 270×480: Wren waving in the studio set, mean RGB 163/140/123, full tonal range.

The test episode, its registry entry, and its output were then deleted. The catalogue is
clean; the test proved scaffold → typecheck → gate → renderer end to end.

## Known gaps

- No example episode ships in this branch. The upstream `legacy/` folder has finished
  films and data if a reference is ever needed.
- The published `references/*.md` and the studio came from the backup branch; `main` is
  incomplete by design.
- `npm` blocked esbuild's postinstall under its new install-scripts policy. Remotion worked
  without it here; if a bundle ever fails, run `npm rebuild esbuild` or
  `npm install-scripts approve esbuild`.