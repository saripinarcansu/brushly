"""Test görsellerini yapay zekâya analiz ettirir (Stage 1) ve sonuçları gösterir.

Kullanım (backend klasöründen):
    python -m evals.run_ai --only 006          # tek görsel dene
    python -m evals.run_ai --limit 5           # ilk 5 görsel
    python -m evals.run_ai                     # hepsi (kaldığı yerden devam eder)
    python -m evals.run_ai --model gemini-3.5-flash --thinking low
    python -m evals.run_ai --fake              # yapay zekâ çağırmadan hattı dene
Sonuç: evals/outputs/analysis/<komut sürümü>/<model>/index.html (görsel önizleme) ve report.csv
"""
import argparse
import csv
import hashlib
import html
import io
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.ai.analysis_service import analyze_image, prepare_image
from app.ai.prompts.analysis_v2 import PROMPT_VERSION
from app.ai.providers.base import AIError
from app.ai.schemas.analysis import SCHEMA_VERSION, Analysis
from app.core.config import estimate_cost_usd, load_settings
from app.vision.box_check import box_edge_lift

EVALS_DIR = Path(__file__).parent
IMAGES_DIR = EVALS_DIR / "images"
ANALYSIS_DIR = EVALS_DIR / "outputs" / "analysis"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ROLE_COLORS = {"primary": (255, 82, 82), "secondary": (66, 165, 245), "background": (170, 170, 170)}


def file_category(name: str) -> str:
    parts = name.split("_")
    return parts[1] if len(parts) > 2 else ""


# Dosya adındaki kategori -> modelin verebileceği kabul edilen konu türleri.
# Listede olmayan kategoriler (edge, fantasy, artwork) için tür beklentisi yoktur.
EXPECTED_TYPES = {
    "portrait": {"portrait"},
    "animal": {"animal"},
    "landscape": {"landscape"},
    "architecture": {"architecture"},
    "abstract": {"abstract"},
    "food": {"food"},
    "vehicle": {"vehicle"},
    "plant": {"plant", "landscape"},  # geniş planda ağaç = manzara
    "object": {"object", "food"},     # meyve tabağı = yiyecek
}


