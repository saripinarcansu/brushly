"""Nesne dış hattı (kontur) noktaları: fotoğraf + yapay zekânın kutusu -> 0..1 nokta listesi.

İlke: "LLM önerir, CV doğrular." Kutu yalnızca İPUCUDUR. Kenarı GrabCut, fotoğrafın
pikselleri (renk/ton farkı) üzerinden bulur. Sonuç güvenilmezse None döner ve rehber
kontur çizmez (yanlış göstermektense hiç gösterme).

Kullanım:
    from app.vision.contour import trace_objects
    contours = trace_objects(rgb, {"obj_1": [x0, y0, x1, y1]})   # -> {"obj_1": [[x, y], ...]}

Dönen çizgi AÇIKTIR: fotoğrafın kenarına denk gelen parçalar (ör. kadrajdan taşan gövde)
çizilmez; yalnız gerçekten görülen dış hat kalır. Aynı girdi her zaman aynı çıktıyı verir.
"""
from __future__ import annotations

import cv2
import numpy as np

from .preprocess import resize_max_side

WORK_SIDE = 512        # hız için küçültülmüş çalışma boyu (piksel)
BOX_PAD = 0.05         # kutuyu her yönden bu kadar büyüt: model kutuları sıkça kulak ucu vb. keser
ITERATIONS = 6         # GrabCut tur sayısı
MIN_FILL, MAX_FILL = 0.15, 0.97   # maske / kutu alanı bu aralıkta değilse sonuç güvenilmez
EDGE_EPS = 0.012       # fotoğraf kenarına bu kadar yakın noktalar "kadraj kenarı" sayılır
SIMPLIFY = 0.002       # çizgi sadeleştirme (çevre uzunluğunun oranı)
MAX_POINTS = 220
MIN_BOX_AREA = 0.03   # göz/ağız gibi küçük parçalar bir "siluet" değildir; izlenmez
MIN_COVER_W, MIN_COVER_H = 0.5, 0.3   # çizgi kutunun en az bu kadarını kaplamalı (yoksa leke bulunmuştur)


def _rect(bbox, W: int, H: int) -> tuple[int, int, int, int] | None:
    x0, y0, x1, y1 = [float(v) for v in list(bbox)[:4]]
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    x0, y0 = max(0.0, x0 - BOX_PAD), max(0.0, y0 - BOX_PAD)
    x1, y1 = min(1.0, x1 + BOX_PAD), min(1.0, y1 + BOX_PAD)
    px0, py0 = max(1, int(round(x0 * W))), max(1, int(round(y0 * H)))
    px1, py1 = min(W - 1, int(round(x1 * W))), min(H - 1, int(round(y1 * H)))
    if px1 - px0 < 8 or py1 - py0 < 8:
        return None
    return px0, py0, px1 - px0, py1 - py0


def _open_on_frame(pts: np.ndarray, W: int, H: int) -> np.ndarray | None:
    """Kapalı konturdan kadraj kenarındaki parçaları atar; en uzun görünür parçayı döndürür."""
    ex, ey = EDGE_EPS * W, EDGE_EPS * H
    on_edge = (pts[:, 0] <= ex) | (pts[:, 0] >= W - 1 - ex) | (pts[:, 1] <= ey) | (pts[:, 1] >= H - 1 - ey)
    if not on_edge.any():
        return np.vstack([pts, pts[:1]])  # tamamen görünür: kapalı halka
    if on_edge.all():
        return None
    k = int(np.argmax(on_edge))           # bir kenar noktasından başla ki parçalar bölünmesin
    pts, on_edge = np.roll(pts, -k, axis=0), np.roll(on_edge, -k)
    runs, cur = [], []
    for p, e in zip(pts, on_edge):
        if e:
            if cur:
                runs.append(cur); cur = []
        else:
            cur.append(p)
    if cur:
        runs.append(cur)
    best = max(runs, key=lambda r: cv2.arcLength(np.array(r, np.float32), False))
    return np.array(best)


