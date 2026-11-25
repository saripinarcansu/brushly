"""Phase 10 — "Çizimimi kontrol et" kuralları. AI ÇAĞIRMAZ (sahte AI + yapay kâğıt fotoğrafları).
Çalıştır (backend klasöründen):
  python -m evals.check_drawing        (son satır: TAMAM)
"""
from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from app.ai.check_service import check_drawing, validate_check
from app.ai.providers.fake import FakeProvider
from app.ai.providers.fake_check import FakeCheckProvider
from app.ai.providers.fake_plan import FakePlanProvider
from app.ai.schemas.check import RawCheck
from app.lessons.pipeline import Providers
from app.main import create_app
from app.vision.drawing import findings, measure


def paper_photo(ax: int, ay: int, shade=True, tilt=True) -> np.ndarray:
    """Masada (koyu zemin) eğik duran beyaz kâğıt; üstünde kurşun kalemle elips + gölge."""
    paper = np.full((1100, 850, 3), 245, np.uint8)
    cv2.ellipse(paper, (425, 550), (ax, ay), 0, 0, 360, (60, 60, 60), 3)
    if shade:
        cv2.ellipse(paper, (425 + ax // 3, 550 + ay // 3), (ax // 2, ay // 2), 0, 0, 360, (90, 90, 90), -1)
    bg = np.zeros((1300, 1200, 3), np.uint8)
    bg[:] = (35, 50, 70)
    src = np.float32([[0, 0], [849, 0], [849, 1099], [0, 1099]])
    dst = (np.float32([[200, 120], [1000, 170], [1060, 1200], [140, 1150]]) if tilt
           else np.float32([[175, 100], [1025, 100], [1025, 1200], [175, 1200]]))
    M = cv2.getPerspectiveTransform(src, dst)
    w = cv2.warpPerspective(paper, M, (1200, 1300))
    m = cv2.warpPerspective(np.full((1100, 850), 255, np.uint8), M, (1200, 1300))
    bg[m > 0] = w[m > 0]
    return bg


REF = np.full((800, 600, 3), 200, np.uint8)
cv2.ellipse(REF, (300, 400), (150, 220), 0, 0, 360, (30, 30, 30), -1)
SUBJECT = [150 / 600, 180 / 800, 450 / 600, 620 / 800]


def _jpg(rgb: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "JPEG", quality=90)
    return buf.getvalue()


def main() -> int:
    bad: list[str] = []

    def ok(cond, msg):
        if not cond:
            bad.append(msg)

    # 1) Ölçüm: eğik kâğıt bulunur ve düzleştirilir; aynı oranlı çizimde oran farkı küçük
    for tilt in (True, False):
        m = measure(REF, paper_photo(200, 293, tilt=tilt), SUBJECT)
        ok(m["paper_found"] and m["drawing_found"], f"kâğıt/çizim bulunamadı (eğik={tilt})")
        ok(abs(m["aspect_diff"]) < 0.08, f"aynı oranlı çizimde oran farkı büyük: {m['aspect_diff']} (eğik={tilt})")
        ok("aspect_wide" not in [f["key"] for f in findings(m)], "aynı oranda 'geniş' denmemeli")
    m = measure(REF, paper_photo(300, 293), SUBJECT)
    ok([f["key"] for f in findings(m)][:1] == ["aspect_wide"] and m["aspect_diff"] > 0.3, f"geniş çizim: {m.get('aspect_diff')}")
    m = measure(REF, paper_photo(200, 400), SUBJECT)
    ok("aspect_tall" in [f["key"] for f in findings(m)], "uzun çizim yakalanmadı")
    m = measure(REF, paper_photo(200, 293, shade=False), SUBJECT)
    ok("values_light" in [f["key"] for f in findings(m)], "gölgesiz çizimde 'koyu bölgeler açık' denmeli")
    m = measure(REF, paper_photo(60, 88), SUBJECT)
    ok("small" in [f["key"] for f in findings(m)], "küçük çizim yakalanmadı")
    blank = measure(REF, np.full((900, 700, 3), 240, np.uint8), SUBJECT)
    ok(not blank["drawing_found"] and findings(blank) == [], "boş kâğıtta çizim bulunmamalı")
    en = findings(measure(REF, paper_photo(300, 293), SUBJECT), "en")
    ok(en and en[0]["text"].startswith("Your drawing"), "İngilizce bulgu")

    # 2) Doğrulayıcı
    good = RawCheck.model_validate_json(FakeCheckProvider().generate_structured(system="", prompt="", images=[], schema=RawCheck).text)
    ok(validate_check(good) == [], "sahte geçerli cevap reddedildi")
    worse = good.model_copy(update={"criteria": good.criteria[:2]})
    ok(any("criteria" in e for e in validate_check(worse)), "eksik ölçüt yakalanmadı")
    bad_box = good.model_copy(deep=True)
    bad_box.improvements[0].box_2d = [900, 0, 100, 1000]
    ok(any("box_2d" in e for e in validate_check(bad_box)), "bozuk kutu yakalanmadı")

    # 3) Servis: hatalı ilk cevapta bir kez daha sorulur; kutu 0..1'e çevrilir; 2 görsel gönderilir
    f = FakeCheckProvider(fail_first=True)
    res, jpeg = check_drawing(f, reference_rgb=REF, drawing_rgb=paper_photo(300, 293), subject_box=SUBJECT,
                              subject_summary="a dark ball", title="Top", level="intermediate", technique="pencil", language="tr")
    ok(f.calls == 2 and f.images == [2, 2], f"tekrar sorma/görsel sayısı: {f.calls} {f.images}")
    ok([c.criterion for c in res.criteria] == ["proportion", "edges", "values"], "ölçüt sırası")
    ok(res.improvements[0].box == [0.5, 0.55, 0.9, 0.9] and res.improvements[1].box is None, f"kutu: {res.improvements}")
    ok(res.status == "ok" and any(x["key"] == "aspect_wide" for x in res.findings), "bulgular sonuçta olmalı")
    ok(jpeg[:2] == b"\xff\xd8", "düzleştirilmiş kâğıt JPEG değil")
    res2, _ = check_drawing(FakeCheckProvider(not_drawing=True), reference_rgb=REF, drawing_rgb=paper_photo(200, 293),
                            subject_box=None, subject_summary="", title="", level="beginner", technique="pencil", language="tr")
    ok(res2.status == "not_drawing" and res2.findings == [], "çizim değilse bulgu gösterilmemeli")

    # 4) Sunucu ucu
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = create_app(Path(tmp), Providers(analysis=FakeProvider(), plan=FakePlanProvider(), check=FakeCheckProvider()), "fake")
        c = TestClient(app)
        files = {"drawing": ("cizim.jpg", _jpg(paper_photo(300, 293)), "image/jpeg"),
                 "reference": ("photo.jpg", _jpg(REF), "image/jpeg")}
        form = {"lesson_id": "006", "acknowledged": "true", "title": "Top", "subject": '{"box": [0.25, 0.225, 0.75, 0.775], "summary": "ball"}'}
        ok(c.post("/checks", files=files, data=form).status_code == 401, "anahtarsız kontrol kabul edildi")
        c.headers["Authorization"] = f"Bearer {c.post('/auth/guest').json()['token']}"
        r = c.post("/checks", files=files, data={**form, "acknowledged": "false"})
        ok(r.status_code == 403, f"onaysız kontrol: {r.status_code}")
        r = c.post("/checks", files=files, data=form)
        ok(r.status_code == 200, f"kontrol: {r.status_code} {r.text[:200]}")
        body = r.json() if r.status_code == 200 else {}
        ok(body.get("result", {}).get("status") == "ok" and len(body.get("paper_jpeg", "")) > 1000, "cevap biçimi")
        ok(any(x["key"] == "aspect_wide" for x in body.get("result", {}).get("findings", [])), "sunucu cevabında bulgu yok")
        r = c.post("/checks", files={**files, "drawing": ("x.txt", b"yazi", "text/plain")}, data=form)
        ok(r.status_code == 400, f"görsel olmayan çizim: {r.status_code}")
        lst = c.get("/checks", params={"lesson_id": "006"}).json()["checks"]
        ok(len(lst) == 1 and lst[0]["result"]["summary"], f"geçmiş kontroller: {lst}")
        saved = [p.name for p in Path(tmp).rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")]
        ok(saved == [], f"çizim fotoğrafı diske yazılmamalı: {saved}")
        b = TestClient(app)
        b.headers["Authorization"] = f"Bearer {b.post('/auth/guest').json()['token']}"
        ok(b.get("/checks").json()["checks"] == [], "başka kullanıcı kontrolleri görüyor")
        ok(c.delete("/me").status_code == 200, "hesap silme")
        c.headers["Authorization"] = f"Bearer {c.post('/auth/guest').json()['token']}"
        ok(c.get("/checks").json()["checks"] == [], "yeni hesapta eski kontroller görünmemeli")
        app.state.db_engine.dispose()

    for x in bad:
        print("HATA:", x)
    print("TAMAM" if not bad else f"{len(bad)} HATA")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
