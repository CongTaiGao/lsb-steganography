import numpy as np

from sobel import plan


def embed(img, text, method, t, p=None):
    p = plan(img, method, t) if p is None else p
    raw = text.encode("utf-8")
    if len(raw) > p["bytes"]:
        return None
    flat = img.copy().reshape(-1)
    flat[:32] = (flat[:32] & 254) | np.unpackbits(
        np.frombuffer(len(raw).to_bytes(4, "big"), dtype=np.uint8)
    )
    bits, offset = np.unpackbits(np.frombuffer(raw, dtype=np.uint8)), 0
    for ids, width in p["groups"]:
        count = min(bits.size - offset, len(ids) * width)
        if count <= 0:
            continue
        values = np.pad(bits[offset:offset + count], (0, (-count) % width)).reshape(
            -1, width
        )
        values = (
            values * (1 << np.arange(width - 1, -1, -1, dtype=np.uint8))
        ).sum(axis=1, dtype=np.uint8)
        selected = ids[:len(values)]
        flat[selected] = (
            flat[selected] & (255 ^ ((1 << width) - 1))
        ) | values
        offset += count
    return flat.reshape(img.shape)


def extract(img, method, t, raw=False):
    p, flat = plan(img, method, t), img.reshape(-1)
    size = int.from_bytes(np.packbits(flat[:32] & 1).tobytes(), "big")
    if size > p["bytes"]:
        return None
    bits, offset = np.empty(size * 8, dtype=np.uint8), 0
    for ids, width in p["groups"]:
        count = min(bits.size - offset, len(ids) * width)
        if count <= 0:
            continue
        values = flat[ids[:(count + width - 1) // width]]
        values = (
            (values[:, None] >> np.arange(width - 1, -1, -1, dtype=np.uint8)) & 1
        ).reshape(-1)
        bits[offset:offset + count], offset = values[:count], offset + count
    data = np.packbits(bits).tobytes()
    return data if raw else data.decode("utf-8", errors="replace")
