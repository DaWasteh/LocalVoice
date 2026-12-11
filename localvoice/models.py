"""Explicit, checksum-verified downloads. Inference never accesses the Internet."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import threading
import requests

REPO = 'ggerganov/whisper.cpp'
MODELS = {
    'tiny': ('Tiny · ~75 MB · am schnellsten', 'ggml-tiny.bin'),
    'base': ('Base · ~142 MB', 'ggml-base.bin'),
    'small': ('Small · ~466 MB', 'ggml-small.bin'),
    'small-q8_0': ('Small Q8 · ~265 MB', 'ggml-small-q8_0.bin'),
    'medium': ('Medium · ~1,5 GB', 'ggml-medium.bin'),
    'medium-q8_0': ('Medium Q8 · ~823 MB', 'ggml-medium-q8_0.bin'),
    'large-v3': ('Large v3 · ~3,1 GB · höchste Qualität', 'ggml-large-v3.bin'),
    'large-v3-turbo': ('Large v3 Turbo · ~1,6 GB · schneller', 'ggml-large-v3-turbo.bin'),
    'large-v3-turbo-q8_0': ('Large v3 Turbo Q8 · ~874 MB · kompakt', 'ggml-large-v3-turbo-q8_0.bin'),
    'large-v3-q5_0': ('Large v3 Q5 · ~1,1 GB · weniger Speicher', 'ggml-large-v3-q5_0.bin'),
    'large-v3-turbo-q5_0': ('Large v3 Turbo Q5 · ~574 MB', 'ggml-large-v3-turbo-q5_0.bin'),
}
VAD_FILE = 'ggml-silero-v6.2.0.bin'
LOCAL_PREFIX = 'local:'
_MODEL_EXTS = ('.bin', '.gguf')


def _is_vad_filename(name: str) -> bool:
    low = name.lower()
    return low == VAD_FILE.lower() or low.startswith('ggml-silero-') or 'silero' in low


def _is_safe_model_filename(filename: str) -> bool:
    if not filename or Path(filename).name != filename or '/' in filename or '\\' in filename or '..' in filename:
        return False
    low = filename.lower()
    return low.endswith(_MODEL_EXTS) and not _is_vad_filename(filename)


def _format_size(size_bytes: int) -> str:
    if size_bytes >= 1_000_000_000:
        return f'{size_bytes / 1e9:.1f} GB'.replace('.', ',')
    return f'{max(1, round(size_bytes / 1e6))} MB'


def discover_models(root: Path) -> list[dict]:
    """Return curated Whisper models plus any additional local .bin/.gguf models in models/."""
    folder = root / 'models'
    known_files = {fname.lower() for _, fname in MODELS.values()}
    items = []
    for key, (label, filename) in MODELS.items():
        items.append({
            'key': key,
            'label': label,
            'filename': filename,
            'exists': (folder / filename).is_file(),
            'downloadable': True,
        })
    if folder.is_dir():
        for path in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
            if not path.is_file():
                continue
            name = path.name
            if name.lower() in known_files or not _is_safe_model_filename(name):
                continue
            stem = path.stem
            items.append({
                'key': LOCAL_PREFIX + name,
                'label': f'{stem} · {_format_size(path.stat().st_size)} · lokal',
                'filename': name,
                'exists': True,
                'downloadable': False,
            })
    return items


def model_display_name(root: Path, model: str) -> str:
    if model in MODELS:
        return f'Whisper {model}'
    if model.startswith(LOCAL_PREFIX):
        fname = model[len(LOCAL_PREFIX):]
        if _is_safe_model_filename(fname):
            return Path(fname).stem
    return f'Whisper {model}'


def is_known_model(root: Path, model: str) -> bool:
    if model in MODELS:
        return True
    if model.startswith(LOCAL_PREFIX):
        fname = model[len(LOCAL_PREFIX):]
        return _is_safe_model_filename(fname) and (root / 'models' / fname).is_file()
    return False


def model_path(root: Path, model: str) -> Path:
    if model in MODELS:
        return root / 'models' / MODELS[model][1]
    if model.startswith(LOCAL_PREFIX):
        fname = model[len(LOCAL_PREFIX):]
        if not _is_safe_model_filename(fname):
            raise ValueError('Ungültiger lokaler Modellname')
        candidate = (root / 'models' / fname).resolve()
        models_root = (root / 'models').resolve()
        if candidate.parent != models_root:
            raise ValueError('Ungültiger Modellpfad')
        return candidate
    raise ValueError('Unbekannte Whisper-Variante')


def download(root: Path, filename: str, progress, cancel: threading.Event):
    if filename not in [v[1] for v in MODELS.values()] + [VAD_FILE]:
        raise ValueError('Unbekannte Modelldatei')
    folder = root / 'models'
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / filename
    if dest.is_file():
        progress(f'{filename}: bereits vorhanden', 100)
        return
    repo = 'ggml-org/whisper-vad' if filename == VAD_FILE else REPO
    with requests.Session() as session:
        r = session.get(f'https://huggingface.co/api/models/{repo}/revision/main', params={'blobs': 'true'}, timeout=30)
        r.raise_for_status()
        meta = r.json()
        entry = next((x for x in meta.get('siblings', []) if x.get('rfilename') == filename), None)
        if entry is None:
            raise FileNotFoundError(f'{filename} ist im Repository {repo} nicht (mehr) vorhanden')
        expected = entry.get('lfs', {}).get('sha256')
        size = entry.get('size') or entry.get('lfs', {}).get('size')
        if not expected or not size:
            raise ValueError('Keine SHA-256-Metadaten verfügbar; Download abgebrochen')
        revision = meta['sha']
        part = dest.with_name(dest.name + '.part')
        try:
            digest, received = hashlib.sha256(), 0
            with session.get(f'https://huggingface.co/{repo}/resolve/{revision}/{filename}', stream=True, timeout=(15, 60)) as response:
                response.raise_for_status()
                with part.open('wb') as out:
                    for block in response.iter_content(1024 * 1024):
                        if cancel.is_set():
                            raise InterruptedError('Download abgebrochen')
                        out.write(block)
                        digest.update(block)
                        received += len(block)
                        progress(f'{filename}: {received / 1e6:.0f} / {size / 1e6:.0f} MB', int(received * 100 / size))
            if received != size or digest.hexdigest() != expected:
                raise ValueError('Prüfsumme oder Dateigröße stimmt nicht')
            part.replace(dest)
            dest.with_name(dest.name + '.integrity.json').write_text(json.dumps({'repo': repo, 'revision': revision,
                'filename': filename, 'sha256': expected, 'bytes': received}, indent=2), encoding='utf-8')
        finally:
            part.unlink(missing_ok=True)
