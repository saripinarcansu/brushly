"""Stage 1 analizlerinden ders planı üretir (Stage 2) ve sonuçları gösterir. Görseli tekrar analiz ETMEZ.

Kullanım (backend klasöründen):
    python -m evals.run_plan --no-ai --level all           # yapay zekâsız: yedek planları gör (API çağrısı yok)
    python -m evals.run_plan --fake                        # sahte yapay zekâ ile hattı dene
    python -m evals.run_plan --only 006 --level beginner   # tek görsel, gerçek Gemini
    python -m evals.run_plan --level beginner advanced --lang tr
    python -m evals.run_plan --technique watercolor --limit 5
Girdi : evals/outputs/analysis/analysis_v2/<model>/*.json   (Adım 4c çıktısı)
Çıktı : evals/outputs/plans/plan_v2/<model>/<seviye>_<dil>_<teknik>/  ->  index.html, report.csv, <ad>.json
"""
import argparse
import csv
import html
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from pydantic import ValidationError

from app.ai.analysis_service import prepare_image
from app.ai.plan_service import generate_plan
from app.ai.prompts.plan_v2 import PROMPT_VERSION
from app.ai.providers.base import AIError
from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import LEVEL_STEPS, LEVELS, SCHEMA_VERSION, TECHNIQUES
from app.core.config import estimate_cost_usd, load_settings

EVALS_DIR = Path(__file__).parent
IMAGES_DIR = EVALS_DIR / "images"
ANALYSIS_ROOT = EVALS_DIR / "outputs" / "analysis" / "analysis_v2"
PLANS_DIR = EVALS_DIR / "outputs" / "plans"


def load_analyses(src: Path) -> list[tuple[dict, Analysis]]:
    items = []
    for p in sorted(src.glob("*.json")):
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if rec.get("status") != "ok" or not rec.get("analysis"):
            continue
        try:
            analysis = Analysis.model_validate(rec["analysis"])
        except ValidationError:
            print(f"  atlandı (şema uyuşmuyor, eski analiz olabilir): {p.name}")
            continue
        items.append((rec["meta"], analysis))
    return items


def make_provider(args, settings, model: str):
    if args.no_ai:
        return None
    if args.fake:
        from app.ai.providers.fake_plan import FakePlanProvider
        return FakePlanProvider()
    if not settings.gemini_api_key:
        sys.exit("HATA: GEMINI_API_KEY bulunamadı. backend\\.env dosyasını kontrol et.")
    from app.ai.providers.gemini import GeminiProvider
    return GeminiProvider(settings.gemini_api_key, model, thinking_level=args.thinking)


def is_cached(json_path: Path, meta: dict, level: str, lang: str, technique: str) -> bool:
    if not json_path.exists():
        return False
    try:
        rec = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    m = rec.get("meta", {})
    return (
        rec.get("status") == "ok"
        and m.get("analysis_sha256") == meta["image_sha256"]
        and m.get("analysis_prompt_version") == meta["prompt_version"]
        and m.get("analysis_schema_version") == meta["schema_version"]
        and m.get("plan_prompt_version") == PROMPT_VERSION
        and m.get("plan_schema_version") == SCHEMA_VERSION
        and (m.get("level"), m.get("language"), m.get("technique")) == (level, lang, technique)
    )


