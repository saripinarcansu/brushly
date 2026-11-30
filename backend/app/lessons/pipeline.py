"""Yüklenen görselden ders üretir: analiz (AI) -> plan (AI, olmazsa yedek plan) -> rehber + kalem (kod).

Önbellek:
  - Aynı görsel + aynı ayarlar (seviye, teknik, dil) -> ders zaten var, hiçbir şey yeniden yapılmaz.
  - Aynı görsel, farklı seviye -> analiz önbellekten gelir; yalnız plan için AI çağrılır.
"""
from __future__ import annotations

import hashlib
import io
import re
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from PIL import Image, ImageOps

from app.ai.analysis_service import analyze_image, prepare_image
from app.ai.overlay.labels import localize_label
from app.ai.plan_service import generate_plan
from app.ai.prompts.analysis_v2 import PROMPT_VERSION as ANALYSIS_PROMPT
from app.ai.prompts.plan_v2 import PROMPT_VERSION as PLAN_PROMPT
from app.ai.providers.base import AIError, AIProvider
from app.ai.schemas.analysis import SCHEMA_VERSION as ANALYSIS_SCHEMA
from app.ai.schemas.analysis import Analysis
from app.ai.schemas.plan import Plan
from app.ai.validators.analysis_validator import injection_signals
from app.lessons.assemble import assemble_lesson
from app.lessons.store import LessonStore
from app.vision.preprocess import load_image

PIPELINE_VERSION = "9"  # 9: lesson.json "objects" (Yardım: "buraya bak"); 8: ton adımında gerçek ton bölgeleri; 7: "Nasıl çizilir?" sırası (2026-11-25); 2: parça/bütün + nesne ekseni; 3: komşu nesne dışlama, "buradan başla" yok; 4: Türkçe etiket sözlüğü; 5: çakışan komşuda kontur yok (2026-11-08); 6: lesson.json "subject" (2026-11-12).  # ders üretimi değişirse artır: eski önbellekli dersler yeniden üretilir
UPLOAD_MAX_SIDE = 2048
MAX_UPLOAD_BYTES = 15 * 1024 * 1024

STATUS_TR = {
    "queued": "Sırada bekliyor",
    "analyzing": "Görsel inceleniyor",
    "planning": "Ders planı hazırlanıyor",
    "guides": "Rehber çizgileri ve kalem önerileri hazırlanıyor",
    "done": "Ders hazır",
    "failed": "Ders hazırlanamadı",
}
# Laboratuvarda AI hatalarının kullanıcıya gösterilecek sade açıklamaları
AI_ERROR_TR = {
    "auth": "AI anahtarı geçersiz. backend\\.env dosyasını kontrol et.",
    "daily_quota": "Bugünkü ücretsiz AI hakkı doldu. Yarın tekrar dene.",
    "rate_limit": "AI şu an çok yoğun. Bir dakika sonra tekrar dene.",
    "server": "AI hizmetine şu an ulaşılamıyor. Biraz sonra tekrar dene.",
    "blocked": "AI bu görseli işlemedi. Başka bir görsel dene.",
}
TYPE_TITLE_TR = {
    "portrait": "Portre", "animal": "Hayvan", "landscape": "Manzara", "architecture": "Mimari",
    "plant": "Bitki", "object": "Nesne", "vehicle": "Taşıt", "food": "Yiyecek", "abstract": "Soyut", "other": "Çizim",
}


_SIDE_WORDS = re.compile(r"^(left|right|front|back|top|bottom|upper|lower|small|large|big|main)\s+")


def default_title(analysis: Analysis, language: str = "tr") -> str:
    """Ders adı verilmediyse: ana nesnenin Türkçe adı ("Kedi"); sözlükte yoksa konu türü ("Nesne")."""
    objs = [o for o in analysis.objects if o.role == "primary"] or list(analysis.objects)
    for o in objs:
        base = _SIDE_WORDS.sub("", o.label.strip().lower())
        name = localize_label(base, language) if base else ""
        if name and (language != "tr" or name.lower() != base):  # Türkçede: sözlük gerçekten çevirdiyse
            first = "İ" if name[0] == "i" else name[0].upper()
            return (first + name[1:])[:40]
    return TYPE_TITLE_TR.get(analysis.image_type.value, "Çizim") if language == "tr" else analysis.image_type.value.title()


