from __future__ import annotations

from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageOps


SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".avif",
    ".tif",
    ".tiff",
    ".bmp",
    ".heic",
    ".heif",
}

pillow_heif.register_heif_opener()


def _is_inside(path: Path, directory: Path) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def collect_images(
    input_path: Path,
    recursive: bool,
    exclude_directory: Path,
) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Nicht unterstützte Bilddatei: {input_path}"
            )
        return [input_path]

    if not input_path.is_dir():
        raise FileNotFoundError(input_path)

    iterator = (
        input_path.rglob("*")
        if recursive
        else input_path.iterdir()
    )
    images = [
        path
        for path in iterator
        if (
            path.is_file()
            and path.suffix.lower() in SUPPORTED_EXTENSIONS
            and not _is_inside(path, exclude_directory)
        )
    ]
    return sorted(images, key=lambda path: str(path).lower())


def make_item_key(source_path: Path, input_path: Path) -> str:
    if input_path.is_file():
        return source_path.stem

    relative = source_path.relative_to(input_path).with_suffix("")
    return "__".join(relative.parts)


def has_transparency(image: Image.Image) -> bool:
    return "A" in image.getbands() or "transparency" in image.info


def load_work_image(
    path: Path,
    target_height: int,
) -> np.ndarray:
    """
    Lädt das Bild, berücksichtigt die EXIF-Orientierung, setzt Transparenz
    wie iw3 auf Weiß und skaliert nur bei einer Höhe über target_height.

    EXIF-Brennweiten werden hier bewusst nicht gelesen.
    """
    with Image.open(path) as source:
        if source.format in ('AVIF', 'WEBP', 'GIF', 'PNG') and getattr(source, 'n_frames', 1) != 1:
            raise ValueError('Ein Einzelbild wählen. / Select a still image.')
        if source.mode.startswith('I;16'):
            source = source.convert('I').point(lambda value: value * (1.0 / 257) + 0.5).convert('L')
        image = ImageOps.exif_transpose(source)
        if has_transparency(image):
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, (255, 255, 255))
            background.paste(image, image.getchannel("A"))
            image = background
        else:
            image = image.convert("RGB")
        width, height = image.size

        if target_height > 0 and height > target_height:
            scale = target_height / height
            new_width = max(1, round(width * scale))
            image = image.resize(
                (new_width, target_height),
                Image.Resampling.LANCZOS,
            )

        return np.asarray(image).copy()



def load_render_image(path, config):
    """Retain source samples for the color warp, independent of model input."""
    if not config.photos.precision(config.save_cross) or path.suffix.lower() not in {'.png', '.tif', '.tiff'}:
        return load_work_image(path, config.target_height)
    import cv2
    from PIL import ImageCms
    import io
    with Image.open(path) as source:
        if source.format in ('AVIF', 'WEBP', 'GIF', 'PNG') and getattr(source, 'n_frames', 1) != 1:
            raise ValueError('Ein Einzelbild wählen. / Select a still image.')
        orientation = source.getexif().get(274, 1)
        profile = source.info.get('icc_profile')
        if profile and 'srgb' not in ImageCms.getProfileDescription(
                ImageCms.ImageCmsProfile(io.BytesIO(profile))).lower():
            raise ValueError('16 Bit: sRGB erforderlich / sRGB required')
        transparency = 'transparency' in source.info
    pixels = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if pixels is None or pixels.dtype not in (np.uint8, np.uint16):
        raise ValueError('8/16 Bit RGB')
    if pixels.dtype == np.uint8:
        return load_work_image(path, config.target_height)
    if pixels.ndim == 2:
        pixels = np.repeat(pixels[:, :, None], 3, axis=2)
    if pixels.shape[2] not in (3, 4) or (transparency and pixels.shape[2] != 4):
        raise ValueError('16 Bit RGB/RGBA')
    rgb = pixels[:, :, 2::-1]
    if pixels.shape[2] == 4:
        alpha = pixels[:, :, 3:].astype(np.float32) / 65535
        rgb = np.rint(rgb * alpha + 65535 * (1 - alpha)).astype(np.uint16)
    # OpenCV's TIFF decoder applies TIFF orientation when reading scanlines.
    if path.suffix.lower() == '.png':
        transforms = {2: np.fliplr, 3: lambda a: np.rot90(a, 2), 4: np.flipud,
                      5: lambda a: a.swapaxes(0, 1), 6: lambda a: np.rot90(a, -1),
                      7: lambda a: a[::-1, ::-1].swapaxes(0, 1), 8: np.rot90}
        if orientation in transforms:
            rgb = transforms[orientation](rgb)
    h, w = rgb.shape[:2]
    target = config.target_height
    if 0 < target < h:
        rgb = cv2.resize(rgb, (max(1, round(w * (target / h))), target), interpolation=cv2.INTER_LANCZOS4)
    return np.ascontiguousarray(rgb)
