"""Adım 5c — Plan kalite karnesi.

sira_dogru: başka nesneye geçerken önceki aşamaya dönmek serbest (5c düzeltmesi).

Kayıtlı planları (JSON) bulur, her birine 14 küçük kontrol uygular, seviye/dil/teknik/kaynak bazında
özet çıkarır. AI ÇAĞIRMAZ, para harcamaz, saniyeler sürer.

Çalıştır (backend klasöründen):
  python -m evals.score_plans                      # outputs\\plans altında her yeri tarar
  python -m evals.score_plans --dir outputs\\plans\\plan_v2 --min 0.85
Çıktı: ekranda tablo + outputs\\plan_scores.json   (--min altında kalırsa çıkış kodu 1)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from pydantic import ValidationError

from app.ai.schemas.plan import COLOR_TECHNIQUES, LEVEL_STEPS, STAGE_RANK, Plan

EARLY = {"setup", "proportion", "block_in"}
NEEDS_OBJECT_EXEMPT = {"setup", "proportion", "finish"}


def _words(t: str) -> int:
    return len((t or "").split())


def _first(t: str, n: int = 4) -> str:
    return " ".join((t or "").lower().split()[:n])


def _order_ok(steps) -> bool:
    """Aşamalar büyükten küçüğe ilerlemeli. İSTİSNA: geri dönen adım BAŞKA bir nesneye geçiyorsa serbesttir
    (ör. yüzün yapısından sonra elin kütlesini kurmak doğru bir öğretimdir)."""
    for a, b in zip(steps, steps[1:]):
        if STAGE_RANK[b.step_type] < STAGE_RANK[a.step_type]:
            new_obj = bool(b.focus_object_ids) and not (set(b.focus_object_ids) & set(a.focus_object_ids))
            if not new_obj:
                return False
    return True


def checks(plan: Plan) -> dict[str, bool]:
    s = plan.steps
    n = len(s)
    lo, hi = LEVEL_STEPS[plan.level]
    ranks = [STAGE_RANK[x.step_type] for x in s]
    types = [x.step_type for x in s]
    body = [x for x in s if x.step_type not in NEEDS_OBJECT_EXEMPT]
    firsts = [_first(x.instruction) for x in s]
    return {
        "adim_sayisi_araligi": lo <= n <= hi,
        "sira_dogru": _order_ok(s),
        "bitis_sonda": ("finish" not in types) or types[-1] == "finish",
        "baslangic_erken": (not s) or ranks[0] <= 2,
        "talimat_uzunlugu": all(5 <= _words(x.instruction) <= 45 for x in s),
        "baslik_uzunlugu": all(1 <= _words(x.title) <= 7 for x in s),
        "ipucu_orani": n > 0 and sum(bool(x.tip.strip()) for x in s) / n >= 0.5,
        "sik_hata_orani": n > 0 and sum(bool(x.common_mistake.strip()) for x in s) / n >= 0.3,
        "ayni_talimat_yok": len(set(x.instruction.strip().lower() for x in s)) == n,
        "baslangic_cesitliligi": len(set(firsts)) >= max(1, n - 1),
        "tur_cesitliligi": len(set(types)) >= min(4, max(1, n - 1)),
        "malzeme_ozet_var": bool(plan.materials) and 0 < _words(plan.summary) <= 30,
        "renk_adimi_uygun": plan.technique in COLOR_TECHNIQUES or "color" not in types,
        "nesne_baglantisi": (not body) or sum(bool(x.focus_object_ids) for x in body) / len(body) >= 0.5,
    }


def find_plans(root: Path):
    ok, skipped = [], 0
    for p in sorted(root.rglob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict) and isinstance(data.get("plan"), dict):
                data = data["plan"]  # {"plan": {...}} biçiminde saklanmışsa
            plan = Plan.model_validate(data)
        except (ValidationError, ValueError, KeyError, OSError):
            skipped += 1
            continue
        ok.append((p, plan))
    return ok, skipped


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="outputs/plans")
    ap.add_argument("--min", type=float, default=0.85, help="grup ortalaması bunun altına düşerse çıkış kodu 1")
    ap.add_argument("--out", default="outputs/plan_scores.json")
    a = ap.parse_args(argv)
    root = Path(a.dir)
    if not root.exists():
        print(f"Klasör yok: {root}"); return 2
    found, skipped = find_plans(root)
    if not found:
        print(f"{root} altında geçerli plan JSON'u bulunamadı ({skipped} JSON atlandı)."); return 2

    rows, groups, fails = [], defaultdict(list), Counter()
    for path, plan in found:
        c = checks(plan)
        score = sum(c.values()) / len(c)
        bad = [k for k, v in c.items() if not v]
        rows.append({"dosya": str(path), "level": plan.level, "dil": plan.language, "teknik": plan.technique,
                     "kaynak": plan.source, "adim": len(plan.steps), "puan": round(score, 3), "basarisiz": bad})
        groups[(plan.level, plan.language, plan.technique, plan.source)].append(score)
        for k in bad:
            fails[k] += 1

    print(f"{len(found)} plan puanlandı ({skipped} plan olmayan JSON atlandı)\n")
    print(f"{'seviye':<13}{'dil':<4}{'teknik':<15}{'kaynak':<9}{'adet':>5}{'ort.puan':>10}")
    worst = 1.0
    for k in sorted(groups):
        m = sum(groups[k]) / len(groups[k]); worst = min(worst, m)
        flag = "  <-- düşük" if m < a.min else ""
        print(f"{k[0]:<13}{k[1]:<4}{k[2]:<15}{k[3]:<9}{len(groups[k]):>5}{m:>10.3f}{flag}")
    print("\nEn çok takılan kontroller:")
    for k, v in fails.most_common(6):
        print(f"  {k:<24}{v:>4} plan")
    if not fails:
        print("  (hiç yok)")
    low = [r for r in rows if r["puan"] < a.min]
    if low:
        print("\nDüşük puanlı planlar (ilk 8):")
        for r in sorted(low, key=lambda r: r["puan"])[:8]:
            print(f"  {r['puan']:.2f}  {r['dosya']}  -> {', '.join(r['basarisiz'])}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"min": a.min, "planlar": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nKayıt: {a.out}")
    return 1 if worst < a.min else 0


if __name__ == "__main__":
    sys.exit(main())
