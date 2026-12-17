"""Data model (SQLAlchemy 2). Same schema runs on SQLite (tests, laptop) and PostgreSQL (target, NFR-08).

Provenance chain (FR-07, ADR-03): Document -> Page -> Line -> Flag -> Decision, all NOT NULL foreign keys,
plus an append-only, hash-chained AuditLog.
"""
from datetime import datetime, timezone

from sqlalchemy import (JSON, Boolean, Float, ForeignKey, Integer, String, Text, DateTime,
                        create_engine, event)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def utcnow():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # clerk | reviewer | admin
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    uploaded_by: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(String(16), default="queued")  # queued|processing|done|failed
    error: Mapped[str] = mapped_column(Text, default="")
    pages: Mapped[list["Page"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class Page(Base):
    __tablename__ = "pages"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), nullable=False)
    page_no: Mapped[int] = mapped_column(Integer, nullable=False)
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    rules_version: Mapped[str] = mapped_column(String(32), nullable=False)
    document: Mapped[Document] = relationship(back_populates="pages")
    lines: Mapped[list["Line"]] = relationship(back_populates="page", cascade="all, delete-orphan",
                                               order_by="Line.line_no")
    flags: Mapped[list["Flag"]] = relationship(back_populates="page", cascade="all, delete-orphan")


class Line(Base):
    __tablename__ = "lines"
    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id"), nullable=False)
    line_no: Mapped[int] = mapped_column(Integer, nullable=False)
    crop_key: Mapped[str] = mapped_column(String(64), nullable=False)  # object-store key of the line image
    text: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, nullable=False)       # calibrated (PB-14)
    raw_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)  # as returned by the model
    escalated: Mapped[bool] = mapped_column(Boolean, default=False)  # below tau -> human queue
    page: Mapped[Page] = relationship(back_populates="lines")


class Flag(Base):
    __tablename__ = "flags"
    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id"), nullable=False)
    line_id: Mapped[int | None] = mapped_column(ForeignKey("lines.id"), nullable=True)
    rule_id: Mapped[str] = mapped_column(String(16), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(16), nullable=False)
    severity: Mapped[str] = mapped_column(String(8), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    regulation_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    gating: Mapped[str] = mapped_column(String(16), nullable=False)  # confident | uncertain
    status: Mapped[str] = mapped_column(String(16), default="open")  # open|accepted|rejected|corrected
    page: Mapped[Page] = relationship(back_populates="flags")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="flag")


class Decision(Base):
    __tablename__ = "decisions"
    id: Mapped[int] = mapped_column(primary_key=True)
    flag_id: Mapped[int] = mapped_column(ForeignKey("flags.id"), nullable=False)
    reviewer: Mapped[str] = mapped_column(String(64), nullable=False)
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)  # accepted|rejected|corrected
    comment: Mapped[str] = mapped_column(Text, default="")
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    flag: Mapped[Flag] = relationship(back_populates="decisions")


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[str] = mapped_column(String(40), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)


def make_session_factory(database_url: str):
    if database_url.startswith("sqlite:///"):
        from pathlib import Path
        Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(database_url, future=True)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _):  # enforce NOT NULL FKs in SQLite as PostgreSQL does
            dbapi_conn.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)
