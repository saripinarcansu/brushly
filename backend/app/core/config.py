"""Ayarlar: .env dosyasından okunur. Anahtarlar asla koda yazılmaz."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = "gemini-3.1-flash-lite"

# Ücretli katman fiyatları (1 milyon token için, USD: giriş, çıkış). Kaynak: Gemini fiyat sayfası, Ekim 2026.
# Ücretsiz katmanda bedel yok; bu tablo yalnızca "ücretli olsaydı ne tutardı" hesabı içindir.
# gemini-3.8-flash fiyatı 1 Ocak 2027'de (1.50, 7.50) olacak.
PRICES_USD_PER_MILLION = {
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3-flash-preview": (0.50, 3.00),
    "gemini-3.8-flash": (0.75, 3.75),
    # Anthropic (Claude) fiyat sayfası, 2026-11-25. Haiku 5.5: 100 bin token altı istem için (bizimkiler ~2-4 bin).
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    ai_model: str
    anthropic_api_key: str = ""


def load_settings() -> Settings:
    load_dotenv(BACKEND_DIR / ".env")
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        ai_model=os.getenv("AI_MODEL", "").strip() or DEFAULT_MODEL,
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
    )


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    """Düşünme (thinking) tokenları da çıkış fiyatından ücretlendirilir: output_tokens'a dahil edin."""
    prices = PRICES_USD_PER_MILLION.get(model)
    if prices is None:
        return None
    return (input_tokens * prices[0] + output_tokens * prices[1]) / 1_000_000
