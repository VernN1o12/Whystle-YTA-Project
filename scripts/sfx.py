"""Step 7: sound. Resolves the episode's sound effects and music bed (Freesound CC0/CC-BY, or an explicit local
AudioCraft clip), lines each hit up on its frame, mixes the effects and music stems, and sets their levels against
the voice.

python <skill>/scripts/sfx.py <slug> [--dry]
Reads  src/episodes/<slug>/episode.json "sound", timeline.json and words.json
Writes public/<slug>/sfx.wav and music.wav, sets their volumes in timeline.json, and writes
       out/<slug>/attribution.json for any CC-BY Freesound clip that needs a credit line.
--dry lists every clip, what is already cached, and the top Freesound candidates for a missing clip: it downloads
and generates nothing.

"sound": {
  "clips": {
    "alarm": ["low urgent habitat alarm pulse, steady", 2.0],   Freesound search: query, max seconds (CC0/CC-BY)
    "music": {"engine": "audiocraft", "prompt": "ambient Mars soundscape, low wind, slow minor chords",
              "seconds": 30, "model": "musicgen-small"}          local AudioCraft: opt-in per clip
  },
  "events":  [[cue, clip, gain, align, until], ...]   align "onset" (default: the attack lands on the cue) or "peak"
                                                       (the loudest moment does, for whooshes and booms); until = a cue
                                                       where the clip is cut with a short fade
  "repeats": [{"at": cue, "clip": name, "n": 15, "every": 2, "gain": [lo, hi], "pitch": [lo, hi]}]
                                                       one clip many times, each pitched a little differently
  "music":   {"clip": name, "until": cue, "reverse_looks": ["rewind"], "from": cue}
                                                       the bed starts at "from" (default 0), cut at "until"; during a look
                                                       listed in reverse_looks it plays what just played, backwards
  "levels":  {"sfx_lu": 1.5, "music_lu": -9.5}         integrated loudness of each stem against the voice's
}
Every source is free. Freesound previews are cached in library/sfx/ by query + picked sound id; AudioCraft takes
are cached by model + prompt + length in the same library. AudioCraft weights are CC-BY-NC 4.0, so Freesound is
the default and a CC-BY-NC clip is a deliberate choice. Cues are the same as in plan.py: "S3+2", "f:46", "s:1.5".
"""
import hashlib, os, pathlib, subprocess, sys

import numpy as np

import freesound
from wi import LIB, SR, STUDIO, decode, ep_dir, load_episode, load_json, log_cost, loudness, out_dir, pub_dir, resolve, save_json, stem, write_wav

slug = sys.argv[1]
dry = '--dry' in sys.argv
ep = load_episode(slug)
S = ep.get('sound')
if not S:
    raise SystemExit('episode.json has no "sound" section')
tl = load_json(ep_dir(slug) / 'timeline.json')
if not tl:
    raise SystemExit('No timeline.json: run plan.py first')
words = load_json(ep_dir(slug) / 'words.json', [])
FPS = tl['fps']
ids = [s['id'] for s in tl['shots']]
cue = lambda c: resolve(c, words, FPS, tl['segments'], ids)
DUR = tl['total'] / FPS + 0.4


# ---------------------------------------------------------------- clip specs: Freesound by default, AudioCraft on request
def spec_of(name, raw):
    if isinstance(raw, (list, tuple)):
        return {'engine': 'freesound', 'query': str(raw[0]), 'seconds': float(raw[1])}
    if isinstance(raw, dict):
        engine = str(raw.get('engine') or 'freesound').lower()
        if engine == 'audiocraft':
            return {'engine': 'audiocraft', 'prompt': str(raw['prompt']), 'seconds': float(raw.get('seconds', 8)),
                    'model': str(raw.get('model') or 'musicgen-small')}
        spec = {'engine': 'freesound', 'query': str(raw.get('search') or raw.get('query') or raw.get('prompt') or ''),
                'seconds': float(raw.get('seconds', 4))}
        if raw.get('id'):
            spec['id'] = int(raw['id'])
        return spec
    raise SystemExit(f'sound.clips.{name}: use ["query", seconds] or {{"engine": "audiocraft", "prompt": ..., "seconds": ...}}')


def ac_path(name, spec):
    h = hashlib.sha1(f'{spec["model"]}|{spec["prompt"]}|{spec["seconds"]}'.encode()).hexdigest()[:8]
    LIB.mkdir(parents=True, exist_ok=True)
    return LIB / f'{name}-ac{h}.wav'


def audiocraft_python():
    p = os.environ.get('AUDIOCRAFT_PYTHON')
    if p:
        return p
    venv = STUDIO.parent / '.venv-audiocraft'
    p = venv / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
    if not p.exists():
        raise SystemExit(f'AudioCraft is not installed ({p}). Run: python ../scripts/setup_audiocraft.py')
    return str(p)


