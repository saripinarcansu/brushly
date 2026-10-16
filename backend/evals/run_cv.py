import csv
import html
import json
import time
from pathlib import Path
from urllib.parse import quote

from app.vision.complexity import analyze
from app.vision.lineart import line_art
from app.vision.palette import quantize_colors
from app.vision.preprocess import (
    faded_reference,
    load_image,
    resize_max_side,
    save_image,
)
from app.vision.value_map import value_map

EVALS_DIR = Path(__file__).parent
IMAGES_DIR = EVALS_DIR / "images"
OUTPUTS_DIR = EVALS_DIR / "outputs"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

# (dosya adı, başlık) sırasıyla önizlemede gösterilecek katmanlar
LAYERS = [
    ("00_reference.jpg", "Referans"),
    ("01_faded.jpg", "Soluk"),
    ("02_lineart_main.png", "Ana kontur"),
    ("03_lineart_detail.png", "Detay kontur"),
    ("04_value5.png", "Değer (5)"),
    ("05_value3.png", "Değer (3)"),
    ("06_colorblocks.png", "Renk blokları"),
]


def process_image(path: Path) -> dict:
    """Tek görseli işler, katmanları ve cv_features.json dosyasını kaydeder."""
    rgb = resize_max_side(load_image(path))  # önce aç: bozuk dosyada boş klasör oluşmasın
    out_dir = OUTPUTS_DIR / path.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    blocks, palette = quantize_colors(rgb, k=6)

    save_image(rgb, out_dir / "00_reference.jpg")
    save_image(faded_reference(rgb), out_dir / "01_faded.jpg")
    save_image(line_art(rgb, "main"), out_dir / "02_lineart_main.png")
    save_image(line_art(rgb, "detail"), out_dir / "03_lineart_detail.png")
    save_image(value_map(rgb, 5), out_dir / "04_value5.png")
    save_image(value_map(rgb, 3), out_dir / "05_value3.png")
    save_image(blocks, out_dir / "06_colorblocks.png")

    height, width = rgb.shape[:2]
    info = {
        "file": path.name,
        "width": width,
        "height": height,
        "palette": palette,
        **analyze(rgb),
    }
    (out_dir / "cv_features.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return info


def write_report(results: list[dict]) -> None:
    """Karmaşıklık sıralamasını CSV olarak kaydeder ve ekrana yazdırır."""
    ranked = sorted(results, key=lambda r: r["complexity_score"])
    with (OUTPUTS_DIR / "complexity_report.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "score", "label", "edge_density", "contour_count", "value_regions", "color_entropy"])
        for r in ranked:
            m = r["measurements"]
            writer.writerow([r["file"], r["complexity_score"], r["complexity_label"],
                             m["edge_density"], m["contour_count"], m["value_regions"], m["color_entropy"]])

    print("\nKARMAŞIKLIK SIRALAMASI (en sade -> en karmaşık)")
    for r in ranked:
        print(f"  {r['complexity_score']:3d}  {r['complexity_label']:13s} {r['file']}")


def build_index(results: list[dict]) -> None:
    """Sonuçları tek bir HTML sayfasında gösterir (çift tıkla tarayıcıda aç)."""
    rows = []
    for info in results:
        stem = Path(info["file"]).stem
        cells = "".join(
            f'<figure><img loading="lazy" src="{quote(stem)}/{name}"><figcaption>{label}</figcaption></figure>'
            for name, label in LAYERS
        )
        swatches = "".join(
            f'<span class="sw{" ac" if c.get("accent") else ""}" style="background:{c["hex"]}" '
            f'title="{c["hex"]} %{c["percent"]}"></span>'
            for c in info["palette"]
        )
        rows.append(
            f'<section><h2>{html.escape(info["file"])} '
            f'<small>{info["width"]}×{info["height"]}</small> '
            f'<span class="badge">Karmaşıklık {info["complexity_score"]} · {info["complexity_label"]}</span></h2>'
            f'<div class="layers">{cells}</div><div class="pal">{swatches}</div></section>'
        )

    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<title>Brushly CV Lab</title>
<style>
body{{font-family:system-ui,sans-serif;background:#14161a;color:#e8e8ea;margin:0;padding:24px}}
h1{{margin:0 0 16px}} h2{{font-size:16px;margin:28px 0 8px}} small{{color:#8b8f98;font-weight:400}}
.badge{{background:#2a2e36;border-radius:12px;padding:2px 10px;font-size:12px;font-weight:500;margin-left:6px}}
.layers{{display:flex;gap:8px;overflow-x:auto}}
figure{{margin:0;flex:0 0 auto}} img{{height:200px;border-radius:8px;display:block;background:#fff}}
figcaption{{font-size:12px;color:#8b8f98;margin-top:4px;text-align:center}}
.pal{{display:flex;gap:6px;margin-top:8px}} .sw{{width:36px;height:20px;border-radius:5px;border:1px solid #ffffff22}}
.sw.ac{{outline:2px solid #fff;outline-offset:1px}}
</style></head><body><h1>Brushly CV Lab</h1>{''.join(rows)}</body></html>"""
    (OUTPUTS_DIR / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    files = sorted(p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in EXTENSIONS)
    if not files:
        print(f"Görsel bulunamadı. Şu klasöre görsel koy: {IMAGES_DIR}")
        return

    results = []
    for path in files:
        start = time.perf_counter()
        try:
            results.append(process_image(path))
            print(f"OK   {path.name}  ({time.perf_counter() - start:.2f} sn)")
        except Exception as exc:  # tek görsel bozuksa diğerleri devam etsin
            print(f"HATA {path.name}: {exc}")

    build_index(results)
    write_report(results)
    print(f"\n{len(results)}/{len(files)} görsel işlendi.")
    print(f"Önizleme sayfası: {OUTPUTS_DIR / 'index.html'}")


if __name__ == "__main__":
    main()
