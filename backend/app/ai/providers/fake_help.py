"""Sahte "Yardım" sağlayıcısı (AI çağırmadan soru-cevap hattını denemek için).
fail_first=True: ilk cevap bilerek hatalı (obj_ kimliği) gelir; tekrar sorma mantığını sınar.
off_topic=True: soruyu konu dışı sayar."""
import json
from typing import Sequence

from pydantic import BaseModel

from .base import AIProvider, AIResult, ImagePart, Usage


class FakeHelpProvider(AIProvider):
    def __init__(self, fail_first: bool = False, off_topic: bool = False):
        self.model = "fake"
        self.calls = 0
        self.prompts: list[str] = []
        self.images: list[int] = []
        self._fail_first = fail_first
        self._off_topic = off_topic

    def generate_structured(self, *, system: str, prompt: str, images: Sequence[ImagePart],
                            schema: type[BaseModel]) -> AIResult:
        self.calls += 1
        self.prompts.append(prompt)
        self.images.append(len(images))
        if self._off_topic:
            data = {"on_topic": False, "answer": "Bunu bilemem ama çizimine yardım edebilirim. Hangi parçada zorlandın?",
                    "tips": [], "look_at": ""}
        else:
            data = {"on_topic": True,
                    "answer": "Burnu önce küçük bir üçgen gibi düşün; sonra alt kenarını yumuşak bir eğriyle bitir.",
                    "tips": ["2H ile çok hafif bir üçgen çiz.", "Burun deliklerini iki küçük virgül gibi ekle."],
                    "look_at": "obj_2" if "obj_2" in prompt else ""}
            if self._fail_first and self.calls == 1:
                data["answer"] = "obj_3 bölgesine bak."
        return AIResult(text=json.dumps(data, ensure_ascii=False), usage=Usage(1500, 200, 0), model=self.model, latency_s=0.01)