def generate_clip(name, spec):
    p = ac_path(name, spec)
    if p.exists():
        return p
    cmd = [audiocraft_python(), str(pathlib.Path(__file__).resolve().parent / 'audiocraft_gen.py'),
           '--model', spec['model'], '--prompt', spec['prompt'], '--seconds', str(spec['seconds']), '--out', str(p)]
    print(f'  generating {name} with {spec["model"]} ({spec["seconds"]:g} s)')
    subprocess.run(cmd, check=True)
    return p


need, missing = {}, []
for name, raw in S['clips'].items():
    spec = spec_of(name, raw)
    if spec['engine'] == 'audiocraft':
        p = ac_path(name, spec)
        if not p.exists():
            missing.append(name)
    else:
        p, _ = freesound.cached(name, spec['query'], spec['seconds'], spec.get('id'))
        if not p:
            missing.append(name)
    need[name] = [spec, p]

print(f'{len(need)} clips, {len(need) - len(missing)} already in the library, {len(missing)} to fetch or generate: {", ".join(missing) or "none"}')

if dry:
    for name in missing:
        spec = need[name][0]
        if spec['engine'] == 'audiocraft':
            print(f'  {name}: would generate with {spec["model"]} ({spec["seconds"]:g} s): {spec["prompt"]}')
            continue
        if spec.get('id'):
            s = freesound.get(spec['id'])
            print(f'  {name}: pinned Freesound {s["id"]} [{freesound.license_kind(s.get("license"))}] '
                  f'{s["name"]} | {float(s.get("duration") or 0):.2f} s | {freesound.page_url(s)}')
            continue
        hits = freesound.search(spec['query'], spec['seconds'], limit=15)
        if not hits:
            print(f'  ! {name}: no CC0/CC-BY match for "{spec["query"]}" at or under {spec["seconds"]:g} s')
            continue
        print(f'  {name}: top candidates for "{spec["query"]}"')
        for s in sorted(hits, key=lambda x: freesound.score(x, spec['query']), reverse=True)[:3]:
            print(f'      [{freesound.license_kind(s.get("license"))}] {s["name"]} | {float(s.get("duration") or 0):.2f} s | '
                  f'rating {float(s.get("avg_rating") or 0):.1f} | {freesound.page_url(s)}')
    sys.exit(0)

# ---------------------------------------------------------------- resolve the missing clips
credits = {}
if missing:
    for name in missing:
        spec = need[name][0]
        if spec['engine'] == 'audiocraft':
            need[name][1] = generate_clip(name, spec)
        else:
            p, row, hit = freesound.resolve(name, spec['query'], spec['seconds'], spec.get('id'))
            if not p:
                raise SystemExit(f'No CC0/CC-BY Freesound match for "{spec["query"]}" ({name}). '
                                 'Use a simpler query, a longer max duration, or an explicit audiocraft clip.')
            need[name][1] = p
            print(f'  {"cached" if hit else "fetched"} {name}: {row["name"]} [{row["license"]}] by {row["username"]}')
        row = freesound.cached(name, spec['query'], spec['seconds'], spec.get('id'))[1] if spec['engine'] == 'freesound' else None
        if row and row['license'] == 'CC-BY':
            credits[name] = {'clip': name, 'id': row['id'], 'name': row['name'], 'author': row['username'],
                             'license': row['license'], 'url': row['url']}
    log_cost(slug, 'sound', 0, f'{len(missing)} clips (Freesound / AudioCraft)', provider='sound')

# collect credits for cached CC-BY clips too, so the file is accurate on every run
for name, (spec, p) in need.items():
    if spec['engine'] == 'freesound':
        row = freesound.cached(name, spec['query'], spec['seconds'], spec.get('id'))[1]
        if row and row['license'] == 'CC-BY':
            credits[name] = {'clip': name, 'id': row['id'], 'name': row['name'], 'author': row['username'],
                             'license': row['license'], 'url': row['url']}

clips = {}
for n, (spec, p) in need.items():
    x = decode(p)
    if spec['engine'] == 'freesound' and spec.get('seconds'):
        keep = int(spec['seconds'] * SR)
        if len(x) > keep:
            x = x[:keep].copy()
            f = min(len(x), int(0.06 * SR))
            x[-f:] *= np.linspace(1, 0, f)  # a short fade on the trim, so a long recording does not just stop
    clips[n] = x / max(1e-9, np.abs(x).max())  # every clip at the same peak, so the gains mean something


def onset(x, mode):
    a = np.abs(x)
    win = int(0.01 * SR)
    sm = np.convolve(a, np.ones(win) / win, mode='same')
    return int(np.argmax(sm)) if mode == 'peak' else int(np.argmax(sm > 0.2 * sm.max()))


