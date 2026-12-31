from dataclasses import replace
import hashlib
import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from depthtricia.cache import cache_identity, cache_paths, load_depth, save_depth
from depthtricia.config import ProcessingConfig, DepthPreset
from depthtricia.downloads import DownloadCancelled, download_models
from depthtricia.model_catalog import ModelFile
from depthtricia.stereo_geometry import iw3_parameters, normalize_disparity


def test_depth_extrema_and_flat_scene():
    assert np.array_equal(normalize_disparity(np.array([[2, 4], [3, 2]])), [[0, 1], [.5, 0]])
    assert not normalize_disparity(np.ones((3, 4))).any()
    with pytest.raises(ValueError):
        normalize_disparity(np.array([[float("nan")]]))


def test_width_based_deviation_for_portrait_and_landscape():
    assert iw3_parameters(1920, (1218, 1820), 15, 100) == (1.5, 1)
    assert iw3_parameters(1080, (1820, 1218), 15, 50) == (1.5 * 1218 / 1820, .5)


def test_cache_reuses_depth_for_stereo_changes_but_not_depth_changes(tmp_path):
    source, checkpoint = tmp_path / "source.jpg", tmp_path / "model.pth"
    source.write_bytes(b"source")
    checkpoint.write_bytes(b"model")
    cfg = ProcessingConfig(tmp_path)
    identity = cache_identity(source, cfg, checkpoint)
    assert identity == cache_identity(source, replace(cfg, deviation_permille=20), checkpoint)
    assert identity == cache_identity(source, replace(cfg, save_depth_map=True, append_settings_to_filename=True), checkpoint)
    assert identity != cache_identity(source, replace(cfg, target_height=0), checkpoint)
    assert identity != cache_identity(source, replace(cfg, preset=DepthPreset(resolution=2048)), checkpoint)
    paths = cache_paths(tmp_path, "image", identity)
    data = np.array([[0, .5, 1]], dtype=np.float32)
    save_depth(*paths, data, identity)
    assert np.array_equal(load_depth(*paths, identity), data)
    paths[0].write_bytes(b"damaged")
    assert load_depth(*paths, identity) is None


def test_depthpro_native_pipeline_invalidates_only_old_depthpro_maps(tmp_path):
    source, checkpoint = tmp_path / "source.jpg", tmp_path / "model.pth"
    source.write_bytes(b"source")
    checkpoint.write_bytes(b"model")
    for model_id in ("da2", "da3", "depthpro"):
        config = ProcessingConfig(tmp_path, model_id=model_id)
        current = cache_identity(source, config, checkpoint)
        previous = {**current, "pipeline": "iw3-normalized-disparity-v1"}
        paths = cache_paths(tmp_path, model_id, previous)
        save_depth(*paths, np.array([[0, .5, 1]], dtype=np.float32), previous)
        if model_id == "depthpro":
            assert load_depth(*paths, current) is None
            assert cache_paths(tmp_path, model_id, current) != paths
        else:
            assert load_depth(*paths, current) is not None


@pytest.mark.parametrize('model_id', ['da2', 'da3', 'depthpro'])
def test_white_alpha_compositing_rebuilds_only_affected_input_caches(tmp_path, model_id):
    checkpoint = tmp_path / 'model.pth'
    checkpoint.write_bytes(b'model')
    config = ProcessingConfig(tmp_path, model_id=model_id)
    for mode in ('RGB', 'RGBA'):
        source = tmp_path / (mode + '.png')
        Image.new(mode, (3, 2), (20, 40, 60) if mode == 'RGB' else (20, 40, 60, 0)).save(source)
        current = cache_identity(source, config, checkpoint)
        previous = {key: value for key, value in current.items() if key != 'input'}
        paths = cache_paths(tmp_path, mode, previous)
        depth = np.array([[0, .5, 1]], dtype=np.float32)
        save_depth(*paths, depth, previous)
        if mode == 'RGBA':
            assert load_depth(*paths, current) is None
            assert cache_paths(tmp_path, mode, current) != paths
        else:
            assert np.array_equal(load_depth(*paths, current), depth)
            assert cache_paths(tmp_path, mode, current) == paths


def test_quick_uses_automatic_da2_and_preserves_saved_custom_profiles():
    from dataclasses import asdict
    from depthtricia.config import BUILTIN_PRESETS, InferencePreset
    from depthtricia.presets import restore_presets
    quick = BUILTIN_PRESETS["quick"]
    assert quick == InferencePreset(model_id="da2", device="auto", resolution=0)
    assert BUILTIN_PRESETS["standard"] == InferencePreset(resolution=1218)
    assert BUILTIN_PRESETS["balanced"] == InferencePreset(model_id="da3", device="auto", resolution=0)
    saved = {"My DA3": asdict(InferencePreset(resolution=0))}
    own, active, builtin, selected = restore_presets({
        "preset_schema": 1, "builtin_preset": "quick", "depth_presets": saved})
    assert selected == quick and builtin == "quick" and active == "" and own == saved
    _, active, builtin, selected = restore_presets({
        "preset_schema": 1, "active_preset": "My DA3", "depth_presets": saved})
    assert selected.model_id == "da3" and selected.resolution == 0
    assert active == "My DA3" and builtin is None


