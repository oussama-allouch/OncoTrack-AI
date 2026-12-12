from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, Record
from .clinical import User


class KnowledgeSource(Record, Base):
    __tablename__ = "knowledge_sources"
    __table_args__ = (UniqueConstraint("url", "version"),)

    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(String(80))
    publication_date: Mapped[date | None]
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BenchmarkResult(Record, Base):
    __tablename__ = "benchmark_results"
    __table_args__ = (
        CheckConstraint("method IN ('regex', 'ner', 'llm', 'llm_rag')", name="method"),
        CheckConstraint("split IN ('train', 'validation', 'test')", name="split"),
        CheckConstraint("jsonb_typeof(metrics) = 'object'", name="metrics_object"),
        Index(
            "ix_benchmarks_dataset_split_method", "dataset_version", "split", "method"
        ),
    )

    dataset_version: Mapped[str] = mapped_column(String(80))
    split: Mapped[str] = mapped_column(String(15))
    method: Mapped[str] = mapped_column(String(20))
    metrics: Mapped[dict] = mapped_column(JSONB)
    configuration: Mapped[dict] = mapped_column(JSONB)


class AuditLog(Record, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_entity_date", "entity_type", "entity_key", "created_at"),
    )

    actor_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    action: Mapped[str] = mapped_column(String(60))
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_key: Mapped[str] = mapped_column(String(160))
    details: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))

    actor: Mapped[User | None] = relationship()
