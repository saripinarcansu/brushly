"""overlay_builder: plan + analiz -> adım başına rehber çizgisi geometrisi.

İlke: "LLM önerir, kod doğrular/türetir." Model hiçbir koordinat yazmaz; bu dosya
adım türünden (StepType), odak nesnelerinin kutularından ve ışık yönünden geometri türetir.
Aynı girdi her zaman aynı çıktıyı verir (rastlantı yok), bu yüzden testi kolaydır.

Analiz nesnesine "duck typing" ile bakar: objects[].id/role/label/bbox, image_type,
composition.focal_point, lighting.direction, perspective.horizon_y (varsa).
"""
from __future__ import annotations

from typing import Any

from app.ai.overlay.labels import localize_label
from app.ai.schemas.overlay import Chip, Item, OverlayPack, StepOverlay

FULL = [0.0, 0.0, 1.0, 1.0]
SCENE_LIKE = {"architecture", "landscape", "cityscape", "interior"}  # iç elips çizilmez

TEXT = {
    "tr": {
        "focus": "Odak noktası", "ratio": "oran", "edge": "kenar", "tone": "ton",
        "start": "buradan başla", "one_line": "tek akıcı çizgi", "axis": "dikey eksen",
        "horizon": "ufuk çizgisi", "light": "ışık yönü", "shade": "gölge düşen alan",
        "detail": "buraya odaklan", "texture": "dokuyu burada çalış", "whole": "bütün kare",
    },
    "en": {
        "focus": "Focal point", "ratio": "proportion", "edge": "edge", "tone": "tone",
        "start": "start here", "one_line": "one flowing line", "axis": "vertical axis",
        "horizon": "horizon line", "light": "light direction", "shade": "shadow area",
        "detail": "focus here", "texture": "work the texture here", "whole": "whole frame",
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


def _g(obj: Any, name: str, default=None):
    return getattr(obj, name, default) if obj is not None else default


def _enum(v) -> str:
    return str(getattr(v, "value", v) or "").lower()


# ---------------- hedef nesneler ----------------
def _objects(analysis) -> list:
    return list(_g(analysis, "objects", []) or [])


def _targets(step, analysis) -> list[tuple[str | None, str, list[float]]]:
    """(id, ad, kutu) listesi, en çok 3. Odak yoksa baskın nesne; o da bütün kareyse bütün kare."""
    objs = {_g(o, "id"): o for o in _objects(analysis)}
    found = []
    for oid in _g(step, "focus_object_ids", []) or []:
        o = objs.get(oid)
        if o is not None:
            found.append((oid, _g(o, "label", ""), _box(_g(o, "bbox"))))
    if found:
        return found[:3]
    prim = [o for o in objs.values() if _g(o, "role") == "primary"] or list(objs.values())
    if prim:
        o = prim[0]
        b = _box(_g(o, "bbox"))
        if _area(b) <= 0.85:
            return [(_g(o, "id"), _g(o, "label", ""), b)]
    return [(None, "", list(FULL))]


def _focal(analysis) -> list[float]:
    fp = _g(_g(analysis, "composition"), "focal_point", None)
    try:
        return [_c(fp[0]), _c(fp[1])]
    except Exception:
        return [0.5, 0.5]


def _nearest_third(p: list[float]) -> list[float]:
    pts = [[x, y] for x in (1 / 3, 2 / 3) for y in (1 / 3, 2 / 3)]
    best = min(pts, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)
    return [_c(best[0]), _c(best[1])]


def _light_source(analysis) -> tuple[list[float], str]:
    """Işık kaynağı konumu ve gölgenin düştüğü taraf ('left'|'right'|'bottom')."""
    d = str(_g(_g(analysis, "lighting"), "direction", "") or "").lower()
    x, y = 0.12, 0.12  # bilinmiyorsa sol üst
    if "right" in d:
        x = 0.88
    elif "left" in d:
        x = 0.12
    elif any(k in d for k in ("front", "back", "top", "above", "overhead", "diffuse", "flat")):
        x = 0.5
    if any(k in d for k in ("low", "side", "horizontal")) and ("left" in d or "right" in d):
        y = 0.3
    shade = "right" if x < 0.4 else "left" if x > 0.6 else "bottom"
    return [x, y], shade


def _chip(text, anchor, placement="above", index=None) -> Chip:
    return Chip(text=text, index=index, anchor=[_c(anchor[0]), _c(anchor[1])], placement=placement)


def _idx(i: int) -> str:
    return f"{i:02d}"


# ---------------- adım türü -> geometri ----------------
def _proportion(step, analysis, T, lang):
    tg = _targets(step, analysis)
    ub = _union([t[2] for t in tg])
    w, h = _size(ub)
    items = [
        Item(kind="grid_thirds", bbox=list(FULL), emphasis="soft"),
        Item(kind="center_cross", center=_center(ub), radii=[0.04, 0.04], style="dashed", emphasis="soft"),
    ]
    if _area(ub) < 0.9:
        items.append(Item(kind="measure_bracket", bbox=ub, text=f"{round(w * 100)}% × {round(h * 100)}%"))
    node = _nearest_third(_focal(analysis))
    items.append(Item(kind="focus_node", center=node, emphasis="focus"))
    place = "above" if node[1] > 0.5 else "below"
    chips = [_chip(T["focus"], node, place, _idx(1))]
    return items, chips, None, False


def _block_in(step, analysis, T, lang):
    items, chips = [], []
    inner = _enum(_g(analysis, "image_type")) not in SCENE_LIKE
    for i, (oid, label, b) in enumerate(_targets(step, analysis), start=1):
        items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01)))
        cx, cy = _center(b)
        w, h = _size(b)
        items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, cy],
                          radii=[_c(w / 2), _c(h / 2)], style="dashed"))
        if inner and _area(b) < 0.8:
            items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, cy],
                              radii=[_c(w * 0.22), _c(h / 2)], style="dashed", emphasis="soft"))
        name = localize_label(label, lang) if label else T["whole"]
        chips.append(_chip(name, [cx, b[1]], "above", _idx(i)))
    return items, chips, None, False


