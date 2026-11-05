"""Phase 2 — Lab'daki bir dersi Flutter uygulamasına "örnek ders" olarak dışa aktarır (AI ÇAĞIRMAZ).

Sunucu (Phase 3) gelene kadar uygulama dersi kendi içinden okur. Bu script, sunucunun ileride
göndereceği verinin AYNISINI dosya olarak üretir:
  lesson.json  = {"id", "title", "level", "technique", "language", "image": {w,h}, "layers": {...}, "plan": {...},
                  "overlay": {...}, "tools": {...}}   (tools = malzeme rehberi: adım adım kalem, STATE 1.1)
  photo.jpg, faded_reference.jpg, lineart_main.png, lineart_detail.png, value_map.jpg

Çalıştır (backend klasöründen):
  python -m evals.export_demo_lesson                       # varsayılan: 006 kedi, intermediate TR
  python -m evals.export_demo_lesson --id 011 --title "Karlı Dağ"
Çıktı: apps/mobile/assets/demo/<id>/   (son satır: TAMAM)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

from app.ai.overlay import build_overlays
from app.ai.overlay.builder import contour_targets, focus_box, needs_perspective
from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import Plan
from app.ai.tools.pencil import pencil_tools, tone_stats
from app.vision.contour import subject_mask, trace_objects
from app.vision.focus import focus_layer
from app.vision.perspective import vanishing_point
from app.vision.lineart import line_art
from app.vision.preprocess import faded_reference, load_image, resize_max_side
from evals.overlay_preview import _load_wrapped, _value_preview

ANALYSIS_DIR = Path("evals/outputs/analysis/analysis_v2/gemini-3.1-flash-lite")
PLAN_ROOT = Path("evals/outputs/plans/plan_v2")
IMAGE_DIR = Path("evals/images")
OUT_ROOT = Path("../apps/mobile/assets/demo")
MAX_SIDE = 1080  # telefon ekranı için yeterli, dosyalar küçük kalsın


def _find(folder: Path, prefix: str, ext: str) -> Path | None:
    hits = sorted(folder.glob(f"{prefix}_*{ext}"))
    return hits[0] if hits else None


def _save(arr, path: Path) -> None:
    im = Image.fromarray(arr)
    if im.mode != "RGB":
        im = im.convert("RGB")
    if path.suffix == ".png":
        im.convert("L").save(path, optimize=True)  # çizgi katmanı: gri tonlu PNG, küçük
    else:
        im.save(path, quality=84, optimize=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="006")
    ap.add_argument("--title", default="Tekir Kedi")
    ap.add_argument("--level", default="intermediate_tr_pencil")
    a = ap.parse_args(argv)

    an_path = _find(ANALYSIS_DIR, a.id, ".json")
    if an_path is None:
        print(f"HATA: {a.id} için analiz yok ({ANALYSIS_DIR})"); return 1
    name = an_path.stem
    plan_path = next((p for p in (PLAN_ROOT / src / a.level / f"{name}.json" for src in ("gemini-3.1-flash-lite", "none"))
                      if p.exists()), None)
    img_path = IMAGE_DIR / f"{name}.jpg"
    if plan_path is None or not img_path.exists():
        print(f"HATA: plan={plan_path} görsel={img_path.exists()}"); return 1

    analysis = Analysis.model_validate(_load_wrapped(str(an_path), "analysis"))
    plan = Plan.model_validate(_load_wrapped(str(plan_path), "plan"))
    rgb = load_image(img_path)
    contours = trace_objects(rgb, contour_targets(plan, analysis))
    persp = vanishing_point(rgb) if needs_perspective(analysis) else None
    pack = build_overlays(plan, analysis, contours, persp)

    small = resize_max_side(rgb, MAX_SIDE)
    fb = focus_box(analysis)
    mask = subject_mask(small, fb) if fb else None  # çizgi katmanı özneye odaklanır (arka plan gürültüsü soluklaşır)
    tools = pencil_tools(plan, tone_stats(small, mask))  # tonlar öznenin içinden ölçülür (maske varsa)
    h, w = small.shape[:2]
    out = OUT_ROOT / a.id
    out.mkdir(parents=True, exist_ok=True)
    layers = {
        "photo": ("photo.jpg", small),
        "faded_reference": ("faded_reference.jpg", faded_reference(small)),
        "lineart_main": ("lineart_main.png", focus_layer(line_art(small, "main"), mask)),
        "lineart_detail": ("lineart_detail.png", focus_layer(line_art(small, "detail"), mask)),
        "value_map": ("value_map.jpg", _value_preview(small)),
    }
    for _key, (fname, arr) in layers.items():
        _save(arr, out / fname)

    lesson = {
        "id": a.id,
        "title": a.title,
        "source_file": name,
        "level": plan.level,
        "technique": plan.technique,
        "language": plan.language,
        "image": {"width": w, "height": h},
        "layers": {k: v[0] for k, v in layers.items()},
        "plan": json.loads(plan.model_dump_json()),
        "overlay": json.loads(pack.model_dump_json()),
        "tools": json.loads(tools.model_dump_json()),
    }
    (out / "lesson.json").write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding="utf-8")

    size_kb = sum(p.stat().st_size for p in out.iterdir()) // 1024
    print(f"Ders: {name} · {len(plan.steps)} adım · kontur: {sorted(contours)} · {w}x{h} · "
          f"odak maskesi: {'var' if mask is not None else 'yok'} · perspektif: {persp['vp'] if persp else 'yok'}")
    print(f"Kalemler: {tools.materials[0] if tools.materials else '-'}")
    print(f"Yazıldı: {out.resolve()}  ({size_kb} KB)")
    ok = size_kb < 3000 and len(pack.steps) == len(plan.steps)
    print("TAMAM" if ok else "UYARI: boyut ya da adım sayısı beklenmedik")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
