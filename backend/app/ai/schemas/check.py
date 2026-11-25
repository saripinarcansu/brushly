"""Phase 10 — "Çizimimi kontrol et" geri bildirim şeması.

Model yalnız ÖĞRETMEN GÖZÜYLE yorum yazar; ölçümleri (oran, doluluk, koyuluk) kod yapar (app/vision/drawing.py).
Kutular (box_2d) modelden gelir ve yalnız "buraya bak" işareti olarak kullanılır (yumuşak halka).
"""
from typing import Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = "1.0"
CRITERIA = ("proportion", "edges", "values")  # adım ekranındaki son kontrol listesiyle aynı: oran / kenar / ton
Rating = Literal["good", "developing", "work_on"]


class RawCriterion(BaseModel):
    criterion: Literal["proportion", "edges", "values"]
    rating: Rating
    comment: str = Field(description="One short sentence, at most 20 words, about this criterion in the learner's drawing.")


class RawImprovement(BaseModel):
    text: str = Field(description="One concrete, kind suggestion, at most 25 words: what to change and how.")
    box_2d: list[int] = Field(default_factory=list,
                              description="[ymin, xmin, ymax, xmax] 0-1000 on IMAGE 2 (the drawing) where this applies; empty if general.")


class RawCheck(BaseModel):
    is_drawing: bool = Field(description="True if IMAGE 2 shows a hand-made drawing on paper.")
    matches_reference: bool = Field(description="True if the drawing clearly tries to depict the subject of IMAGE 1.")
    summary: str = Field(description="1-2 warm, encouraging sentences about the drawing as a whole.")
    criteria: list[RawCriterion] = Field(min_length=3, max_length=3)
    strengths: list[str] = Field(max_length=3, description="Up to 3 specific things done well, short.")
    improvements: list[RawImprovement] = Field(max_length=3, description="Up to 3 most useful improvements, most important first.")
    next_step: str = Field(description="One short sentence: what to practise next.")


class Improvement(BaseModel):
    text: str
    box: list[float] | None = None  # [x0,y0,x1,y1] 0..1 düzleştirilmiş kâğıt görselinde


class CheckResult(BaseModel):
    schema_version: str = SCHEMA_VERSION
    status: Literal["ok", "not_drawing", "other_subject"]
    summary: str
    criteria: list[RawCriterion]
    strengths: list[str]
    improvements: list[Improvement]
    next_step: str
    findings: list[dict] = Field(default_factory=list)  # kodun belirgin ölçüm bulguları {"key","text"}
    measures: dict = Field(default_factory=dict)        # ham ölçümler (kalibrasyon için)
    model: str = ""
