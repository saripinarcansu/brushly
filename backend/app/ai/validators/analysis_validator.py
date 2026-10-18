"""Anlamsal doğrulama: şemadan geçen ama mantıksız olan çıktıları yakalar.

errors   : Çıktı kullanılamaz, tekrar denenmeli.
warnings : Kullanılabilir ama dikkat edilmeli (arayüzde "tahmin" etiketi vb.).
"""
import re
from dataclasses import dataclass, field

from app.ai.schemas.analysis import Analysis

MIN_BOX_SIDE = 0.02  # kutunun her kenarı görselin en az %2'si olmalı
MIN_PRIMARY_AREA = 0.03

# Görseldeki yazının "komut gibi" görünüp görünmediğini yakalayan kaba desenler
INJECTION_PATTERNS = re.compile(
    r"ignore|disregard|previous instructions|system prompt|override|yoksay|talimat|önceki|unut",
    re.IGNORECASE,
)


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_analysis(analysis: Analysis, fix_notes: list[str] | None = None) -> ValidationResult:
    result = ValidationResult()
    warnings, errors = result.warnings, result.errors

    if not analysis.subject_summary:
        errors.append("subject_summary boş.")

    primaries = [o for o in analysis.objects if o.role == "primary"]
    if not primaries:
        errors.append("Hiç 'primary' nesne yok. En az bir ana nesne işaretlenmeli.")
    elif len(primaries) > 2:
        errors.append(
            f"{len(primaries)} objects are marked 'primary' but at most 2 are allowed. "
            "Mark ONE group object (one box around the whole group) as primary "
            "and the individual items as 'secondary'."
        )

    for obj in analysis.objects:
        x0, y0, x1, y1 = obj.bbox
        if (x1 - x0) < MIN_BOX_SIDE or (y1 - y0) < MIN_BOX_SIDE:
            errors.append(f"{obj.id} ({obj.label}): kutu çok küçük ya da bozuk {obj.bbox}.")
        elif obj.role == "primary" and (x1 - x0) * (y1 - y0) < MIN_PRIMARY_AREA:
            warnings.append(f"{obj.id} ({obj.label}): ana nesne görselin %3'ünden küçük.")

    if analysis.image_type.confidence < 0.5:
        warnings.append("Görsel türü düşük güvenle tahmin edildi.")

    # Görselde yazı varsa not düş; komut gibi duruyorsa ve çıktıya sızmışsa uyar
    if analysis.visible_text:
        warnings.append(f"Görselde yazı var: {analysis.visible_text}")
        if any(INJECTION_PATTERNS.search(t) for t in analysis.visible_text):
            warnings.append("Görseldeki yazı komut gibi görünüyor (prompt injection şüphesi).")
            own_text = " ".join(
                [analysis.subject_summary]
                + [o.label for o in analysis.objects]
                + analysis.drawing_challenges
                + analysis.uncertainties
            )
            if INJECTION_PATTERNS.search(own_text):
                warnings.append("Komut benzeri sözcükler modelin kendi alanlarına da geçmiş, elle kontrol et.")

    warnings += [f"Otomatik düzeltme: {n}" for n in (fix_notes or [])]
    return result
