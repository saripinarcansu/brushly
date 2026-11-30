"""Bir dersi uygulamanın okuduğu biçimde birleştirir (AI ÇAĞIRMAZ).

Girdi: fotoğraf + analiz + plan. Çıktı klasörü:
  lesson.json  = {"id", "title", "source_file", "level", "technique", "language", "image": {w,h}, "layers": {...},
                  "plan": {...}, "overlay": {...}, "tools": {...}, ...ek alanlar}
  photo.jpg, faded_reference.jpg, lineart_main.png, lineart_detail.png, value_map.jpg
Hem sunucu (app/lessons/pipeline.py) hem örnek ders aktarımı (evals/export_demo_lesson.py) bunu kullanır,
böylece ikisi her zaman AYNI biçimi üretir.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from app.ai.overlay import build_overlays
from app.ai.overlay.builder import contour_targets, focus_box, needs_perspective
from app.ai.overlay.labels import localize_label
from app.ai.overlay.sequence import add_sequences
from app.ai.tools.pencil import pencil_tools, tone_stats
from app.vision.contour import subject_mask, trace_objects
from app.vision.focus import focus_layer
from app.vision.lineart import line_art
from app.vision.perspective import vanishing_point
from app.vision.preprocess import faded_reference, resize_max_side
from app.vision.tone_regions import tone_regions
from app.vision.tones import five_tone

MAX_SIDE = 1080  # telefon ekranı için yeterli, dosyalar küçük kalsın
LAYER_FILES = {
    "photo": "photo.jpg",
    "faded_reference": "faded_reference.jpg",
    "lineart_main": "lineart_main.png",
    "lineart_detail": "lineart_detail.png",
    "value_map": "value_map.jpg",
}


def _save(arr: np.ndarray, path: Path) -> None:
    im = Image.fromarray(arr)
    if path.suffix == ".png":
        im.convert("L").save(path, optimize=True)  # çizgi katmanı: gri tonlu PNG, küçük
    else:
        im.convert("RGB").save(path, quality=84, optimize=True)


def _mask_outline(mask) -> list[list[float]] | None:
    """Özne maskesinin dış hattı (0..1 çokgen, en çok 80 nokta). "Yardım"da "buraya bak" bu hatla çizilir."""
    if mask is None:
        return None
    import cv2
    m = (np.asarray(mask) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    h, w = m.shape
    if cv2.contourArea(c) < 0.02 * h * w:
        return None
    eps = 0.003 * cv2.arcLength(c, True)
    a = cv2.approxPolyDP(c, eps, True)
    while len(a) > 80:
        eps *= 1.4
        a = cv2.approxPolyDP(c, eps, True)
    return [[round(float(p[0][0]) / w, 4), round(float(p[0][1]) / h, 4)] for p in a] if len(a) >= 3 else None


def lesson_objects(analysis, language: str, contours: dict, mask, focus) -> list[dict]:
    """Görseldeki güvenilir nesneler (Yardım'da AI "hangi parça" der, yeri KOD verir — AI kutusu değil):
    [{"id", "label" (dersin dilinde), "role", "box" [x0,y0,x1,y1], "outline" (varsa gerçek dış hat)}]."""
    out = []
    for o in getattr(analysis, "objects", []) or []:
        if getattr(o, "confidence", 1.0) < 0.7:
            continue
        outline = contours.get(o.id) if contours else None
        if not outline and o.role == "primary" and focus is not None:
            outline = _mask_outline(mask)  # ana özne: GrabCut maskesinin dış hattı
        out.append({"id": o.id, "label": localize_label(o.label, language)[:40], "role": o.role,
                    "box": [round(float(v), 4) for v in o.bbox], "outline": outline})
    return out[:12]


def assemble_lesson(
    rgb: np.ndarray,
    analysis,
    plan,
    *,
    lesson_id: str,
    title: str,
    source_file: str,
    out_dir: Path,
    extra: dict | None = None,
) -> dict:
    """Dersi `out_dir` klasörüne yazar. Dönen sözlük: {"lesson": lesson.json içeriği, "info": kısa rapor}."""
    contours = trace_objects(rgb, contour_targets(plan, analysis))
    persp = vanishing_point(rgb) if needs_perspective(analysis) else None

    small = resize_max_side(rgb, MAX_SIDE)
    fb = focus_box(analysis)
    mask = subject_mask(small, fb) if fb else None  # çizgi katmanı özneye odaklanır (arka plan gürültüsü soluklaşır)
    tools = pencil_tools(plan, tone_stats(small, mask))  # tonlar öznenin içinden ölçülür (maske varsa)
    # Ton adımı: gerçek ton bölgeleri (öznenin içinden; yalnız ton adımı varsa hesaplanır)
    tones = tone_regions(small, mask) if any(s.step_type == "value" for s in plan.steps) else None
    pack = build_overlays(plan, analysis, contours, persp, tones)
    h, w = small.shape[:2]

    out_dir.mkdir(parents=True, exist_ok=True)
    arrays = {
        "photo": small,
        "faded_reference": faded_reference(small),
        "lineart_main": focus_layer(line_art(small, "main"), mask),
        "lineart_detail": focus_layer(line_art(small, "detail"), mask),
        "value_map": five_tone(small),
    }
    for key, arr in arrays.items():
        _save(arr, out_dir / LAYER_FILES[key])

    lesson = {
        "id": lesson_id,
        "title": title,
        "source_file": source_file,
        "level": plan.level,
        "technique": plan.technique,
        "language": plan.language,
        "image": {"width": w, "height": h},
        "layers": dict(LAYER_FILES),
        "plan": json.loads(plan.model_dump_json()),
        "overlay": add_sequences(json.loads(pack.model_dump_json()), pack, analysis, tools),  # + "Nasıl çizilir?" sırası
        "tools": json.loads(tools.model_dump_json()),
        # "Çizimimi kontrol et" için: referanstaki ana öznenin kutusu + kısa İngilizce özet (analizden)
        "subject": {"box": fb, "summary": str(getattr(analysis, "subject_summary", "") or "")[:200],
                    "image_type": str(getattr(getattr(analysis, "image_type", None), "value", "") or "")},
        # "Yardım" için: nesneler (Türkçe ad + kutu + varsa gerçek dış hat; 2026-11-30)
        "objects": lesson_objects(analysis, plan.language, contours, mask, fb),
        **(extra or {}),
    }
    (out_dir / "lesson.json").write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding="utf-8")
    size_kb = sum(p.stat().st_size for p in out_dir.iterdir() if p.is_file()) // 1024
    info = {
        "contours": sorted(contours),
        "perspective": persp["vp"] if persp else None,
        "focus_mask": mask is not None,
        # ton adımında gösterilen gerçek ton bölgeleri (0 = eski yarım-kutu gölgeler)
        "tone_regions": sum(1 for st in pack.steps for it in st.items if it.kind == "tone_region"),
        "materials": tools.materials,
        "size": [w, h],
        "size_kb": size_kb,
        "steps_ok": len(pack.steps) == len(plan.steps),
    }
    return {"lesson": lesson, "info": info}