def put(buf, frame, x, gain, align='onset', cut=None):
    i = int(frame / FPS * SR) - onset(x, align)
    if i < 0:
        x, i = x[-i:], 0
    if cut is not None:
        n = max(0, int(cut / FPS * SR) - i)
        x = x[:n].copy()
        f = min(len(x), int(0.08 * SR))
        if f:
            x[-f:] *= np.linspace(1, 0, f)
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[: j - i] * gain


# ---------------------------------------------------------------- effects
sfx = np.zeros(int(DUR * SR))
for ev in S.get('events', []):
    c, name, gain = ev[0], ev[1], ev[2]
    align = ev[3] if len(ev) > 3 else 'onset'
    until = cue(ev[4]) if len(ev) > 4 and ev[4] else None
    put(sfx, cue(c), clips[name], gain, align, until)
for r in S.get('repeats', []):
    base = clips[r['clip']]
    g0, g1 = r.get('gain', [0.3, 0.3])
    p0, p1 = r.get('pitch', [1, 1])
    start = cue(r['at'])
    for i in range(r['n']):
        k = p0 + (p1 - p0) * ((i * 37) % 11) / 10
        shifted = np.interp(np.arange(0, len(base), k), np.arange(len(base)), base)
        put(sfx, start + r.get('every', 2) * i, shifted, g0 + (g1 - g0) * ((i * 53) % 7) / 6)

# ---------------------------------------------------------------- music
music = np.zeros(int(DUR * SR))
M = S.get('music')
if M:
    m = clips[M['clip']]
    m0 = int(cue(M['from']) / FPS * SR) if M.get('from') else 0
    end = int(cue(M['until']) / FPS * SR) if M.get('until') else len(music)
    end = min(end, len(music))
    n = max(0, end - m0)
    if n > 0:
        reps = int(np.ceil(n / len(m)))
        tiled = np.tile(m, reps)[:n].copy()
        f = int(0.12 * SR)
        for k in range(1, reps):
            i = k * len(m)
            if i >= n:
                break
            a, b = max(0, i - f // 2), min(n, i + f // 2)
            tiled[a:b] *= 1 - 0.22 * np.hanning(b - a)  # swallow the seam of each repeat
        music[m0:m0 + n] = tiled
    for seg_look in M.get('reverse_looks', []):
        runs = []
        for s in tl['segments']:
            if s.get('look') == seg_look:
                if runs and runs[-1][1] == s['a']:
                    runs[-1][1] = s['b']
                else:
                    runs.append([s['a'], s['b']])
        for a, b in runs:
            i, j = int(a / FPS * SR), int(b / FPS * SR)
            seg = music[max(0, i - 2 * (j - i)): i][::-2][: j - i]  # what just played, backwards at double speed
            music[i: i + len(seg)] = seg * 0.55
    if M.get('until'):
        end = int(cue(M['until']) / FPS * SR)
        f = int(0.03 * SR)
        music[max(0, end - f): end] *= np.linspace(1, 0, min(f, end))
        music[end:] = 0

# ---------------------------------------------------------------- stems and levels against the voice
pub = pub_dir(slug)
write_wav(pub / 'sfx.wav', sfx, 0.98)
if M:
    write_wav(pub / 'music.wav', music, 0.98)
L = {'sfx_lu': 1.5, 'music_lu': -9.5}
L.update(S.get('levels', {}))
v_lufs, _ = loudness(stem(slug, 'voice'))
s_lufs, _ = loudness(pub / 'sfx.wav')
m_lufs, _ = loudness(pub / 'music.wav') if M else (float('-inf'), 0)
gain_db = {'voice': 0.0, 'sfx': v_lufs + L['sfx_lu'] - s_lufs}
if M:
    gain_db['music'] = v_lufs + L['music_lu'] - m_lufs
top = max(gain_db.values())
vols = {k: round(min(1.0, 0.8 * 10 ** ((g - top) / 20)), 4) for k, g in gain_db.items()}  # the loudest stem at 0.8
audio = tl.get('audio', {})
audio.update({'voice': f'{slug}/{stem(slug, "voice").name}', 'sfx': f'{slug}/sfx.wav', 'voiceVol': vols['voice'], 'sfxVol': vols['sfx']})
if M:
    audio.update({'music': f'{slug}/music.wav', 'musicVol': vols['music']})
tl['audio'] = audio
save_json(ep_dir(slug) / 'timeline.json', tl)
save_json(out_dir(slug) / 'attribution.json', list(credits.values()))
print(f'voice {v_lufs:.1f} LUFS, effects stem {s_lufs:.1f}, music stem {m_lufs:.1f}')
print(f'volumes in the mix: {vols} (effects {L["sfx_lu"]:+.1f} LU and music {L["music_lu"]:+.1f} LU against the voice)')
if credits:
    print('CC-BY sound credits for the publish description:')
    for c in credits.values():
        print(f'  - "{c["name"]}" by {c["author"]} (freesound.org/s/{c["id"]}), CC-BY')
