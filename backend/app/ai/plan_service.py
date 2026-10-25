"""Stage 2 orkestratörü: komutu hazırla > modele sor > şemayı doğrula > planı doğrula > gerekirse bir kez tekrar sor > olmazsa YEDEK PLAN.

Kullanıcı hiçbir durumda "plan yok" ile karşılaşmaz: AI cevap vermezse, iki denemede de doğrulamadan geçemezse ya da AI hiç
kullanılmazsa (provider=None) kural tabanlı yedek plan döner. Oluşan neden `fallback_reason` alanında görünür.
"""
import time
from dataclasses import dataclass, field
from typing import Callable

from pydantic import ValidationError

from app.ai.fallback_plan import build_fallback_plan
from app.ai.planning import plan_mode
from app.ai.prompts.plan_v2 import SYSTEM_INSTRUCTION, build_retry_prompt, build_user_prompt
from app.ai.providers.base import AIError, AIProvider, Usage
from app.ai.retry import call_with_backoff
from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import LEVEL_STEPS, TECHNIQUES, Plan, RawPlan, to_plan
from app.ai.validators.analysis_validator import ValidationResult
from app.ai.validators.plan_validator import validate_plan

MAX_ATTEMPTS = 2  # ilk deneme + doğrulama hatasıyla bir tekrar
LAB_RAISE_KINDS = ("auth", "daily_quota", "rate_limit")  # laboratuvarda bunlarda durup kullanıcıya haber veririz


@dataclass
class PlanOutcome:
    mode: str
    coverage: float
    plan: Plan | None = None
    source: str = "fallback"  # "ai" | "fallback"
    attempts: int = 0
    first_try_ok: bool = False
    usage: Usage = field(default_factory=Usage)
    latency_s: float = 0.0
    validation: ValidationResult = field(default_factory=ValidationResult)  # yayınlanan planın doğrulaması
    ai_errors: list[str] = field(default_factory=list)  # AI'nin son reddedilen cevabının hataları
    first_attempt_errors: list[str] = field(default_factory=list)
    fallback_reason: str | None = None
    raw_text: str | None = None


def generate_plan(
    provider: AIProvider | None,
    analysis: Analysis,
    *,
    level: str,
    technique: str = "pencil",
    language: str = "tr",
    analysis_ref: dict[str, str] | None = None,
    strict: bool = True,
    log: Callable[[str], None] = lambda _msg: None,
    sleep: Callable[[float], None] = time.sleep,
) -> PlanOutcome:
    """strict=True (laboratuvar): auth / günlük limit / dakikalık limit AIError olarak dışarı çıkar ve çalıştırıcı durur.
    strict=False (ürün): bu hatalarda da sessizce yedek plan döner."""
    if level not in LEVEL_STEPS:
        raise ValueError(f"Bilinmeyen seviye: {level}")
    if technique not in TECHNIQUES:
        raise ValueError(f"Bilinmeyen teknik: {technique}")
    if language not in ("tr", "en"):
        raise ValueError(f"Bilinmeyen dil: {language}")

    mode, coverage = plan_mode(analysis)
    outcome = PlanOutcome(mode=mode, coverage=coverage)

    if provider is None:
        outcome.fallback_reason = "AI kullanılmadı (--no-ai)"
    else:
        base_prompt = build_user_prompt(
            analysis, level=level, technique=technique, language=language, mode=mode, coverage=coverage
        )
        prompt = base_prompt
        for attempt in range(1, MAX_ATTEMPTS + 1):
            outcome.attempts = attempt
            try:
                result = call_with_backoff(
                    provider, system=SYSTEM_INSTRUCTION, prompt=prompt, images=[], schema=RawPlan, log=log, sleep=sleep
                )
            except AIError as exc:
                if exc.kind in LAB_RAISE_KINDS and strict:
                    raise
                outcome.fallback_reason = f"AI hatası ({exc.kind}): {str(exc)[:200]}"
                break
            outcome.usage = outcome.usage + result.usage
            outcome.latency_s += result.latency_s
            outcome.raw_text = result.text

            try:
                raw = RawPlan.model_validate_json(result.text)
            except ValidationError as exc:
                errors = [f"Schema error ({'.'.join(map(str, e['loc']))}): {e['msg']}" for e in exc.errors()[:5]]
                plan = None
            else:
                plan = to_plan(raw, level=level, technique=technique, language=language, mode=mode, analysis_ref=analysis_ref)
                plan.materials = list(TECHNIQUES[technique][language])  # malzemeyi model değil kod yazar (tutarlılık)
                validation = validate_plan(plan, analysis)
                errors = validation.errors

            if plan is not None and not errors:
                outcome.plan, outcome.source, outcome.validation = plan, "ai", validation
                outcome.first_try_ok = attempt == 1
                outcome.raw_text = None  # sorunsuz cevabın ham metnini saklamaya gerek yok
                return outcome
            outcome.ai_errors = errors
            if attempt == 1:
                outcome.first_attempt_errors = list(errors)
            log(f"   plan doğrulama hatası (deneme {attempt}): {errors[0]}")
            prompt = build_retry_prompt(base_prompt, errors, language)
        if outcome.fallback_reason is None:
            outcome.fallback_reason = "AI planı iki denemede doğrulamadan geçemedi: " + " | ".join(outcome.ai_errors[:3])

    plan = build_fallback_plan(analysis, level=level, technique=technique, language=language, analysis_ref=analysis_ref)
    outcome.plan, outcome.source = plan, "fallback"
    outcome.validation = validate_plan(plan, analysis)
    return outcome
