"""Yapay zekâ çağrılarında ortak "bekleyip tekrar dene" mantığı (limit ve sunucu hataları için).

Not: analysis_service.py kendi kopyasını kullanmaya devam ediyor; ileride bunu kullanacak şekilde sadeleştirilecek.
"""
import time
from typing import Callable, Sequence

from pydantic import BaseModel

from app.ai.providers.base import AIError, AIProvider, AIResult, ImagePart

MAX_NETWORK_TRIES = 4


def call_with_backoff(
    provider: AIProvider,
    *,
    system: str,
    prompt: str,
    images: Sequence[ImagePart],
    schema: type[BaseModel],
    log: Callable[[str], None] = lambda _msg: None,
    sleep: Callable[[float], None] = time.sleep,
) -> AIResult:
    for attempt in range(MAX_NETWORK_TRIES):
        try:
            return provider.generate_structured(system=system, prompt=prompt, images=images, schema=schema)
        except AIError as exc:
            if exc.kind in ("rate_limit", "server") and attempt < MAX_NETWORK_TRIES - 1:
                wait = min(90.0, exc.retry_after if exc.retry_after else 10.0 * 2**attempt) + 1
                log(f"   {exc.kind}: {wait:.0f} sn bekleniyor...")
                sleep(wait)
                continue
            raise
    raise AIError("other", "Beklenmeyen durum: deneme hakkı bitti.")  # erişilmez; tip denetleyicisi için
