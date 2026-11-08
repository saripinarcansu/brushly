"""BRUSHLY sunucusu (Phase 3, ilk dilim — LAB katmanı).

Çalıştır (backend klasöründen):
  uvicorn app.main:app --port 8000
Sonra tarayıcıda http://127.0.0.1:8000/docs  (her uç noktayı oradan deneyebilirsin)
AI'sız deneme (sahte AI):  $env:BRUSHLY_FAKE_AI="1"; uvicorn app.main:app --port 8000

Uç noktalar:
  GET  /health                       sunucu ayakta mı, hangi AI
  GET  /notice?language=tr           yükleme uyarısı metni (app/core/notices.py)
  POST /lessons                      görsel + seviye/teknik/dil + onay -> iş (job) kimliği
  GET  /jobs/{job_id}                işin durumu: queued/analyzing/planning/guides/done/failed
  GET  /lessons                      üretilen derslerin listesi (en yeni üstte)
  GET  /lessons/{id}                 lesson.json (uygulamadaki örnek derslerle AYNI biçim)
  GET  /lessons/{id}/files/{dosya}   katman görselleri (photo.jpg, lineart_main.png ...)

Güvenlik: yalnız bu bilgisayardan erişilir (127.0.0.1). Onaysız yükleme reddedilir. API anahtarı yalnız backend\\.env'de.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.ai.schemas.plan import LEVEL_STEPS, TECHNIQUES
from app.core.config import BACKEND_DIR, load_settings
from app.core.notices import upload_allowed, upload_notice
from app.lessons.pipeline import JobRunner, LessonRequest, Providers, UploadError, save_upload
from app.lessons.store import LessonStore

TIER = "free_lab"  # şimdilik yalnız lab/deneme katmanı (18+, Gemini ücretsiz) — STATE 0 ve 2.1
DEFAULT_DATA = BACKEND_DIR / "outputs" / "server_data"


def make_providers() -> tuple[Providers | None, str]:
    """(.env'e göre) AI sağlayıcıları. Dönen ikinci değer /health'te görünen kısa ad."""
    if os.getenv("BRUSHLY_FAKE_AI") == "1":
        from app.ai.providers.fake import FakeProvider
        from app.ai.providers.fake_plan import FakePlanProvider
        return Providers(analysis=FakeProvider(), plan=FakePlanProvider()), "fake"
    settings = load_settings()
    if not settings.gemini_api_key:
        return None, "yok"
    from app.ai.providers.gemini import GeminiProvider
    gemini = GeminiProvider(settings.gemini_api_key, settings.ai_model)
    return Providers(analysis=gemini, plan=gemini), settings.ai_model


def create_app(data_dir: Path | None = None, providers: Providers | None = None, ai_name: str | None = None) -> FastAPI:
    if providers is None and ai_name is None:
        providers, ai_name = make_providers()
    store = LessonStore(data_dir or DEFAULT_DATA)
    runner = JobRunner(providers, store)

    app = FastAPI(title="Brushly lab sunucusu", version="0.1")
    # Uygulama Chrome'da (flutter run -d chrome) rastgele bir yerel portta açılır: yalnız yerel adreslere izin.
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    app.state.runner = runner
    app.state.store = store

    @app.get("/health")
    def health() -> dict:
        return {"ok": True, "tier": TIER, "ai": ai_name}

    @app.get("/notice")
    def notice(language: str = "tr") -> dict:
        return upload_notice(TIER, language)

    @app.post("/lessons", status_code=202)
    def create_lesson(
        image: UploadFile = File(..., description="Çizilecek referans görsel (JPEG/PNG/WEBP, en fazla 15 MB)"),
        acknowledged: bool = Form(False, description="Yükleme uyarısı okundu ve onaylandı mı?"),
        level: str = Form("intermediate"),
        technique: str = Form("pencil"),
        language: str = Form("tr"),
        title: str | None = Form(None),
    ) -> dict:
        if not upload_allowed(TIER, acknowledged):
            raise HTTPException(403, detail={"code": "ack_required", "notice": upload_notice(TIER, language)})
        if level not in LEVEL_STEPS or technique not in TECHNIQUES or language not in ("tr", "en"):
            raise HTTPException(422, detail={"code": "bad_option", "message": "Seviye, teknik ya da dil tanınmadı."})
        if runner.providers is None:
            raise HTTPException(503, detail={"code": "no_ai", "message": "AI anahtarı yok (backend\\.env)."})
        try:
            sha = save_upload(image.file.read(), store)
        except UploadError as exc:
            raise HTTPException(400, detail={"code": "bad_image", "message": str(exc)}) from exc
        job = runner.submit(LessonRequest(sha, level, technique, language, title))
        return job.public()

    @app.get("/jobs/{job_id}")
    def job_status(job_id: str) -> dict:
        job = runner.get(job_id)
        if job is None:
            raise HTTPException(404, detail={"code": "no_job", "message": "Böyle bir iş yok (sunucu yeniden başlamış olabilir)."})
        return job.public()

    @app.get("/lessons")
    def list_lessons() -> dict:
        return {"lessons": store.list_lessons()}

    @app.get("/lessons/{lesson_id}")
    def get_lesson(lesson_id: str) -> dict:
        lesson = store.read_lesson(lesson_id)
        if lesson is None:
            raise HTTPException(404, detail={"code": "no_lesson", "message": "Ders bulunamadı."})
        return lesson

    @app.get("/lessons/{lesson_id}/files/{name}")
    def lesson_file(lesson_id: str, name: str) -> FileResponse:
        path = store.file_path(lesson_id, name)
        if path is None:
            raise HTTPException(404, detail={"code": "no_file", "message": "Dosya bulunamadı."})
        return FileResponse(path, headers={"Cache-Control": "max-age=86400"})

    return app


app = create_app()
