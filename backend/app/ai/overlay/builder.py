"""overlay_builder: plan + analiz -> adım başına rehber çizgisi geometrisi.

İlke: "LLM önerir, kod doğrular/türetir." Model hiçbir koordinat yazmaz; bu dosya
adım türünden (StepType), odak nesnelerinin kutularından ve ışık yönünden geometri türetir.
Aynı girdi her zaman aynı çıktıyı verir (rastlantı yok), bu yüzden testi kolaydır.

5d-1 kuralları (gerçek veri denemesinden sonra):
- Güveni düşük nesne (confidence < MIN_CONF) için konum çizilmez: yanlış göstermektense hiç gösterme.
- Bir adımın birden çok odak nesnesi varsa hepsi kullanılır (yalnız ilki değil).
- Özne (subject) görsellerinde üçte bir ızgarası yerine orta eksen + ana form çizilir.
- Ön/yumuşak ışıkta ok çizilmez; gölge her odak nesnesinin alt kısmına konur.
- Kontur için gerçek kenar noktaları yokken dikdörtgen "kontur" çizilmez.
  Öğreticilik adımı: kütle adımı da konturdan 5–8 köşeli GERÇEK şekil çizer (contour_trace, kesik, soft);
  benzer nesnelerin hepsi; kontur yoksa "buradan başla" noktası konmaz.
  Öğreticilik 2. tur: sahnelerde yapı adımı = perspektif rehberi (needs_perspective + app.vision.perspective);
  çizgi katmanı özneye odaklanır (focus_box + app.vision.focus; rehber geometrisini etkilemez).
  5d-2: noktalar app.vision.contour'dan gelir: contours = trace_objects(rgb, contour_targets(plan, analysis))
  ve build_overlays(plan, analysis, contours) ile verilir. Bu dosya fotoğrafa hiç dokunmaz.
- Etiketler kenardan taşmaz, birbirinin üstüne binmez (_tidy_chips).

Analiz nesnesine "duck typing" ile bakar: objects[].id/role/label/bbox/confidence, image_type,
composition.focal_point, lighting.direction, perspective.horizon_y (varsa).
"""
from __future__ import annotations

from typing import Any

from app.ai.overlay.labels import localize_label
from app.ai.schemas.overlay import Chip, Item, OverlayPack, StepOverlay

FULL = [0.0, 0.0, 1.0, 1.0]
SCENE_LIKE = {"architecture", "landscape", "cityscape", "interior"}  # sahne: ızgara + ufuk
MIN_CONF = 0.7          # bunun altındaki nesnelerin kutusuna güvenmeyiz
FEATURE_MAX_AREA = 0.15  # "ana form" kümesine yalnız küçük parçalar girer (göz, burun, kulak; saç/el değil)
MIN_TRACE_AREA = 0.03    # bundan küçük parçanın (göz, ağız) dış hattı GrabCut ile izlenmez
SMALL_SHADE_AREA = 0.15  # ön/üst ışıkta alt gölge yalnız küçük parçalara konur (bütün kişiye değil)
FRONT_LIGHT = ("front", "diffuse", "flat", "ambient", "even", "overcast")
FACE_TYPES = {"portrait", "animal"}  # ortak simetri ekseni / baş-gövde elipsleri yalnız yüzü olan öznelerde
PART_INSIDE = 0.6  # ikincil nesnenin kutusunun bu kadarı bir ana nesnenin içindeyse o bir PARÇADIR (bağcık, göz)
MAX_TRACE = 3      # kontur adımında en çok bu kadar bütün nesnenin dış hattı çizilir
TRACE_OVERLAP = 0.1  # kutusu başka izlenen nesneyle bundan fazla çakışan nesne izlenmez (yumuşak kutu)

TEXT = {
    "tr": {
        "focus": "Odak noktası", "ratio": "oran", "edge": "kenar", "tone": "ton",
        "start": "buradan başla", "one_line": "tek akıcı çizgi", "axis": "dikey eksen",
        "center": "orta çizgi", "main": "ana form", "align": "hiza çizgisi",
        "horizon": "ufuk çizgisi", "light": "ışık yönü", "light_front": "ışık önden · gölgeler yumuşak",
        "shade": "gölge düşen alan",
        "detail": "buraya odaklan", "texture": "dokuyu burada çalış", "whole": "bütün kare",
        "parts": "bu parçaların dış hattı", "outline": "dış hattı bu bölgede çiz",
        "vp": "kaçış noktası", "eye": "göz hizası", "obj_axis": "orta eksen",
        "dark_area": "en koyu", "mid_area": "gölge tonu",
    },
    "en": {
        "focus": "Focal point", "ratio": "proportion", "edge": "edge", "tone": "tone",
        "start": "start here", "one_line": "one flowing line", "axis": "vertical axis",
        "center": "center line", "main": "main form", "align": "alignment line",
        "horizon": "horizon line", "light": "light direction", "light_front": "light from front · soft shadows",
        "shade": "shadow area",
        "detail": "focus here", "texture": "work the texture here", "whole": "whole frame",
        "parts": "outline these parts", "outline": "draw the outline in this area",
        "vp": "vanishing point", "eye": "eye level", "obj_axis": "center axis",
        "dark_area": "darkest", "mid_area": "shadow tone",
    },
}


