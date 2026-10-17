"""Karmaşıklık puanı: bir görselin çizilmesinin ne kadar zor/uzun olacağını 0-100 arası tahmin eder.

Dört ölçüm kullanılır (hepsi bilgisayarın ölçebildiği şeylerdir, tahmin değil):
  edge_density   : Çizgi (kenar) piksellerinin görsele oranı
  contour_count  : Ayrı çizgi parçası sayısı (her megapiksel için)
  value_regions  : Değer haritasındaki ayrı açık-koyu bölge sayısı (her megapiksel için)
  color_entropy  : Renk çeşitliliği (bit)

Her ölçüm (lo, hi) aralığına göre 0-1'e çevrilir. Bu aralıklar ilk tahminlerdir;
40 görsellik test setinde kontrol edilip güncellenecek (Phase 0.5 / Adım 3b).
"""
import cv2
import numpy as np

from .lineart import edge_map
from .preprocess import resize_max_side
from .value_map import value_map

# ölçüm adı: (en düşük beklenen, en yüksek beklenen, ağırlık)
CALIBRATION = {
    "edge_density": (0.005, 0.105, 0.30),
    "contour_count": (50.0, 1300.0, 0.15),
    "value_regions": (10.0, 115.0, 0.30),
    "color_entropy": (1.5, 4.8, 0.25),
}

LABELS = [(25, "simple"), (50, "medium"), (75, "complex"), (101, "very_complex")]


def _count_components(binary: np.ndarray, min_area: int) -> int:
    count, _, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    return int((stats[1:, cv2.CC_STAT_AREA] >= min_area).sum())


def measure(rgb: np.ndarray) -> dict:
    """Ham ölçümleri çıkarır (puana çevirmeden)."""
    rgb = resize_max_side(rgb, 1024)
    h, w = rgb.shape[:2]
    megapixels = h * w / 1e6

    # 1-2) Çizgi yoğunluğu ve çizgi parçası sayısı (ayrıntılı kontur üzerinden)
    edges = edge_map(rgb, "detail")
    edge_density = float((edges > 0).mean())
    contour_count = _count_components(edges, min_area=1) / megapixels

    # 3) Değer haritasında kaç ayrı bölge var (çok parçalı = çizmesi uzun)
    levels = value_map(rgb, 5)
    min_region = int(0.0005 * h * w)
    regions = 0
    for level in np.unique(levels):
        regions += _count_components((levels == level).astype(np.uint8), min_region)
    value_regions = regions / megapixels

    # 4) Renk çeşitliliği: LAB uzayını 8x8x8 kutuya bölüp Shannon entropisi
    small = resize_max_side(rgb, 256)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3)
    bins = (lab // 32).astype(np.int32)
    keys = bins[:, 0] * 64 + bins[:, 1] * 8 + bins[:, 2]
    p = np.bincount(keys, minlength=512).astype(np.float64)
    p = p[p > 0] / p.sum()
    color_entropy = float(-(p * np.log2(p)).sum())

    return {
        "edge_density": round(edge_density, 5),
        "contour_count": round(contour_count, 1),
        "value_regions": round(value_regions, 1),
        "color_entropy": round(color_entropy, 2),
    }


def score(measurements: dict) -> tuple[int, str]:
    """Ham ölçümleri 0-100 puana ve bir etikete çevirir."""
    total = 0.0
    for name, (lo, hi, weight) in CALIBRATION.items():
        normalized = float(np.clip((measurements[name] - lo) / (hi - lo), 0, 1))
        total += weight * normalized
    result = int(round(total * 100))
    label = next(name for limit, name in LABELS if result < limit)
    return result, label


def analyze(rgb: np.ndarray) -> dict:
    """Tek çağrıda: ölçümler + puan + etiket."""
    m = measure(rgb)
    s, label = score(m)
    return {"complexity_score": s, "complexity_label": label, "measurements": m}