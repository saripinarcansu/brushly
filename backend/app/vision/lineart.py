"""Kontur (çizgi) haritası: beyaz zemin üzerinde siyah çizgiler.

İki seviye vardır:
  "main"   : Yalnızca uzun, belirgin çizgiler (ana şekiller). Yapı/kontur adımları için.
  "detail" : Daha ince çizgiler da dahil. Ayrıntı adımları için.
"""
import cv2
import numpy as np

from .preprocess import to_gray

# sigma         : Görüntüyü ne kadar yumuşatacağımız (büyük = daha az ince ayrıntı)
# percentile    : En güçlü kenarların yüzde kaçını "çizgi" sayacağız (büyük = daha az çizgi)
# min_len_ratio : Bundan kısa çizgi parçaları silinir (görselin uzun kenarının oranı)
PRESETS = {
    "main": {"sigma": 2.0, "percentile": 94.0, "min_len_ratio": 0.07},
    "detail": {"sigma": 1.4, "percentile": 89.0, "min_len_ratio": 0.025},
}

# Düz/sade görsellerde sahte çizgi çıkmasın diye en düşük kenar gücü
MIN_EDGE_STRENGTH = 28.0


def edge_map(rgb: np.ndarray, detail: str = "main") -> np.ndarray:
    """İnce (1 piksel) kenar haritası. Kenar = 255, zemin = 0."""
    p = PRESETS[detail]
    gray = to_gray(rgb)

    # Yerel kontrastı aç: gölgedeki ve soluk bölgelerdeki kenarlar da yakalansın
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    blurred = cv2.GaussianBlur(gray, (0, 0), p["sigma"])

    # Eşiği görselin kendi kenar güçlerine göre seç (sabit sayı yerine)
    gx = cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(gx, gy)
    high = max(float(np.percentile(magnitude, p["percentile"])), MIN_EDGE_STRENGTH)
    low = high * 0.4

    edges = cv2.Canny(blurred, low, high, L2gradient=True)

    # Kısa çizgi parçalarını sil (çimen, kürk, gürültü gibi dokular burada elenir)
    min_len = max(10, int(p["min_len_ratio"] * max(edges.shape)))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(edges, connectivity=8)
    keep = stats[:, cv2.CC_STAT_AREA] >= min_len
    keep[0] = False  # 0. bileşen zemin
    return (keep[labels] * 255).astype(np.uint8)


def line_art(rgb: np.ndarray, detail: str = "main") -> np.ndarray:
    """Telefonda görünür kalınlıkta, beyaz zeminde siyah çizgi görseli."""
    edges = edge_map(rgb, detail)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
    return 255 - edges