def spec(data=b"weights"):
    return ModelFile("test.pth", "https://example.invalid/model", len(data), hashlib.sha256(data).hexdigest(), "MIT")


def test_download_requires_consent_before_any_io(tmp_path, monkeypatch):
    monkeypatch.setattr("depthtricia.downloads.urlopen", lambda *a, **kw: pytest.fail("Network access without consent"))
    target = tmp_path / "models"
    with pytest.raises(PermissionError):
        download_models(target, (spec(),), confirmed=False)
    assert not target.exists()


def test_download_checks_hash_before_replacing_existing_model(tmp_path, monkeypatch):
    target = tmp_path / "test.pth"
    target.write_bytes(b"old")
    monkeypatch.setattr("depthtricia.downloads.urlopen", lambda *a, **kw: io.BytesIO(b"damaged"))
    with pytest.raises(ValueError):
        download_models(tmp_path, (spec(),), confirmed=True)
    assert target.read_bytes() == b"old"
    assert not (tmp_path / "test.pth.partial").exists()
    monkeypatch.setattr("depthtricia.downloads.urlopen", lambda *a, **kw: io.BytesIO(b"weights"))
    download_models(tmp_path, (spec(),), confirmed=True)
    assert target.read_bytes() == b"weights"


def test_download_cancel_keeps_existing_model(tmp_path, monkeypatch):
    (tmp_path / "test.pth").write_bytes(b"old")
    monkeypatch.setattr("depthtricia.downloads.urlopen", lambda *a, **kw: pytest.fail("Cancelled download started"))
    with pytest.raises(DownloadCancelled):
        download_models(tmp_path, (spec(),), confirmed=True, cancelled=lambda: True)
    assert (tmp_path / "test.pth").read_bytes() == b"old"


@pytest.mark.parametrize('available', [False, True])
def test_automatic_device_and_explicit_cpu(monkeypatch, available):
    import sys
    from types import SimpleNamespace
    from depthtricia.runtime import select_device
    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(
        cuda=SimpleNamespace(is_available=lambda: available), device=lambda name: name))
    assert select_device('auto') == ('cuda' if available else 'cpu')
    assert select_device('cpu') == 'cpu'
    if available:
        assert select_device('cuda') == 'cuda'
    else:
        with pytest.raises(RuntimeError, match='NVIDIA/CUDA'):
            select_device('cuda')


def test_complete_preset_migration_preserves_own_names_and_old_cpu_choice():
    from depthtricia.config import BUILTIN_PRESETS
    from depthtricia.presets import restore_presets, preset_choices
    from depthtricia.i18n import Translator
    own, active, builtin, profile = restore_presets({
        'model_id': 'da2', 'device': 'cpu', 'builtin_preset': 'fine',
        'depth_presets': {'Standard': {'resolution': 1218, 'edge_x': 2, 'edge_y': 1}}})
    assert profile.model_id == 'da2' and profile.device == 'cpu'
    assert profile.resolution == 2048 and active in own and builtin is None
    assert own['Standard']['model_id'] == 'da2' and own['Standard']['device'] == 'cpu'
    choices = preset_choices(Translator().tr, own)
    assert choices['Standard'] == ('builtin', 'standard')
    assert ('own', 'Standard') in choices.values()
    own2, active2, builtin2, profile2 = restore_presets({
        'preset_schema': 1, 'model_id': 'da2', 'device': 'cpu', 'builtin_preset': 'standard',
        'depth_presets': own})
    assert profile2 == BUILTIN_PRESETS['standard']
    assert active2 == '' and builtin2 == 'standard' and own2 == own


def test_temporary_cleanup_is_confined_to_temp(tmp_path):
    from depthtricia.path_logic import clear_temporary_files

    keep = tmp_path / "keep.txt"
    keep.write_bytes(b"original")
    with pytest.raises(ValueError):
        clear_temporary_files(tmp_path)
    scratch = tmp_path / "_temp"
    scratch.mkdir()
    (scratch / "depth.npy").write_bytes(b"cached")
    clear_temporary_files(scratch)
    assert not scratch.exists()
    clear_temporary_files(scratch)
    assert keep.read_bytes() == b"original"


def test_temporary_link_does_not_clean_target(tmp_path):
    from depthtricia.path_logic import clear_temporary_files

    folder = tmp_path / "original"
    folder.mkdir()
    keep = folder / "keep.txt"
    keep.write_bytes(b"original")
    scratch = tmp_path / "_temp"
    try:
        scratch.symlink_to(folder, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"Cannot create a directory link: {exc}")
    clear_temporary_files(scratch)
    assert not scratch.is_symlink()
    assert keep.read_bytes() == b"original"