# ---------------- küçük geometri yardımcıları ----------------
def _c(v: float) -> float:
    return round(min(1.0, max(0.0, float(v))), 4)


def _box(b) -> list[float]:
    x0, y0, x1, y1 = [float(v) for v in list(b)[:4]]
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return [_c(x0), _c(y0), _c(x1), _c(y1)]


def _pad(b: list[float], p: float) -> list[float]:
    return _box([b[0] - p, b[1] - p, b[2] + p, b[3] + p])


def _union(boxes: list[list[float]]) -> list[float]:
    return _box([min(b[0] for b in boxes), min(b[1] for b in boxes),
                 max(b[2] for b in boxes), max(b[3] for b in boxes)])


def _center(b: list[float]) -> list[float]:
    return [_c((b[0] + b[2]) / 2), _c((b[1] + b[3]) / 2)]


def _size(b: list[float]) -> tuple[float, float]:
    return b[2] - b[0], b[3] - b[1]


def _area(b: list[float]) -> float:
    w, h = _size(b)
    return w * h


def _inside(p: list[float], b: list[float]) -> bool:
    return b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]


def _median(v: list[float]) -> float:
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _g(obj: Any, name: str, default=None):
    return getattr(obj, name, default) if obj is not None else default


def _enum(v) -> str:
    return str(getattr(v, "value", v) or "").lower()


# ---------------- hedef nesneler ----------------
def _objects(analysis) -> list:
    return list(_g(analysis, "objects", []) or [])


def _reliable(o) -> bool:
    conf = _g(o, "confidence", None)
    return conf is None or float(conf) >= MIN_CONF


def _is_scene(analysis) -> bool:
    return _enum(_g(analysis, "image_type")) in SCENE_LIKE


def _targets(step, analysis) -> list[tuple[str | None, str, list[float]]]:
    """(id, ad, kutu) listesi, en çok 3.

    - Odak nesneleri varsa yalnız güvenilir olanlar döner. Hepsi güvenilmezse BOŞ liste döner
      (adım konum göstermez; yanlış yere işaret etmektense hiç işaret etme).
    - Odak yoksa baskın nesne; o da bütün kareyi kaplıyorsa bütün kare.
    """
    objs = {_g(o, "id"): o for o in _objects(analysis)}
    ids = list(_g(step, "focus_object_ids", []) or [])
    found = []
    for oid in ids:
        o = objs.get(oid)
        if o is not None and _reliable(o):
            found.append((oid, _g(o, "label", ""), _box(_g(o, "bbox"))))
    if found:
        return found[:3]
    if any(oid in objs for oid in ids):
        return []  # odak verilmiş ama kutularına güvenilmiyor
    prim = [o for o in objs.values() if _g(o, "role") == "primary" and _reliable(o)] \
        or [o for o in objs.values() if _reliable(o)]
    if prim:
        o = prim[0]
        b = _box(_g(o, "bbox"))
        if _area(b) <= 0.85:
            return [(_g(o, "id"), _g(o, "label", ""), b)]
    return [(None, "", list(FULL))]


def _primary(analysis):
    for o in _objects(analysis):
        if _g(o, "role") == "primary" and _reliable(o):
            return o
    return None


MAX_SIMILAR = 8  # kütle adımında "benzer nesnelerin hepsi" için üst sınır


def _block_targets(step, analysis) -> list[tuple[str | None, str, list[float]]]:
    """Kütle adımının hedefleri (Öğreticilik adımı):
    - Odak yoksa ve hedef 'bütün kare' çıkıyorsa, özne görsellerde ana nesnenin kendisi kullanılır
      (dev 'bütün kare' elipsi yerine kişinin/nesnenin gerçek şekli çizilebilsin).
    - Odaktaki nesnelerle AYNI etiketi taşıyan diğer güvenilir nesneler de eklenir
      (meyve tabağında 3 meyve değil, bütün armut ve şeftaliler)."""
    tg = _targets(step, analysis)
    if tg and tg[0][0] is None and not _is_scene(analysis):
        p = _primary(analysis)
        if p is not None:
            tg = [(_g(p, "id"), _g(p, "label", ""), _box(_g(p, "bbox")))]
    if not tg or tg[0][0] is None:
        return tg
    labels = {str(lb).lower() for _, lb, _ in tg if lb}
    have = {oid for oid, _, _ in tg}
    for o in _objects(analysis):
        oid = _g(o, "id")
        if len(tg) >= MAX_SIMILAR:
            break
        if oid not in have and _reliable(o) and str(_g(o, "label", "")).lower() in labels and _g(o, "role") != "background":
            tg.append((oid, _g(o, "label", ""), _box(_g(o, "bbox"))))
            have.add(oid)
    return tg