def _grabcut(rgb: np.ndarray, bbox, exclude: list | None = None):
    """(ikili maske 0/255, çalışma W, H, kutu dikdörtgeni) ya da None. trace_object ve subject_mask ortak kullanır.
    exclude: kutusu bizimkiyle çakışan ÖTEKİ nesnelerin kutuları. Onların içi "muhtemelen arka plan" sayılır;
    yoksa GrabCut yandaki nesnenin parçasını da bizimkine katıyor (2026-11-08: yan yana iki ayakkabı)."""
    v = [float(x) for x in list(bbox)[:4]]
    bx0, bx1 = sorted((v[0], v[2]))
    by0, by1 = sorted((v[1], v[3]))
    if (bx1 - bx0) * (by1 - by0) < MIN_BOX_AREA:
        return None
    img = resize_max_side(rgb, WORK_SIDE)
    H, W = img.shape[:2]
    r = _rect(bbox, W, H)
    if r is None:
        return None
    mask = np.zeros((H, W), np.uint8)
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.setRNGSeed(0)  # belirlenimli sonuç
    try:
        if exclude:
            x, y, w, h = r
            mask[:] = cv2.GC_BGD
            mask[y:y + h, x:x + w] = cv2.GC_PR_FGD
            for ob in exclude:
                e = [float(t) for t in list(ob)[:4]]
                ex0, ex1 = sorted((e[0], e[2]))
                ey0, ey1 = sorted((e[1], e[3]))
                sub = mask[int(round(ey0 * H)):int(round(ey1 * H)), int(round(ex0 * W)):int(round(ex1 * W))]
                sub[sub == cv2.GC_PR_FGD] = cv2.GC_PR_BGD
            cv2.grabCut(np.ascontiguousarray(img), mask, None, bg, fg, ITERATIONS, cv2.GC_INIT_WITH_MASK)
        else:
            cv2.grabCut(np.ascontiguousarray(img), mask, r, bg, fg, ITERATIONS, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return None
    m = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    return m, W, H, r


def subject_mask(rgb: np.ndarray, bbox, feather: float = 0.015) -> np.ndarray | None:
    """Öznenin yumuşak kenarlı maskesi (0..1, rgb ile aynı boyutta). Güvenilmezse None.
    Çizgi katmanını özneye odaklamak için kullanılır (app.vision.focus)."""
    g = _grabcut(rgb, bbox)
    if g is None:
        return None
    m, _W, _H, r = g
    fill = float((m > 0).sum()) / float(r[2] * r[3])
    if not (MIN_FILL <= fill <= MAX_FILL):
        return None
    h, w = rgb.shape[:2]
    big = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    k = max(1, int(feather * max(h, w)))
    return np.clip(cv2.GaussianBlur(cv2.dilate(big, np.ones((k, k), np.uint8)), (0, 0), k), 0.0, 1.0)


def trace_object(rgb: np.ndarray, bbox, exclude: list | None = None) -> list[list[float]] | None:
    """Tek nesnenin dış hattı (0..1 noktalar) ya da güvenilmezse None. exclude: bkz. _grabcut."""
    v = [float(x) for x in list(bbox)[:4]]
    bx0, bx1 = sorted((v[0], v[2]))
    by0, by1 = sorted((v[1], v[3]))
    g = _grabcut(rgb, bbox, exclude)
    if g is None:
        return None
    m, W, H, r = g
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    fill = cv2.contourArea(c) / float(r[2] * r[3])
    if not (MIN_FILL <= fill <= MAX_FILL):
        return None
    c = cv2.approxPolyDP(c, SIMPLIFY * cv2.arcLength(c, True), True)[:, 0, :]
    line = _open_on_frame(c.astype(np.float32), W, H)
    if line is None or len(line) < 6:
        return None
    xs, ys = line[:, 0] / (W - 1), line[:, 1] / (H - 1)
    if (xs.max() - xs.min()) < MIN_COVER_W * (bx1 - bx0) or (ys.max() - ys.min()) < MIN_COVER_H * (by1 - by0):
        return None
    if len(line) > MAX_POINTS:
        line = line[np.linspace(0, len(line) - 1, MAX_POINTS).astype(int)]
    return [[round(min(1.0, max(0.0, float(x) / (W - 1))), 4), round(min(1.0, max(0.0, float(y) / (H - 1))), 4)]
            for x, y in line]


def _overlaps(a, b) -> bool:
    """İki kutu kesişiyor mu ve biri ötekinin İÇİNDE değil mi? (parça-bütün ilişkisinde dışlama yapılmaz)"""
    a = [float(v) for v in list(a)[:4]]
    b = [float(v) for v in list(b)[:4]]
    ix = min(a[2], b[2]) - max(a[0], b[0])
    iy = min(a[3], b[3]) - max(a[1], b[1])
    if ix <= 0 or iy <= 0:
        return False
    inter = ix * iy
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return inter < 0.6 * small


def trace_objects(rgb: np.ndarray, boxes: dict[str, list[float]]) -> dict[str, list[list[float]]]:
    """{nesne_id: kutu} -> {nesne_id: noktalar}. Güvenilmez sonuçlar sözlüğe girmez."""
    out = {}
    for oid, bbox in boxes.items():
        others = [b for k, b in boxes.items() if k != oid and _overlaps(bbox, b)]
        pts = trace_object(rgb, bbox, others or None)
        if pts:
            out[oid] = pts
    return out
