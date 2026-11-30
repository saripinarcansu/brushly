"""Phase 9 — "Yardım" (adım içinde soru sor) şeması.

Kullanıcı bir adımdayken soru sorar ("Burnu nasıl çizerim?"). Model, referans görsele ve adımın planına bakarak
kısa bir öğretmen cevabı yazar. "Buraya bak": model kutu ÇİZMEZ, dersteki nesnelerden HANGİSİ olduğunu söyler
(look_at = nesne kimliği); yeri ve dış hattı kod/CV verir (2026-11-30: AI kutuları kayık/eksik çıkıyordu).
Model yalnız ÇİZİMLE ilgili sorulara cevap verir; konu dışı sorular kibarca derse yönlendirilir (on_topic=false).
"""
from typing import Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = "1.0"
MAX_QUESTION_CHARS = 300


class RawHelp(BaseModel):
    on_topic: bool = Field(description="True if the question is about drawing this reference or this step (or drawing in general).")
    answer: str = Field(description="The teacher's answer: 1-3 short sentences, at most 60 words.")
    tips: list[str] = Field(max_length=3, description="Up to 3 concrete mini-steps the learner can do now, each at most 18 words. Empty if off topic.")
    look_at: str = Field(default="", description="Id of ONE part from the given list that the answer is mainly about "
                                                  "(e.g. obj_2). Empty string for general questions (pencils, pressure, the whole step).")


class HelpResult(BaseModel):
    schema_version: str = SCHEMA_VERSION
    status: Literal["ok", "off_topic"]
    answer: str
    tips: list[str] = Field(default_factory=list)
    object_id: str | None = None  # "buraya bak": dersin nesnelerinden biri (lesson.json "objects")
    model: str = ""
