"""Sahte çizim geri bildirimi sağlayıcısı (AI çağırmadan "Çizimimi kontrol et" hattını denemek için).
fail_first=True: ilk cevap bilerek hatalı (eksik ölçüt) gelir; tekrar sorma mantığını sınar."""
import json
from typing import Sequence

from pydantic import BaseModel

from .base import AIProvider, AIResult, ImagePart, Usage


class FakeCheckProvider(AIProvider):
    def __init__(self, fail_first: bool = False, not_drawing: bool = False):
        self.model = "fake"
        self.calls = 0
        self._fail_first = fail_first
        self._not_drawing = not_drawing
        self.images: list[int] = []

    def generate_structured(self, *, system: str, prompt: str, images: Sequence[ImagePart],
                            schema: type[BaseModel]) -> AIResult:
        self.calls += 1
        self.images.append(len(images))
        crit = [
            {"criterion": "proportion", "rating": "good", "comment": "Genel oranları güzel yakalamışsın."},
            {"criterion": "edges", "rating": "developing", "comment": "Dış hat bazı yerlerde kesik kesik kalmış."},
            {"criterion": "values", "rating": "work_on", "comment": "Gölgeler referanstakinden açık kalmış."},
        ]
        if self._fail_first and self.calls == 1:
            crit = crit[:2]
        data = {
            "is_drawing": not self._not_drawing, "matches_reference": True,
            "summary": "Emeğin belli oluyor; şekli tanınır biçimde çizmişsin.",
            "criteria": crit,
            "strengths": ["Ana şekli doğru yere yerleştirmişsin."],
            "improvements": [{"text": "Sağ alttaki gölgeyi 4B ile biraz daha koyulaştır.", "box_2d": [550, 500, 900, 900]},
                             {"text": "Dış hattı tek akıcı çizgiyle bağla.", "box_2d": []}],
            "next_step": "Bir dahaki derste tonlama adımına daha çok zaman ayır.",
        }
        return AIResult(text=json.dumps(data, ensure_ascii=False), usage=Usage(1500, 400, 0), model=self.model, latency_s=0.01)
