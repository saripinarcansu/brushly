"""Basit CV kontrolü: yapay zekânın verdiği kutunun içinde gerçekten "çizilecek bir şey" var mı?

edge_lift = (kutunun içindeki güçlü kenar oranı) / (tüm görseldeki güçlü kenar oranı)
  ~1 : kutu, görselin ortalaması kadar detay içeriyor
  >1 : kutu detaylı bir yerde (ana nesne için beklenen durum)
  <1 : kutu sade bir bölgede (arka plan olabilir ya da kutu kaymış olabilir)
Şimdilik yalnızca RAPORLANIR. Eşikleri gerçek sayılara bakıp sonra belirleriz.
"""
import cv2
import numpy as np

STRONG_PERCENTILE = 90  # en güçlü %10'luk eğim "kenar" sayılır


def strong_edge_mask(rgb: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (0, 0), 1.5)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(gx, gy)
    return magnitude > np.percentile(magnitude, STRONG_PERCENTILE)


def box_edge_lift(rgb: np.ndarray, boxes: dict[str, list[float]]) -> dict[str, float | None]:
    """boxes: {kimlik: [x0, y0, x1, y1]} (0-1 arası). Hesaplanamayan kutu için None döner."""
    mask = strong_edge_mask(rgb)
    height, width = mask.shape
    overall = float(mask.mean())
    result: dict[str, float | None] = {}
    for key, (x0, y0, x1, y1) in boxes.items():
        region = mask[int(round(y0 * height)): int(round(y1 * height)), int(round(x0 * width)): int(round(x1 * width))]
        if overall == 0 or region.size == 0:
            result[key] = None
        else:
            result[key] = round(float(region.mean()) / overall, 2)
    return result
