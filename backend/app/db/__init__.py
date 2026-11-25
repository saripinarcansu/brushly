"""Veritabanı (STATE 2 / 10). SQLAlchemy 2: aynı kod laboratuvarda SQLite ile, yayında PostgreSQL ile çalışır.

Kural: yalnız iki veritabanında da olan özellikler kullanılır (JSONB gibi PostgreSQL'e özel tipler yok).
Böylece geçiş = bağlantı adresini (DATABASE_URL) değiştirmek + tabloları kurmak.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    """Kullanıcı. Şimdilik yalnız MİSAFİR: uygulama ilk açılışta gizli bir anahtar alır, kimseye bir şey sorulmaz.
    Ad, e-posta, yaş... TUTULMAZ. Gerçek giriş (e-posta/Google/Apple) gelince bu satıra bağlanır."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), default="guest")
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # anahtarın kendisi saklanmaz
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    lessons: Mapped[list[UserLesson]] = relationship(back_populates="user", cascade="all, delete-orphan")


class UserLesson(Base):
    """"Senin derslerin": hangi kullanıcı hangi dersi oluşturdu. Dersin İÇERİĞİ paylaşımlı önbellekte
    (aynı görsel + ayar = aynı ders, AI tekrar çağrılmaz); burada yalnız sahiplik ve kullanıcının verdiği ad var."""

    __tablename__ = "user_lessons"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship(back_populates="lessons")


class DrawingCheck(Base):
    """"Çizimimi kontrol et" sonucu. Çizimin FOTOĞRAFI SAKLANMAZ; yalnız geri bildirim metni ve ölçümler (JSON metin)."""

    __tablename__ = "drawing_checks"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[str] = mapped_column(String(32), index=True)
    result_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _rec):  # SQLite'ta yabancı anahtar kuralları varsayılan olarak KAPALI
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        return engine
    return create_engine(url, pool_pre_ping=True)


def init_db(url: str) -> sessionmaker:
    """Tabloları (yoksa) kurar ve oturum üreticisini döndürür.
    Not: şema değişiklikleri için Alembic (STATE 2) PostgreSQL'e geçişte eklenecek; şimdilik create_all yeterli."""
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
