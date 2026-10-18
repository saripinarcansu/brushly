"""Stage 1 orkestratörü: görseli hazırla > modele sor > şemayı doğrula > mantığı doğrula > gerekirse bir kez tekrar dene."""
import io
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PIL import Image
from pydantic import ValidationError

from app.ai.prompts.analysis_v2 import SYSTEM_INSTRUCTION, USER_PROMPT, build_retry_prompt
from app.ai.providers.base import AIError, AIProvider, ImagePart, Usage
from app.ai.schemas.analysis import Analysis, RawAnalysis, to_analysis
from app.ai.validators.analysis_validator import ValidationResult, validate_analysis
from app.vision.preprocess import load_image, resize_max_side

AI_IMAGE_MAX_SIDE = 1024
MAX_ATTEMPTS = 2          # ilk deneme + doğrulama hatasıyla bir tekrar
MAX_NETWORK_TRIES = 4     # limit/sunucu hatalarında bekleyip tekrar deneme


@dataclass
class AnalysisOutcome:
    model: str
    analysis: Analysis | None = None
    validation: ValidationResult = field(default_factory=ValidationResult)
    attempts: int = 0
    first_try_ok: bool = False
    usage: Usage = field(default_factory=Usage)
    latency_s: float = 0.0
    raw_text: str | None = None
    error: str | None = None
    first_attempt_errors: list[str] = field(default_factory=list)  # ilk cevap neden reddedildi

    @property
    def ok(self) -> bool:
        return self.analysis is not None and self.validation.ok and self.error is None


def prepare_image(path: str | Path, max_side: int = AI_IMAGE_MAX_SIDE) -> bytes:
    """EXIF yönünü düzelt, küçült, JPEG'e çevir (EXIF/GPS bilgisi de böylece düşer)."""
    rgb = resize_max_side(load_image(path), max_side)
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def _call_with_backoff(provider, prompt, images, log, sleep):
    for attempt in range(MAX_NETWORK_TRIES):
        try:
            return provider.generate_structured(
                system=SYSTEM_INSTRUCTION, prompt=prompt, images=images, schema=RawAnalysis
            )
        except AIError as exc:
            if exc.kind in ("rate_limit", "server") and attempt < MAX_NETWORK_TRIES - 1:
                wait = min(90.0, exc.retry_after if exc.retry_after else 10.0 * 2**attempt) + 1
                log(f"   {exc.kind}: {wait:.0f} sn bekleniyor...")
                sleep(wait)
                continue
            raise


def analyze_image(
    provider: AIProvider,
    image_bytes: bytes,
    *,
    log: Callable[[str], None] = lambda _msg: None,
    sleep: Callable[[float], None] = time.sleep,
) -> AnalysisOutcome:
    """auth / daily_quota / (bekleyince geçmeyen) rate_limit hataları AIError olarak dışarı çıkar;
    boş yanıt ve bozuk çıktı gibi görsele özgü sorunlar sonuca yazılır."""
    outcome = AnalysisOutcome(model=provider.model)
    images = [ImagePart(image_bytes)]
    prompt = USER_PROMPT

    for attempt in range(1, MAX_ATTEMPTS + 1):
        outcome.attempts = attempt
        try:
            result = _call_with_backoff(provider, prompt, images, log, sleep)
        except AIError as exc:
            if exc.kind == "blocked":
                outcome.error = f"Model cevap vermedi: {exc}"
                return outcome
            raise
        outcome.usage = outcome.usage + result.usage
        outcome.latency_s += result.latency_s
        outcome.raw_text = result.text

        try:
            raw = RawAnalysis.model_validate_json(result.text)
        except ValidationError as exc:
            problems = [f"Şema hatası ({'.'.join(map(str, e['loc']))}): {e['msg']}" for e in exc.errors()[:5]]
            outcome.analysis = None
            outcome.validation = ValidationResult(errors=problems)
        else:
            analysis, notes = to_analysis(raw)
            outcome.analysis = analysis
            outcome.validation = validate_analysis(analysis, notes)

        if outcome.validation.ok:
            outcome.first_try_ok = attempt == 1
            return outcome
        if attempt == 1:
            outcome.first_attempt_errors = list(outcome.validation.errors)
        log(f"   doğrulama hatası (deneme {attempt}): {outcome.validation.errors[0]}")
        prompt = build_retry_prompt(outcome.validation.errors)

    return outcome
