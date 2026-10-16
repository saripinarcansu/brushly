import csv
from pathlib import Path

EVALS_DIR = Path(__file__).parent
IMAGES_DIR = EVALS_DIR / "images"
MANIFEST = EVALS_DIR / "manifest.csv"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
HEADER = ["file", "category", "source_url", "license", "notes"]

def main() -> None:
    known: set[str] = set()
    if MANIFEST.exists():
        with MANIFEST.open(encoding="utf-8-sig", newline="") as f:
            known = {row["file"] for row in csv.DictReader(f)}

    new_files = sorted(
        p.name for p in IMAGES_DIR.iterdir() if p.suffix.lower() in EXTENSIONS and p.name not in known
    )

    write_header = not MANIFEST.exists()
    with MANIFEST.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(HEADER)
        for name in new_files:
            parts = name.split("_")
            category = parts[1] if len(parts) > 2 else ""
            writer.writerow([name, category, "", "", ""])

    print(f"{len(new_files)} yeni satır eklendi. Toplam görsel: {len(known) + len(new_files)}")
    print(f"Dosya: {MANIFEST}")

if __name__ == "__main__":
    main()