def build_record(meta: dict, analysis: Analysis, model: str, level: str, lang: str, technique: str, outcome) -> dict:
    total_out = outcome.usage.output_tokens + outcome.usage.thinking_tokens
    return {
        "meta": {
            "file": meta["file"],
            "analysis_sha256": meta["image_sha256"],
            "analysis_prompt_version": meta["prompt_version"],
            "analysis_schema_version": meta["schema_version"],
            "plan_prompt_version": PROMPT_VERSION,
            "plan_schema_version": SCHEMA_VERSION,
            "model": model,
            "level": level,
            "language": lang,
            "technique": technique,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mode": outcome.mode,
            "primary_coverage": round(outcome.coverage, 3),
            "attempts": outcome.attempts,
            "first_try_ok": outcome.first_try_ok,
            "latency_s": round(outcome.latency_s, 2),
            "input_tokens": outcome.usage.input_tokens,
            "output_tokens": outcome.usage.output_tokens,
            "thinking_tokens": outcome.usage.thinking_tokens,
            "est_cost_usd": estimate_cost_usd(model, outcome.usage.input_tokens, total_out),
        },
        "status": "ok" if outcome.source == "ai" else "fallback",
        "plan": outcome.plan.model_dump(),
        "object_labels": {o.id: o.label for o in analysis.objects},
        "validation": {"errors": outcome.validation.errors, "warnings": outcome.validation.warnings},
        "ai_errors": outcome.ai_errors,
        "first_attempt_errors": outcome.first_attempt_errors,
        "fallback_reason": outcome.fallback_reason,
        "raw_text": outcome.raw_text,
    }


def load_records(out_dir: Path) -> list[dict]:
    records = []
    for p in sorted(out_dir.glob("*.json")):
        try:
            records.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return records


def write_csv(out_dir: Path, records: list[dict]) -> None:
    with (out_dir / "report.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "level", "language", "technique", "mode", "primary_coverage", "source", "attempts", "steps",
                    "steps_in_range", "latency_s", "in_tokens", "out_tokens", "est_cost_usd", "fallback_reason",
                    "first_attempt_errors", "warnings"])
        for r in records:
            m, p = r["meta"], r["plan"]
            lo, hi = LEVEL_STEPS[m["level"]]
            n = len(p["steps"])
            w.writerow([m["file"], m["level"], m["language"], m["technique"], m["mode"], m["primary_coverage"],
                        "ai" if r["status"] == "ok" else "fallback", m["attempts"], n, "yes" if lo <= n <= hi else "no",
                        m["latency_s"], m["input_tokens"], m["output_tokens"], m["est_cost_usd"],
                        r["fallback_reason"] or "", " | ".join(r["first_attempt_errors"]), " | ".join(r["validation"]["warnings"])])


def summarize(records: list[dict], model: str, label: str) -> None:
    n = len(records)
    if not n:
        print("Henüz kayıt yok.")
        return
    ai = [r for r in records if r["status"] == "ok"]
    fb = [r for r in records if r["status"] != "ok"]
    first = sum(r["meta"]["first_try_ok"] for r in records)
    steps = sum(len(r["plan"]["steps"]) for r in records) / n
    in_range = sum(LEVEL_STEPS[r["meta"]["level"]][0] <= len(r["plan"]["steps"]) <= LEVEL_STEPS[r["meta"]["level"]][1] for r in records)
    ins = sum(r["meta"]["input_tokens"] for r in records)
    outs = sum(r["meta"]["output_tokens"] for r in records)
    think = sum(r["meta"]["thinking_tokens"] for r in records)
    lat = sum(r["meta"]["latency_s"] for r in records) / n
    warns = sum(len(r["validation"]["warnings"]) for r in records)
    print(f"\nÖZET  ({label}, model: {model}, komut: {PROMPT_VERSION})")
    print(f"  plan: {n}   yapay zekâ planı: {len(ai)}   yedek plan: {len(fb)}")
    if model != "none":
        print(f"  ilk denemede doğrulamadan geçen: {first}/{n}  (%{100 * first / n:.0f})")
    print(f"  ortalama adım sayısı: {steps:.1f}   seviye aralığında: {in_range}/{n}   toplam uyarı: {warns}")
    print(f"  ortalama süre: {lat:.1f} sn/plan   toplam token: giriş {ins}, çıkış {outs}, düşünme {think}")
    cost = estimate_cost_usd(model, ins, outs + think)
    if cost is not None and ins:
        print(f"  ücretli katmanda olsaydı: plan başına ~${cost / n:.4f}  (1000 plan ~${cost / n * 1000:.2f})")
    for r in [x for x in fb if not (x["fallback_reason"] or "").startswith("AI kullanılmadı")][:5]:
        print(f"  yedek plan nedeni [{r['meta']['file']}]: {(r['fallback_reason'] or '')[:150]}")


