"""Set up the optional local AudioCraft generator in its own venv (never touches the system Python).

    python <skill>/scripts/setup_audiocraft.py          # CUDA wheels for this machine (cu126)
    python <skill>/scripts/setup_audiocraft.py --cpu    # CPU-only wheels, much smaller but slow
    python <skill>/scripts/setup_audiocraft.py --check  # only verify an existing install

What it does, in order:
  1. checks free disk (the CUDA torch + runtime deps are about 3.5-4 GB before the model weights);
  2. creates <skill>/.venv-audiocraft;
  3. installs torch / torchaudio / xformers from the PyTorch CUDA wheel index;
  4. installs the AudioCraft repo in third_party/audiocraft with --no-deps (its requirements.txt pins torch 2.1,
     which has no Python 3.12 wheels) and a curated inference-only dependency list;
  5. imports MusicGen/AudioGen as a smoke test and prints the versions.

Model weights download on first use (musicgen-small is about 1.2 GB) into the Hugging Face cache; override with
AUDIOCRAFT_CACHE_DIR. AudioCraft weights are CC-BY-NC 4.0: sfx.py keeps Freesound as the default and only uses
this generator for an explicit {"engine": "audiocraft"} clip.
"""
import argparse, os, shutil, subprocess, sys, venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT / 'third_party' / 'audiocraft'
VENV = ROOT / '.venv-audiocraft'
PY = VENV / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
GIT = 'https://github.com/facebookresearch/audiocraft.git'

# The inference path needs these; training-only deps (demucs, gradio, pesq, pystoi, torchvision, torchtext) are
# skipped because the repo imports them lazily. numpy<2 keeps EnCodec/transformers happy inside this venv only.
DEPS = [
    'setuptools', 'wheel',
    'av', 'einops', 'flashy', 'hydra-core', 'hydra_colorlog', 'julius', 'num2words', 'numpy<2',
    'sentencepiece', 'huggingface_hub', 'tqdm', 'transformers>=4.31,<5', 'librosa', 'soundfile',
    'spacy', 'torchdiffeq', 'omegaconf', 'protobuf',
]
MIN_FREE_GB = 4.5


def run(cmd, **kw):
    print('>', ' '.join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def pip(*args):
    env = dict(os.environ, PIP_NO_CACHE_DIR='1')  # no wheel cache: this machine has little disk to spare
    run([PY, '-m', 'pip', *args], env=env)


def smoke():
    code = ('import torch, torchaudio; '
            'from audiocraft.models import MusicGen, AudioGen; '
            'print("torch", torch.__version__, "cuda", torch.cuda.is_available()); '
            'print("torchaudio", torchaudio.__version__)')
    run([PY, '-c', code])


def main():
    ap = argparse.ArgumentParser(description='Install AudioCraft in a dedicated venv for the shorts skill.')
    ap.add_argument('--cpu', action='store_true', help='install CPU-only torch (small, slow generation)')
    ap.add_argument('--cuda', default='cu126', help='PyTorch CUDA wheel tag (default cu126)')
    ap.add_argument('--check', action='store_true', help='only verify the existing install')
    a = ap.parse_args()

    if a.check:
        if not PY.exists():
            raise SystemExit(f'No AudioCraft venv at {VENV}: run this script without --check first.')
        smoke()
        print('AudioCraft venv OK:', VENV)
        return

    free = shutil.disk_usage(ROOT).free / 1e9
    print(f'free disk: {free:.1f} GB')
    if free < MIN_FREE_GB:
        raise SystemExit(f'Need at least {MIN_FREE_GB} GB free for the CUDA install; {free:.1f} GB is not enough. '
                         'Re-run with --cpu, or free some space first.')

    if not REPO.exists():
        run(['git', 'clone', '--depth', '1', GIT, REPO])
    else:
        print('using existing clone:', REPO)

    if not PY.exists():
        print('creating venv:', VENV)
        venv.EnvBuilder(with_pip=True).create(VENV)

    index = 'https://download.pytorch.org/whl/cpu' if a.cpu else f'https://download.pytorch.org/whl/{a.cuda}'
    pip('install', '--upgrade', 'pip')
    pip('install', 'torch', 'torchaudio', '--index-url', index)
    if not a.cpu:
        pip('install', 'xformers', '--index-url', index)
    pip('install', '-e', str(REPO), '--no-deps')
    pip('install', *DEPS)
    pip('cache', 'purge')

    smoke()
    print()
    print('AudioCraft ready:', VENV)
    print('First generation downloads weights (musicgen-small ~1.2 GB) into the Hugging Face cache.')
    print('Set AUDIOCRAFT_CACHE_DIR to keep them inside this skill instead.')
    print('Freesound stays the default in sfx.py; use {"engine": "audiocraft", ...} only for a deliberate local clip.')


if __name__ == '__main__':
    main()