class UploadError(ValueError):
    """Yüklenen dosya kullanılamıyor (kullanıcıya gösterilecek Türkçe mesajla)."""


def save_upload(data: bytes, store: LessonStore) -> str:
    """Görseli doğrular, EXIF/GPS'i silip küçültür, kaydeder. Dönen: görselin sha256 kimliği."""
    if not data:
        raise UploadError("Dosya boş.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadError("Görsel çok büyük (en fazla 15 MB).")
    try:
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((UPLOAD_MAX_SIDE, UPLOAD_MAX_SIDE))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=90)  # yeniden kaydetmek EXIF/GPS bilgisini düşürür
    except Exception as exc:  # Pillow açamadıysa görsel değildir
        raise UploadError("Bu dosya bir görsel değil (JPEG, PNG ya da WEBP yükle).") from exc
    clean = buf.getvalue()
    sha = hashlib.sha256(clean).hexdigest()
    path = store.upload_path(sha)
    if not path.exists():
        path.write_bytes(clean)
    return sha


def lesson_id_for(sha: str, level: str, technique: str, language: str) -> str:
    key = f"{sha}|{level}|{technique}|{language}|{PIPELINE_VERSION}"
    return "u_" + hashlib.sha256(key.encode()).hexdigest()[:12]


@dataclass
class LessonRequest:
    image_sha: str
    level: str = "intermediate"
    technique: str = "pencil"
    language: str = "tr"
    title: str | None = None


@dataclass
class Providers:
    analysis: AIProvider
    plan: AIProvider
    check: AIProvider | None = None  # "Çizimimi kontrol et"; yoksa plan sağlayıcısı kullanılır
    help: AIProvider | None = None   # "Yardım" (adım içinde soru); yoksa check, o da yoksa plan sağlayıcısı


def build_lesson(
    req: LessonRequest,
    *,
    providers: Providers,
    store: LessonStore,
    progress: Callable[[str], None] = lambda _s: None,
) -> str:
    """Dersi üretir ve kimliğini döndürür. AI hatalarında AIError, görsel anlaşılamazsa RuntimeError fırlatır."""
    lesson_id = lesson_id_for(req.image_sha, req.level, req.technique, req.language)
    if store.has_lesson(lesson_id):
        return lesson_id
    image_path = store.upload_path(req.image_sha)

    progress("analyzing")
    akey = f"{req.image_sha[:24]}_{ANALYSIS_PROMPT}_{ANALYSIS_SCHEMA}_{providers.analysis.model}".replace("/", "_")
    cached = store.get_analysis(akey)
    if cached:
        analysis = Analysis.model_validate(cached["analysis"])
    else:
        outcome = analyze_image(providers.analysis, prepare_image(image_path))
        if not outcome.ok or outcome.analysis is None:
            raise RuntimeError("Görsel anlaşılamadı. Daha net ya da başka bir görsel dene.")
        analysis = outcome.analysis
        store.put_analysis(akey, {"analysis": analysis.model_dump(), "model": providers.analysis.model})

    progress("planning")
    # Plan da önbelleğe alınır: rehber kuralları değişip PIPELINE_VERSION artınca yalnız rehberler yeniden çizilir,
    # AI tekrar çağrılmaz. Yalnız AI planları saklanır (yedek plan, AI düzelince yeniden denensin).
    pkey = (f"plan_{req.image_sha[:24]}_{req.level}_{req.technique}_{req.language}_{PLAN_PROMPT}_"
            f"{providers.plan.model}").replace("/", "_")
    cached_plan = store.get_analysis(pkey)
    if cached_plan:
        plan, plan_source = Plan.model_validate(cached_plan["plan"]), "ai"
    else:
        plan_out = generate_plan(
            providers.plan, analysis, level=req.level, technique=req.technique, language=req.language,
            analysis_ref={"image_sha256": req.image_sha}, strict=False,  # ürün davranışı: AI hatasında yedek plan
        )
        plan, plan_source = plan_out.plan, plan_out.source
        if plan_source == "ai":
            store.put_analysis(pkey, {"plan": plan.model_dump(), "model": providers.plan.model})

    progress("guides")
    title = (req.title or "").strip()[:40] or default_title(analysis, req.language)
    assemble_lesson(
        load_image(image_path), analysis, plan,
        lesson_id=lesson_id, title=title, source_file=f"upload:{req.image_sha[:12]}",
        out_dir=store.lesson_dir(lesson_id),
        extra={
            "source": "upload",
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "image_type": analysis.image_type.value,
            "plan_source": plan_source,  # ai | fallback
            "warnings": [f"görselde komut benzeri yazı: {s}" for s in injection_signals(analysis.visible_text)],
        },
    )
    return lesson_id


