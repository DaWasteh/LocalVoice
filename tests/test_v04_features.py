"""Regression tests for LocalVoice v0.4.0:
- Lazy PortAudio/sounddevice import (fixes Linux CI & headless startup without PulseAudio)
- Extended curated Whisper catalog (Q8_0 variants)
- Automatic discovery of custom local .bin/.gguf models in models/
- Safe path handling and Settings UI refresh/download behavior for custom local models
"""
from __future__ import annotations

import builtins
import os
import subprocess
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PySide6.QtWidgets import QApplication

from localvoice.config import Settings
from localvoice.models import (
    MODELS,
    VAD_FILE,
    discover_models,
    is_known_model,
    model_display_name,
    model_path,
)
from localvoice.settings_ui import SettingsDialog
from localvoice.ui import Window


@pytest.fixture(scope='module')
def app():
    instance = QApplication.instance() or QApplication([])
    instance.setQuitOnLastWindowClosed(False)
    return instance


def test_audio_module_imports_without_portaudio():
    """Importing localvoice.audio must not initialize PortAudio at import time."""
    code = (
        "import builtins, sys\n"
        "real_import = builtins.__import__\n"
        "def guard(name, *a, **k):\n"
        "    if name == 'sounddevice':\n"
        "        raise RuntimeError('PortAudio unavailable')\n"
        "    return real_import(name, *a, **k)\n"
        "builtins.__import__ = guard\n"
        "import localvoice.audio\n"
        "assert localvoice.audio.SAMPLE_RATE == 16000\n"
    )
    proc = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr


def test_curated_q8_models_present():
    assert 'large-v3-turbo-q8_0' in MODELS
    assert 'medium-q8_0' in MODELS
    assert 'small-q8_0' in MODELS


def test_discover_local_custom_models_and_ignore_vad_and_partials(tmp_path):
    models_dir = tmp_path / 'models'
    models_dir.mkdir()
    (models_dir / 'ggml-large-v3-turbo.bin').write_bytes(b'x' * 1024)
    (models_dir / 'ggml-silero-v6.2.0.bin').write_bytes(b'vad')
    (models_dir / 'whisper-german-custom.bin').write_bytes(b'm' * 2_500_000)
    (models_dir / 'whisper-bavarian.gguf').write_bytes(b'g' * 1_500_000)
    (models_dir / 'incomplete.bin.part').write_bytes(b'partial')
    (models_dir / 'notes.txt').write_text('ignore', encoding='utf-8')

    items = discover_models(tmp_path)
    keys = [item['key'] for item in items]
    assert 'large-v3-turbo' in keys
    assert 'local:whisper-german-custom.bin' in keys
    assert 'local:whisper-bavarian.gguf' in keys
    assert not any('silero' in k.lower() for k in keys)
    assert not any('part' in k.lower() for k in keys)
    assert not any('notes' in k.lower() for k in keys)

    custom_path = model_path(tmp_path, 'local:whisper-german-custom.bin')
    assert custom_path == (models_dir / 'whisper-german-custom.bin').resolve()
    assert is_known_model(tmp_path, 'local:whisper-german-custom.bin')
    assert model_display_name(tmp_path, 'local:whisper-german-custom.bin') == 'whisper-german-custom'


@pytest.mark.parametrize(
    'bad_key',
    [
        'local:../escape.bin',
        'local:sub/model.bin',
        'local:sub\\model.bin',
        'local:ggml-silero-v6.2.0.bin',
        'local:not-a-model.txt',
        'local:',
    ],
)
def test_local_model_path_rejects_traversal_and_invalid_names(tmp_path, bad_key):
    with pytest.raises(ValueError):
        model_path(tmp_path, bad_key)
    assert not is_known_model(tmp_path, bad_key)


def test_window_preserves_custom_local_model_and_shows_gpu_name(app, tmp_path, monkeypatch):
    models_dir = tmp_path / 'models'
    models_dir.mkdir()
    (models_dir / 'custom-german.bin').write_bytes(b'x' * 2048)
    Settings(model='local:custom-german.bin', device='vulkan:1').save(tmp_path)

    monkeypatch.setattr('localvoice.ui.Hotkey.register', lambda *a: None)
    monkeypatch.setattr('localvoice.ui.gpu_devices', lambda: [('vulkan:1', 'AMD Radeon AI PRO R9700 · Vulkan 1')])
    w = Window(tmp_path)
    try:
        assert w.settings.model == 'local:custom-german.bin'
        assert 'custom-german' in w.model_label.text()
        assert 'AMD Radeon AI PRO R9700' in w.model_label.text()
    finally:
        w.busy = False
        w.quit()
        w.deleteLater()
        app.processEvents()


def test_settings_dialog_displays_custom_local_model_and_downloads_vad_only(app, tmp_path, monkeypatch):
    models_dir = tmp_path / 'models'
    models_dir.mkdir()
    (models_dir / 'my-whisper-de.bin').write_bytes(b'x' * 2_000_000)

    monkeypatch.setattr('localvoice.ui.Hotkey.register', lambda *a: None)
    monkeypatch.setattr('localvoice.settings_ui.microphones', lambda: [])
    monkeypatch.setattr('localvoice.settings_ui.gpu_devices', lambda: [])

    downloaded = []
    monkeypatch.setattr(
        'localvoice.settings_ui.download',
        lambda root, filename, progress, cancel: downloaded.append(filename),
    )

    w = Window(tmp_path)
    try:
        dialog = SettingsDialog(Settings(model='local:my-whisper-de.bin'), tmp_path, w)
        try:
            assert dialog.model.currentData() == 'local:my-whisper-de.bin'
            assert 'VAD' in dialog.download_button.text()
            dialog.start_download()
            import time
            from PySide6.QtTest import QTest
            deadline = time.monotonic() + 3
            while dialog.downloading and time.monotonic() < deadline:
                QTest.qWait(20)
            assert downloaded == [VAD_FILE]
        finally:
            dialog.deleteLater()
    finally:
        w.busy = False
        w.quit()
        w.deleteLater()
        app.processEvents()
