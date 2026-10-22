"""Stage 2 (ders planı) şemaları.

Stage 1 analizini (Analysis) + seviye + teknik + dil alır, bir ders planı (Plan) üretir.

Tasarım ilkeleri:
  - Model YALNIZCA "ne öğretilecek"i yazar: başlık, açıklama, adım türü, hangi nesneler (obj_N), ipucu.
  - Rehber katmanı (CV görseli) ve overlay GEOMETRİSİ modele sorulmaz; kod, adım türünden ve nesne kutularından türetir.
    (Model koordinat uydurmasın diye. Overlay'ler Adım 5b'de.)
  - Adımlar yalnızca Stage 1'deki nesne kimliklerine dayanabilir.
"""
from typing import Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = "1.0"

LevelName = Literal["beginner", "intermediate", "advanced", "professional"]
# Seviyeye göre izin verilen adım sayısı (en az, en çok)
LEVEL_STEPS: dict[str, tuple[int, int]] = {
    "beginner": (10, 14),
    "intermediate": (7, 9),
    "advanced": (4, 6),
    "professional": (3, 4),
}
LEVELS = tuple(LEVEL_STEPS)

LANGUAGES = {"tr": "Turkish", "en": "English"}

# Teknik -> malzeme listesi (yedek plan kullanır; AI planı kendi yazar)
TECHNIQUES: dict[str, dict[str, list[str]]] = {
    "pencil": {
        "tr": ["Kurşun kalem (HB ve 4B)", "Silgi", "Çizim kağıdı", "Cetvel (isteğe bağlı)"],
        "en": ["Pencils (HB and 4B)", "Eraser", "Drawing paper", "Ruler (optional)"],
    },
    "charcoal": {
        "tr": ["Kömür kalem", "Hamur silgi", "Kağıt", "Fiksatif (isteğe bağlı)"],
        "en": ["Charcoal pencils or sticks", "Kneaded eraser", "Paper", "Fixative (optional)"],
    },
    "ink": {
        "tr": ["Çizim kalemi ya da tüy kalem", "Mürekkep", "Kağıt", "Kurşun kalem (ön taslak için)"],
        "en": ["Drawing pen or dip pen", "Ink", "Paper", "Pencil (for the first sketch)"],
    },
    "watercolor": {
        "tr": ["Suluboya seti", "Fırçalar (büyük ve küçük)", "Suluboya kağıdı", "Su kabı ve bez"],
        "en": ["Watercolor set", "Brushes (large and small)", "Watercolor paper", "Water jar and cloth"],
    },
    "colored_pencil": {
        "tr": ["Renkli kalemler", "Kurşun kalem (ön taslak için)", "Silgi", "Kağıt"],
        "en": ["Colored pencils", "Pencil (for the first sketch)", "Eraser", "Paper"],
    },
}
COLOR_TECHNIQUES = {"watercolor", "colored_pencil"}

StepType = Literal[
    "setup", "proportion", "block_in", "structure", "contour",
    "detail", "value", "texture", "color", "finish",
]
GuideLayer = Literal["none", "faded_reference", "lineart_main", "lineart_detail", "value_map", "color_blocks"]

# Adım türü -> öğrencinin görseli altında göreceği CV katmanı (kod belirler, model değil)
DEFAULT_LAYER: dict[str, str] = {
    "setup": "none",
    "proportion": "faded_reference",
    "block_in": "faded_reference",
    "structure": "lineart_main",
    "contour": "lineart_main",
    "detail": "lineart_detail",
    "texture": "lineart_detail",
    "value": "value_map",
    "color": "color_blocks",
    "finish": "none",
}
# Büyükten küçüğe sıra: düşük sayı = daha erken aşama
STAGE_RANK: dict[str, int] = {
    "setup": 0, "proportion": 1, "block_in": 2, "structure": 3, "contour": 4,
    "detail": 5, "texture": 6, "value": 6, "color": 6, "finish": 7,
}

PlanMode = Literal["subject", "scene"]
PlanSource = Literal["ai", "fallback"]


# ---------- Modelden istenen biçim ----------
class RawStep(BaseModel):
    title: str = Field(description="Short step title, at most 6 words.")
    instruction: str = Field(description="1 to 3 short sentences, at most 40 words: what to draw and how.")
    step_type: StepType
    focus_object_ids: list[str] = Field(
        max_length=3,
        description="Object ids from the analysis this step is about, e.g. ['obj_1']. Empty list if the step is about the whole image.",
    )
    tip: str = Field(description="One short helpful tip. Empty string if none.")
    common_mistake: str = Field(description="One short common mistake to avoid. Empty string if none.")


class RawPlan(BaseModel):
    summary: str = Field(description="One short sentence: what the learner will draw and learn.")
    materials: list[str] = Field(max_length=6, description="Materials needed, short names.")
    steps: list[RawStep] = Field(min_length=3, max_length=14)


# ---------- Saklanan son biçim ----------
class Step(BaseModel):
    index: int  # 1'den başlar
    title: str
    instruction: str
    step_type: StepType
    guide_layer: GuideLayer
    focus_object_ids: list[str]
    tip: str
    common_mistake: str


class Plan(BaseModel):
    schema_version: str = SCHEMA_VERSION
    level: LevelName
    technique: str
    language: str
    mode: PlanMode
    source: PlanSource
    summary: str
    materials: list[str]
    steps: list[Step]
    analysis_ref: dict[str, str] = Field(default_factory=dict)  # hangi analizden üretildi


def step_range(level: str) -> tuple[int, int]:
    return LEVEL_STEPS[level]


def to_plan(
    raw: RawPlan,
    *,
    level: str,
    technique: str,
    language: str,
    mode: str,
    analysis_ref: dict[str, str] | None = None,
) -> Plan:
    """Model çıktısını saklanacak biçime çevirir: sıra numarası ve rehber katmanını koddan ekler."""
    steps = []
    for i, s in enumerate(raw.steps, start=1):
        ids = list(dict.fromkeys(x.strip() for x in s.focus_object_ids))  # tekrarları at, sırayı koru
        steps.append(
            Step(
                index=i,
                title=s.title.strip(),
                instruction=s.instruction.strip(),
                step_type=s.step_type,
                guide_layer=DEFAULT_LAYER[s.step_type],
                focus_object_ids=ids,
                tip=s.tip.strip(),
                common_mistake=s.common_mistake.strip(),
            )
        )
    return Plan(
        level=level,
        technique=technique,
        language=language,
        mode=mode,
        source="ai",
        summary=raw.summary.strip(),
        materials=[m.strip() for m in raw.materials],
        steps=steps,
        analysis_ref=analysis_ref or {},
    )
