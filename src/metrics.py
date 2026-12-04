import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


def capacity_utilization(payload_bytes, capacity_bytes):
    return 100 * payload_bytes / capacity_bytes if capacity_bytes else 0.0


def image_ssim(cover, stego):
    return structural_similarity(
        cover, stego, data_range=255, channel_axis=-1, win_size=7
    )


def image_psnr(cover, stego):
    mse = np.mean((cover.astype(np.float64) - stego.astype(np.float64)) ** 2)
    return np.inf if mse == 0 else peak_signal_noise_ratio(cover, stego, data_range=255)


def score(cover, stego, expected, decoded):
    before = np.unpackbits(np.frombuffer(expected, dtype=np.uint8))
    after = np.unpackbits(np.frombuffer(decoded or b"", dtype=np.uint8))
    common = min(len(before), len(after))
    errors = np.count_nonzero(before[:common] != after[:common]) + abs(
        len(before) - len(after)
    )
    return {
        "PSNR": image_psnr(cover, stego),
        "SSIM": image_ssim(cover, stego),
        "BER": errors / max(len(before), len(after), 1),
    }
