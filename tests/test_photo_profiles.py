"""Round-trip checks independent of model and graphics hardware."""
import tempfile
import unittest
from pathlib import Path
from depthtricia.photo_profiles import Photos, PROFILES, write_photo


class TestOutputs(unittest.TestCase):
    def test_selection(self):
        defaults = Photos()
        self.assertEqual((defaults.sbs, defaults.anaglyph, defaults.cross), ('jpg95', 'jpg90', 'jpg90'))
        self.assertEqual(Photos.load({'sbs_suffix': '../outside'}), defaults)
        self.assertEqual(Photos.load({'sbs': 'bad'}), defaults)
        options = Photos(enabled=False, sbs='png16', sbs_suffix='-lr', cross='lossless')
        self.assertEqual(Photos.load(options.dump()), options)
        self.assertEqual(options.paths(Path('out'), 'img', True),
                         (Path('out/sbs/img-lr.png'), None, Path('out/cross/img_cross.webp')))

    def test_encoders(self):
        import numpy as np
        from PIL import Image, JpegImagePlugin
        from depthtricia.anaglyph import make_anaglyph
        ramp = np.repeat((np.arange(4096, dtype=np.uint16) * 16).reshape(64, 64, 1), 3, axis=2)
        for gray in [True, False]:
            result = make_anaglyph(ramp, ramp, gray=gray)
            self.assertEqual(result.dtype, np.uint16)
            self.assertGreater(len(np.unique(result)), 256)
        with tempfile.TemporaryDirectory() as folder:
            for key, (_, ext) in PROFILES.items():
                target = Path(folder) / (key + ext)
                write_photo(target, ramp, key)
                with Image.open(target) as img:
                    img.load()
                    self.assertEqual(img.size, (64, 64))
                    if key.startswith('jpg'):
                        self.assertEqual(JpegImagePlugin.get_sampling(img), 0)
                    if key == 'tif16':
                        self.assertEqual(img.tag_v2[258], (16, 16, 16))
                    if key == 'png16':
                        self.assertEqual(target.read_bytes()[24:26], bytes([16, 2]))

    def test_jpeg_quality_and_chroma(self):
        import io
        import numpy as np
        from PIL import Image, JpegImagePlugin
        from depthtricia.output_writer import save_sbs_jpeg, save_cross_jpeg, save_anaglyph_jpeg

        pixels = np.arange(32 * 64 * 3, dtype=np.uint8).reshape(32, 64, 3)
        flipped = pixels[:, ::-1].copy()
        with tempfile.TemporaryDirectory() as folder:
            for quality in (90, 95):
                key = 'jpg' + str(quality)
                chosen = Photos(sbs=key, cross=key, anaglyph=key)
                profile = Photos.load(chosen.dump())
                self.assertEqual(chosen, profile)
                sbs, ana, cross = profile.paths(Path(folder), key, True)
                save_sbs_jpeg(pixels, flipped, sbs, int(profile.sbs[3:]))
                save_cross_jpeg(pixels, flipped, cross, int(profile.cross[3:]))
                save_anaglyph_jpeg(pixels, ana, int(profile.anaglyph[3:]))
                baseline = io.BytesIO()
                Image.fromarray(pixels).save(baseline, 'JPEG', quality=quality, subsampling=0)
                with Image.open(baseline) as expected:
                    for path in (sbs, ana, cross):
                        with Image.open(path) as output:
                            self.assertEqual(output.quantization, expected.quantization)
                            self.assertEqual(JpegImagePlugin.get_sampling(output), 0)

    def test_selected_profiles_in_the_real_export(self):
        from types import SimpleNamespace
        import numpy as np
        from PIL import Image, JpegImagePlugin
        from depthtricia.renderer import write_outputs
        from depthtricia.config import ProcessingConfig
        from depthtricia.photo_profiles import ANA
        left = np.arange(64 * 64 * 3, dtype=np.uint16).reshape(64, 64, 3)
        right = left[:, ::-1].copy()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for i, key in enumerate(PROFILES):
                photos = Photos(sbs=key, cross=key, anaglyph=ANA[i % len(ANA)])
                cfg = ProcessingConfig(root, photos=Photos.load(photos.dump()), save_cross=True)
                paths = cfg.photos.paths(root, str(i), True)
                item = SimpleNamespace(sbs_path=paths[0], anaglyph_path=paths[1], cross_path=paths[2])
                write_outputs(left, right, item, cfg, lambda *_: None)
                for pos, (path, profile) in enumerate(zip(paths, [key, photos.anaglyph, key])):
                    with Image.open(path) as result:
                        result.load()
                        self.assertEqual(result.size, (64 if pos == 1 else 128, 64))
                        if profile.startswith('jpg'):
                            self.assertEqual(JpegImagePlugin.get_sampling(result), 0)
                            self.assertEqual(result.quantization[0][0], 3 if profile == 'jpg90' else 2)
                        elif profile == 'tif16':
                            self.assertEqual(result.tag_v2[258], (16, 16, 16))
                        elif profile == 'png16':
                            self.assertEqual(path.read_bytes()[24:26], bytes([16, 2]))
