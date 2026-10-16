"""Renk paleti çıkarma ve büyük renk blokları üretme."""
import cv2
import numpy as np

from .preprocess import resize_max_side

MAX_ACCENTS = 2           # En fazla kaç "küçük ama canlı" renk eklenebilir
ACCENT_MIN_SHARE = 0.004  # Görselin en az %0,4'ünü kaplamalı
ACCENT_MIN_CHROMA = 35    # Yeterince canlı olmalı (gri tonları sayılmaz)
ACCENT_MIN_DISTANCE = 32  # Paletteki mevcut renklerden yeterince farklı olmalı


def _chroma(lab: np.ndarray) -> np.ndarray:
    """OpenCV LAB (8-bit) içinde renk canlılığı: a ve b 128'den ne kadar uzak."""
    return np.hypot(lab[:, 1] - 128.0, lab[:, 2] - 128.0)


def _find_accent(data: np.ndarray, centers: np.ndarray) -> np.ndarray | None:
    """Paletin temsil edemediği küçük ama canlı bir renk varsa onu bulur."""
    dists = np.linalg.norm(data[:, None, :] - centers[None, :, :], axis=2).min(axis=1)
    candidates = data[(dists > ACCENT_MIN_DISTANCE) & (_chroma(data) > ACCENT_MIN_CHROMA)]
    if len(candidates) < ACCENT_MIN_SHARE * len(data):
        return None
    return candidates.mean(axis=0)


def quantize_colors(rgb: np.ndarray, k: int = 6) -> tuple[np.ndarray, list[dict]]:
    """Görseli ana renklere indirger.

    Döndürür:
      blocks  : Görselin renkli "boyama blokları" hali (RGB)
      palette : [{"hex": "#aabbcc", "percent": 31.2, "accent": False}, ...] (büyük alan önce)
    """
    # 1) Küçük kopyada ana renkleri bul (LAB renk uzayı insan gözüne daha yakındır)
    small = resize_max_side(rgb, 160)
    data = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)

    cv2.setRNGSeed(42)  # her çalıştırmada aynı sonuç çıksın
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, _, centers = cv2.kmeans(data, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    centers = np.clip(centers, 0, 255).astype(np.float32)

    # 2) Vurgu renkleri: küçük ama canlı renkler (kuşun sarı boğazı, dudak kırmızısı gibi)
    is_accent = [False] * len(centers)
    for _ in range(MAX_ACCENTS):
        accent = _find_accent(data, centers)
        if accent is None:
            break
        centers = np.vstack([centers, accent.astype(np.float32)])
        is_accent.append(True)

    # 3) Tam boyutlu görselde her pikseli en yakın renge ata
    lab_full = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    labels = np.linalg.norm(lab_full[:, None, :] - centers[None, :, :], axis=2).argmin(axis=1)

    centers_rgb = cv2.cvtColor(
        centers.astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_LAB2RGB
    ).reshape(-1, 3)

    blocks = centers_rgb[labels].reshape(rgb.shape).astype(np.uint8)
    blocks = cv2.medianBlur(blocks, 5)  # küçük lekeleri birleştir

    # 4) Palet bilgisi (alan yüzdesine göre sıralı)
    counts = np.bincount(labels, minlength=len(centers))
    total = counts.sum()
    palette = [
        {
            "hex": "#{:02x}{:02x}{:02x}".format(*centers_rgb[i]),
            "percent": round(float(counts[i] / total * 100), 1),
            "accent": bool(is_accent[i]),
        }
        for i in np.argsort(-counts)
        if counts[i] > 0
    ]
    return blocks, palette