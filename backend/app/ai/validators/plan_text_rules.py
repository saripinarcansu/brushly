"""Plan metin kuralları (plan_v2). plan_validator.validate_plan, sonunda check_text_rules'u çağırır.

errors   : modele geri gönderilir (İngilizce), plan bir kez tekrar istenir.
warnings : yalnızca rapora yazılır (Türkçe).

Neden hata, neden uyarı?
  - İç kimlik sızması (obj_N) KESİN yanlıştır: hata.
  - Ton ("siz" kipi), tekniğe uymayan sözcük ve yabancı sözcük SEZGİSELDİR (yanlış alarm olabilir): uyarı.
    Önce sayarız; sık çıkıyorsa hataya yükseltiriz.
"""
import re

from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import Plan

LANGUAGE_NAMES = {"tr": "Turkish", "en": "English"}

# 1) İç nesne kimliği metne sızmış mı? (obj_2, obj 2, obj-2)
ID_LEAK = re.compile(r"\bobj[_\s-]?\d+\b", re.IGNORECASE)

# 2) Türkçede "siz" kipi (tek ton "sen" olacak)
#    a) -ınız / -iniz / -unuz / -ünüz (kaleminiz, açınız, bakınız)
SIZ_POSSESSIVE = re.compile(r"\b\w*(?:ınız|iniz|unuz|ünüz)\w*\b")
#    b) çoğul emir: çizin, belirleyin, bakın ... (isim olabilen "yap", "al", "kal" bilerek listede yok)
_SIZ_STEMS = (
    "çiz belirle ayır yerleştir oluştur ekle vurgula kullan bırak tamamla yönlendir koyulaştır netleştir gözlemle "
    "odaklan başla sil tonla işle gölgele koy bak ed karşılaştır hafiflet güçlendir birleştir işaretle ölç dene tut "
    "ver bul çek geç artır azalt yumuşat incelt kalınlaştır doldur taşı çevir uygula dağıt sürt vur hizala böl ayarla "
    "planla düzenle ol gör düşün hisset yaklaş uzaklaş sınırla pekiştir derinleştir keskinleştir "
    "sabitle destekle koru ara dinlen"
).split()
SIZ_IMPERATIVE = re.compile(r"\b(?:" + "|".join(sorted(set(_SIZ_STEMS), key=len, reverse=True)) + r")y?[ıiuü]n\b")
#    c) olumsuz çoğul emir: çizmeyin, unutmayın
SIZ_NEGATIVE = re.compile(r"\b\w+m[ae]y[ıi]n\b")

# 3) Tekniğe uymayan sözcük (kalem tekniklerinde fırça / boya yok)
NO_BRUSH_TECHNIQUES = {"pencil", "charcoal", "colored_pencil"}
BRUSH_WORDS = re.compile(r"fırça|suluboya|akrilik|yağlıboya|yağlı boya|\bbrush|watercolor|oil paint|acrylic")

# 4) Analizden kopyalanmış İngilizce sözcük (ör. "Tabby deseninin"). Türkçe ile çakışan sözcükler hariç.
ENGLISH_MIN_LEN = 5
ENGLISH_SKIP = {
    "minimal", "normal", "final", "total", "ideal", "global", "formal", "optimal", "metal", "mineral", "spiral",
    "diagonal", "horizontal", "vertical", "original", "detail", "model", "form", "plan", "park", "natural", "central",
}


def _tr_lower(text: str) -> str:
    """Türkçe küçük harf: İ→i, I→ı (Python'un varsayılanı bunu yanlış yapar)."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def _text_fields(plan: Plan):
    """(yer, metin) çiftleri: kullanıcıya görünen tüm metinler. Malzemeler kodla eklendiği için dışarıda."""
    yield "summary", plan.summary
    for s in plan.steps:
        yield f"step {s.index} title", s.title
        yield f"step {s.index} instruction", s.instruction
        yield f"step {s.index} tip", s.tip
        yield f"step {s.index} common_mistake", s.common_mistake


def _tr_where(where: str) -> str:
    """'step 2 instruction' -> 'Adım 2 (açıklama)' (uyarılar Türkçe okunur)."""
    names = {"title": "başlık", "instruction": "açıklama", "tip": "ipucu", "common_mistake": "sık hata"}
    parts = where.split(" ", 2)
    if parts[0] == "step" and len(parts) == 3:
        return f"Adım {parts[1]} ({names.get(parts[2], parts[2])})"
    return "Özet"


def _english_words(analysis: Analysis) -> set[str]:
    parts = [analysis.subject_summary, *analysis.drawing_challenges, *(o.label for o in analysis.objects)]
    words: set[str] = set()
    for part in parts:
        for w in re.findall(rf"[A-Za-z]{{{ENGLISH_MIN_LEN},}}", str(part)):
            w = w.lower()
            if w not in ENGLISH_SKIP:
                words.add(w)
    return words


def check_text_rules(plan: Plan, analysis: Analysis) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    fields = list(_text_fields(plan))

    # 1) İç kimlik sızması -> HATA (modele nasıl düzelteceği söylenir)
    leaks, places = [], []
    for where, text in fields:
        found = ID_LEAK.findall(text)
        if found:
            leaks.extend(found)
            places.append(where)
    if leaks:
        language = LANGUAGE_NAMES.get(plan.language, plan.language)
        shown = ", ".join(dict.fromkeys(x.lower() for x in leaks))
        errors.append(
            f"The text contains internal object ids ({shown}) in: {', '.join(places[:4])}. "
            f"Object ids may appear ONLY in focus_object_ids. In title, instruction, tip, common_mistake and summary, "
            f"call the object by its name in {language} (translate the label) or by where it is in the picture "
            f"(for example: the left building, the top right corner)."
        )

    # 2) Türkçe ton: "siz" kipi -> UYARI
    if plan.language == "tr":
        siz: list[str] = []
        steps_with_siz: set[str] = set()
        for where, text in fields:
            lowered = _tr_lower(text)
            hits = [m.group(0) for p in (SIZ_POSSESSIVE, SIZ_IMPERATIVE, SIZ_NEGATIVE) for m in p.finditer(lowered)]
            if hits:
                siz.extend(hits)
                steps_with_siz.add(where.split(" ")[1] if where.startswith("step") else "özet")
        if siz:
            examples = ", ".join(dict.fromkeys(siz[:4]))
            warnings.append(
                f"'siz' kipi kullanılmış ({examples}); ton 'sen' olmalı (etkilenen: {', '.join(sorted(steps_with_siz))})."
            )

    # 3) Tekniğe uymayan sözcük -> UYARI
    if plan.technique in NO_BRUSH_TECHNIQUES:
        for where, text in fields:
            m = BRUSH_WORDS.search(_tr_lower(text))
            if m:
                warnings.append(f"{_tr_where(where)}: '{plan.technique}' tekniğinde uygun olmayan sözcük ('{m.group(0)}').")

    # 4) Türkçe metinde analizden kalan İngilizce sözcük -> UYARI
    if plan.language == "tr":
        english = _english_words(analysis)
        left: list[str] = []
        for _where, text in fields:
            for token in re.findall(r"[a-zçğıöşüâîû]+", _tr_lower(text)):
                if any(token.startswith(w) for w in english):
                    left.append(token)
        if left:
            warnings.append(f"Türkçe metinde İngilizce sözcük kalmış olabilir: {', '.join(dict.fromkeys(left[:5]))}.")

    return errors, warnings
