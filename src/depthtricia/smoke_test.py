"""Build verification through the same frozen executable shipped to testers."""
from pathlib import Path
import gc
import socket
import tempfile


def _batch_check(config, folder, source, pixels, baseline):
    """Cancel a real inference queue and reuse only the completed cache entry."""
    from dataclasses import replace
    from .controller import ProcessingController, ProcessingCancelled
    from PIL import Image

    inputs = folder / "batch"
    output = inputs / "results"
    inputs.mkdir()
    first, broken, last = [inputs / name for name in ("scene.jpg", "test.jpg", "view.jpg")]
    first.write_bytes(source.read_bytes())
    broken.write_bytes(b"invalid JPEG")
    with Image.open(source) as image:
        image.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(last, exif=image.getexif())
    originals = {path:path.read_bytes() for path in (first, broken, last)}
    events = []
    def stop():
        return bool(events) and events[-1].stage=="inference_done"

    try:
        ProcessingController(config,events.append,stop).run(inputs,output,recursive=True)
    except ProcessingCancelled:
        assert stop() and events[-1].item_key=="scene"
    else:
        raise AssertionError("Depth queue did not stop after the first depth map")
    assert len(list((output/"_temp").glob("*.npy")))==1
    assert not list(output.rglob("*.jpg")) and not list(output.rglob("*.png"))
    events.clear()
    items = ProcessingController(config,events.append).run(inputs,output,recursive=True)
    assert [item.status for item in items]==["ok","fehler_inferenz","ok"], events
    assert [e.item_key for e in events if e.stage=="inference"]==["test","view"]
    assert [e.item_key for e in events if e.stage=="item_error"]==["test"]
    assert [e.item_key for e in events if e.stage=="rendering_done"]==["scene","view"]
    assert events[-1].stage=="finished" and (events[-1].current,events[-1].total)==(2,3)
    assert not any(e.stage=="item_warning" for e in events)
    assert pixels(items[0])==baseline and len(pixels(items[2]))==4
    assert len(list(output.rglob("*.jpg")))==6 and len(list(output.rglob("*.png")))==2
    assert not list(output.rglob("*.partial.*"))
    assert all(p.read_bytes()==before for p,before in originals.items())

    # Use the same input and output tree to catch accidental DA2 cache reuse.
    events.clear()
    other = replace(config,model_id="da3")
    result, = ProcessingController(other,events.append).run(first,output)
    assert result.status=="ok" and sum(e.stage=="inference_done" for e in events)==1, events
    assert not any(e.stage in ("item_error","item_warning","inference_skipped") for e in events)
    assert result.sbs_path!=items[0].sbs_path and pixels(items[0])==baseline
    maps, sbs, anaglyph, cross = pixels(result)
    assert sbs[2]==cross[2]==(384,128) and anaglyph[2]==(192,128)
    assert all(row[4]=="DepthTricia smoke test" for row in (sbs,anaglyph,cross))
    assert maps[3]!=baseline[0][3] and len(list((output/"_temp").glob("*.npy")))==3
    return dict(cancelled_after=1, resumed=2, unreadable=1, da3_depth_size=maps[2],
                da3_resolution=other.preset.resolution, da3_inference=True, da2_preserved=True)