def _simplify(pts: list[list[float]], max_vertices: int = 8) -> list[list[float]]:
    """Kontur noktalarını 5–8 köşeli basit bir taslağa indirger (Douglas–Peucker, saf Python)."""
    def dp(p, eps):
        if len(p) < 3:
            return p
        (x0, y0), (x1, y1) = p[0], p[-1]
        dx, dy = x1 - x0, y1 - y0
        n = (dx * dx + dy * dy) ** 0.5 or 1e-9
        dists = [abs(dy * (x - x0) - dx * (y - y0)) / n for x, y in p[1:-1]]
        i = max(range(len(dists)), key=dists.__getitem__) + 1
        if dists[i - 1] <= eps:
            return [p[0], p[-1]]
        return dp(p[: i + 1], eps)[:-1] + dp(p[i:], eps)
    closed = len(pts) > 2 and pts[0] == pts[-1]
    k = max(range(len(pts)), key=lambda j: (pts[j][0] - pts[0][0]) ** 2 + (pts[j][1] - pts[0][1]) ** 2)

    def run(eps):  # kapalı halka: en uzak noktadan ikiye bölüp iki yarıyı ayrı sadeleştir
        return dp(pts[: k + 1], eps)[:-1] + dp(pts[k:], eps) if closed and 0 < k < len(pts) - 1 else dp(pts, eps)
    eps, out, prev = 0.005, pts, None
    while eps < 0.5:
        out = run(eps)
        n = len(out) - (1 if closed else 0)
        if n <= max_vertices:
            if n < 5 and prev is not None and len(prev) - (1 if closed else 0) <= max_vertices + 4:
                out = prev  # 4 köşeye düştüyse (simetrik şekiller) bir önceki, biraz daha ayrıntılı hâli al
            break
        prev = out
        eps *= 1.12
    return [[_c(x), _c(y)] for x, y in out]


def _role(analysis, oid) -> str:
    return next((str(_g(o, "role", "")) for o in _objects(analysis) if _g(o, "id") == oid), "")


def _overlap_frac(b, other) -> float:
    """b kutusunun ne kadarı other'ın içinde (0..1)."""
    ix = max(0.0, min(b[2], other[2]) - max(b[0], other[0]))
    iy = max(0.0, min(b[3], other[3]) - max(b[1], other[1]))
    a = _area(b)
    return ix * iy / a if a > 0 else 0.0


def _is_part(analysis, oid, b) -> bool:
    """Ana nesnenin bir PARÇASI mı? (ana olmayan ve kutusunun çoğu bir ana nesnenin içinde: bağcık, göz, kalıp)"""
    if analysis is None or _role(analysis, oid) == "primary":
        return False
    for o in _objects(analysis):
        if _g(o, "role") == "primary" and _g(o, "id") != oid and _reliable(o):
            pb = _box(_g(o, "bbox"))
            if _area(pb) > 0.85:  # bütün kareyi kaplayan "ana nesne" (sokak, manzara) kap değildir: içindekiler bütündür
                continue
            if _overlap_frac(b, pb) >= PART_INSIDE:
                return True
    return False


def _is_face_subject(analysis) -> bool:
    return _enum(_g(analysis, "image_type")) in FACE_TYPES


def _feature_boxes(analysis) -> list[list[float]]:
    """Ana nesnenin içinde merkezi olan güvenilir ikincil nesnelerin kutuları (göz, burun, kulak...)."""
    p = _primary(analysis)
    if p is None:
        return []
    pb = _box(_g(p, "bbox"))
    out = []
    for o in _objects(analysis):
        if o is p or not _reliable(o) or _g(o, "role") == "primary":
            continue
        b = _box(_g(o, "bbox"))
        if _inside(_center(b), pb) and _area(b) <= FEATURE_MAX_AREA:
            out.append(b)
    return out


def _focal(analysis) -> list[float]:
    fp = _g(_g(analysis, "composition"), "focal_point", None)
    try:
        return [_c(fp[0]), _c(fp[1])]
    except Exception:
        return [0.5, 0.5]


def _snap_third(p: list[float], tol: float = 0.08) -> list[float]:
    """Odak noktası bir üçte bir kesişimine yakınsa ona yapıştır; değilse olduğu gibi bırak."""
    pts = [[x, y] for x in (1 / 3, 2 / 3) for y in (1 / 3, 2 / 3)]
    best = min(pts, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)
    if abs(best[0] - p[0]) <= tol and abs(best[1] - p[1]) <= tol:
        return [_c(best[0]), _c(best[1])]
    return [_c(p[0]), _c(p[1])]


def _light(analysis) -> tuple[str, list[float], str]:
    """(tür, kaynak konumu, gölge tarafı). tür: 'side' | 'top' | 'front'. taraf: 'left'|'right'|'bottom'."""
    d = str(_g(_g(analysis, "lighting"), "direction", "") or "").lower()
    if "right" in d:
        return "side", [0.88, 0.3 if any(k in d for k in ("low", "side", "horizontal")) else 0.12], "left"
    if "left" in d:
        return "side", [0.12, 0.3 if any(k in d for k in ("low", "side", "horizontal")) else 0.12], "right"
    if any(k in d for k in FRONT_LIGHT):
        return "front", [0.5, 0.06], "bottom"
    return "top", [0.5, 0.08], "bottom"


def _chip(text, anchor, placement="above", index=None) -> Chip:
    return Chip(text=text, index=index, anchor=[_c(anchor[0]), _c(anchor[1])], placement=placement)


def _idx(i: int) -> str:
    return f"{i:02d}"


# ---------------- etiket yerleşimi ----------------
CHIP_H = 0.07


