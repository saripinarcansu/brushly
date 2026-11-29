"""Ton adımı için GERÇEK ton bölgeleri (öğreticilik, 2026-11-25). AI çağırmaz.

Ressamların "3 değer" çalışması: açık / orta / koyu. Fotoğraf uygulamadaki "Değer" katmanıyla (five_tone) AYNI
5 basamağa ayrılır, sonra iki bölge çıkarılır:
  - "mid":  orta ve daha koyu her yer (basamak 0-2) -> önce bunlar hafifçe taranır
  - "dark": en koyu yerler (basamak 0)              -> sonra bunlar koyulaştırılır
  - açık yerler (basamak 3-4) hiç taranmaz: kâğıdın beyazı.
Katmanlı tarama ressamların yoludur: koyu bölgeler orta bölgenin içindedir, üstüne ikinci kat gelir.
Bölgeler yumuşatılır, küçük lekeler atılır; çıktı 0..1 çokgenlerdir (dış hat + iç boşluklar; rehber geometrisi,
fotoğrafa dokunmaz).
Maske verilirse (özne) yalnız öznenin içi; sahnelerde bütün kare.
"""
from __future__ import annotations

import cv2
import numpy as np

from app.vision.preprocess import to_gray

WORK_SIDE = 320       # küçük boyutta çalış: hızlı ve bölgeler sade
MIN_AREA = 0.006      # karenin bu kadarından küçük leke atılır
MAX_REGIONS = 6       # her ton için en çok bu kadar bölge (en büyükler)
MAX_POINTS = 48


def _levels(gray: np.ndarray) -> np.ndarray:
    """five_tone ile aynı basamaklar (0 = en koyu, 4 = en açık)."""
    g = gray.astype("float32")
    lo, hi = np.percentile(g, 2), np.percentile(g, 98)
    return np.clip(((g - lo) / max(1.0, hi - lo) * 5).astype(int), 0, 4)


def _simplify(c) -> list[list[float]] | None:
    eps = 0.004 * cv2.arcLength(c, True)
    a = cv2.approxPolyDP(c, eps, True)
    while len(a) > MAX_POINTS:
        eps *= 1.4
        a = cv2.approxPolyDP(c, eps, True)
    return [[float(p[0][0]), float(p[0][1])] for p in a] if len(a) >= 3 else None


def _polys(mask: np.ndarray) -> list[dict]:
    """Bölgeler: [{"points": dış çokgen, "holes": [iç boşluk çokgenleri]}], 0..1, büyükten küçüğe.
    Boşluklar önemli: ör. açık renkli yüz koyu saçla çevriliyse yüz taranmamalı."""
    h, w = mask.shape
    k = max(3, int(round(min(h, w) * 0.02)) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    m = cv2.morphologyEx(mask.astype(np.uint8) * 255, cv2.MORPH_OPEN, kernel)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel)
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hier is None:
        return []
    hier = hier[0]
    min_a = MIN_AREA * h * w
    outers = [i for i in range(len(cs)) if hier[i][3] < 0 and cv2.contourArea(cs[i]) >= min_a]
    outers.sort(key=lambda i: cv2.contourArea(cs[i]), reverse=True)
    norm = lambda pts: [[round(x / w, 4), round(y / h, 4)] for x, y in pts]  # noqa: E731
    out = []
    for i in outers[:MAX_REGIONS]:
        outer = _simplify(cs[i])
        if outer is None:
            continue
        holes = []
        j = hier[i][2]  # ilk iç boşluk
        while j >= 0:
            if cv2.contourArea(cs[j]) >= min_a:
                hp = _simplify(cs[j])
                if hp:
                    holes.append(norm(hp))
            j = hier[j][0]
        out.append({"points": norm(outer), "holes": holes[:MAX_REGIONS]})
    return out


def tone_regions(rgb: np.ndarray, mask: np.ndarray | None = None) -> dict[str, list[dict]]:
    """{"mid": [bölge...], "dark": [bölge...]}; bölge = {"points": [[x, y], ...], "holes": [[[x, y], ...], ...]}
    (0..1). Bulunamazsa boş listeler."""
    h, w = rgb.shape[:2]
    s = WORK_SIDE / max(h, w)
    small = cv2.resize(rgb, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA) if s < 1 else rgb
    gray = cv2.GaussianBlur(to_gray(small), (0, 0), max(1.0, 0.012 * max(small.shape[:2])))
    q = _levels(gray)
    inside = np.ones(q.shape, bool)
    if mask is not None:
        mk = cv2.resize(mask.astype(np.float32), (q.shape[1], q.shape[0]), interpolation=cv2.INTER_LINEAR)
        if (mk > 0.5).sum() > 0.02 * mk.size:
            inside = mk > 0.5
    return {"mid": _polys((q <= 2) & inside), "dark": _polys((q == 0) & inside)}
