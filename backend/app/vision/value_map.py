"""Değer haritası: görseli birkaç açık-koyu seviyeye indirger (ışık-gölge çalışması için)."""
import cv2
import numpy as np

from .preprocess import to_gray


def value_map(rgb: np.ndarray, levels: int = 5) -> np.ndarray:
    """Görseli `levels` gri seviyeye böler (3 = basit, 5 = detaylı). Çıktı: tek kanallı (gri) görsel."""
    if levels < 2:
        raise ValueError("levels en az 2 olmalı")

    gray = to_gray(rgb)
    gray = cv2.GaussianBlur(gray, (0, 0), 3)  # doku ve gürültüyü yumuşat

    # En koyu ve en açık %2'yi yok sayıp kontrastı aç
    lo, hi = np.percentile(gray, (2, 98))
    if hi - lo < 1:
        hi = lo + 1
    norm = np.clip((gray.astype(np.float32) - lo) / (hi - lo), 0, 1)

    # Çok karanlık / çok parlak görsellerde her şey tek seviyeye yığılmasın:
    # ortanca parlaklığı orta tonlara doğru çek (gamma). Sıra bozulmaz, sadece dağılım dengelenir.
    median = float(np.clip(np.median(norm), 0.03, 0.97))
    gamma = float(np.clip(np.log(0.45) / np.log(median), 0.45, 1.6))
    norm = norm ** gamma

    idx = np.minimum((norm * levels).astype(np.int32), levels - 1)
    out = np.round(idx * (255 / (levels - 1))).astype(np.uint8)

    # Küçük lekeleri birleştir: büyük ışık/gölge bölgeleri kalsın
    k = 2 * max(3, round(max(out.shape) / 90)) + 1  # 1024 px için 23
    return cv2.medianBlur(out, min(k, 31))