def _chip_rect(ch: Chip, placement: str) -> list[float]:
    """Etiketin kaplayacağı yaklaşık alan (görsel genişliğine oranla)."""
    w = 0.028 * len(ch.text) + (0.08 if ch.index else 0.05)  # dar (dikey) görsellerde de yetecek kadar cömert
    x, y = ch.anchor
    g = 0.01
    if placement == "above":
        return [x - w / 2, y - CHIP_H - g, x + w / 2, y - g]
    if placement == "below":
        return [x - w / 2, y + g, x + w / 2, y + CHIP_H + g]
    if placement == "right":
        return [x + g, y - CHIP_H / 2, x + w + g, y + CHIP_H / 2]
    return [x - w - g, y - CHIP_H / 2, x - g, y + CHIP_H / 2]  # left


def _overlap(a: list[float], b: list[float]) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _in_frame(r: list[float]) -> bool:
    return r[0] >= 0 and r[1] >= 0 and r[2] <= 1 and r[3] <= 1


def _nudge(ch: Chip, placement: str) -> Chip:
    """Etiket kareden taşıyorsa çapasını içeri kaydırır (uzun yazılı, kenardaki etiketler için)."""
    r = _chip_rect(ch, placement)
    dx = -r[0] if r[0] < 0 else (1 - r[2] if r[2] > 1 else 0.0)
    dy = -r[1] if r[1] < 0 else (1 - r[3] if r[3] > 1 else 0.0)
    if not dx and not dy:
        return ch.model_copy(update={"placement": placement})
    a = [_c(ch.anchor[0] + dx), _c(ch.anchor[1] + dy)]
    return ch.model_copy(update={"placement": placement, "anchor": a})


def _tidy_chips(chips: list[Chip]) -> list[Chip]:
    """Etiketleri kareden taşırmadan ve üst üste bindirmeden yerleştirir (sıra korunur, ilk gelen önceliklidir)."""
    placed: list[list[float]] = []
    out = []
    for ch in chips:
        order = [ch.placement] + [p for p in ("above", "below", "right", "left") if p != ch.placement]
        cands = [ch.model_copy(update={"placement": p}) for p in order if _in_frame(_chip_rect(ch, p))]
        cands += [_nudge(ch, p) for p in order]  # sığmayanlar: içeri kaydırılmış halleri
        for k in (1, 2, 3):  # hâlâ çakışıyorsa: bir alt sıraya in (yığın)
            low = ch.model_copy(update={"anchor": [ch.anchor[0], _c(ch.anchor[1] + k * (CHIP_H + 0.01))]})
            cands += [_nudge(low, "below"), _nudge(low, "above")]
        pick = next((c for c in cands if _in_frame(_chip_rect(c, c.placement))
                     and not any(_overlap(_chip_rect(c, c.placement), q) for q in placed)), None)
        if pick is None:  # hiçbiri uymadı: en azından kareden taşmasın
            pick = next((c for c in cands if _in_frame(_chip_rect(c, c.placement))), cands[-1])
        placed.append(_chip_rect(pick, pick.placement))
        out.append(pick)
    return out


# ---------------- adım türü -> geometri ----------------
def _proportion(step, analysis, T, lang):
    tg = _targets(step, analysis)
    if not tg:
        return [], [], None, False
    ub = _union([t[2] for t in tg])
    w, h = _size(ub)
    if _is_scene(analysis):
        items = [Item(kind="grid_thirds", bbox=list(FULL), emphasis="soft")]
        node = _snap_third(_focal(analysis))
        items.append(Item(kind="focus_node", center=node, emphasis="focus"))
        chips = [_chip(T["focus"], node, "above" if node[1] > 0.5 else "below", _idx(1))]
        hy = _g(_g(analysis, "perspective"), "horizon_y", None)
        if isinstance(hy, (int, float)) and 0 <= hy <= 1:
            items.append(Item(kind="horizon_line", style="dashed", points=[[0.02, _c(hy)], [0.98, _c(hy)]]))
            chips.append(_chip(T["horizon"], [0.98, hy], "left"))
        return items, chips, None, False

    # Özne: ana formu (ikincil parçaların kümesi) ve orta ekseni göster.
    items, chips = [], []
    feats = _feature_boxes(analysis)
    if len(feats) >= 2:
        fb = _pad(_union(feats), 0.02)
        ax = _c(_median([_center(b)[0] for b in feats]))
        fc = _center(fb)
        fw, fh = _size(fb)
        items.append(Item(kind="fit_ellipse", center=[ax, fc[1]], radii=[_c(fw / 2), _c(fh / 2)], style="dashed"))
        top, bot = fb[1], fb[3]
        chips.append(_chip(T["main"], [_c(ax - fw / 2), fc[1]], "left", _idx(1)))
    else:
        ax = _center(ub)[0]
        top, bot = ub[1], ub[3]
    items.append(Item(kind="axis_line", points=[[ax, _c(top - 0.02)], [ax, _c(bot + 0.02)]]))
    chips.append(_chip(T["center"], [ax, _c(top - 0.02)], "right"))
    return items, chips, None, False


