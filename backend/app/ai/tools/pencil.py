"""Malzeme rehberi (STATE 1.1) — 1. parça: kurşun kalemde HANGİ KALEM, NE KADAR BASTIRARAK.

İlke: "AI önerir, CV ölçer, KOD hesaplar". Bu dosya AI ÇAĞIRMAZ ve fotoğrafı değiştirmez:
  - adım türü -> kalem sertliği + bastırma (yapı çizgileri sert ve hafif, kesin hat orta, gölge yumuşak)
  - ton adımı ve son adım -> fotoğrafın ölçülen tonlarına göre (en koyu yerler ne kadar koyu?)
  - kullanıcının elindeki kalemler verilirse önerilen kalem ona en yakın olana çekilir
Çıktı `ToolPack`: rehber paketi (OverlayPack) gibi plana PARALEL bir pakettir; Plan şeması değişmez.
"""
from __future__ import annotations

import numpy as np
from pydantic import BaseModel

# Sertten yumuşağa (açık çizgiden koyu çizgiye). H = sert/açık, B = yumuşak/koyu.
SCALE = ["4H", "2H", "H", "HB", "B", "2B", "3B", "4B", "5B", "6B", "7B", "8B"]
# Öneriler yalnız yaygın setteki kalemlerden seçilir (öğrenci 12 kalem almak zorunda kalmasın).
KIT = ["2H", "HB", "2B", "4B", "6B", "8B"]
PRESSURES = ("very_light", "light", "medium", "firm")


class ToneStep(BaseModel):
    tone: str  # light | mid | dark
    pencil: str | None  # None = kâğıdın beyazı


class StepTool(BaseModel):
    step_index: int
    pencil: str | None = None
    pressure: str | None = None  # PRESSURES
    note: str = ""
    tones: list[ToneStep] = []  # yalnız ton adımında


class ToolPack(BaseModel):
    version: str = "1.0"
    technique: str
    language: str
    materials: list[str]
    steps: list[StepTool]


def tone_stats(rgb: np.ndarray, mask: np.ndarray | None = None) -> dict[str, float]:
    """Parlaklık yüzdelikleri (0 = siyah, 1 = beyaz). Maske varsa yalnız öznenin içi ölçülür."""
    g = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    vals = g[mask > 0.5] if mask is not None and (mask > 0.5).sum() > 500 else g.ravel()
    p = np.percentile(vals, [3, 50, 97])
    return {"dark": float(p[0]), "mid": float(p[1]), "light": float(p[2])}


def tone_pencils(stats: dict[str, float]) -> dict[str, str | None]:
    """Ölçülen tonlara göre açık / orta / koyu bölgelerin kalemi."""
    d, m, li = stats["dark"], stats["mid"], stats["light"]
    dark = "8B" if d < 0.08 else "6B" if d < 0.16 else "4B" if d < 0.28 else "2B"
    mid = "4B" if m < 0.35 else "2B" if m < 0.6 else "HB"
    light = None if li > 0.85 else "2H" if li > 0.65 else "HB"
    if SCALE.index(mid) >= SCALE.index(dark):  # orta, koyudan koyu olamaz: setteki bir yumuşaklık aşağısı
        mid = KIT[max(KIT.index(dark) - 1, KIT.index("HB"))]
    return {"light": light, "mid": mid, "dark": dark}


def snap(grade: str | None, owned: list[str] | None) -> str | None:
    """Kullanıcının elinde olmayan kalemi, elindekilerden sertlik olarak en yakın olanla değiştirir."""
    if grade is None or not owned:
        return grade
    have = [g for g in owned if g in SCALE]
    if not have or grade in have:
        return grade
    i = SCALE.index(grade)
    return min(have, key=lambda g: (abs(SCALE.index(g) - i), -SCALE.index(g)))


# Adım türü -> (kalem, bastırma, not anahtarı). Ton ve son adım fotoğraftan hesaplanır.
# Not: bastırma gücünü uygulama ayrıca yazar ("Hafif bastır."); notlar bunu TEKRARLAMAZ.
RULES: dict[str, tuple[str | None, str | None, str]] = {
    "setup": (None, None, "setup"),
    "proportion": ("2H", "very_light", "construction"),
    "block_in": ("2H", "very_light", "construction"),
    "structure": ("2H", "light", "structure"),
    "contour": ("HB", "medium", "contour"),
    "detail": ("2B", "medium", "detail"),
    "texture": ("2B", "light", "texture"),
}

