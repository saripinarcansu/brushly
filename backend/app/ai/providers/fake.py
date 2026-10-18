"""Sahte sağlayıcı: gerçek yapay zekâ çağırmadan hattı (kayıt, doğrulama, rapor) denemek için.
fail_first=True ise ilk cevap bilerek hatalı gelir (tekrar deneme mantığını sınamak için)."""
import json
from typing import Sequence

from pydantic import BaseModel

from .base import AIProvider, AIResult, ImagePart, Usage


def _answer(with_primary: bool) -> dict:
    return {
        "image_type": "object",
        "image_type_confidence": "high",
        "medium": "photo",
        "is_fictional": False,
        "subject_summary": "A fake test object in the middle of the image.",
        "objects": [
            {"label": "test object", "role": "primary" if with_primary else "secondary",
             "box_2d": [200, 250, 800, 750], "confidence": "high"},
            {"label": "background wall", "role": "background", "box_2d": [0, 0, 1000, 1000], "confidence": "medium"},
        ],
        "composition": {"type": "centered", "focal_x": 500, "focal_y": 500, "confidence": "medium"},
        "perspective": {"type": "frontal", "confidence": "medium"},
        "lighting": {"direction": "upper_left", "quality": "soft", "confidence": "low"},
        "drawing_challenges": ["even shading"],
        "uncertainties": [],
        "visible_text": [],
    }


class FakeProvider(AIProvider):
    def __init__(self, fail_first: bool = False):
        self.model = "fake"
        self._fail_first = fail_first
        self.calls = 0
        self.last_prompt = ""

    def generate_structured(
        self, *, system: str, prompt: str, images: Sequence[ImagePart], schema: type[BaseModel]
    ) -> AIResult:
        self.calls += 1
        self.last_prompt = prompt
        bad = self._fail_first and self.calls == 1
        return AIResult(
            text=json.dumps(_answer(with_primary=not bad)),
            usage=Usage(input_tokens=1500, output_tokens=400, thinking_tokens=0),
            model=self.model,
            latency_s=0.01,
        )
