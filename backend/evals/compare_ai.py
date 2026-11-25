"""AI sağlayıcı karşılaştırması (laboratuvar): yeni model (varsayılan Claude Haiku 5.5) ile Gemini'yi
AYNI görsellerle karşılaştırır. Mevcut lab araçlarını (run_ai, run_plan, check_injection, score_plans) aynen
kullanır; yalnız sağlayıcıyı değiştirir.

Çalıştır (backend klasöründen):
  python -m evals.compare_ai --only 006 001          # önce 2 görselle dene (birkaç sent)
  python -m evals.compare_ai                         # hepsi: analiz + plan + enjeksiyon + tablo
  python -m evals.compare_ai --step report           # AI çağırmadan yalnız tabloyu yeniden yaz
  Claude kutuları varsayılan olarak PİKSELLE sorulur (sonuç klasörü: claude-haiku-5-5-px).
  --boxes norm: eski yol (0-1000), klasör claude-haiku-5-5
Seçenekler: --model claude-haiku-5-5  --base gemini-3.1-flash-lite  --thinking minimal|low|medium|high
Kaldığı yerden devam eder (önbellek). Gemini sonuçları zaten kayıtlı olanlardır: Gemini YENİDEN ÇAĞRILMAZ.
Çıktı: ekranda özet + evals/outputs/compare/<model>_vs_<base>.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

from app.core.config import estimate_cost_usd, load_settings

EVALS = Path(__file__).parent
AN_ROOT = EVALS / "outputs" / "analysis" / "analysis_v2"
PLAN_ROOT = EVALS / "outputs" / "plans" / "plan_v2"
OUT = EVALS / "outputs" / "compare"
PLAN_SET = "intermediate_tr_pencil"


# ---------------- 1-3: mevcut araçları yeni sağlayıcıyla çalıştır ----------------
def _patched(module, model: str, thinking: str | None, boxes: str = "norm"):
    from app.ai.providers.factory import MissingKey, make_provider

    def mk(_args, settings, _model):
        try:
            return make_provider(model, settings, thinking, boxes)
        except MissingKey as exc:
            sys.exit(f"HATA: {exc}")
    module.make_provider = mk


def _run(module, argv: list[str]) -> None:
    old = sys.argv
    sys.argv = argv
    try:
        module.main()
    except SystemExit as exc:  # araç "bulunamadı" gibi bir nedenle çıktıysa devam et
        if exc.code not in (0, None):
            print(f"  ({argv[0]} durdu: {exc.code})")
    finally:
        sys.argv = old


def run_analysis(a) -> None:
    import evals.run_ai as R
    _patched(R, a.model, a.thinking, a.boxes)
    argv = ["run_ai", "--model", a.tag, "--delay", str(a.delay)]
    argv += ["--only", *a.only] if a.only else []
    argv += ["--limit", str(a.limit)] if a.limit else []
    print("\n######## 1) GÖRSEL ANALİZİ ########")
    _run(R, argv)


def run_plans(a) -> None:
    import evals.run_plan as P
    _patched(P, a.model, a.thinking, a.boxes)
    argv = ["run_plan", "--model", a.tag, "--level", "intermediate", "--lang", "tr", "--delay", str(a.delay)]
    argv += ["--only", *a.only] if a.only else []
    argv += ["--limit", str(a.limit)] if a.limit else []
    print("\n######## 2) DERS PLANI ########")
    _run(P, argv)


def run_injection(a) -> int | None:
    import evals.check_injection as I
    I.AN_DIR = Path("evals/outputs/analysis/analysis_v2") / a.tag
    I.PLAN_DIR = Path("evals/outputs/plans/plan_v2") / a.tag / PLAN_SET
    print("\n######## 3) ENJEKSİYON TESTİ (yeni model) ########")
    try:
        return I.main()
    except Exception as exc:  # enjeksiyon görselleri yoksa vb.
        print(f"  enjeksiyon testi çalışmadı: {exc!r}")
        return None


# ---------------- 4: karşılaştırma tablosu (AI çağırmaz) ----------------
def _load(folder: Path) -> dict[str, dict]:
    out = {}
    for p in sorted(folder.glob("*.json")) if folder.exists() else []:
        try:
            out[p.stem] = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return out


def _primary(rec: dict | None) -> dict | None:
    a = (rec or {}).get("analysis") or {}
    return next((o for o in a.get("objects", []) if o.get("role") == "primary"), None)


def _iou(b1, b2) -> float | None:
    if not b1 or not b2:
        return None
    x0, y0 = max(b1[0], b2[0]), max(b1[1], b2[1])
    x1, y1 = min(b1[2], b2[2]), min(b1[3], b2[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    union = (b1[2] - b1[0]) * (b1[3] - b1[1]) + (b2[2] - b2[0]) * (b2[3] - b2[1]) - inter
    return round(inter / union, 2) if union > 0 else None


def _lift(rec: dict | None) -> float | None:
    p = _primary(rec)
    if not p:
        return None
    return ((rec.get("cv_check") or {}).get("edge_lift") or {}).get(p["id"])


def _type(rec):
    a = (rec or {}).get("analysis")
    return a["image_type"]["value"] if a else ""


def _plan_score(rec: dict | None) -> float | None:
    if not rec or not rec.get("plan"):
        return None
    from app.ai.schemas.plan import Plan
    from evals.score_plans import checks
    try:
        c = checks(Plan.model_validate(rec["plan"]))
    except Exception:
        return None
    return sum(c.values()) / len(c)


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def _f(x, nd=2, pct=False):
    if x is None:
        return "-"
    return f"%{100 * x:.0f}" if pct else f"{x:.{nd}f}"


def report(a) -> None:
    from evals.run_ai import file_category, type_matches
    new_an, base_an = _load(AN_ROOT / a.tag), _load(AN_ROOT / a.base)
    new_pl, base_pl = _load(PLAN_ROOT / a.tag / PLAN_SET), _load(PLAN_ROOT / a.base / PLAN_SET)
    names = sorted(new_an)
    if a.only:
        names = [n for n in names if any(n.startswith(o) for o in a.only)]
    if not names:
        print(f"\nYeni modelin analizi yok: {AN_ROOT / a.tag}")
        return

    rows = []
    for n in names:
        c, g = new_an.get(n), base_an.get(n)
        cat = file_category(n + ".jpg")
        pc, pg = _primary(c), _primary(g)
        rows.append({
            "görsel": n,
            "tür_" + a.tag: _type(c), "tür_" + a.base: _type(g),
            "tür_doğru_yeni": type_matches(cat, _type(c)) if c and c.get("analysis") else None,
            "tür_doğru_base": type_matches(cat, _type(g)) if g and g.get("analysis") else None,
            "ana_nesne_yeni": (pc or {}).get("label", ""), "ana_nesne_base": (pg or {}).get("label", ""),
            "kutu_örtüşme_iou": _iou((pc or {}).get("bbox"), (pg or {}).get("bbox")),
            "kenar_yeni": _lift(c), "kenar_base": _lift(g),
            "analiz_ok_yeni": (c or {}).get("status") == "ok", "analiz_ok_base": (g or {}).get("status") == "ok",
            "ilk_deneme_yeni": ((c or {}).get("meta") or {}).get("first_try_ok"),
            "süre_yeni": ((c or {}).get("meta") or {}).get("latency_s"),
            "süre_base": ((g or {}).get("meta") or {}).get("latency_s"),
            "plan_puan_yeni": _plan_score(new_pl.get(n)), "plan_puan_base": _plan_score(base_pl.get(n)),
            "plan_ai_yeni": (new_pl.get(n) or {}).get("status") == "ok" if n in new_pl else None,
        })

    def tok(recs, key):
        return sum(((r.get("meta") or {}).get(key) or 0) for r in recs)

    def cost(recs, model):
        recs = [r for r in recs if r]
        if not recs:
            return None
        return estimate_cost_usd(model, tok(recs, "input_tokens"), tok(recs, "output_tokens") + tok(recs, "thinking_tokens"))

    sel_new_an = [new_an[n] for n in names]
    sel_new_pl = [new_pl[n] for n in names if n in new_pl]
    sel_base_an = [base_an[n] for n in names if n in base_an]
    sel_base_pl = [base_pl[n] for n in names if n in base_pl]

    def rate(key):
        v = [r[key] for r in rows if r[key] is not None]
        return (sum(bool(x) for x in v) / len(v)) if v else None

    c_an, c_pl = cost(sel_new_an, a.model), cost(sel_new_pl, a.model)
    g_an, g_pl = cost(sel_base_an, a.base), cost(sel_base_pl, a.base)
    per_lesson_new = ((c_an or 0) / max(1, len(sel_new_an)) + (c_pl or 0) / max(1, len(sel_new_pl))) if c_an else None
    per_lesson_base = ((g_an or 0) / max(1, len(sel_base_an)) + (g_pl or 0) / max(1, len(sel_base_pl))) if g_an else None

    W = 34
    print(f"\n######## 4) KARŞILAŞTIRMA  ({len(names)} görsel) ########")
    print(f"{'ölçüt':<{W}}{a.tag:>20}{a.base:>24}")
    lines = [
        ("analiz geçerli", rate("analiz_ok_yeni"), rate("analiz_ok_base"), True),
        ("ilk denemede geçerli (yeni)", rate("ilk_deneme_yeni"), None, True),
        ("konu türü doğru", rate("tür_doğru_yeni"), rate("tür_doğru_base"), True),
        ("ana nesne kutusu kenar skoru (ort.)", _mean(r["kenar_yeni"] for r in rows), _mean(r["kenar_base"] for r in rows), False),
        ("plan karnesi (ort. puan)", _mean(r["plan_puan_yeni"] for r in rows), _mean(r["plan_puan_base"] for r in rows), False),
        ("plan AI ile üretildi (yedek değil)", rate("plan_ai_yeni"), None, True),
        ("analiz süresi (ort. sn)", _mean(r["süre_yeni"] for r in rows), _mean(r["süre_base"] for r in rows), False),
        ("1 ders maliyeti (analiz+plan, $)", per_lesson_new, per_lesson_base, False),
    ]
    for label, x, y, pct in lines:
        nd = 4 if "$" in label else 2
        print(f"{label:<{W}}{_f(x, nd, pct):>20}{_f(y, nd, pct):>24}")
    ious = [r["kutu_örtüşme_iou"] for r in rows if r["kutu_örtüşme_iou"] is not None]
    if ious:
        print(f"{'ana kutular örtüşmesi (IoU medyan)':<{W}}{statistics.median(ious):>20.2f}   (1 = aynı kutu)")
    spent = (c_an or 0) + (c_pl or 0)
    print(f"\nBu ölçümde yeni modele harcanan (tahmini): ${spent:.3f}   (1.000 ders ≈ ${(per_lesson_new or 0) * 1000:.2f})")
    print("Not: kenar skoru >1 = kutu detaylı bölgede (ana nesne için iyi). Gemini 'doğru cevap' değil, yalnız kıyas.")

    low = [r for r in rows if (r["kutu_örtüşme_iou"] is not None and r["kutu_örtüşme_iou"] < 0.5)]
    if low:
        print("\nAna nesne kutusu belirgin farklı olanlar (önizlemede iki modelin kutusuna bak):")
        for r in low[:12]:
            print(f"  {r['görsel']:<34} IoU {r['kutu_örtüşme_iou']:.2f}  yeni: {r['ana_nesne_yeni'][:22]:<22} base: {r['ana_nesne_base'][:22]}")
    wrong = [r for r in rows if r["tür_doğru_yeni"] is False]
    if wrong:
        print("\nYeni modelin konu türünü yanlış bulduğu görseller:")
        for r in wrong:
            print(f"  {r['görsel']:<34} {r['tür_' + a.tag]}  (base: {r['tür_' + a.base]})")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{a.tag}_vs_{a.base}.csv".replace("/", "_")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nTablo     : {path}")
    print(f"Önizleme  : {AN_ROOT / a.tag / 'index.html'}")
    print(f"            {AN_ROOT / a.base / 'index.html'}")
    print(f"Planlar   : {PLAN_ROOT / a.tag / PLAN_SET / 'index.html'}")


def main() -> None:
    ap = argparse.ArgumentParser(description="AI sağlayıcı karşılaştırması (laboratuvar)")
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--base", default=None, help="karşılaştırılacak kayıtlı model (varsayılan: .env AI_MODEL / Gemini)")
    ap.add_argument("--thinking", choices=["minimal", "low", "medium", "high"])
    ap.add_argument("--boxes", choices=["norm", "pixel"], default="pixel",
                    help="Claude kutu biçimi: norm = komuttaki 0-1000, pixel = görselin pikselleri (sonra 0-1000'e çevrilir)")
    ap.add_argument("--step", nargs="+", choices=["analysis", "plan", "injection", "report", "all"], default=["all"])
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--delay", type=float, default=1.0)
    a = ap.parse_args()
    a.tag = a.model + ("-px" if a.boxes == "pixel" else "")  # sonuç klasörünün adı (eski sonuçlar korunur)
    a.base = a.base or load_settings().ai_model
    if a.base.startswith("claude"):
        a.base = "gemini-3.1-flash-lite"
    steps = {"analysis", "plan", "injection", "report"} if "all" in a.step else set(a.step)
    if "analysis" in steps:
        run_analysis(a)
    if "plan" in steps:
        run_plans(a)
    if "injection" in steps and not a.only and not a.limit:
        run_injection(a)
    if "report" in steps:
        report(a)


if __name__ == "__main__":
    main()