# ---------------- arka plan işleri ----------------
@dataclass
class Job:
    id: str
    user_id: str | None = None  # işi başlatan kullanıcı (yalnız o görebilir)
    title: str | None = None    # kullanıcının verdiği ders adı (kendi listesinde görünür)
    status: str = "queued"
    lesson_id: str | None = None
    error: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    def public(self) -> dict:
        msg = self.error if self.status == "failed" and self.error else STATUS_TR.get(self.status, self.status)
        return {"job_id": self.id, "status": self.status, "message": msg, "lesson_id": self.lesson_id}


class JobRunner:
    """GEÇİCİ: işler bellekte tutulur ve tek tek çalışır (ücretsiz AI dakika limiti için yeterli).
    Phase 4'te veritabanındaki `jobs` tablosu ve ayrı bir işçi süreci gelecek (STATE 2)."""

    def __init__(self, providers: Providers | None, store: LessonStore,
                 on_done: Callable[[Job], None] | None = None):
        self.providers = providers
        self.store = store
        self.on_done = on_done or (lambda _job: None)  # ör. dersi kullanıcının listesine ekle (veritabanı)
        self.jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="lesson")

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self.jobs.get(job_id)

    def submit(self, req: LessonRequest, user_id: str | None = None) -> Job:
        job = Job(id=uuid.uuid4().hex[:12], user_id=user_id, title=(req.title or "").strip()[:40] or None)
        lid = lesson_id_for(req.image_sha, req.level, req.technique, req.language)
        if self.store.has_lesson(lid):  # önbellek: hemen hazır
            job.status, job.lesson_id = "done", lid
        with self._lock:
            self.jobs[job.id] = job
        if job.status == "done":
            self.on_done(job)
        else:
            self._pool.submit(self._run, job, req)
        return job

    def _set(self, job: Job, **kw) -> None:
        with self._lock:
            for k, v in kw.items():
                setattr(job, k, v)

    def _run(self, job: Job, req: LessonRequest) -> None:
        try:
            if self.providers is None:
                raise AIError("auth", "AI sağlayıcısı yok")
            lid = build_lesson(req, providers=self.providers, store=self.store,
                               progress=lambda s: self._set(job, status=s))
            self._set(job, status="done", lesson_id=lid)
            self.on_done(job)
        except AIError as exc:
            self._set(job, status="failed", error=AI_ERROR_TR.get(exc.kind, "AI hatası. Biraz sonra tekrar dene."))
        except RuntimeError as exc:
            self._set(job, status="failed", error=str(exc))
        except Exception as exc:  # beklenmeyen: kullanıcıya sade mesaj, ayrıntı sunucu penceresine
            print(f"[ders işi {job.id}] beklenmeyen hata: {exc!r}")
            self._set(job, status="failed", error="Beklenmeyen bir hata oldu. Sunucu penceresindeki mesaja bak.")

    def wait(self, timeout: float = 30.0) -> None:
        """Testler için: kuyruktaki işlerin bitmesini bekle."""
        self._pool.submit(lambda: None).result(timeout=timeout)
