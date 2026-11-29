"""Kendi kendine yeten kontrol: overlay_builder'ı sentetik analizlerle dener (internet/AI gerekmez).

Çalıştır (backend klasöründen):  python -m evals.check_overlay
Beklenen son satır:  TAMAM

5d eklemeleri: güvenilmez kutu, çok parçalı yapı, ön ışık, etiket çakışması, kontur noktaları
ve app.vision.contour (sentetik bir şeklin dış hattını gerçekten buluyor mu).
"""
import sys
from types import SimpleNamespace as NS

import numpy as np

from app.ai.overlay import build_overlays
from app.ai.overlay.builder import _chip_rect, _in_frame, _overlap, contour_targets
from app.ai.overlay.labels import localize_label
from app.ai.overlay.sequence import MAX_STAGES, add_sequences
from app.ai.schemas.overlay import OverlayPack
from app.ai.schemas.plan import DEFAULT_LAYER, Plan, Step


def obj(i, role, label, bbox, confidence=None):
    o = NS(id=f"obj_{i}", role=role, label=label, bbox=bbox)
    if confidence is not None:
        o.confidence = confidence
    return o


CAT = NS(image_type="animal", composition=NS(focal_point=(0.4, 0.35)), lighting=NS(direction="soft from the left"),
         perspective=NS(), objects=[obj(1, "primary", "tabby cat", [.1, .1, .9, 1]), obj(2, "secondary", "left eye", [.3, .3, .4, .4])])
STREET = NS(image_type="architecture", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="top right"),
            perspective=NS(horizon_y=0.45), objects=[obj(1, "primary", "street", [0, 0, 1, 1]), obj(2, "secondary", "left building facade", [0, 0, .4, 1]),
            obj(3, "secondary", "right building facade", [.6, 0, 1, 1]), obj(5, "secondary", "hanging lantern", [.2, .2, .3, .4])])
BARE = NS(image_type="plant", objects=[obj(1, "primary", "weird thing", [.2, .2, .8, .9])])  # kompozisyon/ışık yok
# Gerçek kedi analizine (006) benzer: önden ışık, iki göz + burun, güveni düşük bıyık
CAT2 = NS(image_type="animal", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="front"), perspective=NS(),
          objects=[obj(1, "primary", "cat", [.092, .146, .893, 1.0], .9), obj(2, "secondary", "left eye", [.172, .465, .319, .574], .9),
                   obj(3, "secondary", "right eye", [.439, .467, .584, .578], .9), obj(4, "secondary", "nose", [.311, .587, .439, .715], .9),
                   obj(5, "secondary", "ears", [.142, .146, .626, .411], .9), obj(6, "secondary", "whiskers", [.114, .664, .755, .946], .6)])
# Gerçek 001/003 portrelerine benzer: kişi bütün kareyi kaplıyor; saç büyük ikincil parça
PERSON = NS(image_type="portrait", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="front"), perspective=NS(),
            objects=[obj(1, "primary", "person", [0, 0, 1, 1], .9), obj(2, "secondary", "left eye", [.243, .41, .383, .458], .9),
                     obj(3, "secondary", "right eye", [.584, .414, .706, .456], .9), obj(4, "secondary", "nose", [.396, .447, .57, .627], .9),
                     obj(5, "secondary", "mouth", [.362, .665, .578, .715], .9), obj(6, "secondary", "hair", [0, 0, 1, .775], .9)])


def make_plan(lang, types, ids):
    steps = [Step(index=i + 1, title="t", instruction="x", step_type=t, guide_layer=DEFAULT_LAYER[t],
                  focus_object_ids=list(ids[i % len(ids)]), tip="", common_mistake="") for i, t in enumerate(types)]
    return Plan(level="advanced", technique="pencil", language=lang, mode="subject", source="ai",
                summary="s", materials=["m"], steps=steps)


ALL = ["setup", "proportion", "block_in", "structure", "contour", "detail", "texture", "value", "color", "finish"]


def walk_numbers(x):
    if isinstance(x, bool):
        return
    if isinstance(x, (int, float)):
        yield x
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from walk_numbers(v)


def kinds(step):
    return [i.kind for i in step.items]


