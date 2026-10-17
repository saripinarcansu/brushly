"""Gemini bağlantı testi.

1) Modelleri listele:      python -m evals.ai_check
2) Bir modeli resimle dene: python -m evals.ai_check MODEL_ADI
"""
import io
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = Path(__file__).resolve().parent / "images"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def get_client() -> genai.Client:
    load_dotenv(BACKEND_DIR / ".env")
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        sys.exit(
            "HATA: GEMINI_API_KEY bulunamadı.\n"
            f"Şu dosyayı kontrol et: {BACKEND_DIR / '.env'}\n"
            "İçinde şu satır olmalı: GEMINI_API_KEY=anahtarin"
        )
    return genai.Client(api_key=key)


def list_models(client: genai.Client) -> None:
    print("generateContent destekleyen Gemini modelleri:\n")
    found = 0
    for m in client.models.list():
        actions = m.supported_actions or []
        name = (m.name or "").removeprefix("models/")
        if "generateContent" in actions and name.startswith("gemini"):
            print(f"  {name}")
            found += 1
    print(f"\n{found} model listelendi.")
    print("Bir tanesini denemek için:  python -m evals.ai_check MODEL_ADI")


def small_jpeg(path: Path, max_side: int = 768) -> bytes:
    im = Image.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return buf.getvalue()


def try_model(client: genai.Client, model: str) -> None:
    files = sorted(p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in EXTENSIONS)
    if not files:
        sys.exit(f"Test için görsel yok: {IMAGES_DIR}")
    image_path = files[5] if len(files) > 5 else files[0]  # 006_animal_kedi olmalı
    print(f"Model : {model}\nGörsel: {image_path.name}\n")

    response = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=small_jpeg(image_path), mime_type="image/jpeg"),
            "Bu görselde ne var? Türkçe, tek cümleyle anlat.",
        ],
    )
    print("Cevap :", (response.text or "").strip())
    u = response.usage_metadata
    if u:
        print(
            f"\nToken: giriş={u.prompt_token_count}  çıkış={u.candidates_token_count}  "
            f"düşünme={u.thoughts_token_count}  toplam={u.total_token_count}"
        )
    print("\nTAMAM: model görseli okuyabiliyor.")


def main() -> None:
    client = get_client()
    if len(sys.argv) < 2:
        list_models(client)
    else:
        try_model(client, sys.argv[1])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # anahtar/limit/model adı hatalarını sade göster
        print(f"\nHATA ({type(exc).__name__}): {str(exc)[:600]}")
        sys.exit(1)