def build_html(out_dir: Path, records: list[dict], model: str, label: str) -> None:
    esc = html.escape
    cards = []
    for r in records:
        m, p, labels = r["meta"], r["plan"], r.get("object_labels", {})
        stem = Path(m["file"]).stem
        lo, hi = LEVEL_STEPS[m["level"]]
        ok_range = lo <= len(p["steps"]) <= hi
        src = "ai" if r["status"] == "ok" else "fallback"
        badges = (
            f'<span class="b {src}">{src}</span><span class="b">{esc(m["level"])}</span><span class="b">{esc(m["language"])}</span>'
            f'<span class="b">{esc(m["technique"])}</span><span class="b">mod: {esc(m["mode"])} ({m["primary_coverage"]:.0%})</span>'
            f'<span class="b {"ok" if ok_range else "bad"}">{len(p["steps"])} adım ({lo}-{hi})</span>'
        )
        mats = "".join(f'<span class="chip">{esc(x)}</span>' for x in p["materials"])
        steps = []
        for s in p["steps"]:
            focus = "".join(
                f'<span class="pill f">{esc(i)} {esc(labels.get(i, ""))}</span>' for i in s["focus_object_ids"]
            )
            tip = f'<p class="tip"><b>İpucu</b> {esc(s["tip"])}</p>' if s["tip"] else ""
            mistake = f'<p class="mis"><b>Sık hata</b> {esc(s["common_mistake"])}</p>' if s["common_mistake"] else ""
            steps.append(
                f'<li><div class="n">{s["index"]}</div><div class="sb"><h3>{esc(s["title"])}'
                f'<span class="pill t">{esc(s["step_type"])}</span><span class="pill l">{esc(s["guide_layer"])}</span>{focus}</h3>'
                f'<p>{esc(s["instruction"])}</p>{tip}{mistake}</div></li>'
            )
        problems = "".join(f'<li class="warn">{esc(w)}</li>' for w in r["validation"]["warnings"])
        problems += "".join(f'<li class="err">{esc(e)}</li>' for e in r["validation"]["errors"])
        problems += "".join(f'<li class="warn">1. denemede reddedildi: {esc(e)}</li>' for e in r["first_attempt_errors"])
        if r["fallback_reason"] and not r["fallback_reason"].startswith("AI kullanılmadı"):
            problems += f'<li class="err">Yedek plan nedeni: {esc(r["fallback_reason"])}</li>'
        cost = m["est_cost_usd"]
        meta = (f'{m["latency_s"]} sn · giriş {m["input_tokens"]} · çıkış {m["output_tokens"]} · deneme {m["attempts"]}'
                + (f" · ~${cost:.4f}" if cost is not None else ""))
        cards.append(
            f'<article><div class="im"><img loading="lazy" src="img/{quote(stem)}.jpg" onerror="this.style.display=\'none\'"></div>'
            f'<div class="tx"><h2>{esc(m["file"])}</h2><div>{badges}</div><p class="sum">{esc(p["summary"])}</p>'
            f'<div class="mats">{mats}</div><ol class="steps">{"".join(steps)}</ol>'
            f'<ul class="pr">{problems}</ul><p class="meta">{esc(meta)}</p></div></article>'
        )
    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Brushly Plan Lab</title>