def check_contour_cv() -> int:
    """Sentetik görsel: açık zemin üstünde koyu elips. Kontur elipsin kenarında olmalı."""
    from app.vision.contour import trace_object
    fails = 0
    H, W = 400, 300
    yy, xx = np.mgrid[0:H, 0:W]
    inside = ((xx - 150) / 90.0) ** 2 + ((yy - 200) / 130.0) ** 2 <= 1.0
    rgb = np.full((H, W, 3), 225, np.uint8)
    rgb[inside] = (70, 55, 40)
    pts = trace_object(rgb, [0.22, 0.2, 0.78, 0.8])
    if not pts or len(pts) < 8:
        print("HATA kontur: elips bulunamadı", pts); return 1
    for x, y in pts:  # her nokta elipsin kenarına yakın olmalı (normalize uzaklık ~1)
        d = ((x * (W - 1) - 150) / 90.0) ** 2 + ((y * (H - 1) - 200) / 130.0) ** 2
        if not (0.8 <= d <= 1.25):
            print("HATA kontur: nokta kenarda değil", x, y, round(d, 2)); fails += 1; break
    if trace_object(rgb, [0.22, 0.2, 0.78, 0.8]) != pts:
        print("HATA kontur belirlenimsiz"); fails += 1
    if trace_object(rgb, [0.4, 0.4, 0.5, 0.45]) is not None:
        print("HATA kontur: göz boyunda küçük kutu izlendi"); fails += 1
    flat = np.full((H, W, 3), 200, np.uint8)  # düz görsel: güvenilir kontur yok
    if trace_object(flat, [0.2, 0.2, 0.8, 0.8]) is not None:
        print("HATA kontur: düz görselde çizgi uydurdu"); fails += 1
    return fails


def check_tone_regions() -> int:
    """Sentetik görsel: açık zemin, orta gri daire, içinde koyu kare, dairenin ortasında açık delik."""
    from app.vision.tone_regions import tone_regions
    import cv2
    im = np.full((400, 400, 3), 235, np.uint8)
    cv2.circle(im, (200, 200), 140, (120, 120, 120), -1)
    cv2.rectangle(im, (150, 250), (250, 320), (15, 15, 15), -1)
    cv2.circle(im, (200, 150), 40, (235, 235, 235), -1)
    t = tone_regions(im)
    bad = 0
    if len(t["mid"]) != 1 or len(t["mid"][0]["holes"]) != 1:
        print("HATA ton bölgesi: orta ton tek bölge + 1 boşluk olmalı", [(len(r["points"]), len(r["holes"])) for r in t["mid"]]); bad += 1
    if len(t["dark"]) != 1:
        print("HATA ton bölgesi: tek koyu bölge olmalı", len(t["dark"])); bad += 1
    else:
        xs = [p[0] for p in t["dark"][0]["points"]]; ys = [p[1] for p in t["dark"][0]["points"]]
        if not (0.33 < min(xs) < 0.42 and 0.58 < max(xs) < 0.67 and 0.58 < min(ys) < 0.67 and 0.76 < max(ys) < 0.84):
            print("HATA koyu bölge yeri:", min(xs), max(xs), min(ys), max(ys)); bad += 1
    if all(0 <= v <= 1 for r in t["mid"] + t["dark"] for p in r["points"] for v in p) is False:
        print("HATA ton bölgesi aralık dışı"); bad += 1
    return bad


