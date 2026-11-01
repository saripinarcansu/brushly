"""Kendi kendine yeten kontrol: overlay_builder'ı sentetik analizlerle dener (internet/AI gerekmez).

Çalıştır (backend klasöründen):  python -m evals.check_overlay
Beklenen son satır:  TAMAM
"""
import json
import sys
from types import SimpleNamespace as NS

from app.ai.overlay import build_overlays
from app.ai.overlay.labels import localize_label
from app.ai.schemas.overlay import OverlayPack
from app.ai.schemas.plan import DEFAULT_LAYER, Plan, Step


def obj(i, role, label, bbox):
    return NS(id=f"obj_{i}", role=role, label=label, bbox=bbox)


CAT = NS(image_type="animal", composition=NS(focal_point=(0.4, 0.35)), lighting=NS(direction="soft from the left"),
         perspective=NS(), objects=[obj(1, "primary", "tabby cat", [.1, .1, .9, 1]), obj(2, "secondary", "left eye", [.3, .3, .4, .4])])
STREET = NS(image_type="architecture", composition=NS(focal_point=(0.5, 0.5)), lighting=NS(direction="top right"),
            perspective=NS(horizon_y=0.45), objects=[obj(1, "primary", "street", [0, 0, 1, 1]), obj(2, "secondary", "left building facade", [0, 0, .4, 1]),
            obj(3, "secondary", "right building facade", [.6, 0, 1, 1]), obj(5, "secondary", "hanging lantern", [.2, .2, .3, .4])])
BARE = NS(image_type="plant", objects=[obj(1, "primary", "weird thing", [.2, .2, .8, .9])])  # kompozisyon/ışık yok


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


def main() -> int:
    fails = 0
    n_items = 0
    for name, an in (("kedi", CAT), ("sokak", STREET), ("bos", BARE)):
        for lang in ("tr", "en"):
            for ids in ([[]], [["obj_1"]], [["obj_2"], ["obj_1", "obj_5"], ["obj_99"]]):
                plan = make_plan(lang, ALL, ids)
                pack = build_overlays(plan, an)
                again = build_overlays(plan, an)
                tag = f"{name}/{lang}/{ids[0]}"
                if pack.model_dump() != again.model_dump():
                    print("HATA belirlenimsiz:", tag); fails += 1
                if len(pack.steps) != len(plan.steps):
                    print("HATA adım sayısı:", tag); fails += 1
                for so in pack.steps:
                    n_items += len(so.items)
                    for it in so.items:
                        for v in walk_numbers([it.bbox, it.center, it.radii, it.points]):
                            if not (0.0 <= v <= 1.0):
                                print("HATA aralık dışı:", tag, so.step_type, it.kind, v); fails += 1
                        if it.bbox and not (it.bbox[0] <= it.bbox[2] and it.bbox[1] <= it.bbox[3]):
                            print("HATA kutu ters:", tag, it.kind); fails += 1
                    for ch in so.chips:
                        if not all(0.0 <= v <= 1.0 for v in ch.anchor) or not ch.text.strip():
                            print("HATA çip:", tag, so.step_type, ch); fails += 1
                    if len(so.chips) > 4:
                        print("HATA çok çip:", tag, so.step_type); fails += 1
                    if so.step_type == "setup" and so.items:
                        print("HATA setup boş olmalı:", tag); fails += 1
                    if so.step_type == "value" and not so.tone_strip:
                        print("HATA value tone_strip:", tag); fails += 1
                    if so.step_type == "finish" and sum(i.kind == "check_nodes" for i in so.items) == 0:
                        print("HATA finish kontrol noktası yok:", tag); fails += 1
                OverlayPack.model_validate_json(pack.model_dump_json())  # gidiş-dönüş

    # kurallı örnekler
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
    print(f"{n_items} rehber ögesi üretildi, hata: {fails}")
    print("TAMAM" if fails == 0 else "BAŞARISIZ")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
