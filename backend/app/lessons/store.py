"""Ders deposu — GEÇİCİ: bilgisayardaki bir klasör.

Mimari kararda (STATE 2) dersler PostgreSQL'e, görseller S3 uyumlu depoya (MinIO) yazılacak (Phase 4).
O gün yalnız bu sınıfın yerine aynı yöntemlere sahip yeni bir sınıf gelir; sunucunun geri kalanı değişmez.

Klasör düzeni (varsayılan `backend/outputs/server_data/`, .gitignore'daki `outputs/` kuralıyla GitHub'a gitmez):
  uploads/<sha>.jpg               yüklenen görsel (EXIF/GPS silinmiş, küçültülmüş)
  analyses/<anahtar>.json         görsel analizi önbelleği (aynı görsel = AI tekrar çağrılmaz)
  lessons/<ders_id>/lesson.json   ders + katman görselleri
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from app.lessons.assemble import LAYER_FILES

_SAFE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


class LessonStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        for sub in ("uploads", "analyses", "lessons"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)

    # ---- yüklenen görseller ----
    def upload_path(self, sha: str) -> Path:
        return self.root / "uploads" / f"{sha}.jpg"

    # ---- analiz önbelleği ----
    def get_analysis(self, key: str) -> dict | None:
        p = self.root / "analyses" / f"{key}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def put_analysis(self, key: str, data: dict) -> None:
        p = self.root / "analyses" / f"{key}.json"
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- dersler ----
    def lesson_dir(self, lesson_id: str) -> Path:
        if not _SAFE.match(lesson_id):
            raise ValueError("geçersiz ders kimliği")
        return self.root / "lessons" / lesson_id

    def has_lesson(self, lesson_id: str) -> bool:
        return _SAFE.match(lesson_id) is not None and (self.lesson_dir(lesson_id) / "lesson.json").exists()

    def read_lesson(self, lesson_id: str) -> dict | None:
        if not self.has_lesson(lesson_id):
            return None
        return json.loads((self.lesson_dir(lesson_id) / "lesson.json").read_text(encoding="utf-8"))

    def file_path(self, lesson_id: str, name: str) -> Path | None:
        """Yalnız bilinen katman dosyaları verilir (başka dosya adı / klasör dışına çıkma yok)."""
        if name not in LAYER_FILES.values() or not self.has_lesson(lesson_id):
            return None
        p = self.lesson_dir(lesson_id) / name
        return p if p.exists() else None

    def list_lessons(self) -> list[dict]:
        """Kütüphane için kısa özetler, en yeni üstte."""
        out = []
        for d in (self.root / "lessons").iterdir():
            f = d / "lesson.json"
            if not f.exists():
                continue
            try:
                j = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            out.append({
                "id": j["id"],
                "title": j.get("title", ""),
                "level": j.get("level"),
                "technique": j.get("technique"),
                "steps": len(j.get("plan", {}).get("steps", [])),
                "created_at": j.get("created_at", ""),
                "image_type": j.get("image_type", ""),
            })
        return sorted(out, key=lambda x: x["created_at"], reverse=True)
