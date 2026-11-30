"""BRUSHLY sunucusu (Phase 3, ilk dilim — LAB katmanı).

Çalıştır (backend klasöründen):
  uvicorn app.main:app --port 8000
Sonra tarayıcıda http://127.0.0.1:8000/docs  (her uç noktayı oradan deneyebilirsin)
AI'sız deneme (sahte AI):  $env:BRUSHLY_FAKE_AI="1"; uvicorn app.main:app --port 8000

Uç noktalar (🔑 = `Authorization: Bearer <anahtar>` gerekir; anahtar POST /auth/guest'ten):
  GET    /health                       sunucu ayakta mı, hangi AI
  GET    /notice?language=tr           yükleme uyarısı metni (app/core/notices.py)
  POST   /auth/guest                   yeni misafir hesabı -> {"user_id", "token"}
  GET    /me                        🔑 hesabım (kimlik + ders sayısı)
  DELETE /me                        🔑 hesabımı ve ders listemi sil
  POST   /lessons                   🔑 görsel + seviye/teknik/dil + onay -> iş (job) kimliği
  GET    /jobs/{job_id}             🔑 işin durumu: queued/analyzing/planning/guides/done/failed (yalnız kendi işin)
  GET    /lessons                   🔑 SENİN derslerin (en yeni üstte)
  GET    /lessons/{id}              🔑 lesson.json (uygulamadaki örnek derslerle AYNI biçim; yalnız kendi derslerin)
  POST   /checks                    🔑 "Çizimimi kontrol et": çizim fotoğrafı + referans -> öğretmen geri bildirimi
                                       (çizim fotoğrafı SAKLANMAZ; yalnız sonuç metni)
  GET    /checks?lesson_id=..       🔑 önceki geri bildirimlerin (en yeni üstte)
  GET    /lessons/{id}/files/{dosya}   katman görselleri (photo.jpg, ...). Anahtar istemez: ders kimliği tahmin
                                       edilemez (görsel kimliğinin özeti). Yayında imzalı bağlantıya geçilecek.

Güvenlik: yalnız bu bilgisayardan erişilir (127.0.0.1). Onaysız yükleme reddedilir. API anahtarı yalnız backend\\.env'de.
"""
from __future__ import annotations

import base64
import io
import json
import os
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.accounts import bearer, create_guest, user_for_token
from app.ai.check_service import check_drawing
from app.ai.help_service import HelpInputError, ask_help
from app.ai.providers.base import AIError
from app.ai.schemas.plan import LEVEL_STEPS, TECHNIQUES
from app.core.config import BACKEND_DIR, load_settings
from app.core.notices import upload_allowed, upload_notice
from app.db import DrawingCheck, User, UserLesson, init_db
from app.lessons.pipeline import AI_ERROR_TR, MAX_UPLOAD_BYTES, JobRunner, LessonRequest, Providers, UploadError, save_upload
from app.lessons.store import LessonStore

TIER = "free_lab"  # şimdilik yalnız lab/deneme katmanı (18+, Gemini ücretsiz) — STATE 0 ve 2.1
DEFAULT_DATA = BACKEND_DIR / "outputs" / "server_data"


def make_providers() -> tuple[Providers | None, str]:
    """(.env'e göre) AI sağlayıcıları. Dönen ikinci değer /health'te görünen kısa ad."""
    if os.getenv("BRUSHLY_FAKE_AI") == "1":
        from app.ai.providers.fake import FakeProvider
        from app.ai.providers.fake_check import FakeCheckProvider
        from app.ai.providers.fake_help import FakeHelpProvider
        from app.ai.providers.fake_plan import FakePlanProvider
        return Providers(analysis=FakeProvider(), plan=FakePlanProvider(), check=FakeCheckProvider(),
                         help=FakeHelpProvider()), "fake"
    settings = load_settings()
    # AI_MODEL (.env) hangi modeli seçerse: claude-... -> Anthropic, diğerleri -> Gemini (varsayılan Gemini)
    from app.ai.providers.factory import MissingKey, make_provider
    try:
        provider = make_provider(settings.ai_model, settings)
    except MissingKey:
        return None, "yok"
    return Providers(analysis=provider, plan=provider), settings.ai_model