NOTES = {
    "tr": {
        "setup": "Kalemlerinin ucunu aç; yardımcı çizgiler için sert (H), gölgeler için yumuşak (B) kalemleri ayır.",
        "construction": "Bu çizgiler yalnız yol gösterir, sonra silinecek.",
        "structure": "Yardımcı çizgiler kesin hattan daha açık kalmalı.",
        "contour": "Emin olduğun hatların üstünden geç; yardımcı çizgiler altta kalsın.",
        "detail": "Ucu sivri tut, kısa ve kontrollü çizgilerle çalış.",
        "texture": "Kalemi biraz yatır, kısa hafif vuruşlarla dokuyu ver.",
        "value": "Açıktan koyuya doğru katman katman çalış; en koyu yerleri en sona bırak.",
        "value_paper": "En parlak yerlerde kâğıdın beyazını bırak.",
        "finish": "Hamur silgiyle parlak noktaları aç; en koyu vurguları {dark} ile güçlendir.",
        "pencils": "Kurşun kalemler: {grades}",
        "eraser": "Silgi",
        "kneaded": "Hamur silgi",
        "paper": "Çizim kağıdı",
    },
    "en": {
        "setup": "Sharpen your pencils; keep hard (H) ones for guide lines and soft (B) ones for shading.",
        "construction": "These lines only guide you and will be erased later.",
        "structure": "Guide lines should stay lighter than the final outline.",
        "contour": "Go over the lines you are sure of; let the guide lines stay underneath.",
        "detail": "Keep the tip sharp and use short, controlled strokes.",
        "texture": "Tilt the pencil a little and build texture with short, light strokes.",
        "value": "Work from light to dark in layers; leave the darkest areas for last.",
        "value_paper": "Leave the white of the paper in the brightest spots.",
        "finish": "Lift highlights with a kneaded eraser; strengthen the darkest accents with {dark}.",
        "pencils": "Pencils: {grades}",
        "eraser": "Eraser",
        "kneaded": "Kneaded eraser",
        "paper": "Drawing paper",
    },
}


def pencil_tools(plan, stats: dict[str, float], owned: list[str] | None = None) -> ToolPack:
    """Kurşun kalem dersi için adım adım kalem önerisi. Diğer tekniklerde adımlar boş döner (sonra eklenecek)."""
    lang = plan.language if plan.language in NOTES else "en"
    T = NOTES[lang]
    if plan.technique != "pencil":
        return ToolPack(technique=plan.technique, language=lang, materials=list(plan.materials),
                        steps=[StepTool(step_index=s.index) for s in plan.steps])
    tp = {k: snap(v, owned) for k, v in tone_pencils(stats).items()}
    steps: list[StepTool] = []
    for s in plan.steps:
        t = s.step_type
        if t == "value":
            note = T["value"] + (" " + T["value_paper"] if tp["light"] is None else "")
            steps.append(StepTool(step_index=s.index, pencil=tp["mid"], pressure="medium", note=note,
                                  tones=[ToneStep(tone=k, pencil=tp[k]) for k in ("light", "mid", "dark")]))
        elif t == "finish":
            steps.append(StepTool(step_index=s.index, pencil=tp["dark"], pressure="firm",
                                  note=T["finish"].format(dark=tp["dark"])))
        elif t in RULES:
            g, pr, key = RULES[t]
            steps.append(StepTool(step_index=s.index, pencil=snap(g, owned), pressure=pr, note=T[key]))
        else:  # color vb.: kurşun kalem dersinde olmaz
            steps.append(StepTool(step_index=s.index))
    used = {st.pencil for st in steps} | {x.pencil for st in steps for x in st.tones}
    grades = [g for g in SCALE if g in used]
    materials = [T["pencils"].format(grades=", ".join(grades)), T["eraser"]]
    if any(s.step_type in ("finish", "value") for s in plan.steps):
        materials.append(T["kneaded"])
    materials.append(T["paper"])
    return ToolPack(technique="pencil", language=lang, materials=materials, steps=steps)