def _structure(step, analysis, T, lang):
    items, chips = [], []
    oid, _, b = _targets(step, analysis)[0]
    cx, cy = _center(b)
    w, h = _size(b)
    items.append(Item(kind="axis_line", object_id=oid,
                      points=[[cx, _c(b[1] - 0.02)], [cx, _c(b[3] + 0.02)]]))
    items.append(Item(kind="axis_line", object_id=oid, style="dashed", emphasis="soft",
                      points=[[_c(cx - w * 0.35), cy], [_c(cx + w * 0.35), cy]]))
    chips.append(_chip(T["axis"], [cx, max(0.04, b[1] - 0.02)], "right"))
    hy = _g(_g(analysis, "perspective"), "horizon_y", None)
    if isinstance(hy, (int, float)) and 0 <= hy <= 1:
        items.append(Item(kind="horizon_line", style="dashed", points=[[0.02, _c(hy)], [0.98, _c(hy)]]))
        chips.append(_chip(T["horizon"], [0.98, hy], "left"))
    if _enum(_g(analysis, "image_type")) not in SCENE_LIKE and _area(b) < 0.8:
        items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, _c(b[1] + h * 0.28)],
                          radii=[_c(w * 0.32), _c(h * 0.22)], style="dashed"))
        items.append(Item(kind="fit_ellipse", object_id=oid, center=[cx, _c(b[1] + h * 0.68)],
                          radii=[_c(w * 0.5), _c(h * 0.30)], style="dashed"))
    return items, chips, None, False


def _contour(step, analysis, T, lang):
    items, chips = [], []
    oid, _, b = _targets(step, analysis)[0]
    cx, _cy = _center(b)
    items.append(Item(kind="contour_trace", object_id=oid, bbox=b, emphasis="focus"))
    start = [cx, b[1]]
    items.append(Item(kind="focus_node", center=start, emphasis="focus"))
    chips.append(_chip(T["start"], start, "above"))
    chips.append(_chip(T["one_line"], [b[2], _center(b)[1]], "left"))
    return items, chips, _pad(b, 0.04), False


