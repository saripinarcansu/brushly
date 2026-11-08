"""Misafir hesapları (STATE 10, kullanıcı kararı 2026-11-08: Firebase yerine şimdilik kendi misafir hesabımız).

- `POST /auth/guest` yeni kullanıcı + gizli anahtar verir. Uygulama anahtarı saklar, her istekte
  `Authorization: Bearer <anahtar>` başlığıyla gönderir.
- Veritabanında anahtarın KENDİSİ değil, SHA-256 özeti tutulur (veritabanı sızsa bile anahtar çıkmaz).
"""
from __future__ import annotations

import hashlib
import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import User, utcnow


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_guest(db: Session) -> tuple[User, str]:
    token = secrets.token_urlsafe(32)
    user = User(id=uuid.uuid4().hex, kind="guest", token_hash=_hash(token))
    db.add(user)
    db.commit()
    return user, token


def user_for_token(db: Session, token: str | None) -> User | None:
    if not token or len(token) > 200:
        return None
    user = db.scalar(select(User).where(User.token_hash == _hash(token)))
    if user is not None:
        user.last_seen_at = utcnow()
        db.commit()
    return user


def bearer(header: str | None) -> str | None:
    """'Bearer abc' -> 'abc'."""
    if not header:
        return None
    kind, _, value = header.partition(" ")
    return value.strip() if kind.lower() == "bearer" and value.strip() else None
