"""Phase 10 — "Çizimimi kontrol et": ölç (kod) -> yorumla (AI) -> doğrula (kod).

Çizimin fotoğrafı SAKLANMAZ: yalnız işlenir; sonuç metni ve ölçümler kullanıcının hesabına yazılır (app/main.py).
"""
from __future__ import annotations

import io
import time

import numpy as np
from PIL import Image
from pydantic import ValidationError

from app.ai.prompts.check_v1 import PROMPT_VERSION, SYSTEM_INSTRUCTION, build_prompt
from app.ai.providers.base import AIError, AIProvider, ImagePart
from app.ai.schemas.check import CRITERIA, CheckResult, Improvement, RawCheck
from app.vision.drawing import findings, measure

AI_MAX_SIDE = 1024
MAX_ATTEMPTS = 2
MAX_NETWORK_TRIES = 3


def _jpeg(rgb: np.ndarray, max_side: int = AI_MAX_SIDE, quality: int = 85) -> bytes:
    im = Image.fromarray(rgb)
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def validate_check(raw: RawCheck) -> list[str]:
    """Hatalar (boşsa geçerli). Model bir kez daha sorulur."""
    errors = []
    got = [c.criterion for c in raw.criteria]
    if sorted(got) != sorted(CRITERIA):
        errors.append(f"criteria must contain exactly one item for each of {list(CRITERIA)}, got {got}")
    texts = [raw.summary, raw.next_step] + [c.comment for c in raw.criteria] + raw.strengths + [i.text for i in raw.improvements]
    if any(not t.strip() for t in [raw.summary, raw.next_step] + [c.comment for c in raw.criteria]):
        errors.append("summary, next_step and every criterion comment must be non-empty")
    if any("obj_" in t for t in texts):
        errors.append("never write object ids (obj_1 ...) in texts")
    if any(len(t.split()) > 45 for t in texts):
        errors.append("keep every text short (at most 40 words)")
    for i in raw.improvements:
        b = i.box_2d
        if b and (len(b) != 4 or not all(0 <= v <= 1000 for v in b) or b[0] >= b[2] or b[1] >= b[3]):
            errors.append(f"invalid box_2d {b}: use [ymin, xmin, ymax, xmax] with integers 0-1000, or an empty list")
    return errors


def _box(b: list[int]) -> list[float] | None:
    """Model kutusu [ymin,xmin,ymax,xmax] 0-1000 -> [x0,y0,x1,y1] 0..1; çok küçük/bozuksa None."""
    if len(b) != 4:
        return None
    y0, x0, y1, x1 = (min(1000, max(0, v)) / 1000 for v in b)
    if x1 - x0 < 0.03 or y1 - y0 < 0.03:
        return None
    return [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)]


def _call(provider: AIProvider, prompt: str, images, sleep):
    for attempt in range(MAX_NETWORK_TRIES):
        try:
            return provider.generate_structured(system=SYSTEM_INSTRUCTION, prompt=prompt, images=images, schema=RawCheck)
        except AIError as exc:
            if exc.kind in ("rate_limit", "server") and attempt < MAX_NETWORK_TRIES - 1:
                sleep(min(30.0, exc.retry_after or 5.0 * 2 ** attempt) + 1)
                continue
            raise


def check_drawing(
    provider: AIProvider,
    *,
    reference_rgb: np.ndarray,
    drawing_rgb: np.ndarray,
    subject_box: list[float] | None,
    subject_summary: str,
    title: str,
    level: str,
    technique: str,
    language: str,
    sleep=time.sleep,
) -> tuple[CheckResult, bytes]:
    """(sonuç, düzleştirilmiş kâğıt JPEG'i). AI hatası AIError, geçersiz cevap RuntimeError fırlatır."""
    m = measure(reference_rgb, drawing_rgb, subject_box)
    paper = m.pop("paper")
    fnd = findings(m, language)
    paper_jpeg = _jpeg(paper, 900, 82)
    images = [ImagePart(_jpeg(reference_rgb)), ImagePart(_jpeg(paper))]
    base = build_prompt(title=title, level=level, technique=technique, language=language,
                        subject_summary=subject_summary, measures=m, findings=fnd)
    prompt, raw = base, None
    for _ in range(MAX_ATTEMPTS):
        res = _call(provider, prompt, images, sleep)
        try:
            cand = RawCheck.model_validate_json(res.text)
            errors = validate_check(cand)
        except ValidationError as exc:
            cand, errors = None, [f"schema error: {e['msg']} at {'.'.join(map(str, e['loc']))}" for e in exc.errors()[:4]]
        if not errors:
            raw = cand
            break
        prompt = base + "\n\nYour previous answer was rejected. Fix these problems:\n" + "\n".join(f"- {e}" for e in errors)
    if raw is None:
        raise RuntimeError("Geri bildirim hazırlanamadı. Biraz sonra tekrar dene.")

    status = "ok" if raw.is_drawing and raw.matches_reference else ("not_drawing" if not raw.is_drawing else "other_subject")
    order = {c: i for i, c in enumerate(CRITERIA)}
    result = CheckResult(
        status=status,
        summary=raw.summary.strip(),
        criteria=sorted(raw.criteria, key=lambda c: order[c.criterion]),
        strengths=[s.strip() for s in raw.strengths if s.strip()][:3],
        improvements=[Improvement(text=i.text.strip(), box=_box(i.box_2d) if i.box_2d else None)
                      for i in raw.improvements if i.text.strip()][:3],
        next_step=raw.next_step.strip(),
        findings=fnd if status == "ok" else [],
        measures={**m, "prompt_version": PROMPT_VERSION},
        model=getattr(provider, "model", ""),
    )
    return result, paper_jpeg
