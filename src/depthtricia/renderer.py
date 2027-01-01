import time
import numpy as np
from .photo_profiles import eight, write_photo
from .anaglyph import make_anaglyph
from .floating_window import apply_floating_window
from .output_writer import save_anaglyph_jpeg, save_cross_jpeg, save_sbs_jpeg


def write_outputs(left, right, item, config, progress):
    left, right = apply_floating_window(left, right, config.float_left_permille,
                                      config.float_right_permille, config.float_top_permille,
                                      config.float_bottom_permille)
    progress("save_sbs", 0.60)
    photos = config.photos
    if photos.sbs.startswith("jpg"):
        save_sbs_jpeg(eight(left), eight(right), item.sbs_path, int(photos.sbs[3:]))
    else:
        write_photo(item.sbs_path, np.concatenate((left, right), axis=1), photos.sbs)
    if item.cross_path is not None:
        if photos.cross.startswith("jpg"):
            save_cross_jpeg(eight(left), eight(right), item.cross_path, int(photos.cross[3:]))
        else:
            write_photo(item.cross_path, np.concatenate((right, left), axis=1), photos.cross)
    anaglyph_seconds = 0.0
    if item.anaglyph_path is not None and photos.enabled:
        progress("anaglyph", 0.72)
        start = time.perf_counter()
        if not photos.anaglyph.endswith("16"):
            left, right = eight(left), eight(right)
        anaglyph = make_anaglyph(left, right, gray=config.gray_anaglyph)
        anaglyph_seconds = time.perf_counter() - start
        progress("save_anaglyph", 0.90)
        if photos.anaglyph.startswith("jpg"):
            save_anaglyph_jpeg(anaglyph, item.anaglyph_path, int(photos.anaglyph[3:]))
        else:
            write_photo(item.anaglyph_path, anaglyph, photos.anaglyph)
        del anaglyph
    return anaglyph_seconds