def _block_in(step, analysis, T, lang, contours=None):
    """Kütle: nesnenin GERÇEK basit şekli (konturdan 5–8 köşeli kesik taslak). Kontur yoksa kutu + elips.
    Benzer nesnelerin hepsi çizilir; etiket yalnız ilk 3'üne (kalabalık olmasın)."""
    items, chips = [], []
    contours = contours or {}
    for i, (oid, label, b) in enumerate(_block_targets(step, analysis), start=1):
        cx, cy = _center(b)
        pts = contours.get(oid) if oid else None
        if pts and len(pts) >= 6:
            items.append(Item(kind="contour_trace", object_id=oid, style="dashed", emphasis="soft",
                              bbox=b, points=_simplify(pts)))
        else:
            w, h = _size(b)
            items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01)))
            if not _is_scene(analysis):  # bina/cephe gibi sahne parçaları köşelidir: elips yanıltır, yalnız kutu
                items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, cy],
                                  radii=[_c(w / 2), _c(h / 2)], style="dashed"))
        if i <= 3:
            name = localize_label(label, lang) if label else T["whole"]
            chips.append(_chip(name, [cx, b[1]], "above", _idx(i)))
    return items, chips, None, False


def needs_perspective(analysis) -> bool:
    """Kaçış noktası aranmalı mı? (sahne türü ya da analiz 'one_point/two_point' perspektif dediyse)"""
    ptype = str(_g(_g(analysis, "perspective"), "type", "") or "").lower()
    return _is_scene(analysis) or "point" in ptype


def focus_box(analysis) -> list[float] | None:
    """Çizgi katmanını özneye odaklamak için ana nesnenin kutusu (sahnelerde ve kareyi kaplayan öznede None)."""
    p = _primary(analysis)
    if p is None or _is_scene(analysis):
        return None
    b = _box(_g(p, "bbox"))
    return b if _area(b) < 0.9 else None


def _perspective_guide(persp, T):
    """Tek noktalı perspektif: kaçış noktası + oradan kareye açılan kaçış çizgileri + göz hizası."""
    vp = [float(v) for v in persp["vp"]]
    items, chips = [], []
    for end in persp.get("rays", [])[:8]:
        items.append(Item(kind="axis_line", style="dashed", points=[[_c(vp[0]), _c(vp[1])], [_c(end[0]), _c(end[1])]]))
    if 0.02 < vp[1] < 0.98:
        items.append(Item(kind="horizon_line", style="dashed", points=[[0.02, _c(vp[1])], [0.98, _c(vp[1])]]))
        chips.append(_chip(T["eye"], [0.98, vp[1]], "left"))
    if 0 <= vp[0] <= 1 and 0 <= vp[1] <= 1:
        items.append(Item(kind="focus_node", center=[_c(vp[0]), _c(vp[1])], emphasis="focus"))
        chips.append(_chip(T["vp"], [_c(vp[0]), _c(vp[1])], "above"))
    return items, chips


def _structure(step, analysis, T, lang, perspective=None):
    if perspective and perspective.get("vp") and _is_scene(analysis):
        items, chips = _perspective_guide(perspective, T)
        return items, chips, None, False
    items, chips = [], []
    tg = _targets(step, analysis)
    if not tg:
        return [], [], None, False
    if len(tg) >= 2 and not _is_face_subject(analysis):
        # Nesneler (iki ayakkabı, meyveler...): ortak simetri ekseni YANILTIR; her nesnenin kendi orta ekseni.
        for i, (oid, _, b) in enumerate(tg):
            items += _own_axis(oid, b)
            items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.005), emphasis="soft"))
            if i == 0:
                chips.append(_chip(T["obj_axis"], [_center(b)[0], max(0.04, b[1] - 0.02)], "above"))
        return items, chips, None, False
    if len(tg) >= 2:
        # Birden çok parça (ör. iki göz + burun): ortak eksen + hiza çizgisi + parça kutuları.
        ub = _union([t[2] for t in tg])
        ax = _c(_median([_center(t[2])[0] for t in tg]))
        items.append(Item(kind="axis_line", points=[[ax, _c(ub[1] - 0.04)], [ax, _c(ub[3] + 0.04)]]))
        chips.append(_chip(T["axis"], [ax, _c(ub[1] - 0.04)], "above"))
        cs = [_center(t[2]) for t in tg]
        pairs = [(i, j) for i in range(len(cs)) for j in range(i + 1, len(cs))]
        i, j = min(pairs, key=lambda p: abs(cs[p[0]][1] - cs[p[1]][1]) - abs(cs[p[0]][0] - cs[p[1]][0]))
        if abs(cs[i][1] - cs[j][1]) < 0.06:  # aynı hizadaki iki parça (göz-göz, teker-teker)
            a, b2 = sorted((cs[i], cs[j]))
            items.append(Item(kind="axis_line", style="dashed", emphasis="soft",
                              points=[[_c(a[0] - 0.04), a[1]], [_c(b2[0] + 0.04), b2[1]]]))
            chips.append(_chip(T["align"], [_c(b2[0] + 0.04), b2[1]], "right"))
        for oid, _, b in tg:
            items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.005), emphasis="soft"))
        return items, chips, None, False

    oid, _, b = tg[0]
    cx, cy = _center(b)
    w, h = _size(b)
    face = _is_face_subject(analysis) or _is_scene(analysis)
    if face:
        items.append(Item(kind="axis_line", object_id=oid,
                          points=[[cx, _c(b[1] - 0.02)], [cx, _c(b[3] + 0.02)]]))
        items.append(Item(kind="axis_line", object_id=oid, style="dashed", emphasis="soft",
                          points=[[_c(cx - w * 0.35), cy], [_c(cx + w * 0.35), cy]]))
    else:
        items += _own_axis(oid, b)
    chips.append(_chip(T["axis"] if face else T["obj_axis"], [cx, max(0.04, b[1] - 0.02)], "right"))
    hy = _g(_g(analysis, "perspective"), "horizon_y", None)
    if isinstance(hy, (int, float)) and 0 <= hy <= 1:
        items.append(Item(kind="horizon_line", style="dashed", points=[[0.02, _c(hy)], [0.98, _c(hy)]]))
        chips.append(_chip(T["horizon"], [0.98, hy], "left"))
    if _is_face_subject(analysis) and 0.15 <= _area(b) < 0.8:  # baş+gövde elipsleri yalnız insan/hayvan öznede
        items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, _c(b[1] + h * 0.28)],
                          radii=[_c(w * 0.32), _c(h * 0.22)], style="dashed"))
        items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, _c(b[1] + h * 0.68)],
                          radii=[_c(w * 0.5), _c(h * 0.30)], style="dashed"))
    return items, chips, None, False


