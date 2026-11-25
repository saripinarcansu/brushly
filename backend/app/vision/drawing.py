"""Phase 10 — "Çizimimi kontrol et": kâğıttaki çizimin fotoğrafını ölçer (AI ÇAĞIRMAZ).

1) Kâğıdı bulur ve düzleştirir (eğik çekilmiş fotoğraf -> dik dörtgen kâğıt). Bulamazsa fotoğrafı olduğu gibi kullanır.
2) Kalem izlerini (koyu çizgiler) ayırır, çizimin kâğıttaki kutusunu bulur.
3) Referansla karşılaştırır: en-boy oranı, kâğıdı ne kadar kapladığı, koyu tonların payı.
Bu ölçümler KABADIR (çizim referansın birebir kopyası değildir); AI'a "ölçülen gerçek" olarak verilir,
kullanıcıya yalnız belirgin farklar gösterilir ("çizimin referanstan belirgin biçimde geniş").
"""
from __future__ import annotations

import cv2
import numpy as np

WORK_SIDE = 1000
MIN_PAPER = 0.2       # kâğıt fotoğrafın en az bu kadarını kaplamalı
EDGE_MARGIN = 0.03    # kâğıt kenarındaki gölge/çerçeve izleri yok sayılır
ASPECT_TOL = 0.15     # en-boy farkı bunun altındaysa "oran iyi"
PAPER_RATIOS = (1.414, 1.294)  # A serisi, Letter


def _resize(rgb: np.ndarray, side: int = WORK_SIDE) -> np.ndarray:
    h, w = rgb.shape[:2]
    s = side / max(h, w)
    return cv2.resize(rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA) if s < 1 else rgb.copy()


def _order(pts: np.ndarray) -> np.ndarray:
    """4 köşeyi sol-üst, sağ-üst, sağ-alt, sol-alt sırasına koyar."""
    s, d = pts.sum(1), np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], dtype=np.float32)


def find_paper(rgb: np.ndarray) -> tuple[np.ndarray, bool]:
    """(düzleştirilmiş kâğıt görseli, kâğıt bulundu mu). Kâğıt: fotoğraftaki en büyük, açık renkli dörtgen."""
    img = _resize(rgb)
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (5, 5), 0)
    _, bright = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    bright = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))  # kalem çizgilerini kapat
    cs, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    H, W = gray.shape
    for c in sorted(cs, key=cv2.contourArea, reverse=True)[:3]:
        area = cv2.contourArea(c)
        if area < MIN_PAPER * H * W or area > 0.98 * H * W:  # kâğıt kareyi tamamen dolduruyorsa düzleştirmeye gerek yok
            continue
        quad = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(quad) != 4 or not cv2.isContourConvex(quad):
            continue
        q = _order(quad.reshape(4, 2).astype(np.float32))
        wd = int(max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])))
        ht = int(max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])))
        if wd < 100 or ht < 100:
            continue
        # Eğik çekimde kenar uzunlukları kâğıdın gerçek oranını bozar: standart kâğıda (A4/A5 = 1.414,
        # Letter = 1.294) yakınsa o orana çekilir; böylece çizimin en-boy ölçümü doğru kalır.
        long_, short = max(wd, ht), min(wd, ht)
        ratio = min(PAPER_RATIOS, key=lambda r: abs(long_ / short - r))
        if abs(long_ / short - ratio) < 0.25:
            short = int(long_ / ratio)
            wd, ht = (long_, short) if wd >= ht else (short, long_)
        M = cv2.getPerspectiveTransform(q, np.array([[0, 0], [wd - 1, 0], [wd - 1, ht - 1], [0, ht - 1]], np.float32))
        return cv2.warpPerspective(img, M, (wd, ht), flags=cv2.INTER_LINEAR), True
    return img, False


def stroke_mask(paper: np.ndarray) -> np.ndarray:
    """Kalem izleri (255) — kâğıdın ışık farkından etkilenmeyen uyarlamalı eşik."""
    gray = cv2.cvtColor(paper, cv2.COLOR_RGB2GRAY)
    m = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 12)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))  # tek tük noktalar (kâğıt dokusu)
    H, W = m.shape
    mx, my = int(W * EDGE_MARGIN), int(H * EDGE_MARGIN)
    m[:my, :], m[H - my:, :], m[:, :mx], m[:, W - mx:] = 0, 0, 0, 0
    return m


