"""Sunucu (Phase 3 ilk dilim) kuralları. AI ÇAĞIRMAZ: sahte AI ile tam ders üretir.
Çalıştır (backend klasöründen):
  python -m evals.check_server        (son satır: TAMAM)
Geçici bir klasörde çalışır; gerçek sunucu verisine (outputs/server_data) dokunmaz.
"""
from __future__ import annotations

import io
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.ai.providers.fake import FakeProvider
from app.ai.providers.fake_plan import FakePlanProvider
from app.lessons.pipeline import Providers
from app.main import create_app


def _image(color=(200, 120, 60), exif_gps=False) -> bytes:
    im = Image.new("RGB", (900, 700), (235, 230, 220))
    d = ImageDraw.Draw(im)
    d.ellipse((260, 160, 640, 560), fill=color)
    d.rectangle((380, 300, 520, 420), fill=(40, 30, 30))
    buf = io.BytesIO()
    if exif_gps:
        exif = Image.Exif()
        exif[0x8825] = {1: "N", 2: (41.0, 0.0, 0.0)}  # GPS bilgisi
        im.save(buf, "JPEG", exif=exif)
    else:
        im.save(buf, "JPEG")
    return buf.getvalue()


def _wait(c: TestClient, job_id: str, timeout=60.0) -> dict:
    end = time.time() + timeout
    while time.time() < end:
        j = c.get(f"/jobs/{job_id}").json()  # istemcinin varsayılan başlığında anahtar var
        if j["status"] in ("done", "failed"):
            return j
        time.sleep(0.2)
    return {"status": "timeout"}


