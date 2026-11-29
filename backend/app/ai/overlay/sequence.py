"""Öğreticilik 3. tur: "Nasıl çizilir?" sırası (2026-11-25).

Her adımın rehber ögeleri (items) birkaç AŞAMAYA bölünür: hangi çizgi önce, hangisi sonra çizilir ve her
aşamada kısa bir "nasıl" notu. Uygulama ▶ düğmesiyle aşamaları sırayla, yavaşça çizer (GuideStage).
KOD üretir (AI yok, para yok); aynı girdi her zaman aynı sırayı verir.

Kurallar (ressamların genel yolu): büyükten küçüğe · önce yerleşim/eksen, sonra şekil · çok hafif başla ·
dış hat tek akıcı çizgiyle · ton: önce ışığı bul, sonra gölge tarafı, en koyular en son.
Çıktı: [{"items": [öge sırası...], "text": "..."}]; öge numaraları StepOverlay.items içindeki sıradır.
lesson.json'da her adımın overlay'ine "sequence" olarak yazılır (app/lessons/assemble.py; OverlayPack şeması değişmedi).
Metinsiz aşama yok; ögesiz (yalnız metin) aşama olabilir (ör. "en koyuları en son koyulaştır").
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

MAX_STAGES = 4
SCENE_OR_FACE = {"portrait", "animal", "architecture", "landscape", "cityscape", "interior"}


@dataclass
class Stage:
    items: list[int] = field(default_factory=list)
    text: str = ""

T = {
    "tr": {
        "grid": "Kâğıdı çok hafif iki dikey, iki yatay çizgiyle üçe böl.",
        "node": "Ana konuyu bu kesişime yerleştir; ilk bakış buraya gelir.",
        "horizon": "Ufku düz ve yatay çiz; kâğıdın tam ortasına koyma.",
        "main_ellipse": "Ana formu çok hafif bir elipsle yerleştir; bastırma, sonra silebilmelisin.",
        "center_axis": "Ortadan geçen dikey çizgiyi çiz: sağ ve sol bu çizgiye göre dengelenir.",
        "block_first": "Önce en büyük şekli birkaç düz çizgiyle kabaca çiz; ayrıntıya girme.",
        "block_next": "Sonra yanındaki şekli ekle; boyunu ve yerini ilkiyle karşılaştır.",
        "block_more": "Sıradaki şekli de ekle; şekiller arasındaki boşluklara bak.",
        "block_rest": "Kalan benzer şekilleri de aynı yolla, kaba çizgilerle ekle.",
        "eye_level": "Göz hizasını yatay bir çizgiyle çiz.",
        "vp": "Kaçış noktasını bu çizginin üstünde işaretle.",
        "rays": "Kaçış noktasından cetvelle çizgiler aç; bina kenarları bunlara uyar.",
        "axis": "Önce dikey orta ekseni çiz: şekil bu çizginin iki yanına dengeli oturur.",
        "cross": "Sonra yatay yardımcı çizgiyi çiz; karşılıklı parçalar bu hizada durur.",
        "ellipses": "Baş ve gövdeyi iki hafif elipsle yerleştir.",
        "parts_axis": "Parçaların ortak eksenini çiz.",
        "align": "Aynı hizadaki parçaları bu çizgiyle bağla; ikisi aynı yükseklikte olmalı.",
        "parts_boxes": "Parçaları bu bölgelere küçük, hafif şekillerle yerleştir.",
        "obj_axis": "Nesnenin orta eksenini uzun kenarı boyunca çiz; kesik çizgi genişliğini gösterir.",
        "obj_axis_next": "Sonraki nesnenin eksenini de aynı yolla çiz; boylarını karşılaştır.",
        "trace": "Dış hattı yavaşça izle: kalemi az kaldır, tek akıcı çizgiyle git.",
        "trace_next": "Sonraki dış hattı da aynı yolla izle.",
        "outline_box": "Bu bölgenin dış hattını bakarak çiz: önce uzun, sakin kenarlar, sonra kıvrımlar.",
        "detail": "Bu bölgedeki ayrıntıyı çiz: önce büyük şekiller, sonra küçükler.",
        "detail_next": "Sonra bu bölgeye geç; aynı sırayla ilerle.",
        "texture": "Dokuyu küçük, aynı yöne giden çizgilerle çalış; her yeri doldurma.",
        "light": "Işığın nereden geldiğini bul: gölgeler karşı tarafa düşer.",
        "light_front": "Işık önden geliyor: gölgeler yumuşak, çoğu parçaların altında.",
        "shade": "Gölge taraflarını hafif ve aynı yöne giden çizgilerle tarayarak başlat.",
        "darkest": "En koyu yerleri katman katman koyulaştır; en açık yerler kâğıdın beyazı kalsın.",
        "tone_mid": "Önce gölgede kalan her yeri{pen} çok hafif, aynı yöne giden çizgilerle tara.",
        "tone_dark": "Sonra en koyu yerlerin üstünden{pen} ikinci kat geç; katman katman koyulaştır.",
        "tone_paper": "Taranmayan yerlere dokunma: ışık oraya vuruyor, kâğıdın beyazı kalsın.",
        "with": " {p} ile",
        "check_ratio": "Oran: çizimini referansla yan yana koy, büyük oranları karşılaştır.",
        "check_edge": "Kenarlar: önemli kenarları netleştir, gereksiz yardımcı çizgileri sil.",
        "check_tone": "Ton: en koyu ve en açık yerler referanstaki gibi mi?",
        "region": "Bu bölgeyi çalış.",
    },
    "en": {
        "grid": "Divide the paper into thirds with two light vertical and two light horizontal lines.",
        "node": "Place the main subject on this intersection; the eye lands here first.",
        "horizon": "Draw the horizon straight and level; avoid the exact middle.",
        "main_ellipse": "Place the main form with a very light ellipse; do not press.",
        "center_axis": "Draw the vertical center line: left and right balance on it.",
        "block_first": "First block in the biggest shape with a few straight lines; no details yet.",
        "block_next": "Then add the next shape; compare its size and place with the first.",
        "block_more": "Add the next shape too; look at the gaps between shapes.",
        "block_rest": "Add the remaining similar shapes the same rough way.",
        "eye_level": "Draw the eye level as a horizontal line.",
        "vp": "Mark the vanishing point on this line.",
        "rays": "Draw lines out of the vanishing point with a ruler; building edges follow them.",
        "axis": "First draw the vertical center axis: the shape sits balanced on both sides.",
        "cross": "Then draw the horizontal helper line; paired parts sit on it.",
        "ellipses": "Place the head and body with two light ellipses.",
        "parts_axis": "Draw the shared axis of the parts.",
        "align": "Connect parts at the same height with this line.",
        "parts_boxes": "Place the parts in these areas with small, light shapes.",
        "obj_axis": "Draw the object's center axis along its long side; the dashed line shows its width.",
        "obj_axis_next": "Draw the next object's axis the same way; compare their heights.",
        "trace": "Trace the outline slowly: lift the pencil rarely, one flowing line.",
        "trace_next": "Trace the next outline the same way.",
        "outline_box": "Draw the outline of this area by looking: long calm edges first, then curves.",
        "detail": "Draw the details here: big shapes first, then small ones.",
        "detail_next": "Then move to this area in the same order.",
        "texture": "Work the texture with small strokes in one direction; do not fill everything.",
        "light": "Find where the light comes from: shadows fall on the opposite side.",
        "light_front": "Light comes from the front: shadows are soft, mostly under the parts.",
        "shade": "Start the shadow sides with light hatching in one direction.",
        "darkest": "Darken the darkest areas layer by layer; keep the lightest areas paper white.",
        "tone_mid": "First hatch every shadowed area very lightly{pen}, strokes in one direction.",
        "tone_dark": "Then go over the darkest areas again{pen}; build them up layer by layer.",
        "tone_paper": "Leave the untouched areas alone: the light hits there, keep the paper white.",
        "with": " with {p}",
        "check_ratio": "Proportion: put your drawing next to the reference and compare.",
        "check_edge": "Edges: sharpen the important edges, erase helper lines.",
        "check_tone": "Tone: are the darkest and lightest areas like the reference?",
        "region": "Work on this area.",
    },
}


def _area(b) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]) if b else 0.0


def _groups_by_object(items: list[Any], idx: list[int]) -> list[list[int]]:
    """Aynı nesneye ait ögeleri bir arada tutar (ilk görünüş sırasıyla)."""
    order: list[str] = []
    groups: dict[str, list[int]] = {}
    for i in idx:
        key = items[i].object_id or f"_{i}"
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(i)
    return [groups[k] for k in order]


def _gbox(items, group):
    boxes = [items[i].bbox for i in group if items[i].bbox]
    if not boxes:
        return None
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def _cap(stages: list[Stage], rest_text: str) -> list[Stage]:
    """En çok MAX_STAGES aşama: fazlası sonuncuda toplanır."""
    if len(stages) <= MAX_STAGES:
        return stages
    head = stages[:MAX_STAGES - 1]
    tail = [i for s in stages[MAX_STAGES - 1:] for i in s.items]
    return head + [Stage(items=tail, text=rest_text)]


def _build(step_type: str, items: list[Any], lang: str = "tr", face: bool = False,
           pencils: dict | None = None) -> list[Stage]:
    L = T.get(lang, T["en"])
    if not items or step_type in ("setup", "color"):
        return []
    of = lambda *kinds: [i for i, it in enumerate(items) if it.kind in kinds]  # noqa: E731
    stages: list[Stage] = []

    def add(idx, text):
        if idx or text:
            stages.append(Stage(items=list(idx), text=text))

    if step_type == "proportion":
        if of("grid_thirds"):  # sahne
            add(of("grid_thirds"), L["grid"])
            if of("focus_node"):
                add(of("focus_node"), L["node"])
            if of("horizon_line"):
                add(of("horizon_line"), L["horizon"])
        else:
            if of("fit_ellipse"):
                add(of("fit_ellipse"), L["main_ellipse"])
            if of("axis_line"):
                add(of("axis_line"), L["center_axis"])

    elif step_type == "block_in":
        groups = _groups_by_object(items, of("contour_trace", "box_handles", "fit_ellipse"))
        groups.sort(key=lambda g: -_area(_gbox(items, g)))  # büyükten küçüğe
        for n, g in enumerate(groups):
            add(g, L["block_first"] if n == 0 else L["block_next"] if n == 1 else L["block_more"])
        return _cap(stages, L["block_rest"])

    elif step_type == "structure":
        if of("focus_node") and of("horizon_line"):  # perspektif rehberi
            add(of("horizon_line"), L["eye_level"])
            add(of("focus_node"), L["vp"])
            add(of("axis_line"), L["rays"])
        else:
            solid_axes = [i for i in of("axis_line") if items[i].style != "dashed"]
            dashed_axes = [i for i in of("axis_line") if items[i].style == "dashed"]
            boxes = of("box_handles")
            per_object = len({items[i].object_id for i in solid_axes if items[i].object_id}) >= 2
            if per_object:  # birden çok nesne: her nesnenin kendi ekseni
                for n, g in enumerate(_groups_by_object(items, sorted(solid_axes + dashed_axes + boxes))):
                    add(g, L["obj_axis"] if n == 0 else L["obj_axis_next"])
                return _cap(stages, L["obj_axis_next"])
            if boxes and len(boxes) >= 2:  # parçalar (iki göz + burun)
                add(solid_axes, L["parts_axis"])
                if dashed_axes:
                    add(dashed_axes, L["align"])
                add(boxes, L["parts_boxes"])
            else:
                add(solid_axes, L["axis"] if face else L["obj_axis"])
                if dashed_axes and face:
                    add(dashed_axes, L["cross"])
                elif dashed_axes and stages:  # nesnede kesik çizgi eksenin parçasıdır (genişlik)
                    stages[-1].items.extend(dashed_axes)
                if of("horizon_line"):
                    add(of("horizon_line"), L["horizon"])
                if of("fit_ellipse"):
                    add(of("fit_ellipse"), L["ellipses"])
                if boxes:
                    add(boxes, L["parts_boxes"])

    elif step_type == "contour":
        traces = of("contour_trace")
        for n, i in enumerate(traces):
            add([i], L["trace"] if n == 0 else L["trace_next"])
        boxes = of("box_handles")
        if boxes:
            add(boxes, L["outline_box"])

    elif step_type in ("detail", "texture"):
        boxes = sorted(of("box_handles"), key=lambda i: -_area(items[i].bbox))
        first = L["texture"] if step_type == "texture" else L["detail"]
        for n, i in enumerate(boxes):
            add([i], first if n == 0 else L["detail_next"])
        return _cap(stages, L["detail_next"])

    elif step_type == "value":
        arrows = of("light_arrow")
        add(arrows, L["light"] if arrows else L["light_front"])
        # bölge + iç boşlukları (tone_hole) aynı aşamada
        mids = [i for i in of("tone_region", "tone_hole") if getattr(items[i], "text", None) != "dark"]
        darks = [i for i in of("tone_region", "tone_hole") if getattr(items[i], "text", None) == "dark"]
        pen = lambda key: L["with"].format(p=(pencils or {})[key]) if (pencils or {}).get(key) else ""  # noqa: E731
        if mids or darks:  # gerçek ton bölgeleri (app.vision.tone_regions): katman katman
            if mids:
                add(mids, L["tone_mid"].format(pen=pen("mid")))
            if darks:
                add(darks, L["tone_dark"].format(pen=pen("dark")))
            add([], L["tone_paper"])
        else:
            if of("shade_hatch"):
                add(of("shade_hatch"), L["shade"])
            add([], L["darkest"])

    elif step_type == "finish":
        nodes = of("check_nodes")
        texts = [L["check_ratio"], L["check_edge"], L["check_tone"]]
        corners = of("corner_marks")
        for n, i in enumerate(nodes[:3]):
            add(([*corners] if n == 0 else []) + [i], texts[n])

    else:  # bilinmeyen tür: her öge bir aşama
        for i in range(len(items)):
            add([i], L["region"])

    # Hiçbir aşamaya girmeyen öge kalmasın (yeni öge türü eklenirse): ilk aşamaya ekle
    used = {i for s in stages for i in s.items}
    left = [i for i in range(len(items)) if i not in used]
    if left and stages:
        stages[0].items.extend(left)
    return _cap(stages, L["region"])


def build_sequence(step_type: str, items: list[Any], lang: str = "tr", face: bool = False,
                   pencils: dict | None = None) -> list[dict]:
    """items: StepOverlay.items (kind/style/object_id/bbox alanları olan ögeler). face: yüzlü özne ya da sahne.
    pencils: ton adımında {"mid": "2B", "dark": "6B"} (malzeme rehberinden); notlarda kalem adı geçer."""
    return [asdict(st) for st in _build(step_type, items, lang, face, pencils) if st.text]


def add_sequences(overlay: dict, pack, analysis, tools=None) -> dict:
    """lesson.json'un overlay sözlüğüne her adımın "sequence" alanını ekler (yerinde) ve döndürür.
    tools: isteğe bağlı ToolPack (app.ai.tools.pencil); ton adımının notlarına kalem adı ekler."""
    kind = str(getattr(getattr(analysis, "image_type", ""), "value", getattr(analysis, "image_type", "")) or "").lower()
    pens: dict[int, dict] = {}
    for t in getattr(tools, "steps", None) or []:
        tones = {x.tone: x.pencil for x in (getattr(t, "tones", None) or [])}
        if tones:
            pens[t.step_index] = tones
    for d, st in zip(overlay.get("steps", []), pack.steps):
        d["sequence"] = build_sequence(st.step_type, list(st.items), overlay.get("language", "tr"),
                                       kind in SCENE_OR_FACE, pens.get(st.step_index))
    return overlay