def _own_axis(oid, b) -> list[Item]:
    """Nesnenin kendi orta ekseni: uzun kenarı boyunca düz çizgi + kısa kenarda kesik yardımcı çizgi."""
    cx, cy = _center(b)
    w, h = _size(b)
    if w > h * 1.15:  # yatay duran nesne
        main = [[_c(b[0] - 0.02), cy], [_c(b[2] + 0.02), cy]]
        cross = [[cx, _c(cy - h * 0.35)], [cx, _c(cy + h * 0.35)]]
    else:
        main = [[cx, _c(b[1] - 0.02)], [cx, _c(b[3] + 0.02)]]
        cross = [[_c(cx - w * 0.35), cy], [_c(cx + w * 0.35), cy]]
    return [Item(kind="axis_line", object_id=oid, points=main),
            Item(kind="axis_line", object_id=oid, style="dashed", emphasis="soft", points=cross)]


def _touches_neighbor(analysis, oid, b) -> bool:
    """Kutusu, görseldeki BAŞKA bir bütün nesnenin kutusuyla çakışıyor mu? (yan yana iki ayakkabı gibi)
    Böyle nesnelerde otomatik dış hat (GrabCut) komşunun bir kısmını alıp bir kısmını almıyor: güvenilmez.
    Kullanıcı kararı 2026-11-08: o durumda dış hat çizilmez, yalnız bölge gösterilir."""
    if analysis is None:
        return False
    for o in _objects(analysis):
        other = _g(o, "id")
        if other == oid or not _reliable(o):
            continue
        ob = _box(_g(o, "bbox"))
        if _area(ob) < MIN_TRACE_AREA or _area(ob) > 0.85 or _is_part(analysis, other, ob):
            continue
        fa, fb = _overlap_frac(b, ob), _overlap_frac(ob, b)
        if 0.03 <= max(fa, fb) and fa < PART_INSIDE and fb < PART_INSIDE:  # kesişiyor ama biri ötekinin içinde değil
            return True
    return False


def _trace_targets(tg, analysis=None) -> list:
    """Dış hattı izlenecek BÜTÜN nesneler (parça değil, komşusuyla çakışmayan): önce ana nesneler; en çok MAX_TRACE."""
    ok = [t for t in tg if t[0] is not None and _area(t[2]) >= MIN_TRACE_AREA and not _is_part(analysis, t[0], t[2])
          and not _touches_neighbor(analysis, t[0], t[2])]
    ok.sort(key=lambda t: (_role(analysis, t[0]) != "primary", -_area(t[2])))
    # Kutuları üst üste binen nesnelerde GrabCut ötekinin parçasını da alır (yanlış hat): yalnız ilki izlenir.
    out = []
    for t in ok:
        if all(_overlap_frac(t[2], o[2]) < TRACE_OVERLAP and _overlap_frac(o[2], t[2]) < TRACE_OVERLAP for o in out):
            out.append(t)
    return out[:MAX_TRACE]


def _trace_target(tg, analysis=None):
    """Dış hattı izlenecek hedef: parça yerine BÜTÜN (önce ana nesne, sonra en büyüğü). Hepsi küçükse None."""
    ok = _trace_targets(tg, analysis)
    return ok[0] if ok else None