def run(app_dir: Path) -> dict:
    def offline(*args, **kwargs):
        raise RuntimeError("Unexpected network connection during packaged smoke test")

    original_connect, original_create = socket.socket.connect, socket.create_connection
    socket.socket.connect, socket.create_connection = offline, offline
    try:
        from PIL import Image, ImageDraw
        from .config import ProcessingConfig, DepthPreset
        from .controller import ProcessingController
        from .runtime import prepare_imports
        from .gui_check import check
        gui_report = check(app_dir)
        # Start the GUI before installing the large libraries. Build tests use
        # verified local ZIPs; no online request is permitted in this test.
        from .runtime_install import install_runtime
        install_runtime(app_dir, confirmed=True)
        from .downloads import verify_model
        from .model_catalog import FILES
        verify_model(app_dir / 'models', FILES['depthpro'])
        import torch
        torch.set_num_threads(min(4, torch.get_num_threads()))  # Test host only.
        prepare_imports(app_dir)
        # Config-selected modules must work in the frozen package too.
        from depth_anything_3.cfg import create_object, load_config
        from depth_anything_3.registry import MODEL_REGISTRY
        from depth_pro.depth_pro import create_model_and_transforms  # noqa: F401
        da3 = create_object(load_config(MODEL_REGISTRY["da3mono-large"]))
        da3_parameters = sum(parameter.numel() for parameter in da3.parameters())
        del da3
        gc.collect()
        # Exercise the packaged native-map adapter with a small surrogate.
        # This checks imports/math/output size, not full Depth Pro inference.
        from .depth_backend import _infer_depthpro_native
        class NativeDepthProbe(torch.nn.Module):
            img_size = 64
            def __init__(self):
                super().__init__()
                self.anchor = torch.nn.Parameter(torch.zeros(()))
            def forward(self, image):
                return image[:, :1].abs() + .5, torch.full((image.shape[0], 1), 63.)
        with torch.inference_mode():
            native_depth = _infer_depthpro_native(NativeDepthProbe(), torch.zeros(1, 3, 96, 144))
        if native_depth.shape != (1, 1, 64, 64) or not torch.isfinite(native_depth).all():
            raise RuntimeError('Depth Pro native-map adapter failed')
        del native_depth
        with tempfile.TemporaryDirectory(prefix="depthtricia-smoke-") as folder:
            temporary = Path(folder)
            source = temporary / "scene.jpg"
            image = Image.new("RGB", (192, 128), (70, 110, 170))
            ImageDraw.Draw(image).ellipse((40, 20, 150, 118), fill=(220, 80, 50))
            exif = Image.Exif()
            exif[315] = "DepthTricia smoke test"
            image.save(source, exif=exif)
            config = ProcessingConfig(app_dir, model_id="da2", device="cpu",
                preset=DepthPreset(resolution=392), exiftool_path=app_dir / "tools/exiftool.exe",
                target_height=0, save_depth_map=True, save_cross=True, append_settings_to_filename=True)
            stages = []
            controller = ProcessingController(config, lambda event: stages.append(event.stage))
            from . import renderer as output_renderer
            writer = output_renderer.save_sbs_jpeg
            finished = {}
            def capture_sbs(left, right, path, quality):
                finished['left'], finished['right'] = left.copy(), right.copy()
                return writer(left, right, path, quality)
            output_renderer.save_sbs_jpeg = capture_sbs
            try:
                items = controller.run(source, temporary / "output")
            finally:
                output_renderer.save_sbs_jpeg = writer
            if len(items) != 1 or items[0].status != "ok":
                raise RuntimeError("Packaged CPU conversion failed")
            for path, dimensions in ((items[0].sbs_path, (384, 128)),
                                     (items[0].anaglyph_path, (192, 128)),
                                     (items[0].cross_path, (384, 128))):
                with Image.open(path) as output:
                    if output.size != dimensions or output.getexif().get(315) != exif[315]:
                        raise RuntimeError("Output dimensions or metadata are incorrect")
            import numpy as np
            with Image.open(items[0].sbs_path) as output:
                sbs = np.asarray(output)
            with Image.open(items[0].cross_path) as output:
                cross = np.asarray(output)
            reference = temporary/'expected-cross.jpg'
            Image.fromarray(np.concatenate([finished['right'], finished['left']], axis=1)).save(
                reference, quality=90, subsampling=0)
            with Image.open(reference) as expected, Image.open(items[0].cross_path) as actual:
                np.testing.assert_array_equal(np.asarray(actual), np.asarray(expected))
                assert actual.quantization == expected.quantization
                from PIL import JpegImagePlugin
                assert JpegImagePlugin.get_sampling(actual) == 0
            from .cache import load_depth
            import json
            import numpy as np
            cache_file = next((temporary / 'output/_temp').glob('*.npy'))
            cache_record = cache_file.with_suffix('.json')
            depth = load_depth(cache_file, cache_record, json.loads(cache_record.read_text())['identity'])
            with Image.open(items[0].depth_png_path) as output:
                if output.size != (depth.shape[1], depth.shape[0]):
                    raise RuntimeError('Depth PNG resolution changed')
                if not np.array_equal(np.asarray(output), np.rint(depth * 65535).astype(np.uint16)):
                    raise RuntimeError('Depth PNG values differ from the used depth cache')
            for output_path in (items[0].sbs_path, items[0].anaglyph_path, items[0].cross_path, items[0].depth_png_path):
                if '_DA2Small_r392_d15_w100_o0_' not in output_path.name:
                    raise RuntimeError('Model or depth resolution missing from settings filename')
            def pixels(item):
                result = []
                for output in (item.depth_png_path, item.sbs_path, item.anaglyph_path, item.cross_path):
                    with Image.open(output) as image:
                        result.append((output.name,image.mode,image.size,image.tobytes(),image.getexif().get(315)))
                return result
            original = pixels(items[0])
            assert "inference_skipped" not in stages
            for generated in (items[0].sbs_path, items[0].anaglyph_path, items[0].cross_path, items[0].depth_png_path):
                assert generated.is_relative_to(temporary)
                generated.unlink()
            stages.clear()
            items = controller.run(source, temporary / "output")
            if items[0].status != "ok" or "inference_skipped" not in stages:
                raise RuntimeError("Packaged depth cache reuse failed")
            if not items[0].depth_png_path.is_file():
                raise RuntimeError('Cached depth PNG was not exported')
            if pixels(items[0]) != original:
                raise RuntimeError('Cached rendering changed pixels, dimensions, filenames or author')
            from dataclasses import replace
            from .photo_profiles import Photos, write_photo
            from .image_input import load_render_image
            precision = replace(config, photos=Photos(sbs="png16", cross="tif16", enabled=False))
            rgb = np.arange(128 * 192 * 3, dtype=np.uint16).reshape(128, 192, 3)
            for key, extension in (("tif16", ".tif"), ("png16", ".png")):
                sample = temporary / ("precision" + extension)
                write_photo(sample, rgb, key)
                np.testing.assert_array_equal(load_render_image(sample, precision), rgb)
                sample.unlink()
            target = temporary / "precise"
            precise = ProcessingController(precision, lambda event: None).run(source, target)[0]
            assert precise.status == "ok" and precise.anaglyph_path is None
            assert not (target / "anaglyph").exists()
            assert precise.sbs_path.read_bytes()[24:26] == bytes([16, 2])
            with Image.open(precise.cross_path) as written:
                assert written.tag_v2[258] == (16, 16, 16) and written.getexif().get(315) == exif[315]
            batch_report = _batch_check(config, temporary, source, pixels, original)
        # Real shipped checkpoints, float ramps, landscape and portrait.
        from dataclasses import replace
        from .stereo_backend import StereoSession
        stereo = StereoSession(config, torch.device('cpu'))
        backshift_checks = []
        try:
            with torch.inference_mode():
                for height, width, depth_h, depth_w in ((128, 320, 140, 350), (256, 128, 280, 140)):
                    ramp = torch.linspace(.2, .8, width).reshape(1, 1, 1, width).expand(1, 3, height, width).contiguous()
                    endpoint_separations = []
                    for endpoint in (0., 1.):
                        depth = torch.full((1, 1, depth_h, depth_w), endpoint)
                        stereo.config = config
                        base_left, base_right = stereo._infer_pair(ramp, depth)
                        stereo.config = replace(config, window_back_permille=10)
                        left, right = stereo._infer_pair(ramp, depth)
                        center = (..., slice(height//3, 2*height//3), slice(width//4, 3*width//4))
                        slope = .6 / (width - 1)
                        added = float(((left - right - base_left + base_right)[center] / slope).median())
                        if abs(added - width * .01) > .5:
                            raise RuntimeError(f'Scene setback has wrong direction or amount: {added}')
                        if left[..., -1].min() < .01 or right[..., 0].min() < .01:
                            raise RuntimeError('Scene setback left black output borders')
                        endpoint_separations.append(float(((left - right)[center] / slope).median()))
                        backshift_checks.append(dict(width=width, endpoint=endpoint, added_px=added, expected_added_px=width * .01))
                    if abs(endpoint_separations[0] - endpoint_separations[1] - width * .015) > .5:
                        raise RuntimeError('Scene setback changed the deviation span')
        finally:
            stereo.close()
        return dict(torch=torch.__version__, cuda_runtime=torch.version.cuda,
            inference_device="cpu", gui=True, presets=True, preset_model_device=True, gui_layout=gui_report, da3_configuration=True,
            da3_parameters=da3_parameters, depthpro_import=True, depthpro_weights=True, depthpro_native=True, da2_inference=True,
            stereo_inpainting=True, outputs=True, cross_view=True, depth_png=True, original_size=True,
            model_filename=True, metadata=True, cache=True, cache_pixels_equal=True, offline=True, batch=batch_report,
            window_backshift=True, backshift_checks=backshift_checks)
    finally:
        socket.socket.connect, socket.create_connection = original_connect, original_create

