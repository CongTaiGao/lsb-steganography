from io import BytesIO

import numpy as np
from PIL import Image, ImageOps


SOBEL_THRESHOLD_KEY = "SobelLSBThreshold"


def png_io(img, path=None):
    target = BytesIO() if path is None else path
    Image.fromarray(img).save(target, format="PNG")
    if path is None:
        target.seek(0)
    with Image.open(target) as file:
        return np.array(file.convert("RGB"), dtype=np.uint8)


def load_png(path, max_px=768):
    with Image.open(path) as file:
        file.seek(0)
        rgb = ImageOps.exif_transpose(file).convert("RGBA")
        rgb = Image.alpha_composite(
            Image.new("RGBA", rgb.size, (255, 255, 255, 255)), rgb
        ).convert("RGB")
        if max_px is not None:
            rgb.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        return np.array(rgb, dtype=np.uint8)


def read_png(path):
    with Image.open(path) as file:
        return np.array(file.convert("RGB"), dtype=np.uint8)


def read_png_threshold(path):
    with Image.open(path) as file:
        return file.info.get(SOBEL_THRESHOLD_KEY)