def _contour(step, analysis, T, lang, contours=None):
    """CV'nin bulduğu gerçek dış hat varsa onu ışıldat; yoksa dikdörtgen 'kontur' çizme (bölge + başlangıç)."""
    tg = _targets(step, analysis)
    if not tg or tg[0][0] is None:
        return [], [], None, False
    dim = _pad(_union([t[2] for t in tg]), 0.04)
    wholes = _trace_targets(tg, analysis)
    if not wholes:
        # Uydurma dış hat yok; her hedefi yumuşak kutuyla göster. Hepsi parçaysa (göz, bağcık) "bu parçaların dış hattı",
        # içlerinde komşusuyla çakışan BÜTÜN nesne varsa (yan yana ayakkabılar) "dış hattı bu bölgede çiz".
        items = [Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft") for oid, _, b in tg]
        ub = _union([t[2] for t in tg])
        only_parts = all(oid is None or _is_part(analysis, oid, b) or _area(b) < MIN_TRACE_AREA for oid, _, b in tg)
        return items, [_chip(T["parts"] if only_parts else T["outline"], [_center(ub)[0], ub[1]], "above")], dim, False
    items, chips, traced = [], [], []
    for oid, _, b in wholes:
        pts = (contours or {}).get(oid)
        if pts and len(pts) >= 6:
            pts = [[_c(x), _c(y)] for x, y in pts]
            items.append(Item(kind="contour_trace", object_id=oid, bbox=b, points=pts, emphasis="focus"))
            traced.append((oid, b, pts))
        else:
            items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft"))
    for oid, _, b in tg:  # izlenmeyen öteki odak nesneleri (çakışan bütünler, parçalar): yalnız yer, yumuşak kutu
        if oid is not None and all(oid != w[0] for w in wholes):
            items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft"))
    if traced:
        # "buradan başla" noktası KONMAZ (kullanıcı geri bildirimi 2026-11-08: hep yanlış yere düşüyordu; dış hatta
        # tek doğru başlangıç yoktur). Yalnız "tek akıcı çizgi" hatırlatması, çizginin en sağ noktasında.
        oid, b, pts = traced[0]
        side = max(pts, key=lambda p: p[0])
        chips = [_chip(T["one_line"], side, "right")]
        all_pts = [p for _, _, ps in traced for p in ps]
        return items, chips, _pad(_union([dim, _union([[p[0], p[1], p[0], p[1]] for p in all_pts])]), 0.0), False
    # Güvenilir kontur bulunamadı: uydurma "buradan başla" noktası koyma, yalnız bölgeyi göster.
    b = wholes[0][2]
    return items, [_chip(T["outline"], [_center(b)[0], b[1]], "below")], dim, False


def _detail(step, analysis, T, lang, key="detail"):
    tg = _targets(step, analysis)
    if not tg or tg[0][0] is None:
        return [], [], None, False
    items, chips = [], []
    for oid, _, b in tg:
        items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft"))
    ub = _union([t[2] for t in tg])
    chips.append(_chip(T[key], [_center(ub)[0], ub[1]], "above"))
    return items, chips, _pad(ub, 0.03), False


def _texture(step, analysis, T, lang):
    return _detail(step, analysis, T, lang, key="texture")


def _poly_center(pts) -> list[float]:
    return [_c(sum(p[0] for p in pts) / len(pts)), _c(sum(p[1] for p in pts) / len(pts))]


def _value(step, analysis, T, lang, tones=None):
    tg = _targets(step, analysis)
    if not tg:
        return [], [], None, True
    if tones and (tones.get("mid") or tones.get("dark")):
        out = _value_regions(tg, analysis, T, tones)
        if out is not None:
            return out
    items, chips = [], []
    kind, src, shade = _light(analysis)
    ub = _union([t[2] for t in tg])
    if kind == "front":
        chips.append(_chip(T["light_front"], src, "below"))
    else:
        cx, cy = _center(ub)
        tip = [_c(src[0] + (cx - src[0]) * 0.55), _c(src[1] + (cy - src[1]) * 0.55)]
        items.append(Item(kind="light_arrow", points=[[_c(src[0]), _c(src[1])], tip], emphasis="focus"))
        chips.append(_chip(T["light"], src, "right" if src[0] < 0.5 else "left"))
    first = None
    for oid, _, b in tg:
        if shade == "bottom" and _area(b) >= SMALL_SHADE_AREA:
            continue  # ör. bütün kişinin "alt kısmı" süveter olur: anlamsız, çizme
        cx, cy = _center(b)
        w, h = _size(b)
        if shade == "right":
            hb = [_c(cx + w * 0.05), b[1], b[2], b[3]]
        elif shade == "left":
            hb = [b[0], b[1], _c(cx - w * 0.05), b[3]]
        else:  # alt kısım: göz altı, burun altı, çene altı...
            hb = [b[0], _c(b[3] - h * 0.35), b[2], b[3]]
        hb = _box(hb)
        items.append(Item(kind="shade_hatch", object_id=oid, bbox=hb))
        first = first or hb
    if first:
        chips.append(_chip(T["shade"], [_center(first)[0], first[3]], "below"))
    return items, chips, None, True


def _value_regions(tg, analysis, T, tones):
    """Gerçek ton bölgeleri (app.vision.tone_regions; 2026-11-25): ışık oku + "gölge tonu" (orta ve koyu her yer,
    hafif tarama) + "en koyu" (çapraz tarama). Kutuyla tahmin edilen yarım-kutu gölgelerin yerini alır.
    Hedef bölgesine (biraz genişletilmiş) DOKUNAN bölgeler alınır: adım "göz altları" gibi küçük parçaları anlatsa da
    o parçaları içine alan bölge gösterilir (2026-11-29: merkez şartı kedide her bölgeyi eliyordu). Hiç kalmazsa None."""
    ub = _union([t[2] for t in tg])
    area = _pad(ub, 0.05)

    def touches(r):
        pts = r.get("points") or []
        if len(pts) < 3:
            return False
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs) < area[2] and max(xs) > area[0] and min(ys) < area[3] and max(ys) > area[1]
    keep = lambda rs: [r for r in rs if touches(r)]  # noqa: E731
    mids, darks = keep(tones.get("mid") or []), keep(tones.get("dark") or [])
    if not mids and not darks:
        return None
    items, chips = [], []
    kind, src, _shade = _light(analysis)
    if kind == "front":
        chips.append(_chip(T["light_front"], src, "below"))
    else:
        cx, cy = _center(ub)
        tip = [_c(src[0] + (cx - src[0]) * 0.55), _c(src[1] + (cy - src[1]) * 0.55)]
        items.append(Item(kind="light_arrow", points=[[_c(src[0]), _c(src[1])], tip], emphasis="focus"))
        chips.append(_chip(T["light"], src, "right" if src[0] < 0.5 else "left"))
    # Bölgenin iç boşlukları ayrı "tone_hole" ögesi (aynı object_id): uygulama taramayı boşluklarda keser.
    # (Eski uygulama sürümü tone_hole'u tanımaz, atlar; bölge yine çizilir.)
    for key, regions, emph in (("mid", mids, "soft"), ("dark", darks, "focus")):
        for n, r in enumerate(regions):
            rid = f"tone_{key}_{n + 1}"
            items.append(Item(kind="tone_region", object_id=rid, text=key, style="dashed", emphasis=emph,
                              points=[[_c(x), _c(y)] for x, y in r["points"]]))
            for hole in r.get("holes") or []:
                items.append(Item(kind="tone_hole", object_id=rid, text=key,
                                  points=[[_c(x), _c(y)] for x, y in hole]))
    if darks:
        top = min(darks[0]["points"], key=lambda q: q[1])
        chips.append(_chip(T["dark_area"], top, "above"))
    if mids:
        bottom = max(mids[0]["points"], key=lambda q: q[1])
        chips.append(_chip(T["mid_area"], bottom, "below"))
    return items, chips, None, True


