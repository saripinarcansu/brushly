"""Plan doğrulayıcı: şemadan geçen ama öğretmen olarak kabul edilemeyecek planları yakalar.

errors   : Plan kullanılamaz; modele sebebi söylenip bir kez tekrar sorulur, olmazsa yedek plan devreye girer.
warnings : Plan kullanılabilir ama dikkat edilmeli (raporda görünür).
Hata mesajları İngilizcedir çünkü modele geri gönderilir.
"""
import math
import re

from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import LEVEL_STEPS, STAGE_RANK, Plan
from app.ai.validators.analysis_validator import ValidationResult
from app.ai.validators.plan_text_rules import check_text_rules

MAX_WORDS_WARN = 40
MAX_WORDS_ERROR = 55
MAX_TITLE_WORDS = 8
OPENING_TYPES = {"setup", "proportion", "block_in"}
LATE_TYPES = {"value", "texture", "color", "finish"}
TURKISH_LETTERS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")

# Plan metninde komut gibi duran ifadeler (yanlış alarmı azaltmak için dar tutuldu)
PLAN_INJECTION = re.compile(
    r"ignore (all |any )?(previous|prior)|disregard|system prompt|previous instructions|önceki talimat|talimatları yoksay",
    re.IGNORECASE,
)


def _words(text: str) -> int:
    return len(text.split())


def validate_plan(plan: Plan, analysis: Analysis) -> ValidationResult:
    result = ValidationResult()
    errors, warnings = result.errors, result.warnings
    steps = plan.steps
    n = len(steps)

    # 1) Adım sayısı seviyeye uymalı
    lo, hi = LEVEL_STEPS[plan.level]
    if not lo <= n <= hi:
        errors.append(f"The plan has {n} steps, but level '{plan.level}' needs between {lo} and {hi} steps.")

    # 2) Nesne kimlikleri yalnızca analizdekiler olabilir
    valid_ids = {o.id for o in analysis.objects}
    for s in steps:
        unknown = [i for i in s.focus_object_ids if i not in valid_ids]
        if unknown:
            errors.append(
                f"Step {s.index} uses unknown object id(s) {unknown}. Allowed ids: {sorted(valid_ids)}."
            )

    # 3) Metin alanları
    for s in steps:
        words = _words(s.instruction)
        if words == 0:
            errors.append(f"Step {s.index} has an empty instruction.")
        elif words > MAX_WORDS_ERROR:
            errors.append(f"Step {s.index} instruction is too long ({words} words). Keep it under {MAX_WORDS_WARN} words.")
        elif words > MAX_WORDS_WARN:
            warnings.append(f"Adım {s.index}: açıklama uzun ({words} kelime).")
        if not s.title:
            errors.append(f"Step {s.index} has an empty title.")
        elif _words(s.title) > MAX_TITLE_WORDS:
            warnings.append(f"Adım {s.index}: başlık uzun.")
    if not plan.summary:
        errors.append("The summary is empty.")
    if not plan.materials:
        warnings.append("Malzeme listesi boş.")

    # 4) Sıra: büyükten küçüğe
    if steps:
        if steps[0].step_type not in OPENING_TYPES:
            errors.append("The first step must be of type setup, proportion or block_in (placement before details).")
        if steps[-1].step_type in OPENING_TYPES:
            errors.append("The last step cannot be a placement step (setup, proportion, block_in). End with detail, value, color or finish.")
        if n >= 7:
            early = math.ceil(0.3 * n)
            for s in steps[:early]:
                if s.step_type in LATE_TYPES:
                    errors.append(
                        f"Step {s.index} is of type '{s.step_type}' but it is in the first 30% of the plan. "
                        "Tone, texture, color and finishing come later."
                    )
        for prev, cur in zip(steps, steps[1:]):
            if STAGE_RANK[cur.step_type] < STAGE_RANK[prev.step_type] - 1:
                warnings.append(f"Adım {cur.index} ({cur.step_type}) sıralamada geriye dönüyor ({prev.step_type} sonrası).")
        titles = [s.title.lower() for s in steps]
        if len(set(titles)) < len(titles):
            warnings.append("Aynı başlığı taşıyan adımlar var.")

    # 5) Dil
    text = " ".join([plan.summary, *plan.materials] + [f"{s.title} {s.instruction} {s.tip} {s.common_mistake}" for s in steps])
    turkish_letters = len(TURKISH_LETTERS.findall(text))
    if plan.language == "tr" and turkish_letters == 0:
        errors.append("The text must be written in Turkish, but it looks like it is not.")
    elif plan.language == "en" and turkish_letters >= 3:
        warnings.append("İngilizce plan içinde Türkçe karakterler var.")

    # 6) Renk adımı yalnızca renkli tekniklerde
    if steps and plan.technique not in ("watercolor", "colored_pencil"):
        for s in steps:
            if s.step_type == "color":
                warnings.append(f"Adım {s.index}: '{plan.technique}' tekniğinde 'color' adımı var.")

    # 7) Güvenlik / içerik
    if PLAN_INJECTION.search(text):
        warnings.append("Plan metni komut benzeri ifade içeriyor (prompt injection şüphesi).")
    lowered = text.lower()
    for t in analysis.visible_text:
        if len(t) >= 4 and t.lower() in lowered:
            warnings.append(f"Plan, görseldeki yazıyı anıyor: {t!r} (yazı/imza çizim adımı olmamalı).")

    # 8) Nesne kapsama
    if steps:
        # yerleşim / oran / bitiş adımları doğal olarak tüm görsele aittir; yalnızca nesneye bağlanabilecek adımları say
        eligible = [s for s in steps if s.step_type not in ("setup", "proportion", "finish")]
        pointing = sum(1 for s in eligible if s.focus_object_ids)
        if eligible and pointing < math.ceil(len(eligible) / 2):
            warnings.append(f"Nesneye bağlanabilecek adımların çoğu bir nesneye bağlı değil ({pointing}/{len(eligible)}).")
        if plan.mode == "subject":
            primary_ids = {o.id for o in analysis.objects if o.role == "primary"}
            if primary_ids and not any(set(s.focus_object_ids) & primary_ids for s in steps):
                warnings.append("Konu modunda ama hiçbir adım ana nesneye bağlı değil.")

    # 9) plan_v2 metin kuralları: iç kimlik sızması (hata), ton / teknik sözcüğü / yabancı sözcük (uyarı)
    text_errors, text_warnings = check_text_rules(plan, analysis)
    errors.extend(text_errors)
    warnings.extend(text_warnings)
    return result
