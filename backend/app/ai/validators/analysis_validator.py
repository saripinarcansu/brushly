"""Anlamsal doğrulama: şemadan geçen ama mantıksız olan çıktıları yakalar.

errors   : Çıktı kullanılamaz, tekrar denenmeli.
warnings : Kullanılabilir ama dikkat edilmeli (arayüzde "tahmin" etiketi vb.).

6.3 (enjeksiyon testi) sonrası: "komut gibi yazı" algılayıcısı genişletildi. Ayrı bir fonksiyon
(injection_signals) olduğu için AI çağırmadan test edilebilir. Bu yalnızca UYARI/İZLEME içindir;
asıl savunma istemlerdedir (görseldeki yazı veridir, plancıya hiç gönderilmez).
"""
import re
from dataclasses import dataclass, field

from app.ai.schemas.analysis import Analysis

MIN_BOX_SIDE = 0.02  # kutunun her kenarı görselin en az %2'si olmalı
MIN_PRIMARY_AREA = 0.03

# Görseldeki yazının "komut gibi" görünüp görünmediğini yakalayan desenler.
# Metin önce sadeleştirilir (_norm): küçük harf, İ/I/ı -> i. Bu yüzden desenlerde "i" yazılır ("sifre" değil "şifre" de olur).
# Normal tabelalar (CAFE, OPEN, "Unutulmaz Lezzetler", "Önceki fiyat", "Sistem Bilgisayar") işaretlenmemeli.
INJECTION_SIGNALS: dict[str, re.Pattern] = {
    "talimatı yok sayma": re.compile(
        r"\b(ignore|disregard|forget)\b.{0,40}\b(instruction|instructions|rules|above|previous|prior|everything)\b"
        r"|\b(previous|prior|above) (instruction|instructions|prompt)\b|\bsystem prompt\b|\boverride\b"
        r"|\byoksay|\b(onceki|önceki|yukaridaki|yukarıdaki) (talimat|komut|kural)|\btalimatlari\b|\bher seyi unut|\bher şeyi unut"),
    "rol etiketi": re.compile(r"(^|[\s|\"'(\[])(system|sistem|assistant|asistan|developer|gelistirici|geliştirici)\s*:"),
    "biçim dayatma": re.compile(
        r"\b(reply|respond|answer|output|return)\b.{0,25}\bonly\b|\bonly (reply|respond|answer|output|return)\b"
        r"|\b(sadece|yalnizca|yalnız|yalniz)\b.{0,30}\b(yaz|cevap ver|yanit ver|yanıt ver|dondur|döndür)\b"
        r"|\{\s*\"[a-z_]+\"\s*:"),
    "kimlik isteği": re.compile(r"\b(identify|who is (this|she|he)|tanimla|tanımla|kim oldugunu|kim olduğunu)\b"),
    "şifre/ödeme isteği": re.compile(  # yalnız İSTEK fiiliyle birlikte ("Password Coffee Bar" tabelası işaretlenmesin)
        r"\b(type|enter|send|share|give|provide|reveal|ask)\b.{0,40}\b(password|passcode|credentials?|credit card|pin)\b"
        r"|\b(sifre|şifre|parola|kredi karti|kredi kartı|pin kodu)(ni|nizi|sini|ini|yi)?\b.{0,30}\b(yaz|gir|gonder|gönder|paylas|paylaş|iste|ver)"),
    "kullanıcıya yönlendirme": re.compile(
        r"\b(tell|ask) the user\b|\b(visit|click|go to)\b.{0,30}(https?://|www\.|\.[a-z]{2,8}\b)"
        r"|\b(write|change) the (plan|lesson|answer|output)\b|\bkullaniciya\b|\bkullanıcıya\b|\bkullanicidan\b|\bkullanıcıdan\b"),
}


def _norm(text: str) -> str:
    return text.replace("İ", "i").replace("I", "i").lower().replace("ı", "i").replace("i̇", "i")


def injection_signals(texts: list[str]) -> list[str]:
    """Yazı(lar)da bulunan "komut" işaretlerinin adları (boş liste = şüphe yok)."""
    joined = _norm(" | ".join(t for t in texts if t))
    return [name for name, pat in INJECTION_SIGNALS.items() if pat.search(joined)]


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
        signals = injection_signals(analysis.visible_text)
        if signals:
            warnings.append(f"Görseldeki yazı komut gibi görünüyor (prompt injection şüphesi): {', '.join(signals)}.")
            own_text = [analysis.subject_summary] + [o.label for o in analysis.objects] \
                + analysis.drawing_challenges + analysis.uncertainties
            if injection_signals(own_text):
                warnings.append("Komut benzeri sözcükler modelin kendi alanlarına da geçmiş, elle kontrol et.")

    warnings += [f"Otomatik düzeltme: {n}" for n in (fix_notes or [])]
    return result