def _color(step, analysis, T, lang):
    tg = _targets(step, analysis)
    if not tg:
        return [], [], None, False
    items = [Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft") for oid, _, b in tg]
    return items, [], _pad(_union([t[2] for t in tg]), 0.04), False


def _finish(step, analysis, T, lang):
    """Son kontrol bir kontrol listesidir: nesnelere değil, alt şeride dizilir."""
    items = [Item(kind="corner_marks", bbox=[0.03, 0.03, 0.97, 0.97])]
    chips = []
    names = [T["ratio"], T["edge"], T["tone"]]
    for i, x in enumerate((0.22, 0.5, 0.78)):
        c = [x, 0.9]
        items.append(Item(kind="check_nodes", center=c, text=str(i + 1)))
        chips.append(_chip(names[i], c, "above", _idx(i + 1)))
    return items, chips, None, False


def _setup(step, analysis, T, lang):
    return [], [], None, False


BUILDERS = {
    "setup": _setup, "proportion": _proportion, "block_in": _block_in, "structure": _structure,
    "contour": _contour, "detail": _detail, "texture": _texture, "value": _value,
    "color": _color, "finish": _finish,
}


def contour_targets(plan, analysis) -> dict[str, list[float]]:
    """Kontur adımlarının izlenecek nesneleri: {nesne_id: kutu}. Görüntü işleme (app.vision.contour) bunlara bakar."""
    out = {}
    for s in plan.steps:
        if s.step_type == "contour":
            for oid, _, b in _trace_targets(_targets(s, analysis), analysis):
                out[oid] = b
        elif s.step_type == "block_in":  # kütle adımı da gerçek şekil ister
            for oid, _, b in _block_targets(s, analysis):
                if oid is not None and _area(b) >= MIN_TRACE_AREA:  # kaba kesik şekil: komşu kuralı uygulanmaz
                    out[oid] = b
    return out


def build_overlays(plan, analysis, contours: dict[str, list[list[float]]] | None = None,
                   perspective: dict | None = None, tones: dict | None = None) -> OverlayPack:
    """contours: isteğe bağlı {nesne_id: [[x, y], ...]} (app.vision.contour.trace_objects çıktısı).
    Verilmezse kontur adımı yalnız bölge + başlangıç noktası gösterir.
    perspective: isteğe bağlı {"vp": [x, y], "rays": [[x, y], ...]} (app.vision.perspective.vanishing_point);
    sahnelerde yapı adımı kaçış noktası + kaçış çizgileri + göz hizası gösterir.
    tones: isteğe bağlı {"mid": [çokgen...], "dark": [çokgen...]} (app.vision.tone_regions.tone_regions);
    verilirse ton adımı gerçek ton bölgelerini gösterir, verilmezse eski yarım-kutu gölgeleri."""
    lang = plan.language if plan.language in TEXT else "en"
    T = TEXT[lang]
    steps = []
    for s in plan.steps:
        fn = BUILDERS.get(s.step_type, _setup)
        if fn in (_contour, _block_in):
            items, chips, dim, tone = fn(s, analysis, T, lang, contours)
        elif fn is _structure:
            items, chips, dim, tone = _structure(s, analysis, T, lang, perspective)
        elif fn is _value:
            items, chips, dim, tone = _value(s, analysis, T, lang, tones)
        else:
            items, chips, dim, tone = fn(s, analysis, T, lang)
        steps.append(StepOverlay(
            step_index=s.index, step_type=s.step_type, guide_layer=s.guide_layer,
            items=items, chips=_tidy_chips(chips), dim_outside=dim, tone_strip=tone,
            proximity_glow=bool(items),
        ))
    return OverlayPack(language=lang, steps=steps)