def type_matches(category: str, image_type: str) -> bool | None:
    """True/False; bu kategori için beklenti yoksa None."""
    expected = EXPECTED_TYPES.get(category)
    return None if expected is None else image_type in expected


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def draw_boxes(image_bytes: bytes, analysis: Analysis) -> Image.Image:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    draw = ImageDraw.Draw(img)
    w, h = img.size
    try:
        font = ImageFont.load_default(size=max(20, w // 26))
    except TypeError:  # eski Pillow
        font = ImageFont.load_default()
    for obj in reversed(analysis.objects):  # ana nesne en üstte kalsın
        x0, y0, x1, y1 = obj.bbox
        box = (x0 * w, y0 * h, x1 * w, y1 * h)
        color = ROLE_COLORS[obj.role]
        draw.rectangle(box, outline=color, width=max(3, w // 160))
        label = f"{obj.id} {obj.label}"
        tag_w = draw.textlength(label, font=font) + 8
        tag_h = font.size + 8 if hasattr(font, "size") else 16
        top = max(0, box[1] - tag_h)
        draw.rectangle((box[0], top, box[0] + tag_w, top + tag_h), fill=color)
        draw.text((box[0] + 4, top + 2), label, fill=(255, 255, 255), font=font)
    fx, fy = analysis.composition.focal_point
    r = max(5, w // 90)
    draw.ellipse((fx * w - r, fy * h - r, fx * w + r, fy * h + r), outline=(255, 214, 0), width=3)
    return img


def compute_cv_check(image_bytes: bytes, analysis: Analysis | None) -> dict:
    """Yapay zekâ kutularını CV ile sınar (şimdilik yalnızca raporlanır)."""
    if analysis is None:
        return {}
    rgb = np.asarray(Image.open(io.BytesIO(image_bytes)).convert("RGB"))
    return {"edge_lift": box_edge_lift(rgb, {o.id: o.bbox for o in analysis.objects})}


def make_provider(args, settings, model: str):
    if args.fake:
        from app.ai.providers.fake import FakeProvider
        return FakeProvider()
    if not settings.gemini_api_key:
        sys.exit("HATA: GEMINI_API_KEY bulunamadı. backend\\.env dosyasını kontrol et.")
    from app.ai.providers.gemini import GeminiProvider
    return GeminiProvider(settings.gemini_api_key, model, thinking_level=args.thinking)


def is_cached(json_path: Path, sha: str) -> bool:
    if not json_path.exists():
        return False
    try:
        rec = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    meta = rec.get("meta", {})
    return (
        rec.get("status") == "ok"
        and meta.get("image_sha256") == sha
        and meta.get("prompt_version") == PROMPT_VERSION
        and meta.get("schema_version") == SCHEMA_VERSION
    )


def build_record(path: Path, sha: str, model: str, outcome, cv_check: dict | None = None) -> dict:
    total_out = outcome.usage.output_tokens + outcome.usage.thinking_tokens
    status = "error" if outcome.error else ("ok" if outcome.ok else "invalid")
    return {
        "meta": {
            "file": path.name,
            "image_sha256": sha,
            "model": model,
            "prompt_version": PROMPT_VERSION,
            "schema_version": SCHEMA_VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "attempts": outcome.attempts,
            "first_try_ok": outcome.first_try_ok,
            "first_attempt_errors": outcome.first_attempt_errors,
            "latency_s": round(outcome.latency_s, 2),
            "input_tokens": outcome.usage.input_tokens,
            "output_tokens": outcome.usage.output_tokens,
            "thinking_tokens": outcome.usage.thinking_tokens,
            "est_cost_usd": estimate_cost_usd(model, outcome.usage.input_tokens, total_out),
        },
        "status": status,
        "analysis": outcome.analysis.model_dump() if outcome.analysis else None,
        "validation": {"errors": outcome.validation.errors, "warnings": outcome.validation.warnings},
        "error": outcome.error,
        "raw_text": None if status == "ok" else outcome.raw_text,
        "cv_check": cv_check or {},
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
        w.writerow(["file", "category", "status", "attempts", "image_type", "type_matches", "objects",
                    "primary", "latency_s", "in_tokens", "out_tokens", "think_tokens", "est_cost_usd",
                    "errors", "warnings", "medium", "is_fictional", "primary_edge_lift", "first_attempt_errors"])
        for r in records:
            m, a = r["meta"], r["analysis"]
            cat = file_category(m["file"])
            itype = a["image_type"]["value"] if a else ""
            primary = next((o["label"] for o in (a or {}).get("objects", []) if o["role"] == "primary"), "")
            expected_ok = type_matches(cat, itype) if a else None
            match = "" if expected_ok is None else ("yes" if expected_ok else "no")
            lift = (r.get("cv_check") or {}).get("edge_lift", {}).get("obj_1", "")
            w.writerow([m["file"], cat, r["status"], m["attempts"], itype, match, len(a["objects"]) if a else 0,
                        primary, m["latency_s"], m["input_tokens"], m["output_tokens"], m["thinking_tokens"],
                        m["est_cost_usd"], " | ".join(r["validation"]["errors"] + ([r["error"]] if r["error"] else [])),
                        " | ".join(r["validation"]["warnings"]),
                        a["medium"] if a else "", a["is_fictional"] if a else "", lift,
                        " | ".join(m.get("first_attempt_errors", []))])


def summarize(records: list[dict], model: str) -> None:
    n = len(records)
    if not n:
        print("Henüz kayıt yok.")
        return
    ok = [r for r in records if r["status"] == "ok"]
    invalid = sum(r["status"] == "invalid" for r in records)
    err = sum(r["status"] == "error" for r in records)
    first = sum(r["meta"]["first_try_ok"] for r in records)
    typed = [(r, file_category(r["meta"]["file"])) for r in ok]
    typed = [(r, c) for r, c in typed if c in EXPECTED_TYPES]
    match = sum(bool(type_matches(c, r["analysis"]["image_type"]["value"])) for r, c in typed)
    ins = sum(r["meta"]["input_tokens"] for r in records)
    outs = sum(r["meta"]["output_tokens"] for r in records)
    think = sum(r["meta"]["thinking_tokens"] for r in records)
    lat = sum(r["meta"]["latency_s"] for r in records) / n
    print(f"\nÖZET  (model: {model}, komut: {PROMPT_VERSION})")
    print(f"  kayıt: {n}   geçerli: {len(ok)}   geçersiz: {invalid}   hata: {err}")
    print(f"  ilk denemede doğrulamadan geçen: {first}/{n}  (%{100 * first / n:.0f})")
    retried = [r["meta"]["file"] for r in records if r["meta"]["attempts"] > 1]
    if retried:
        print(f"  yeniden sorulanlar: {', '.join(retried)}")
    if typed:
        print(f"  konu türü beklenenle uyumlu (edge/fantasy/artwork hariç): {match}/{len(typed)}")
    print(f"  ortalama süre: {lat:.1f} sn/görsel")
    print(f"  toplam token: giriş {ins}, çıkış {outs}, düşünme {think}")
    cost = estimate_cost_usd(model, ins, outs + think)
    if cost is not None:
        print(f"  ücretli katmanda olsaydı: görsel başına ~${cost / n:.4f}  (1000 analiz ~${cost / n * 1000:.2f})")
        print("  (Ücretsiz katmanda bedel yok; bu yalnızca ileride ücretli geçişin maliyet tahminidir.)")


def build_html(out_dir: Path, records: list[dict], model: str) -> None:
    esc = html.escape
    cards = []
    for r in records:
        m, a = r["meta"], r["analysis"]
        stem = Path(m["file"]).stem
        cat = file_category(m["file"])
        badges = f'<span class="b {r["status"]}">{esc(r["status"])}</span>'
        if a:
            itype = a["image_type"]["value"]
            tone = "invalid" if type_matches(cat, itype) is False else "ok"
            badges += f'<span class="b {tone}">{esc(itype)} ({a["image_type"]["confidence"]})</span>'
            badges += f'<span class="b">{esc(a["medium"])}</span>'
            if a["is_fictional"]:
                badges += '<span class="b">fictional</span>'
        rows = ""
        if a:
            lifts = (r.get("cv_check") or {}).get("edge_lift", {})

            def lift_text(o):
                v = lifts.get(o["id"])
                return "" if v is None else f", kenar {v}"

            objs = "".join(
                f'<li class="{o["role"]}"><b>{esc(o["id"])}</b> {esc(o["label"])} '
                f'<i>{o["role"]}, {o["confidence"]}{lift_text(o)}</i></li>'
                for o in a["objects"]
            )
            def lst(items):
                return "".join(f"<li>{esc(x)}</li>" for x in items) or "<li class='none'>-</li>"
            c, p, li = a["composition"], a["perspective"], a["lighting"]
            rows = (
                f'<p class="sum">{esc(a["subject_summary"])}</p><ul class="objs">{objs}</ul>'
                f'<p class="kv"><b>Kompozisyon</b> {esc(c["type"])} <i>{c["confidence"]}</i> · '
                f'<b>Perspektif</b> {esc(p["type"])} <i>{p["confidence"]}</i> · '
                f'<b>Işık</b> {esc(li["direction"])}, {esc(li["quality"])} <i>{li["confidence"]}</i></p>'
                f'<h4>Zorluklar</h4><ul>{lst(a["drawing_challenges"])}</ul>'
                f'<h4>Belirsizlikler</h4><ul>{lst(a["uncertainties"])}</ul>'
                f'<h4>Görseldeki yazı</h4><ul>{lst(a["visible_text"])}</ul>'
            )
        problems = "".join(f'<li class="err">{esc(e)}</li>' for e in r["validation"]["errors"])
        if r["error"]:
            problems += f'<li class="err">{esc(r["error"])}</li>'
        problems += "".join(f'<li class="warn">{esc(w)}</li>' for w in r["validation"]["warnings"])
        problems += "".join(
            f'<li class="warn">1. denemede reddedildi: {esc(e)}</li>' for e in m.get("first_attempt_errors", [])
        )
        cost = m["est_cost_usd"]
        meta = (f'{m["latency_s"]} sn · giriş {m["input_tokens"]} · çıkış {m["output_tokens"]} · '
                f'deneme {m["attempts"]}' + (f" · ~${cost:.4f}" if cost is not None else ""))
        cards.append(
            f'<article><div class="im"><img loading="lazy" src="img/{quote(stem)}.jpg"></div>'
            f'<div class="tx"><h2>{esc(m["file"])}</h2><div>{badges}</div>{rows}'
            f'<ul class="pr">{problems}</ul><p class="meta">{esc(meta)}</p></div></article>'
        )
    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Brushly AI Lab</title>
<style>
body{{font-family:system-ui,sans-serif;background:#14161a;color:#e8e8ea;margin:0;padding:24px}}
h1{{margin:0 0 4px}} .sub{{color:#8b8f98;margin:0 0 20px;font-size:14px}}
.legend span{{display:inline-block;margin-right:14px;font-size:13px}} .legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(620px,1fr));gap:16px;margin-top:18px}}
article{{display:flex;gap:14px;background:#1c1f26;border-radius:12px;padding:12px}}
.im{{flex:0 0 290px}} img{{width:290px;border-radius:8px;display:block;background:#000}}
.tx{{min-width:0;font-size:13px}} h2{{font-size:14px;margin:0 0 6px;word-break:break-all}} h4{{margin:10px 0 2px;font-size:12px;color:#8b8f98;font-weight:600}}
.b{{display:inline-block;border-radius:10px;padding:1px 9px;font-size:12px;margin:0 6px 6px 0;background:#2a2e36}}
.b.ok{{background:#1f4d36;color:#8fe3b5}} .b.invalid{{background:#5a3f16;color:#ffcf7a}} .b.error{{background:#5a1f24;color:#ff9aa2}}
.sum{{margin:4px 0 8px}} ul{{margin:0;padding-left:18px}} .objs{{list-style:none;padding:0;margin:0 0 8px}}
.objs li{{border-left:3px solid #666;padding-left:8px;margin:2px 0}} .objs .primary{{border-color:#ff5252}} .objs .secondary{{border-color:#42a5f5}}
i{{color:#8b8f98;font-style:normal;font-size:12px}} .kv{{margin:6px 0}} .none{{color:#6b6f78;list-style:none}}
.pr{{margin-top:8px}} .err{{color:#ff9aa2}} .warn{{color:#ffcf7a}} .meta{{color:#6b6f78;font-size:12px;margin:8px 0 0}}
@media(max-width:640px){{.grid{{grid-template-columns:1fr}} article{{flex-direction:column}} .im,img{{width:100%;flex-basis:auto}}}}
</style></head><body>
<h1>Brushly AI Lab</h1><p class="sub">Model: {esc(model)} · komut: {PROMPT_VERSION} · {len(records)} görsel</p>
<div class="legend"><span><i style="background:#ff5252"></i>primary</span><span><i style="background:#42a5f5"></i>secondary</span>
<span><i style="background:#aaa"></i>background</span><span><i style="background:#ffd600"></i>odak noktası</span></div>
<div class="grid">{''.join(cards)}</div></body></html>"""
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 görsel analizi (laboratuvar)")
    ap.add_argument("--only", nargs="*", help="yalnızca bu numara/ön ekle başlayan dosyalar (örn. 006 021)")
    ap.add_argument("--limit", type=int, help="en fazla kaç görsel")
    ap.add_argument("--model", help="model adı (varsayılan: .env'deki AI_MODEL ya da gemini-3.1-flash-lite)")
    ap.add_argument("--thinking", choices=["minimal", "low", "medium", "high"], help="düşünme seviyesi")
    ap.add_argument("--delay", type=float, default=5.0, help="çağrılar arası bekleme (sn)")
    ap.add_argument("--force", action="store_true", help="önbelleği yok say, yeniden analiz et")
    ap.add_argument("--fake", action="store_true", help="sahte yapay zekâ ile dene (API çağrısı yok)")
    args = ap.parse_args()

    settings = load_settings()
    model = "fake" if args.fake else (args.model or settings.ai_model)
    provider = make_provider(args, settings, model)

    files = sorted(p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in EXTENSIONS)
    if args.only:
        files = [p for p in files if any(p.name.startswith(o) for o in args.only)]
    if args.limit:
        files = files[: args.limit]
    if not files:
        sys.exit(f"Görsel bulunamadı: {IMAGES_DIR}")

    out_dir = ANALYSIS_DIR / PROMPT_VERSION / model.replace("/", "_")
    (out_dir / "img").mkdir(parents=True, exist_ok=True)
    print(f"Model: {model}   görsel: {len(files)}   çıktı: {out_dir}\n")

    stop_reason = None
    try:
        for i, path in enumerate(files, start=1):
            tag = f"[{i}/{len(files)}] {path.name}"
            json_path = out_dir / f"{path.stem}.json"
            sha = sha256_of(path)
            if not args.force and is_cached(json_path, sha):
                print(f"{tag}  önbellekte, atlandı")
                continue
            try:
                image_bytes = prepare_image(path)
            except Exception as exc:
                print(f"{tag}  HATA (görsel açılamadı): {exc}")
                continue
            try:
                outcome = analyze_image(provider, image_bytes, log=print)
            except AIError as exc:
                if exc.kind in ("daily_quota", "auth", "rate_limit"):
                    stop_reason = (f"{exc.kind}: {exc}\n  -> Durdum. Sorunu çözünce (ya da yarın) aynı komutu "
                                   "çalıştır, kaldığı yerden devam eder.")
                    break
                print(f"{tag}  HATA ({exc.kind}): {str(exc)[:200]}")
                continue

            cv_check = compute_cv_check(image_bytes, outcome.analysis)
            record = build_record(path, sha, model, outcome, cv_check)
            json_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            if outcome.analysis:
                draw_boxes(image_bytes, outcome.analysis).save(out_dir / "img" / f"{path.stem}.jpg", quality=88)
            a = outcome.analysis
            info = f"{a.image_type.value}, {sum(1 for o in a.objects)} nesne" if a else "-"
            print(f"{tag}  {record['status'].upper():8s} {info}  ({outcome.latency_s:.1f} sn, "
                  f"{outcome.usage.input_tokens}+{outcome.usage.output_tokens} token, deneme {outcome.attempts})")
            for e in outcome.validation.errors:
                print(f"      hata: {e}")
            time.sleep(args.delay if not args.fake else 0)
    except KeyboardInterrupt:
        stop_reason = "Ctrl+C ile durduruldu. Aynı komutla kaldığı yerden devam edebilirsin."

    records = load_records(out_dir)
    write_csv(out_dir, records)
    build_html(out_dir, records, model)
    summarize(records, model)
    if stop_reason:
        print(f"\nDURDU: {stop_reason}")
    print(f"\nÖnizleme: {out_dir / 'index.html'}")
    print(f"Tablo   : {out_dir / 'report.csv'}")


if __name__ == "__main__":
    main()
