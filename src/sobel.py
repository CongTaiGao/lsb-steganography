import numpy as np
from scipy.ndimage import sobel as sobel_filter


DEFAULT_THRESHOLD = 64
MIN_THRESHOLD = 16
MAX_THRESHOLD = 256
AUTO_THRESHOLDS = (16, 24, 32, 40, 48, 64, 80, 96, 128, 160, 192, 256)


def parse_threshold(value):
    try:
        threshold = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if MIN_THRESHOLD <= threshold <= MAX_THRESHOLD and threshold.is_integer():
        return int(threshold)
    return None


def gradient(img):
    gray = (img & 252).astype(np.float32) @ np.array(
        [0.299, 0.587, 0.114], dtype=np.float32
    )
    return np.hypot(
        sobel_filter(gray, axis=1, mode="reflect"),
        sobel_filter(gray, axis=0, mode="reflect"),
    )


def edge_map(img, t, *, grad=None):
    grad = gradient(img) if grad is None else grad
    return grad >= t, grad


def plan(img, method, t, *, grad=None):
    ids = np.arange(32, img.size, dtype=np.int64)
    if method == "adaptive":
        edge, grad = edge_map(img, t, grad=grad)
        selected = edge.ravel()[ids // 3]
        groups = [(ids[selected], 2), (ids[~selected], 1)]
    else:
        edge, grad, groups = None, None, [(ids, int(method))]
    bits = sum(len(group) * width for group, width in groups)
    return {
        "groups": groups,
        "bits": bits,
        "bytes": min(bits // 8, 2**32 - 1),
        "edge": edge,
        "grad": grad,
    }
