"""Tek noktalı perspektif: fotoğraftaki düz çizgilerin buluştuğu KAÇIŞ NOKTASINI bulur (AI kullanmaz).

Yöntem: kenarlar (Canny) → düz çizgi parçaları (HoughLinesP) → yatay/dikey olmayan uzun çizgilerin
ikili kesişimleri → en çok çizginin "oy verdiği" bölge (ızgara oylaması, çizgi uzunluğuyla ağırlıklı).
Sonuç güvenilmezse None döner ve rehber perspektif çizmez (yanlış göstermektense hiç gösterme).

    from app.vision.perspective import vanishing_point
    vp = vanishing_point(rgb)   # {"vp": [x, y], "rays": [[x, y], ...], "support": 0.42} ya da None
Koordinatlar 0..1 (görsele göre). Kaçış noktası karenin biraz dışında da olabilir (-0.25..1.25).
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from .preprocess import resize_max_side, to_gray

WORK_SIDE = 900
MIN_LEN = 0.06          # çizgi en az görselin uzun kenarının bu oranı kadar olmalı
ANGLE_MIN, ANGLE_MAX = 8.0, 82.0   # yataya göre derece: neredeyse yatay/dikey çizgiler kaçış noktası göstermez
GRID = 48               # oylama ızgarası (alan -0.25..1.25)
NEAR = 0.025            # bir çizgi kaçış noktasına bu kadar yakından geçerse "destekler"
MIN_SUPPORT_LINES = 8
MIN_SUPPORT = 0.25
MAX_RAYS = 8


def _segments(rgb: np.ndarray):
    img = resize_max_side(rgb, WORK_SIDE)
    h, w = img.shape[:2]
    gray = cv2.GaussianBlur(to_gray(img), (0, 0), 1.6)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=60,
                            minLineLength=int(MIN_LEN * max(h, w)), maxLineGap=6)
    out = []
    for x1, y1, x2, y2 in (lines.reshape(-1, 4) if lines is not None else []):  # OpenCV 4 (N,1,4) / 5 (N,4)
        ang = abs(math.degrees(math.atan2(y2 - y1, x2 - x1))) % 180
        ang = min(ang, 180 - ang)
        if ANGLE_MIN <= ang <= ANGLE_MAX:
            out.append((x1 / w, y1 / h, x2 / w, y2 / h))
    return out, w / h


def _dist(seg, p, aspect) -> float:
    """Noktanın, parçanın uzantısı olan sonsuz doğruya uzaklığı (görsel oranı düzeltilmiş)."""
    x1, y1, x2, y2 = seg
    ax, ay, bx, by, px, py = x1 * aspect, y1, x2 * aspect, y2, p[0] * aspect, p[1]
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy) or 1e-9
    return abs(dy * (px - ax) - dx * (py - ay)) / n / max(aspect, 1.0)


def _intersect(a, b):
    x1, y1, x2, y2 = a
    x3, y3, x4, y4 = b
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(d) < 1e-9:
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
    return x1 + t * (x2 - x1), y1 + t * (y2 - y1)


def vanishing_point(rgb: np.ndarray) -> dict | None:
    segs, aspect = _segments(rgb)
    if len(segs) < MIN_SUPPORT_LINES:
        return None
    segs = sorted(segs, key=lambda s: -math.hypot(s[2] - s[0], s[3] - s[1]))[:120]
    votes = np.zeros((GRID, GRID), np.float64)
    pts: list[tuple[float, float, int, int]] = []
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            p = _intersect(segs[i], segs[j])
            if p is None or not (-0.25 <= p[0] <= 1.25 and -0.25 <= p[1] <= 1.25):
                continue
            gx, gy = int((p[0] + 0.25) / 1.5 * GRID), int((p[1] + 0.25) / 1.5 * GRID)
            gx, gy = min(gx, GRID - 1), min(gy, GRID - 1)
            li = math.hypot(segs[i][2] - segs[i][0], segs[i][3] - segs[i][1])
            lj = math.hypot(segs[j][2] - segs[j][0], segs[j][3] - segs[j][1])
            votes[gy, gx] += li * lj
            pts.append((p[0], p[1], gx, gy))
    if not pts:
        return None
    votes = cv2.GaussianBlur(votes, (3, 3), 0)
    gy, gx = np.unravel_index(int(np.argmax(votes)), votes.shape)
    near = [(x, y) for x, y, cx, cy in pts if abs(cx - gx) <= 1 and abs(cy - gy) <= 1]
    vp = (float(np.median([p[0] for p in near])), float(np.median([p[1] for p in near])))
    support = [s for s in segs if _dist(s, vp, aspect) < NEAR]
    ratio = len(support) / len(segs)
    if len(support) < MIN_SUPPORT_LINES or ratio < MIN_SUPPORT:
        return None
    return {"vp": [round(vp[0], 4), round(vp[1], 4)], "rays": _rays(vp, support), "support": round(ratio, 3)}


def _rays(vp, support) -> list[list[float]]:
    """Kaçış noktasından karenin kenarına ışınlar: bulunan çizgilerin yönleri + karenin 4 köşesi
    (tek noktalı perspektifte sokak/oda kenarları köşelere doğru açılır; öğrenciye dengeli bir yelpaze gösterir).
    Açıları birbirinden farklı en çok 8 ışın."""
    rays = []
    for cx, cy in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)):
        if (cx, cy) != (vp[0], vp[1]):
            ang = math.atan2(cy - vp[1], cx - vp[0])
            rays.append((ang, _to_frame(vp, ang)))
    for x1, y1, x2, y2 in support:
        far = max(((x1, y1), (x2, y2)), key=lambda q: math.hypot(q[0] - vp[0], q[1] - vp[1]))
        ang = math.atan2(far[1] - vp[1], far[0] - vp[0])
        rays.append((ang, _to_frame(vp, ang)))
    rays.sort()
    picked: list[tuple[float, list[float]]] = []
    for ang, end in rays:
        if end and all(abs(ang - a) > 0.16 for a, _ in picked):
            picked.append((ang, end))
    if len(picked) > MAX_RAYS:  # eşit aralıklı seç
        step = len(picked) / MAX_RAYS
        picked = [picked[int(i * step)] for i in range(MAX_RAYS)]
    return [end for _, end in picked]


def _to_frame(vp, ang) -> list[float] | None:
    """Kaçış noktasından [ang] yönünde giden ışının karenin kenarına çarptığı nokta."""
    dx, dy = math.cos(ang), math.sin(ang)
    ts = []
    for t in ((0 - vp[0]) / dx if dx else None, (1 - vp[0]) / dx if dx else None,
              (0 - vp[1]) / dy if dy else None, (1 - vp[1]) / dy if dy else None):
        if t is not None and t > 0:
            x, y = vp[0] + t * dx, vp[1] + t * dy
            if -1e-6 <= x <= 1 + 1e-6 and -1e-6 <= y <= 1 + 1e-6:
                ts.append(t)
    if not ts:
        return None
    t = min(ts)
    return [round(min(1.0, max(0.0, vp[0] + t * dx)), 4), round(min(1.0, max(0.0, vp[1] + t * dy)), 4)]