def _detail(step, analysis, T, lang, key="detail"):
    items, chips = [], []
    oid, _, b = _targets(step, analysis)[0]
    items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft"))
    chips.append(_chip(T[key], [_center(b)[0], b[1]], "above"))
    return items, chips, _pad(b, 0.03), False


def _texture(step, analysis, T, lang):
    return _detail(step, analysis, T, lang, key="texture")


def _value(step, analysis, T, lang):
    items, chips = [], []
    oid, _, b = _targets(step, analysis)[0]
    src, shade = _light_source(analysis)
    cx, cy = _center(b)
    tip = [_c(src[0] + (cx - src[0]) * 0.55), _c(src[1] + (cy - src[1]) * 0.55)]
    items.append(Item(kind="light_arrow", points=[[_c(src[0]), _c(src[1])], tip], emphasis="focus"))
    w, h = _size(b)
    if shade == "right":
        hb = [_c(cx + w * 0.05), b[1], b[2], b[3]]
    elif shade == "left":
        hb = [b[0], b[1], _c(cx - w * 0.05), b[3]]
    else:
        hb = [b[0], _c(cy + h * 0.12), b[2], b[3]]
    items.append(Item(kind="shade_hatch", object_id=oid, bbox=_box(hb)))
    chips.append(_chip(T["light"], src, "right"))
    chips.append(_chip(T["shade"], [_center(hb)[0], hb[3]], "above"))
    return items, chips, None, True


def _color(step, analysis, T, lang):
    items = []
    tg = _targets(step, analysis)
    for oid, _, b in tg:
        items.append(Item(kind="box_handles", object_id=oid, bbox=_pad(b, 0.01), emphasis="soft"))
    return items, [], _pad(_union([t[2] for t in tg]), 0.04), False


def _finish(step, analysis, T, lang):
    items = [Item(kind="corner_marks", bbox=[0.03, 0.03, 0.97, 0.97])]
    chips = []
    objs = sorted(_objects(analysis), key=lambda o: -_area(_box(_g(o, "bbox"))))
    tg = _targets(step, analysis)
    pts = [(t[0], _center(t[2])) for t in tg]
    for o in objs:  # 3 noktaya tamamla (en büyük nesnelerden)
        if len(pts) >= 3:
            break
        c = _center(_box(_g(o, "bbox")))
        if all(abs(c[0] - p[1][0]) + abs(c[1] - p[1][1]) > 0.08 for p in pts):
            pts.append((_g(o, "id"), c))
    names = [T["ratio"], T["edge"], T["tone"]]
    for i, (oid, c) in enumerate(pts[:3]):
        items.append(Item(kind="check_nodes", object_id=oid, center=c, text=str(i + 1)))
        chips.append(_chip(names[i], c, ("right", "below", "above")[i], _idx(i + 1)))  # yan yana düşenler çakışmasın
    return items, chips, None, False


def _setup(step, analysis, T, lang):
    return [], [], None, False


BUILDERS = {
    "setup": _setup, "proportion": _proportion, "block_in": _block_in, "structure": _structure,
    "contour": _contour, "detail": _detail, "texture": _texture, "value": _value,
    "color": _color, "finish": _finish,
}


def build_overlays(plan, analysis) -> OverlayPack:
    lang = plan.language if plan.language in TEXT else "en"
    T = TEXT[lang]
    steps = []
    for s in plan.steps:
        fn = BUILDERS.get(s.step_type, _setup)
        items, chips, dim, tone = fn(s, analysis, T, lang)
        steps.append(StepOverlay(
            step_index=s.index, step_type=s.step_type, guide_layer=s.guide_layer,
            items=items, chips=chips, dim_outside=dim, tone_strip=tone,
            proximity_glow=bool(items),
        ))
    return OverlayPack(language=lang, steps=steps)