def main() -> int:
    fails = 0
    n_items = 0
    for name, an in (("kedi", CAT), ("sokak", STREET), ("bos", BARE), ("kedi2", CAT2), ("kisi", PERSON)):
        for lang in ("tr", "en"):
            for ids in ([[]], [["obj_1"]], [["obj_2"], ["obj_1", "obj_5"], ["obj_99"]], [["obj_2", "obj_3", "obj_4"], ["obj_6"]]):
                plan = make_plan(lang, ALL, ids)
                pack = build_overlays(plan, an)
                again = build_overlays(plan, an)
                tag = f"{name}/{lang}/{ids[0]}"
                if pack.model_dump() != again.model_dump():
                    print("HATA belirlenimsiz:", tag); fails += 1
                if len(pack.steps) != len(plan.steps):
                    print("HATA adım sayısı:", tag); fails += 1
                seqs = add_sequences(pack.model_dump(), pack, an)["steps"]  # "Nasıl çizilir?" sırası (2026-11-25)
                for so, sd in zip(pack.steps, seqs):
                    seq = sd["sequence"]
                    used = sorted(i for st in seq for i in st["items"])
                    if so.step_type not in ("setup", "color") and so.items and used != list(range(len(so.items))):
                        print("HATA sıra her ögeyi bir kez içermeli:", tag, so.step_type, used); fails += 1
                    if len(seq) > MAX_STAGES or any(not st["text"].strip() for st in seq):
                        print("HATA sıra aşaması:", tag, so.step_type); fails += 1
                    if so.step_type in ("setup", "color") and seq:
                        print("HATA bu adımda sıra olmamalı:", tag, so.step_type); fails += 1
                for so in pack.steps:
                    n_items += len(so.items)
                    for it in so.items:
                        for v in walk_numbers([it.bbox, it.center, it.radii, it.points]):
                            if not (0.0 <= v <= 1.0):
                                print("HATA aralık dışı:", tag, so.step_type, it.kind, v); fails += 1
                        if it.bbox and not (it.bbox[0] <= it.bbox[2] and it.bbox[1] <= it.bbox[3]):
                            print("HATA kutu ters:", tag, it.kind); fails += 1
                        if it.kind == "contour_trace" and not it.points:
                            print("HATA noktasız kontur (dikdörtgen çizilir):", tag); fails += 1
                    rects = []
                    for ch in so.chips:
                        if not all(0.0 <= v <= 1.0 for v in ch.anchor) or not ch.text.strip():
                            print("HATA çip:", tag, so.step_type, ch); fails += 1
                        r = _chip_rect(ch, ch.placement)
                        if not _in_frame(r):
                            print("HATA çip kareden taşıyor:", tag, so.step_type, ch.text); fails += 1
                        if any(_overlap(r, q) for q in rects):
                            print("HATA çipler üst üste:", tag, so.step_type, ch.text); fails += 1
                        rects.append(r)
                        if it.kind == "fit_ellipse" and not (it.center[0] - it.radii[0] >= -0.001 and it.center[0] + it.radii[0] <= 1.001):
                            if name != "sokak":  # sahnede elips kare boyu olabilir
                                print("HATA elips kareden taşıyor:", tag, so.step_type); fails += 1
                    if len(so.chips) > 4:
                        print("HATA çok çip:", tag, so.step_type); fails += 1
                    if so.step_type == "setup" and so.items:
                        print("HATA setup boş olmalı:", tag); fails += 1
                    if so.step_type == "value" and not so.tone_strip:
                        print("HATA value tone_strip:", tag); fails += 1
                    if so.step_type == "finish" and sum(i.kind == "check_nodes" for i in so.items) == 0:
                        print("HATA finish kontrol noktası yok:", tag); fails += 1
                OverlayPack.model_validate_json(pack.model_dump_json())  # gidiş-dönüş

    # kurallı örnekler (5b)
    p = build_overlays(make_plan("tr", ["block_in"], [["obj_2"]]), CAT).steps[0]
    assert p.chips[0].text == "sol göz", p.chips[0].text
    p = build_overlays(make_plan("tr", ["value"], [["obj_1"]]), CAT).steps[0]
    assert next(i for i in p.items if i.kind == "light_arrow").points[0][0] < 0.3   # ışık soldan
    hatch = next(i for i in p.items if i.kind == "shade_hatch").bbox
    assert hatch[0] > 0.4, hatch                                                   # gölge sağda
    p = build_overlays(make_plan("en", ["value"], [["obj_1"]]), STREET).steps[0]
    assert next(i for i in p.items if i.kind == "light_arrow").points[0][0] > 0.7  # ışık sağdan
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1"]]), STREET).steps[0]
    assert any(i.kind == "horizon_line" for i in p.items)                          # ufuk yalnız analiz verirse
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1"]]), CAT).steps[0]
    assert not any(i.kind == "horizon_line" for i in p.items)
    assert localize_label("left eye", "tr") == "sol göz"
    assert localize_label("mysterious gizmo", "tr") == "mysterious gizmo"          # bilinmeyen: aynen kalır
    assert localize_label("left eye", "en") == "left eye"

    # kurallı örnekler (5d)
    p = build_overlays(make_plan("tr", ["detail"], [["obj_6"]]), CAT2).steps[0]
    assert not p.items and not p.chips and p.dim_outside is None                   # güvenilmez kutu: konum yok
    p = build_overlays(make_plan("tr", ["structure"], [["obj_2", "obj_3", "obj_4"]]), CAT2).steps[0]
    assert kinds(p).count("box_handles") == 3 and "fit_ellipse" not in kinds(p)    # üç parça, gövde elipsi yok
    assert sum(1 for i in p.items if i.kind == "axis_line") == 2                   # dikey eksen + hiza çizgisi
    p = build_overlays(make_plan("tr", ["value"], [["obj_2", "obj_3", "obj_4"]]), CAT2).steps[0]
    assert "light_arrow" not in kinds(p) and kinds(p).count("shade_hatch") == 3    # ön ışık: ok yok, 3 gölge
    p = build_overlays(make_plan("tr", ["proportion"], [["obj_1"]]), CAT2).steps[0]
    assert "grid_thirds" not in kinds(p) and "axis_line" in kinds(p)               # özne: ızgara değil eksen
    plan = make_plan("tr", ["contour"], [["obj_1", "obj_5"]])
    assert contour_targets(plan, CAT2) == {"obj_1": [0.092, 0.146, 0.893, 1.0]}
    p = build_overlays(plan, CAT2).steps[0]
    assert "contour_trace" not in kinds(p)                                         # nokta yoksa dikdörtgen yok
    ring = [[.3, .2], [.6, .18], [.8, .5], [.7, .95], [.3, .95], [.15, .5]]
    p = build_overlays(plan, CAT2, {"obj_1": ring}).steps[0]
    tr = next(i for i in p.items if i.kind == "contour_trace")
    assert tr.points == ring
    assert "focus_node" not in kinds(p) and [c.text for c in p.chips] == ["tek akıcı çizgi"]  # "buradan başla" yok (2026-11-08)

    # 5d (saha testi sonrası): küçük parçalar izlenmez, büyük hedefe alt gölge konmaz, saç ana forma girmez
    plan = make_plan("tr", ["contour"], [["obj_2", "obj_3", "obj_5"]])
    assert contour_targets(plan, PERSON) == {}                                     # göz/ağız: siluet değil
    p = build_overlays(plan, PERSON).steps[0]
    assert "contour_trace" not in kinds(p) and kinds(p).count("box_handles") == 3
    p = build_overlays(make_plan("tr", ["value"], [[]]), PERSON).steps[0]
    assert "shade_hatch" not in kinds(p)                                           # ön ışık + bütün kişi: süvetere gölge yok
    p = build_overlays(make_plan("tr", ["proportion"], [["obj_2", "obj_3", "obj_4"]]), PERSON).steps[0]
    e = next(i for i in p.items if i.kind == "fit_ellipse")
    assert e.center[1] + e.radii[1] < 0.8 and "measure_bracket" not in kinds(p)    # yüz elipsi, saç dahil değil
    ring = [[.2, .3], [.45, .06], [.62, .02], [.8, .3], [.85, .9], [.15, .9]]      # .62/.02: tepedeki bukle
    p = build_overlays(make_plan("tr", ["contour"], [["obj_1"]]), BARE, {"obj_1": ring}).steps[0]
    assert "focus_node" not in kinds(p)                                            # başlangıç noktası konmaz

    # Öğreticilik adımı: kütle = gerçek basit şekil, benzer nesnelerin hepsi, kontursuz başlangıç noktası yok
    FRUIT = NS(image_type="food", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="left"), perspective=NS(),
               objects=[obj(1, "primary", "fruit bowl", [0, 0, 1, 1], .9)] +
                       [obj(i, "secondary", "pear" if i % 2 else "peach", [.05 * i, .3, .05 * i + .12, .6], .9) for i in range(2, 9)])
    plan = make_plan("tr", ["block_in"], [["obj_2", "obj_3"]])
    ct = contour_targets(plan, FRUIT)
    assert len(ct) == 7, ct                                                        # 2 odak + aynı adlı 5 meyve
    ring = [[.3, .2], [.6, .18], [.8, .5], [.7, .95], [.3, .95], [.15, .5], [.2, .3], [.3, .2]]
    p = build_overlays(make_plan("tr", ["block_in"], [["obj_1"]]), CAT, {"obj_1": ring}).steps[0]
    shape = next(i for i in p.items if i.kind == "contour_trace")
    assert shape.style == "dashed" and shape.emphasis == "soft" and 4 <= len(shape.points) <= 9, shape
    assert "fit_ellipse" not in kinds(p)                                           # şekil varken kutu/elips yok
    p = build_overlays(make_plan("tr", ["block_in"], [[]]), PERSON).steps[0]
    assert all(c.text != "bütün kare" for c in p.chips)                            # özne: dev "bütün kare" yerine ana nesne
    p = build_overlays(make_plan("tr", ["contour"], [["obj_1"]]), BARE).steps[0]
    assert "focus_node" not in kinds(p)                                            # kontur yoksa uydurma başlangıç yok
    plan = make_plan("tr", ["contour"], [["obj_6", "obj_1"]])
    assert list(contour_targets(plan, PERSON)) == ["obj_1"]                        # parça değil, bütün (ana nesne)

    # Öğreticilik 2. tur: sahnede perspektif rehberi
    from app.ai.overlay.builder import focus_box, needs_perspective
    assert needs_perspective(STREET) and not needs_perspective(CAT)
    persp = {"vp": [0.46, 0.63], "rays": [[0, 0], [1, 0], [0, 1], [1, 1], [1, .3]]}
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1"]]), STREET, perspective=persp).steps[0]
    assert kinds(p).count("axis_line") == 5 and "horizon_line" in kinds(p) and "focus_node" in kinds(p)
    assert {c.text for c in p.chips} >= {"kaçış noktası", "göz hizası"}
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1"]]), CAT, perspective=persp).steps[0]
    assert "focus_node" not in kinds(p)                                            # özne görselinde perspektif çizilmez
    assert focus_box(CAT) == [0.1, 0.1, 0.9, 1.0] and focus_box(STREET) is None

    # Gerçek sunucu dersinden (iki ayakkabı, 2026-11-08): parça/bütün ve nesnede eksen kuralları
    SHOES = NS(image_type="object", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="diffuse"), perspective=NS(),
               objects=[obj(1, "primary", "left sneaker", [.222, .204, .568, .746], .9),
                        obj(2, "primary", "right sneaker", [.502, .212, .804, .742], .9),
                        obj(3, "secondary", "shoelaces", [.386, .318, .808, .538], .9),
                        obj(4, "secondary", "shoe tree", [.436, .63, .524, .73], .9)])
    plan = make_plan("tr", ["contour"], [["obj_3"]])
    p = build_overlays(plan, SHOES, {"obj_3": ring}).steps[0]
    assert "contour_trace" not in kinds(p) and contour_targets(plan, SHOES) == {}   # bağcık PARÇADIR: dış hat uydurulmaz
    assert any(c.text == "bu parçaların dış hattı" for c in p.chips)
    plan = make_plan("tr", ["contour"], [["obj_1", "obj_2"]])
    assert contour_targets(plan, SHOES) == {}                                      # çakışan komşular: otomatik dış hat güvenilmez
    p = build_overlays(plan, SHOES, {"obj_1": ring}).steps[0]
    assert "contour_trace" not in kinds(p) and kinds(p).count("box_handles") == 2  # yalnız bölgeler (kullanıcı kararı)
    assert [c.text for c in p.chips] == ["dış hattı bu bölgede çiz"]                # parça değil, bütün nesneler
    assert set(contour_targets(make_plan("tr", ["block_in"], [["obj_1", "obj_2"]]), SHOES)) == {"obj_1", "obj_2"}  # kütlede kaba şekil kalır
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1", "obj_2"]]), SHOES).steps[0]
    assert all(c.text not in ("hiza çizgisi", "dikey eksen") for c in p.chips)    # nesnede ortak simetri ekseni YOK
    assert kinds(p).count("axis_line") == 4 and any(c.text == "orta eksen" for c in p.chips)  # her nesnenin kendi ekseni
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1"]]), SHOES).steps[0]
    assert "fit_ellipse" not in kinds(p)                                           # nesnede baş/gövde elipsi yok
    p = build_overlays(make_plan("tr", ["structure"], [["obj_2", "obj_3"]]), PERSON).steps[0]
    assert any(c.text == "hiza çizgisi" for c in p.chips)                          # yüzde iki göz: hiza çizgisi kalır
    TWO = NS(image_type="object", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="front"), perspective=NS(),
             objects=[obj(1, "primary", "cup", [.05, .3, .4, .7], .9), obj(2, "primary", "jug", [.55, .2, .95, .8], .9)])
    assert set(contour_targets(make_plan("tr", ["contour"], [["obj_1", "obj_2"]]), TWO)) == {"obj_1", "obj_2"}  # ayrık: ikisi de

    # "Nasıl çizilir?": kütlede büyükten küçüğe, tonda en koyular en son, perspektifte önce göz hizası
    p = build_overlays(make_plan("tr", ["block_in"], [["obj_2", "obj_3", "obj_4"]]), CAT2)
    seq = add_sequences(p.model_dump(), p, CAT2)["steps"][0]["sequence"]
    its = p.steps[0].items
    areas = [max((its[i].bbox[2] - its[i].bbox[0]) * (its[i].bbox[3] - its[i].bbox[1]) for i in st["items"] if its[i].bbox)
             for st in seq]
    assert areas == sorted(areas, reverse=True) and seq[0]["text"].startswith("Önce"), (areas, seq)
    p = build_overlays(make_plan("tr", ["value"], [["obj_1"]]), CAT)
    seq = add_sequences(p.model_dump(), p, CAT)["steps"][0]["sequence"]
    assert seq[0]["text"].startswith("Işığın") and seq[-1]["items"] == [] and "koyu" in seq[-1]["text"], seq
    persp = {"vp": [0.47, 0.63], "rays": [[0, 0], [1, 0], [0, 1], [1, 1]]}
    p = build_overlays(make_plan("tr", ["structure"], [["obj_1"]]), STREET, None, persp)
    seq = add_sequences(p.model_dump(), p, STREET)["steps"][0]["sequence"]
    assert [st["text"].split()[0] for st in seq] == ["Göz", "Kaçış", "Kaçış"], seq
    p = build_overlays(make_plan("en", ["contour"], [["obj_1"]]), CAT2, {"obj_1": ring})
    assert add_sequences(p.model_dump(), p, CAT2)["steps"][0]["sequence"][0]["text"].startswith("Trace")

    # Ton adımı: gerçek ton bölgeleri (2026-11-25)
    TONES = {"mid": [{"points": [[.2, .2], [.8, .2], [.8, .9], [.2, .9]], "holes": [[[.4, .4], [.6, .4], [.6, .6], [.4, .6]]]}],
             "dark": [{"points": [[.25, .7], [.5, .7], [.5, .88], [.25, .88]], "holes": []},
                      {"points": [[.0, .0], [.05, .0], [.05, .05]], "holes": []}]}  # kare dışı köşe: hedef bölgesinde değil
    plan = make_plan("tr", ["value"], [["obj_1"]])
    p = build_overlays(plan, CAT, None, None, TONES).steps[0]
    assert kinds(p) == ["light_arrow", "tone_region", "tone_hole", "tone_region"], kinds(p)   # ışık, gölge tonu (+boşluk), en koyu
    assert {c.text for c in p.chips} >= {"en koyu", "gölge tonu"} and "shade_hatch" not in kinds(p)
    assert p.items[1].object_id == p.items[2].object_id == "tone_mid_1" and p.items[3].text == "dark"
    tools = NS(steps=[NS(step_index=1, tones=[NS(tone="light", pencil=None), NS(tone="mid", pencil="2B"), NS(tone="dark", pencil="6B")])])
    pk = build_overlays(plan, CAT, None, None, TONES)
    seq = add_sequences(pk.model_dump(), pk, CAT, tools)["steps"][0]["sequence"]
    assert [st["items"] for st in seq] == [[0], [1, 2], [3], []], seq                  # ışık -> orta -> koyu -> kâğıt
    assert "2B ile" in seq[1]["text"] and "6B ile" in seq[2]["text"], seq
    p = build_overlays(plan, CAT, None, None, {"mid": [], "dark": []}).steps[0]
    assert "shade_hatch" in kinds(p) and "tone_region" not in kinds(p)               # bölge yoksa eski gölge kutuları
    fails += check_tone_regions()

    fails += check_contour_cv()
    print(f"{n_items} rehber ögesi üretildi, hata: {fails}")
    print("TAMAM" if fails == 0 else "BAŞARISIZ")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
