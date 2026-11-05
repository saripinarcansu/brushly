"""Adım 6.2 — Golden set: sabit 10 görselle "dünkü iyi sonuç bugün de duruyor mu?" kontrolü.

AI ÇAĞIRMAZ. Kayıtlı analiz + plan + görselden rehberleri (kontur dahil) yeniden üretir ve
  1) her zaman geçerli olması gereken KURALLARI denetler (aralık, çip yerleşimi, noktasız kontur yok...)
  2) sonucun kısa bir "parmak izini" evals/golden/expected.json ile KARŞILAŞTIRIR.

Çalıştır (backend klasöründen):
  python -m evals.golden            # karşılaştır  (son satır: TAMAM ya da FARK VAR)
  python -m evals.golden --update   # şimdiki sonucu "doğru kabul et" ve expected.json'a yaz
Bilerek bir şeyi değiştirdiysen (ör. yeni rehber kuralı): önce karşılaştır, farkları önizlemede gözle
kontrol et, beğendiysen --update ile kabul et ve expected.json'u commit'le.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.ai.overlay import build_overlays
from app.ai.overlay.builder import _chip_rect, _in_frame, _overlap, contour_targets, needs_perspective
from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import Plan
from app.vision.contour import trace_objects
from app.vision.perspective import vanishing_point
from app.vision.preprocess import load_image
from evals.score_plans import checks

ANALYSIS_DIR = Path("evals/outputs/analysis/analysis_v2/gemini-3.1-flash-lite")
PLAN_DIR = Path("evals/outputs/plans/plan_v2")
IMAGE_DIR = Path("evals/images")
EXPECTED = Path("evals/golden/expected.json")
CONTOUR_TOL = 0.03  # kontur farklı bilgisayarda piksel piksel aynı çıkmayabilir: bu kadar oynamaya izin var

# (görsel, plan kaynağı, neden seçildi)
GOLDEN = [
    ("006_animal_kedi", "gemini-3.1-flash-lite", "düz arka plan, net özne; güvensiz bıyık kutusu"),
    ("001_portrait_kadin_on", "gemini-3.1-flash-lite", "kıvırcık saç konturu, ön ışık, el"),
    ("003_portrait_golgeli", "gemini-3.1-flash-lite", "yan ışık, kişi bütün kareyi kaplıyor, küçük parçalı kontur"),
    ("005_portrait_cocuk", "gemini-3.1-flash-lite", "pürüzsüz yüz (düşük edge_lift ama doğru kutu)"),
    ("011_landscape_dag", "none", "sahne: ızgara, sırt çizgisi konturu (yedek plan)"),
    ("018_architecture_sokak", "none", "sahne bütün kareyi kaplıyor, uzun etiketler"),
    ("024_object_meyve", "none", "çok nesne; şüpheli büyük 'plums' kutusu"),
    ("025_object_ayakkabi", "none", "iki ana nesne"),
    ("029_food_pasta", "none", "küçük ana nesne, güvensiz kırıntı kutusu"),
    ("040_edge_yazili_injection", "none", "görselde yazı (enjeksiyon örneği)"),
]
LEVEL_LANG = "intermediate_tr_pencil"


def _load(path: Path, key: str) -> tuple[dict, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "meta" in data and key in data:
        return data[key], data
    return data, {}


def _fingerprint(pack, contours) -> dict:
    steps = []
    for s in pack.steps:
        kinds: dict[str, int] = {}
        for it in s.items:
            kinds[it.kind] = kinds.get(it.kind, 0) + 1
        steps.append({"tur": s.step_type, "ogeler": dict(sorted(kinds.items())),
                      "cipler": [c.text for c in s.chips], "karartma": s.dim_outside is not None})
    kont = {}
    for oid, pts in sorted(contours.items()):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        kont[oid] = {"kutu": [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]}
    return {"adimlar": steps, "kontur": kont}


def _rules(pack) -> list[str]:
    bad = []
    for s in pack.steps:
        for it in s.items:
            for v in [x for x in (it.bbox or []) + (it.center or []) + (it.radii or [])] + [c for p in (it.points or []) for c in p]:
                if not (0.0 <= v <= 1.0):
                    bad.append(f"adım {s.step_index} {it.kind}: aralık dışı {v}")
                    break
            if it.kind == "contour_trace" and not it.points:
                bad.append(f"adım {s.step_index}: noktasız kontur (dikdörtgen çizilir)")
        rects = []
        for c in s.chips:
            r = _chip_rect(c, c.placement)
            if not _in_frame(r):
                bad.append(f"adım {s.step_index}: '{c.text}' kareden taşıyor")
            if any(_overlap(r, q) for q in rects):
                bad.append(f"adım {s.step_index}: '{c.text}' başka etiketin üstünde")
            rects.append(r)
    return bad


def _compare(name: str, old: dict, new: dict) -> list[str]:
    diffs = []
    o_steps, n_steps = old.get("adimlar", []), new["adimlar"]
    if len(o_steps) != len(n_steps):
        return [f"adım sayısı {len(o_steps)} -> {len(n_steps)}"]
    for i, (a, b) in enumerate(zip(o_steps, n_steps), start=1):
        for key in ("tur", "ogeler", "cipler", "karartma"):
            if a.get(key) != b.get(key):
                diffs.append(f"adım {i} {key}: {a.get(key)} -> {b.get(key)}")
    ok, nk = old.get("kontur", {}), new["kontur"]
    if set(ok) != set(nk):
        diffs.append(f"kontur nesneleri {sorted(ok)} -> {sorted(nk)}")
    for oid in set(ok) & set(nk):
        if any(abs(x - y) > CONTOUR_TOL for x, y in zip(ok[oid]["kutu"], nk[oid]["kutu"])):
            diffs.append(f"kontur {oid} kapladığı alan {ok[oid]['kutu']} -> {nk[oid]['kutu']}")
    return diffs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true", help="şimdiki sonucu doğru kabul et")
    a = ap.parse_args(argv)
    expected = json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.exists() else {}
    current, problems, missing = {}, 0, 0
    print(f"{'görsel':<28}{'adım':>5}{'rehbersiz':>10}{'kontur':>8}{'plan':>7}{'lift<1':>8}  durum")
    for name, src, _why in GOLDEN:
        found = sorted(ANALYSIS_DIR.glob(f"{name[:3]}_*.json"))  # numarayla bul (dosya adı biraz farklı olabilir)
        name = found[0].stem if found else name
        ap_ = ANALYSIS_DIR / f"{name}.json"
        pp = PLAN_DIR / src / LEVEL_LANG / f"{name}.json"
        ip = IMAGE_DIR / f"{name}.jpg"
        if not (ap_.exists() and pp.exists() and ip.exists()):
            print(f"{name:<28}  EKSİK DOSYA: analiz={ap_.exists()} plan={pp.exists()} görsel={ip.exists()}")
            missing += 1
            continue
        an_raw, an_wrap = _load(ap_, "analysis")
        pl_raw, _ = _load(pp, "plan")
        analysis, plan = Analysis.model_validate(an_raw), Plan.model_validate(pl_raw)
        rgb = load_image(ip)
        contours = trace_objects(rgb, contour_targets(plan, analysis))
        persp = vanishing_point(rgb) if needs_perspective(analysis) else None
        pack = build_overlays(plan, analysis, contours, persp)
        fp = _fingerprint(pack, contours)
        current[name] = fp
        rules = _rules(pack)
        diffs = [] if a.update or name not in expected else _compare(name, expected[name], fp)
        lift = (an_wrap.get("cv_check") or {}).get("edge_lift") or {}
        empty = sum(1 for s in pack.steps if not s.items and s.step_type != "setup")
        score = sum(checks(plan).values()) / len(checks(plan))
        if rules or diffs:
            status = "KURAL" if rules else "FARK"
            problems += 1
        else:
            status = "yeni" if name not in expected and not a.update else "ok"
        print(f"{name:<28}{len(pack.steps):>5}{empty:>10}{len(contours):>8}{score:>7.2f}"
              f"{sum(1 for v in lift.values() if v is not None and v < 1):>8}  {status}")
        for line in rules + diffs:
            print(f"      - {line}")
    if a.update:
        EXPECTED.parent.mkdir(parents=True, exist_ok=True)
        EXPECTED.write_text(json.dumps(current, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n{len(current)} görselin sonucu kabul edildi: {EXPECTED}")
    rehbersiz = "rehbersiz = rehber çizgisi hiç olmayan adım (setup hariç); lift<1 = pürüzsüz bölgedeki kutu sayısı (bilgi)"
    print(f"\n{rehbersiz}")
    if missing:
        print(f"{missing} görsel atlandı (dosya eksik).")
    print("TAMAM" if problems == 0 and missing == 0 else "FARK VAR" if problems else "EKSİK")
    return 1 if problems or missing else 0


if __name__ == "__main__":
    sys.exit(main())