def _read_image(up: UploadFile) -> np.ndarray:
    """Yüklenen görseli belleğe açar (diske YAZILMAZ). EXIF yönü düzeltilir."""
    data = up.file.read(MAX_UPLOAD_BYTES + 1)
    if not data:
        raise UploadError("Dosya boş.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadError("Görsel çok büyük (en fazla 15 MB).")
    try:
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((2048, 2048))
            return np.asarray(im)
    except Exception as exc:
        raise UploadError("Bu dosya bir görsel değil (JPEG, PNG ya da WEBP yükle).") from exc


def create_app(data_dir: Path | None = None, providers: Providers | None = None, ai_name: str | None = None,
               db_url: str | None = None) -> FastAPI:
    if providers is None and ai_name is None:
        providers, ai_name = make_providers()
    root = Path(data_dir or DEFAULT_DATA)
    store = LessonStore(root)
    # Lab: tek dosyalık SQLite. Yayında: DATABASE_URL=postgresql+psycopg://... (aynı kod, STATE 10)
    Session_ = init_db(db_url or os.getenv("DATABASE_URL") or f"sqlite:///{(root / 'brushly.db').as_posix()}")

    def link_lesson(job) -> None:
        """İş bitince dersi kullanıcının listesine ekler (zaten varsa dokunmaz)."""
        if not job.user_id or not job.lesson_id:
            return
        with Session_() as db:
            if db.get(User, job.user_id) is None:
                return
            exists = db.scalar(select(UserLesson).where(UserLesson.user_id == job.user_id,
                                                        UserLesson.lesson_id == job.lesson_id))
            if exists is None:
                db.add(UserLesson(user_id=job.user_id, lesson_id=job.lesson_id, title=job.title))
                db.commit()

    runner = JobRunner(providers, store, on_done=link_lesson)

    def get_db():
        with Session_() as db:
            yield db

    def current_user(authorization: str | None = Header(None), db: Session = Depends(get_db)) -> User:
        user = user_for_token(db, bearer(authorization))
        if user is None:
            raise HTTPException(401, detail={"code": "auth_required", "message": "Oturum bulunamadı. Uygulamayı yeniden aç."})
        return user

    app = FastAPI(title="Brushly lab sunucusu", version="0.1")
    # Uygulama Chrome'da (flutter run -d chrome) rastgele bir yerel portta açılır: yalnız yerel adreslere izin.
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )
    app.state.runner = runner
    app.state.store = store
    app.state.db_engine = Session_.kw["bind"]  # testler kapatabilsin (Windows'ta açık dosya silinemez)

    @app.get("/health")
    def health() -> dict:
        return {"ok": True, "tier": TIER, "ai": ai_name}

    @app.get("/notice")
    def notice(language: str = "tr") -> dict:
        return upload_notice(TIER, language)

    @app.post("/auth/guest", status_code=201)
    def guest(db: Session = Depends(get_db)) -> dict:
        user, token = create_guest(db)
        return {"user_id": user.id, "token": token, "kind": user.kind}

    @app.get("/me")
    def me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
        n = db.scalar(select(func.count()).select_from(UserLesson).where(UserLesson.user_id == user.id))
        return {"user_id": user.id, "kind": user.kind, "lessons": n, "created_at": user.created_at.isoformat()}

    @app.delete("/me")
    def delete_me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
        # Hesap + ders listesi silinir. Paylaşımlı ders içeriği (önbellek) şimdilik kalır — STATE 10 "yapılacak".
        db.execute(delete(UserLesson).where(UserLesson.user_id == user.id))
        db.delete(user)
        db.commit()
        return {"deleted": True}

    @app.post("/lessons", status_code=202)
    def create_lesson(
        image: UploadFile = File(..., description="Çizilecek referans görsel (JPEG/PNG/WEBP, en fazla 15 MB)"),
        acknowledged: bool = Form(False, description="Yükleme uyarısı okundu ve onaylandı mı?"),
        level: str = Form("intermediate"),
        technique: str = Form("pencil"),
        language: str = Form("tr"),
        title: str | None = Form(None),
        user: User = Depends(current_user),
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
        job = runner.submit(LessonRequest(sha, level, technique, language, title), user_id=user.id)
        return job.public()

    @app.post("/checks")
    def create_check(
        drawing: UploadFile = File(..., description="Kâğıttaki çizimin fotoğrafı"),
        reference: UploadFile = File(..., description="Dersin referans görseli (photo.jpg)"),
        lesson_id: str = Form(...),
        acknowledged: bool = Form(False),
        title: str = Form(""),
        level: str = Form("intermediate"),
        technique: str = Form("pencil"),
        language: str = Form("tr"),
        subject: str = Form("{}", description='lesson.json "subject": {"box": [x0,y0,x1,y1] | null, "summary": "..."}'),
        user: User = Depends(current_user),
        db: Session = Depends(get_db),
    ) -> dict:
        if not upload_allowed(TIER, acknowledged):
            raise HTTPException(403, detail={"code": "ack_required", "notice": upload_notice(TIER, language)})
        if level not in LEVEL_STEPS or technique not in TECHNIQUES or language not in ("tr", "en") or len(lesson_id) > 32:
            raise HTTPException(422, detail={"code": "bad_option", "message": "Seviye, teknik ya da dil tanınmadı."})
        if runner.providers is None:
            raise HTTPException(503, detail={"code": "no_ai", "message": "AI anahtarı yok (backend\\.env)."})
        try:
            drw, ref = _read_image(drawing), _read_image(reference)
        except UploadError as exc:
            raise HTTPException(400, detail={"code": "bad_image", "message": str(exc)}) from exc
        try:
            subj = json.loads(subject or "{}")
            box = subj.get("box") if isinstance(subj, dict) else None
            box = [float(v) for v in box] if isinstance(box, list) and len(box) == 4 else None
            summary = str(subj.get("summary", ""))[:200] if isinstance(subj, dict) else ""
        except (ValueError, TypeError):
            box, summary = None, ""
        try:
            result, paper_jpeg = check_drawing(
                runner.providers.check or runner.providers.plan, reference_rgb=ref, drawing_rgb=drw, subject_box=box, subject_summary=summary,
                title=title or "Çizim", level=level, technique=technique, language=language)
        except AIError as exc:
            raise HTTPException(503, detail={"code": "ai_error", "message": AI_ERROR_TR.get(exc.kind, "AI hatası. Biraz sonra tekrar dene.")}) from exc
        except RuntimeError as exc:
            raise HTTPException(502, detail={"code": "bad_feedback", "message": str(exc)}) from exc
        check_id = uuid.uuid4().hex[:16]
        db.add(DrawingCheck(id=check_id, user_id=user.id, lesson_id=lesson_id, result_json=result.model_dump_json()))
        db.commit()
        return {"check_id": check_id, "result": json.loads(result.model_dump_json()),
                "paper_jpeg": base64.b64encode(paper_jpeg).decode()}  # düzleştirilmiş kâğıt: yalnız bu cevapta, saklanmaz

    @app.post("/help")
    def ask_teacher(
        question: str = Form(..., description="Kullanıcının sorusu (en fazla 300 harf)"),
        lesson_id: str = Form(...),
        acknowledged: bool = Form(False),
        step: str = Form("{}", description='Adım: {"index","title","instruction","step_type","tip","common_mistake"}'),
        title: str = Form(""),
        level: str = Form("intermediate"),
        technique: str = Form("pencil"),
        language: str = Form("tr"),
        subject: str = Form("{}", description='lesson.json "subject": {"summary": "..."}'),
        history: str = Form("[]", description='Son sorular: [{"q": "...", "a": "..."}] (en çok 2 kullanılır)'),
        objects: str = Form("[]", description='lesson.json "objects": [{"id", "label", "role"}] ("buraya bak" için)'),
        reference: UploadFile | None = File(None, description="Dersin referans görseli (isteğe bağlı)"),
        user: User = Depends(current_user),
    ) -> dict:
        """Phase 9 "Yardım": adımdayken soru sor, öğretmen cevabı al. Soru ve cevap SAKLANMAZ."""
        if not upload_allowed(TIER, acknowledged):
            raise HTTPException(403, detail={"code": "ack_required", "notice": upload_notice(TIER, language)})
        if level not in LEVEL_STEPS or technique not in TECHNIQUES or language not in ("tr", "en") or len(lesson_id) > 32:
            raise HTTPException(422, detail={"code": "bad_option", "message": "Seviye, teknik ya da dil tanınmadı."})
        if runner.providers is None:
            raise HTTPException(503, detail={"code": "no_ai", "message": "AI anahtarı yok (backend\\.env)."})
        ref = None
        if reference is not None:
            try:
                ref = _read_image(reference)
            except UploadError as exc:
                raise HTTPException(400, detail={"code": "bad_image", "message": str(exc)}) from exc

        def _json(text, default):
            try:
                v = json.loads(text or "")
                return v if isinstance(v, type(default)) else default
            except ValueError:
                return default
        st = {k: str(v)[:400] for k, v in _json(step, {}).items()
              if k in ("index", "title", "instruction", "step_type", "tip", "common_mistake")}
        hist = [h for h in _json(history, []) if isinstance(h, dict)][-2:]
        summary = str(_json(subject, {}).get("summary", ""))[:200]
        objs = [{"id": str(o.get("id", ""))[:12], "label": str(o.get("label", ""))[:40], "role": str(o.get("role", ""))[:12]}
                for o in _json(objects, []) if isinstance(o, dict) and o.get("id")][:12]
        p = runner.providers
        try:
            result = ask_help(p.help or p.check or p.plan, question=question, reference_rgb=ref, step=st,
                              subject_summary=summary, title=title or "Çizim", level=level, technique=technique,
                              language=language, history=hist, objects=objs)
        except HelpInputError as exc:
            raise HTTPException(400, detail={"code": "bad_question", "message": str(exc)}) from exc
        except AIError as exc:
            raise HTTPException(503, detail={"code": "ai_error", "message": AI_ERROR_TR.get(exc.kind, "AI hatası. Biraz sonra tekrar dene.")}) from exc
        except RuntimeError as exc:
            raise HTTPException(502, detail={"code": "bad_answer", "message": str(exc)}) from exc
        return {"result": json.loads(result.model_dump_json())}

    @app.get("/checks")
    def list_checks(lesson_id: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
        q = select(DrawingCheck).where(DrawingCheck.user_id == user.id)
        if lesson_id:
            q = q.where(DrawingCheck.lesson_id == lesson_id)
        rows = db.scalars(q.order_by(DrawingCheck.created_at.desc()).limit(20)).all()
        return {"checks": [{"check_id": r.id, "lesson_id": r.lesson_id, "created_at": r.created_at.isoformat(),
                            "result": json.loads(r.result_json)} for r in rows]}

    @app.get("/jobs/{job_id}")
    def job_status(job_id: str, user: User = Depends(current_user)) -> dict:
        job = runner.get(job_id)
        if job is None or job.user_id != user.id:
            raise HTTPException(404, detail={"code": "no_job", "message": "Böyle bir iş yok (sunucu yeniden başlamış olabilir)."})
        return job.public()

    @app.get("/lessons")
    def list_lessons(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
        links = db.scalars(select(UserLesson).where(UserLesson.user_id == user.id)
                           .order_by(UserLesson.created_at.desc(), UserLesson.id.desc())).all()
        summaries = {s["id"]: s for s in store.list_lessons()}
        out = []
        for link in links:
            s = summaries.get(link.lesson_id)
            if s is not None:
                out.append({**s, "title": link.title or s["title"], "created_at": link.created_at.isoformat()})
        return {"lessons": out}

    @app.get("/lessons/{lesson_id}")
    def get_lesson(lesson_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
        link = db.scalar(select(UserLesson).where(UserLesson.user_id == user.id, UserLesson.lesson_id == lesson_id))
        lesson = store.read_lesson(lesson_id) if link is not None else None
        if lesson is None:
            raise HTTPException(404, detail={"code": "no_lesson", "message": "Ders bulunamadı."})
        if link.title:
            lesson["title"] = link.title
        return lesson

    @app.get("/lessons/{lesson_id}/files/{name}")
    def lesson_file(lesson_id: str, name: str) -> FileResponse:
        path = store.file_path(lesson_id, name)
        if path is None:
            raise HTTPException(404, detail={"code": "no_file", "message": "Dosya bulunamadı."})
        return FileResponse(path, headers={"Cache-Control": "max-age=86400"})

    return app


app = create_app()