<style>
body{{font-family:system-ui,sans-serif;background:#14161a;color:#e8e8ea;margin:0;padding:24px}}
h1{{margin:0 0 4px}} .sub{{color:#8b8f98;margin:0 0 20px;font-size:14px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(640px,1fr));gap:16px}}
article{{display:flex;gap:14px;background:#1c1f26;border-radius:12px;padding:14px}}
.im{{flex:0 0 200px}} img{{width:200px;border-radius:8px;display:block;background:#000}}
.tx{{min-width:0;font-size:13px;flex:1}} h2{{font-size:14px;margin:0 0 6px;word-break:break-all}}
.b{{display:inline-block;border-radius:10px;padding:1px 9px;font-size:12px;margin:0 6px 6px 0;background:#2a2e36}}
.b.ai,.b.ok{{background:#1f4d36;color:#8fe3b5}} .b.fallback{{background:#5a3f16;color:#ffcf7a}} .b.bad{{background:#5a1f24;color:#ff9aa2}}
.sum{{margin:4px 0 8px;font-size:14px}} .chip{{display:inline-block;border:1px solid #333845;border-radius:8px;padding:1px 8px;margin:0 6px 6px 0;font-size:12px;color:#b9bdc7}}
.steps{{list-style:none;padding:0;margin:8px 0 0}} .steps li{{display:flex;gap:10px;padding:8px 0;border-top:1px solid #272b33}}
.n{{flex:0 0 24px;height:24px;border-radius:50%;background:#3b4252;text-align:center;line-height:24px;font-size:12px;font-weight:600}}
.sb{{min-width:0}} .sb h3{{margin:0 0 3px;font-size:13.5px}} .sb p{{margin:2px 0}}
.pill{{display:inline-block;border-radius:8px;padding:0 7px;font-size:11px;margin-left:6px;font-weight:400}}
.pill.t{{background:#243b55;color:#9cc7ff}} .pill.l{{background:#33293f;color:#cdb6ee}} .pill.f{{background:#4a2a2a;color:#ffb3b3}}
.tip{{color:#8fe3b5}} .mis{{color:#ffcf7a}} .tip b,.mis b{{font-weight:600}}
.pr{{margin:10px 0 0;padding-left:18px}} .err{{color:#ff9aa2}} .warn{{color:#ffcf7a}} .meta{{color:#6b6f78;font-size:12px;margin:8px 0 0}}
@media(max-width:700px){{.grid{{grid-template-columns:1fr}} article{{flex-direction:column}} .im,img{{width:100%;flex-basis:auto}}}}
</style></head><body>
<h1>Brushly Plan Lab</h1><p class="sub">{esc(label)} · model: {esc(model)} · komut: {PROMPT_VERSION} · {len(records)} plan</p>
<div class="grid">{''.join(cards)}</div></body></html>"""
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 2 ders planı üretimi (laboratuvar)")
    ap.add_argument("--level", nargs="+", choices=[*LEVELS, "all"], default=["beginner"], help="seviye(ler) ya da all")
    ap.add_argument("--lang", choices=["tr", "en"], default="tr")
    ap.add_argument("--technique", choices=list(TECHNIQUES), default="pencil")
    ap.add_argument("--only", nargs="*", help="yalnızca bu numara/ön ekle başlayan dosyalar (örn. 006 021)")
    ap.add_argument("--limit", type=int, help="en fazla kaç görsel")
    ap.add_argument("--model", help="model adı (varsayılan: .env'deki AI_MODEL ya da gemini-3.1-flash-lite)")
    ap.add_argument("--thinking", choices=["minimal", "low", "medium", "high"], help="düşünme seviyesi")
    ap.add_argument("--delay", type=float, default=5.0, help="çağrılar arası bekleme (sn)")
    ap.add_argument("--force", action="store_true", help="önbelleği yok say, yeniden üret")
    ap.add_argument("--fake", action="store_true", help="sahte yapay zekâ (API çağrısı yok)")
    ap.add_argument("--no-ai", action="store_true", help="yapay zekâ kullanma, yalnızca yedek planı üret")
    ap.add_argument("--from", dest="src", help="analiz klasörü (varsayılan: analysis_v2/<model>)")
    args = ap.parse_args()

    settings = load_settings()
    model = args.model or settings.ai_model
    model_tag = "none" if args.no_ai else ("fake" if args.fake else model)
    provider = make_provider(args, settings, model)

    src = Path(args.src) if args.src else ANALYSIS_ROOT / model
    if not src.exists() and not args.src and (args.fake or args.no_ai) and (ANALYSIS_ROOT / "fake").exists():
        src = ANALYSIS_ROOT / "fake"
    if not src.exists():
        sys.exit(f"HATA: analiz klasörü yok: {src}\nÖnce şunu çalıştır: python -m evals.run_ai   (ya da --from ile klasör ver)")
    items = load_analyses(src)
    if args.only:
        items = [(m, a) for m, a in items if any(m["file"].startswith(o) for o in args.only)]
    if args.limit:
        items = items[: args.limit]
    if not items:
        sys.exit(f"Kullanılabilir analiz bulunamadı: {src}")

    levels = list(LEVELS) if "all" in args.level else args.level
    stop_reason = None
    print(f"Analiz klasörü: {src}\nModel: {model_tag}   görsel: {len(items)}   seviyeler: {', '.join(levels)}   dil: {args.lang}   teknik: {args.technique}")

    try:
        for level in levels:
            label = f"{level} · {args.lang} · {args.technique}"
            out_dir = PLANS_DIR / PROMPT_VERSION / model_tag / f"{level}_{args.lang}_{args.technique}"
            (out_dir / "img").mkdir(parents=True, exist_ok=True)
            print(f"\n=== {label} ===  {out_dir}")
            for i, (meta, analysis) in enumerate(items, start=1):
                tag = f"[{i}/{len(items)}] {meta['file']}"
                stem = Path(meta["file"]).stem
                json_path = out_dir / f"{stem}.json"
                if not args.force and is_cached(json_path, meta, level, args.lang, args.technique):
                    print(f"{tag}  önbellekte, atlandı")
                    continue
                ref = {"image_sha256": meta["image_sha256"], "analysis_prompt_version": meta["prompt_version"],
                       "analysis_schema_version": meta["schema_version"]}
                try:
                    outcome = generate_plan(provider, analysis, level=level, technique=args.technique,
                                            language=args.lang, analysis_ref=ref, log=print)
                except AIError as exc:
                    stop_reason = (f"{exc.kind}: {exc}\n  -> Durdum. Sorunu çözünce (ya da yarın) aynı komutu "
                                   "çalıştır, kaldığı yerden devam eder.")
                    break
                record = build_record(meta, analysis, model_tag, level, args.lang, args.technique, outcome)
                json_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
                thumb = out_dir / "img" / f"{stem}.jpg"
                if not thumb.exists() and (IMAGES_DIR / meta["file"]).exists():
                    try:
                        thumb.write_bytes(prepare_image(IMAGES_DIR / meta["file"], 480))
                    except Exception:
                        pass
                kind = "AI    " if outcome.source == "ai" else "YEDEK "
                extra = "" if outcome.source == "ai" else f"  neden: {(outcome.fallback_reason or '')[:90]}"
                print(f"{tag}  {kind} {len(outcome.plan.steps):2d} adım  (mod {outcome.mode}, {outcome.latency_s:.1f} sn, "
                      f"{outcome.usage.input_tokens}+{outcome.usage.output_tokens} token, deneme {outcome.attempts}){extra}")
                if provider is not None and not args.fake:
                    time.sleep(args.delay)
            records = load_records(out_dir)
            write_csv(out_dir, records)
            build_html(out_dir, records, model_tag, label)
            summarize(records, model_tag, label)
            print(f"Önizleme: {out_dir / 'index.html'}")
            if stop_reason:
                break
    except KeyboardInterrupt:
        stop_reason = "Ctrl+C ile durduruldu. Aynı komutla kaldığı yerden devam edebilirsin."
    if stop_reason:
        print(f"\nDURDU: {stop_reason}")


if __name__ == "__main__":
    main()