def drawing_box(mask: np.ndarray) -> list[float] | None:
    """Çizimin kâğıttaki kutusu [x0,y0,x1,y1] (0..1). Uç noktalar (%1) atılır: kenardaki leke kutuyu büyütmesin."""
    ys, xs = np.nonzero(mask)
    if len(xs) < 200:
        return None
    H, W = mask.shape
    x0, x1 = np.percentile(xs, [1, 99])
    y0, y1 = np.percentile(ys, [1, 99])
    if x1 - x0 < 0.05 * W or y1 - y0 < 0.05 * H:
        return None
    return [float(x0 / W), float(y0 / H), float(x1 / W), float(y1 / H)]


def _dark_share(gray01: np.ndarray, thr: float) -> float:
    return float((gray01 < thr).mean()) if gray01.size else 0.0


def measure(reference_rgb: np.ndarray, drawing_rgb: np.ndarray, subject_box: list[float] | None) -> dict:
    """Ölçümler + düzleştirilmiş kâğıt görseli. subject_box: referanstaki ana nesnenin kutusu (0..1), yoksa bütün kare."""
    paper, found = find_paper(drawing_rgb)
    mask = stroke_mask(paper)
    box = drawing_box(mask)
    out: dict = {"paper_found": found, "drawing_found": box is not None, "paper": paper}
    if box is None:
        return out
    ph, pw = paper.shape[:2]
    rh, rw = reference_rgb.shape[:2]
    sb = subject_box or [0.0, 0.0, 1.0, 1.0]
    ref_aspect = ((sb[2] - sb[0]) * rw) / max(1e-6, (sb[3] - sb[1]) * rh)
    drw_aspect = ((box[2] - box[0]) * pw) / max(1e-6, (box[3] - box[1]) * ph)
    # Tonlar: referansta öznenin içi; çizimde çizimin kutusu (kâğıt beyazına göre normalleştirilmiş).
    rg = cv2.cvtColor(reference_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    rx0, ry0, rx1, ry1 = int(sb[0] * rw), int(sb[1] * rh), int(sb[2] * rw), int(sb[3] * rh)
    ref_crop = rg[ry0:ry1, rx0:rx1]
    dg = cv2.cvtColor(paper, cv2.COLOR_RGB2GRAY).astype(np.float32)
    white = max(1.0, float(np.percentile(dg, 90)))  # kâğıdın beyazı
    dg = np.clip(dg / white, 0, 1)
    dx0, dy0, dx1, dy1 = int(box[0] * pw), int(box[1] * ph), int(box[2] * pw), int(box[3] * ph)
    drw_crop = dg[dy0:dy1, dx0:dx1]
    out.update({
        "drawing_box": [round(v, 3) for v in box],
        "aspect_reference": round(ref_aspect, 3),
        "aspect_drawing": round(drw_aspect, 3),
        "aspect_diff": round(drw_aspect / ref_aspect - 1, 3),  # + = çizim daha geniş, - = daha dar/uzun
        "paper_fill": round((box[2] - box[0]) * (box[3] - box[1]), 3),
        "dark_reference": round(_dark_share(ref_crop, 0.3), 3),
        "dark_drawing": round(_dark_share(drw_crop, 0.45), 3),
    })
    return out


def findings(m: dict, language: str = "tr") -> list[dict]:
    """Ölçümlerden yalnız BELİRGİN farklar (kod üretir; AI'a da verilir). Her biri {"key", "text"}."""
    tr = language == "tr"
    out: list[dict] = []
    if not m.get("drawing_found"):
        return out
    d = m["aspect_diff"]
    if d > ASPECT_TOL:
        out.append({"key": "aspect_wide", "text": f"Çizimin referansa göre yaklaşık %{round(d * 100)} daha geniş." if tr
                    else f"Your drawing is about {round(d * 100)}% wider than the reference."})
    elif d < -ASPECT_TOL:
        n = round((1 / (1 + d) - 1) * 100)
        out.append({"key": "aspect_tall", "text": f"Çizimin referansa göre yaklaşık %{n} daha uzun (dar)." if tr
                    else f"Your drawing is about {n}% taller (narrower) than the reference."})
    if m["paper_fill"] < 0.12:
        out.append({"key": "small", "text": "Çizimin kâğıtta küçük kalmış; bir dahakine kâğıdı daha çok kullan." if tr
                    else "Your drawing is small on the paper; use more of the page next time."})
    if m["dark_reference"] >= 0.12 and m["dark_drawing"] < 0.4 * m["dark_reference"]:
        out.append({"key": "values_light", "text": "Koyu bölgeler referanstakinden açık kalmış; gölgeleri biraz daha koyulaştırabilirsin." if tr
                    else "Dark areas are lighter than in the reference; you can deepen the shadows."})
    return out
