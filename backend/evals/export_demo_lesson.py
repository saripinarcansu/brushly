"""Phase 2 — Lab'daki bir dersi Flutter uygulamasına "örnek ders" olarak dışa aktarır (AI ÇAĞIRMAZ).

Sunucudaki derslerle AYNI biçimi üretir: ikisi de `app/lessons/assemble.py` kullanır.
  lesson.json + photo.jpg, faded_reference.jpg, lineart_main.png, lineart_detail.png, value_map.jpg

Çalıştır (backend klasöründen):
  python -m evals.export_demo_lesson                       # varsayılan: 006 kedi, intermediate TR
  python -m evals.export_demo_lesson --id 011 --title "Karlı Dağ"
Çıktı: apps/mobile/assets/demo/<id>/   (son satır: TAMAM)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import Plan
from app.lessons.assemble import assemble_lesson
from app.vision.preprocess import load_image
from evals.overlay_preview import _load_wrapped

ANALYSIS_DIR = Path("evals/outputs/analysis/analysis_v2/gemini-3.1-flash-lite")
PLAN_ROOT = Path("evals/outputs/plans/plan_v2")
IMAGE_DIR = Path("evals/images")
OUT_ROOT = Path("../apps/mobile/assets/demo")


def _find(folder: Path, prefix: str, ext: str) -> Path | None:
    hits = sorted(folder.glob(f"{prefix}_*{ext}"))
    return hits[0] if hits else None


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
    out = OUT_ROOT / a.id
    res = assemble_lesson(load_image(img_path), analysis, plan, lesson_id=a.id, title=a.title, source_file=name, out_dir=out)
    info = res["info"]
    w, h = info["size"]
    print(f"Ders: {name} · {len(plan.steps)} adım · kontur: {info['contours']} · {w}x{h} · "
          f"odak maskesi: {'var' if info['focus_mask'] else 'yok'} · perspektif: {info['perspective'] or 'yok'}")
    print(f"Kalemler: {info['materials'][0] if info['materials'] else '-'}")
    print(f"Ton adımı: {info.get('tone_regions', 0)} ton bölgesi")
    print(f"Yazıldı: {out.resolve()}  ({info['size_kb']} KB)")
    ok = info["size_kb"] < 3000 and info["steps_ok"]
    print("TAMAM" if ok else "UYARI: boyut ya da adım sayısı beklenmedik")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