def main() -> int:
    bad: list[str] = []

    def ok(cond, msg):
        if not cond:
            bad.append(msg)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        fake = Providers(analysis=FakeProvider(), plan=FakePlanProvider())
        app = create_app(Path(tmp), fake, "fake")
        c = TestClient(app)

        h = c.get("/health").json()
        ok(h == {"ok": True, "tier": "free_lab", "ai": "fake"}, f"/health: {h}")
        ok(c.get("/notice").json().get("ack_required") is not None or "title" in c.get("/notice").json(), "/notice metni yok")

        files = {"image": ("kedi.jpg", _image(exif_gps=True), "image/jpeg")}
        # 0) Misafir hesabı: anahtarsız istek reddedilir
        r = c.post("/lessons", files=files, data={"acknowledged": "true"})
        ok(r.status_code == 401 and r.json()["detail"]["code"] == "auth_required", f"anahtarsız: {r.status_code}")
        ok(c.get("/lessons", headers={"Authorization": "Bearer uydurma"}).status_code == 401, "uydurma anahtar kabul edildi")
        g = c.post("/auth/guest").json()
        ok(len(g.get("token", "")) >= 32 and g.get("kind") == "guest", f"misafir: {g}")
        c.headers["Authorization"] = f"Bearer {g['token']}"
        ok(c.get("/me").json().get("user_id") == g["user_id"], "/me")
        # 1) Onaysız yükleme reddedilir
        r = c.post("/lessons", files=files, data={"level": "intermediate"})
        ok(r.status_code == 403 and r.json()["detail"]["code"] == "ack_required", f"onaysız yükleme: {r.status_code} {r.text[:120]}")
        # 2) Görsel olmayan dosya reddedilir
        r = c.post("/lessons", files={"image": ("x.txt", b"merhaba", "text/plain")}, data={"acknowledged": "true"})
        ok(r.status_code == 400 and r.json()["detail"]["code"] == "bad_image", f"görsel olmayan dosya: {r.status_code}")
        # 3) Yanlış seçenek
        r = c.post("/lessons", files=files, data={"acknowledged": "true", "level": "uzman"})
        ok(r.status_code == 422, f"yanlış seviye: {r.status_code}")

        # 4) Tam ders üretimi
        r = c.post("/lessons", files=files, data={"acknowledged": "true", "level": "intermediate", "title": "Test Topu"})
        ok(r.status_code == 202, f"yükleme: {r.status_code} {r.text[:200]}")
        job = _wait(c, r.json()["job_id"])
        ok(job["status"] == "done", f"iş bitmedi: {job}")
        lid = job.get("lesson_id")
        lesson = c.get(f"/lessons/{lid}").json() if lid else {}
        for key in ("id", "title", "level", "technique", "language", "image", "layers", "plan", "overlay", "tools", "subject", "objects"):
            ok(key in lesson, f"lesson.json'da '{key}' yok")
        ok(lesson.get("title") == "Test Topu", f"başlık: {lesson.get('title')}")
        objs = lesson.get("objects") or []
        ok(objs and all(set(o) >= {"id", "label", "role", "box", "outline"} for o in objs), f"objects: {objs[:1]}")
        ok(len(lesson.get("plan", {}).get("steps", [])) == len(lesson.get("overlay", {}).get("steps", [])) > 0, "plan/rehber adım sayısı")
        ok(lesson.get("tools", {}).get("materials", [""])[0].startswith("Kurşun kalemler"), "kalem önerisi yok")
        ok(all("sequence" in st for st in lesson.get("overlay", {}).get("steps", [])) and
           any(st["sequence"] for st in lesson["overlay"]["steps"]), "\"Nasıl çizilir?\" sırası (sequence) yok")
        for name in lesson.get("layers", {}).values():
            fr = c.get(f"/lessons/{lid}/files/{name}")
            ok(fr.status_code == 200 and len(fr.content) > 500, f"katman dosyası: {name}")
        ok(c.get(f"/lessons/{lid}/files/lesson.json").status_code == 404, "katman dışı dosya verilmemeli")
        ok(c.get("/lessons/..%2F..%2Fx/files/photo.jpg").status_code == 404, "klasör dışına çıkma engellenmeli")
        lst = c.get("/lessons").json()["lessons"]
        ok(len(lst) == 1 and lst[0]["id"] == lid and lst[0]["steps"] > 0 and lst[0]["title"] == "Test Topu", f"ders listesi: {lst}")

        # 4b) Başka kullanıcı: A'nın dersini/işini görmez; aynı görseli yüklerse önbellekten anında, kendi adıyla
        b = TestClient(app)
        b.headers["Authorization"] = f"Bearer {b.post('/auth/guest').json()['token']}"
        ok(b.get("/lessons").json()["lessons"] == [], "B, A'nın derslerini görüyor")
        ok(b.get(f"/lessons/{lid}").status_code == 404 and b.get(f"/jobs/{job['job_id']}").status_code == 404, "B, A'nın dersine/işine erişti")
        calls = fake.analysis.calls, fake.plan.calls
        rb = b.post("/lessons", files=files, data={"acknowledged": "true", "title": "Benim topum"}).json()
        ok(rb["status"] == "done" and rb["lesson_id"] == lid, f"B önbellek: {rb}")
        ok((fake.analysis.calls, fake.plan.calls) == calls, "B için AI yeniden çağrıldı")
        ok(b.get(f"/lessons/{lid}").json()["title"] == "Benim topum" and c.get(f"/lessons/{lid}").json()["title"] == "Test Topu",
           "her kullanıcı kendi ders adını görmeli")
        ok(b.delete("/me").json() == {"deleted": True} and b.get("/me").status_code == 401, "hesap silme")
        ok(c.get(f"/lessons/{lid}").status_code == 200, "B silinince A'nın dersi kaybolmamalı")

        # 5) Yüklenen görselde EXIF/GPS kalmaz
        up = next((Path(tmp) / "uploads").glob("*.jpg"))
        ok(not Image.open(up).getexif().get(0x8825), "yüklenen görselde GPS bilgisi kaldı")

        # 6) Aynı görsel + aynı ayar -> önbellek (AI çağrılmaz)
        calls = fake.analysis.calls, fake.plan.calls
        r = c.post("/lessons", files=files, data={"acknowledged": "true", "level": "intermediate"})
        ok(r.json()["status"] == "done" and r.json()["lesson_id"] == lid, f"önbellek: {r.json()}")
        ok((fake.analysis.calls, fake.plan.calls) == calls, "önbellekteyken AI çağrıldı")
        # 7) Aynı görsel, farklı seviye -> analiz önbellekten, yalnız plan AI
        r = c.post("/lessons", files=files, data={"acknowledged": "true", "level": "beginner"})
        job2 = _wait(c, r.json()["job_id"])
        ok(job2["status"] == "done" and job2["lesson_id"] != lid, f"farklı seviye: {job2}")
        ok(fake.analysis.calls == calls[0] and fake.plan.calls > calls[1], "analiz tekrar çağrıldı ya da plan çağrılmadı")

        # 8) Ders kuralları değişince (PIPELINE_VERSION) AI çağrılmadan yeniden çizilir: plan önbellekte
        import app.lessons.pipeline as pl
        old_v, pl.PIPELINE_VERSION = pl.PIPELINE_VERSION, "test-yeni"
        calls = fake.analysis.calls, fake.plan.calls
        r = c.post("/lessons", files=files, data={"acknowledged": "true", "level": "intermediate"})
        job3 = _wait(c, r.json()["job_id"])
        ok(job3["status"] == "done" and job3["lesson_id"] != lid, f"yeni sürüm: {job3}")
        ok((fake.analysis.calls, fake.plan.calls) == calls, "kural değişince AI yeniden çağrıldı (plan önbelleği çalışmıyor)")
        pl.PIPELINE_VERSION = old_v

        # 9) AI yokken anlaşılır hata
        c2 = TestClient(create_app(Path(tmp) / "b", None, "yok"))
        c2.headers["Authorization"] = f"Bearer {c2.post('/auth/guest').json()['token']}"
        r = c2.post("/lessons", files=files, data={"acknowledged": "true"})
        ok(r.status_code == 503 and r.json()["detail"]["code"] == "no_ai", f"AI yokken: {r.status_code}")
        for client in (c, c2):  # veritabanı dosyalarını bırak (Windows geçici klasörü silebilsin)
            client.app.state.db_engine.dispose()

    for b in bad:
        print("HATA:", b)
    print("TAMAM" if not bad else f"{len(bad)} HATA")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
