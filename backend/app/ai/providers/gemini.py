"""Gemini adaptörü (google-genai SDK)."""
import re
import time
from typing import Sequence

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from .base import AIError, AIProvider, AIResult, ImagePart, Usage


def _map_error(exc: errors.APIError) -> AIError:
    code = getattr(exc, "code", None)
    message = str(getattr(exc, "message", "") or exc)
    retry = re.search(r"retry in ([\d.]+)s", message, re.IGNORECASE)
    retry_after = float(retry.group(1)) if retry else None
    if code == 429:
        daily = re.search(r"per ?day|daily", message, re.IGNORECASE)
        return AIError("daily_quota" if daily else "rate_limit", message[:400], retry_after)
    if code in (401, 403) or "API key not valid" in message:
        return AIError("auth", message[:400])
    if code is not None and code >= 500:
        return AIError("server", message[:400], retry_after)
    return AIError("other", message[:400])


class GeminiProvider(AIProvider):
    def __init__(self, api_key: str, model: str, thinking_level: str | None = None):
        self._client = genai.Client(api_key=api_key)
        self.model = model
        self._thinking_level = thinking_level

    def generate_structured(
        self, *, system: str, prompt: str, images: Sequence[ImagePart], schema: type[BaseModel]
    ) -> AIResult:
        # Resmi doküman: tek görselde metin görselden ÖNCE gelir. Sıcaklık (temperature) ayarlanmaz.
        contents = [prompt] + [types.Part.from_bytes(data=i.data, mime_type=i.mime_type) for i in images]
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
        )
        if self._thinking_level:
            config.thinking_config = types.ThinkingConfig(thinking_level=self._thinking_level)

        start = time.perf_counter()
        try:
            response = self._client.models.generate_content(model=self.model, contents=contents, config=config)
        except errors.APIError as exc:
            raise _map_error(exc) from exc
        latency = time.perf_counter() - start

        text = response.text
        if not text:
            feedback = getattr(response, "prompt_feedback", None)
            raise AIError("blocked", f"Boş yanıt (güvenlik filtresi olabilir). {feedback or ''}".strip())

        u = response.usage_metadata
        usage = Usage(
            input_tokens=(u.prompt_token_count or 0) if u else 0,
            output_tokens=(u.candidates_token_count or 0) if u else 0,
            thinking_tokens=(u.thoughts_token_count or 0) if u else 0,
        )
        return AIResult(text=text, usage=usage, model=self.model, latency_s=latency)
