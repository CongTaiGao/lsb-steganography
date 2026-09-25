import numpy as np
from scipy.ndimage import sobel as sobel_filter


def edge_map(img, t):
    gray = (img & 252).astype(np.float32) @ np.array(
        [0.299, 0.587, 0.114], dtype=np.float32
    )
    grad = np.hypot(
        sobel_filter(gray, axis=1, mode="reflect"),
        sobel_filter(gray, axis=0, mode="reflect"),
    )
    return grad >= t, grad


def plan(img, method, t):
    ids = np.arange(32, img.size, dtype=np.int64)
    if method == "adaptive":
        edge, grad = edge_map(img, t)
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
