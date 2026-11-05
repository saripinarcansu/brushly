"""Malzeme rehberi (kalem önerisi) kuralları. AI ÇAĞIRMAZ. Çalıştır (backend klasöründen):
  python -m evals.check_tools        (son satır: TAMAM)
"""
from __future__ import annotations

import sys
from types import SimpleNamespace as NS

import numpy as np

from app.ai.tools.pencil import KIT, SCALE, pencil_tools, snap, tone_pencils, tone_stats

TYPES = ["proportion", "block_in", "structure", "contour", "detail", "value", "texture", "finish"]


def _plan(technique="pencil", language="tr"):
    steps = [NS(index=i, step_type=t) for i, t in enumerate(TYPES, start=1)]
    return NS(technique=technique, language=language, materials=["x"], steps=steps)


def main() -> int:
    bad: list[str] = []

    def ok(cond, msg):
        if not cond:
            bad.append(msg)

    # Ton ölçümü: siyah-beyaz ikiye bölünmüş görsel
    img = np.zeros((100, 100, 3), np.uint8)
    img[:, 50:] = 255
    st = tone_stats(img)
    ok(st["dark"] < 0.05 and st["light"] > 0.95, f"ton ölçümü yanlış: {st}")
    tp = tone_pencils(st)
    ok(tp["dark"] == "8B" and tp["light"] is None, f"siyah/beyaz görsel: {tp}")
    # Soluk görsel: koyu kalem gerekmez
    tp2 = tone_pencils({"dark": 0.4, "mid": 0.7, "light": 0.9})
    ok(tp2["dark"] == "2B" and tp2["mid"] == "HB", f"soluk görsel: {tp2}")
    # Her önerilen kalem yaygın setten, orta her zaman koyudan açık
    for d in np.linspace(0, 0.6, 13):
        for m in np.linspace(0.05, 0.9, 18):
            t = tone_pencils({"dark": float(d), "mid": float(m), "light": 0.7})
            ok(all(v is None or v in KIT for v in t.values()), f"setten olmayan kalem: {t}")
            ok(SCALE.index(t["mid"]) < SCALE.index(t["dark"]), f"orta >= koyu: {t}")

    # Adım kuralları
    pk = pencil_tools(_plan(), {"dark": 0.02, "mid": 0.3, "light": 0.9})
    by = {TYPES[s.step_index - 1]: s for s in pk.steps}
    ok(by["proportion"].pencil == "2H" and by["proportion"].pressure == "very_light", "yapı çizgisi sert ve çok hafif olmalı")
    ok(SCALE.index(by["contour"].pencil) > SCALE.index(by["block_in"].pencil), "kesin hat, yardımcı çizgiden yumuşak olmalı")
    ok(len(by["value"].tones) == 3 and by["value"].tones[0].pencil is None, "ton adımı: açık/orta/koyu; parlakta kâğıt")
    ok("kâğıdın beyazını" in by["value"].note, "parlak görselde 'kâğıdın beyazını bırak' notu")
    ok(by["finish"].pencil == "8B" and "8B" in by["finish"].note, "son adım en koyu kalemle")
    ok(pk.materials[0].startswith("Kurşun kalemler: 2H"), f"malzeme listesi: {pk.materials}")
    ok("Hamur silgi" in pk.materials, "ton/son adım varsa hamur silgi")
    ok(all(s.note for s in pk.steps), "her adımda açıklama olmalı")

    # Kullanıcının elindeki kalemler
    ok(snap("8B", ["HB", "2B"]) == "2B" and snap("2H", ["HB", "2B"]) == "HB", "elde olmayan kalem en yakına çekilmeli")
    pk2 = pencil_tools(_plan(), {"dark": 0.02, "mid": 0.3, "light": 0.9}, owned=["HB", "2B"])
    ok({s.pencil for s in pk2.steps} <= {"HB", "2B"}, "yalnız eldeki kalemler önerilmeli")

    # İngilizce ve başka teknik
    en = pencil_tools(_plan(language="en"), {"dark": 0.2, "mid": 0.5, "light": 0.7})
    ok(en.materials[0].startswith("Pencils:"), "İngilizce malzeme")
    other = pencil_tools(_plan(technique="watercolor"), st)
    ok(all(s.pencil is None for s in other.steps) and other.materials == ["x"], "başka teknikte kalem önerilmez (şimdilik)")

    for b in bad:
        print("HATA:", b)
    print("TAMAM" if not bad else f"{len(bad)} HATA")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
