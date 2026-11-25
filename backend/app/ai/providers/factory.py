"""Model adına göre doğru sağlayıcıyı kurar: "claude-..." -> Anthropic, diğerleri -> Gemini.
Anahtarlar yalnızca backend\\.env dosyasından gelir (config.load_settings)."""
from __future__ import annotations

from app.core.config import Settings

from .base import AIProvider


class MissingKey(RuntimeError):
    pass


def is_claude(model: str) -> bool:
    return model.startswith("claude")


def make_provider(model: str, settings: Settings, thinking: str | None = None, boxes: str = "pixel") -> AIProvider:
    if is_claude(model):
        if not settings.anthropic_api_key:
            raise MissingKey("ANTHROPIC_API_KEY bulunamadı. backend\\.env dosyasını kontrol et.")
        from .claude import ClaudeProvider
        return ClaudeProvider(settings.anthropic_api_key, model, thinking_level=thinking, box_mode=boxes)
    if not settings.gemini_api_key:
        raise MissingKey("GEMINI_API_KEY bulunamadı. backend\\.env dosyasını kontrol et.")
    from .gemini import GeminiProvider
    return GeminiProvider(settings.gemini_api_key, model, thinking_level=thinking)
