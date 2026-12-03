"""Generate one clip locally with AudioCraft. Run with the AudioCraft venv's python, not the system one:

    <skill>/.venv-audiocraft/Scripts/python.exe <skill>/scripts/audiocraft_gen.py \
        --model musicgen-small --prompt "ambient Mars drone, low wind, slow minor pads" --seconds 30 --out clip.wav

MusicGen (music beds): musicgen-small (default), musicgen-medium, musicgen-large, musicgen-melody.
AudioGen (sound effects): audiogen-medium - needs more VRAM than the 4 GB card on this machine; CPU works but is slow.

The AudioCraft model weights are CC-BY-NC 4.0 (non-commercial). sfx.py therefore defaults to Freesound CC0/CC-BY
and only uses this generator for an explicit {"engine": "audiocraft"} clip. Small models only on 4 GB VRAM.
"""
import argparse, pathlib, sys, time


def main():
    ap = argparse.ArgumentParser(description='Generate one clip with AudioCraft (MusicGen or AudioGen).')
    ap.add_argument('--model', default='musicgen-small')
    ap.add_argument('--prompt', required=True)
    ap.add_argument('--seconds', type=float, default=8.0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--device', default=None, help='cuda or cpu; default: cuda when available')
    a = ap.parse_args()

    import torch

    # AudioCraft checkpoints are old-style pickles; torch >= 2.6 requires opting out of weights_only.
    _load = torch.load

    def _compat(*args, **kwargs):
        kwargs.setdefault('weights_only', False)
        return _load(*args, **kwargs)

    torch.load = _compat

    from audiocraft.data.audio import audio_write
    from audiocraft.models import AudioGen, MusicGen

    name = a.model.lower()
    if name.startswith('audiogen'):
        model = AudioGen.get_pretrained(a.model, device=a.device)
    elif name.startswith('musicgen'):
        model = MusicGen.get_pretrained(a.model, device=a.device)
    else:
        raise SystemExit(f'Unknown AudioCraft model "{a.model}": use musicgen-small or audiogen-medium.')

    seconds = max(1.0, min(float(a.seconds), 120.0))
    model.set_generation_params(duration=seconds)
    print(f'AudioCraft {a.model} on {model.device}, {seconds:g} s: {a.prompt}', flush=True)
    t0 = time.time()
    try:
        wav = model.generate([a.prompt], progress=True)
    except RuntimeError as e:
        if 'out of memory' in str(e).lower():
            raise SystemExit('AudioCraft ran out of VRAM: use musicgen-small, a shorter clip, or --device cpu.')
        raise
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    audio_write(str(out.with_suffix('')), wav[0].cpu(), model.sample_rate, strategy='loudness', format='wav')
    print(f'wrote {out} in {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    main()
