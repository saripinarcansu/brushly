"""Sahte plan sağlayıcısı: gerçek yapay zekâ çağırmadan Stage 2 hattını (kayıt, doğrulama, rapor) denemek için.

Komuttan "Number of steps: A to B", "Language: Turkish/English" ve nesne kimliklerini okuyup geçerli bir plan üretir.
fail_first=True : ilk cevap bilerek hatalı gelir (adım sayısı az + olmayan nesne kimliği), tekrar deneme mantığını sınar.
always_bad=True : hep hatalı gelir, yedek plana düşmeyi sınar.
"""
import json
import re
from typing import Sequence

from pydantic import BaseModel

from .base import AIProvider, AIResult, ImagePart, Usage

MIDDLE_TYPES = ["block_in", "structure", "contour", "detail", "value"]


def _plan(n_steps: int, turkish: bool, ids: list[str], bad: bool) -> dict:
    types = ["proportion"] + [MIDDLE_TYPES[min(len(MIDDLE_TYPES) - 1, i * len(MIDDLE_TYPES) // max(1, n_steps - 2))]
                              for i in range(n_steps - 2)] + ["finish"]
    steps = []
    for i, t in enumerate(types, start=1):
        focus = [ids[(i - 1) % len(ids)]] if ids else []
        if turkish:
            title, text = f"Sahte adım {i}", f"Çizgiyi hafifçe çiz ve şekli kontrol et. Adım {i}."
        else:
            title, text = f"Fake step {i}", f"Draw the line lightly and check the shape. Step {i}."
        steps.append({"title": title, "instruction": text, "step_type": t, "focus_object_ids": focus,
                      "tip": "Tip", "common_mistake": ""})
    if bad:
        steps = steps[: max(3, n_steps - 4)]
        steps[1]["focus_object_ids"] = ["obj_99"]
    return {"summary": "Fake summary çizim." if turkish else "Fake summary.", "materials": ["Kalem" if turkish else "Pencil"],
            "steps": steps}


class FakePlanProvider(AIProvider):
    def __init__(self, fail_first: bool = False, always_bad: bool = False):
        self.model = "fake"
        self._fail_first = fail_first
        self._always_bad = always_bad
        self.calls = 0
        self.prompts: list[str] = []

    def generate_structured(
        self, *, system: str, prompt: str, images: Sequence[ImagePart], schema: type[BaseModel]
    ) -> AIResult:
        self.calls += 1
        self.prompts.append(prompt)
        m = re.search(r"Number of steps: (\d+) to (\d+)", prompt)
        lo, hi = (int(m.group(1)), int(m.group(2))) if m else (5, 5)
        ids = re.findall(r"^- (obj_\d+) ", prompt, re.MULTILINE)
        turkish = "Language: Turkish" in prompt
        bad = self._always_bad or (self._fail_first and self.calls == 1)
        return AIResult(
            text=json.dumps(_plan((lo + hi) // 2, turkish, ids, bad), ensure_ascii=False),
            usage=Usage(input_tokens=1400, output_tokens=900, thinking_tokens=0),
            model=self.model,
            latency_s=0.01,
        )
