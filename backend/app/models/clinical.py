from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, Record

if TYPE_CHECKING:
    from .analysis import ExtractionRun


class User(Record, Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('admin', 'reviewer')", name="role"),)

    username: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), server_default="reviewer")
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))


class AuthSession(Record, Base):
    __tablename__ = "auth_sessions"
    __table_args__ = (
        CheckConstraint("char_length(token_hash) = 64", name="token_hash_length"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Patient(Record, Base):
    __tablename__ = "patients"

    code: Mapped[str] = mapped_column(String(80), unique=True)
    cancer_context: Mapped[str | None] = mapped_column(String(80))
    is_synthetic: Mapped[bool] = mapped_column(server_default=text("false"))

    examinations: Mapped[list["Examination"]] = relationship(
        back_populates="patient", passive_deletes="all"
    )
    lesions: Mapped[list["Lesion"]] = relationship(
        back_populates="patient", passive_deletes="all"
    )


class Examination(Record, Base):
    __tablename__ = "examinations"
    __table_args__ = (
        UniqueConstraint("patient_id", "id"),
        CheckConstraint("slice_thickness_mm > 0", name="positive_slice_thickness"),
        Index("ix_examinations_patient_date", "patient_id", "exam_date"),
        Index(
            "uq_examinations_patient_baseline",
            "patient_id",
            unique=True,
            postgresql_where=text("is_baseline"),
        ),
    )

    code: Mapped[str] = mapped_column(String(80), unique=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    exam_date: Mapped[date]
    modality: Mapped[str] = mapped_column(String(20))
    slice_thickness_mm: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    is_baseline: Mapped[bool] = mapped_column(server_default=text("false"))

    patient: Mapped[Patient] = relationship(back_populates="examinations")
    documents: Mapped[list["MedicalDocument"]] = relationship(
        back_populates="examination", passive_deletes="all"
    )


class MedicalDocument(Record, Base):
    __tablename__ = "medical_documents"
    __table_args__ = (
        UniqueConstraint("examination_id", "id"),
        CheckConstraint(
            "format IN ('txt', 'digital_pdf', 'scanned_pdf')", name="format"
        ),
        CheckConstraint("size_bytes > 0", name="positive_size"),
        CheckConstraint("char_length(sha256) = 64", name="sha256_length"),
        CheckConstraint(
            "processing_status IN ('pending', 'processed', 'failed')",
            name="processing_status",
        ),
    )

    code: Mapped[str] = mapped_column(String(80), unique=True)
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id"))
    filename: Mapped[str] = mapped_column(String(255))
    storage_key: Mapped[str] = mapped_column(Text)
    format: Mapped[str] = mapped_column(String(20))
    size_bytes: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    processing_status: Mapped[str] = mapped_column(String(20), server_default="pending")
    synthetic_reference_text: Mapped[str | None] = mapped_column(Text)
    file_content: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    processed_payload: Mapped[dict | None] = mapped_column(
        JSONB(none_as_null=True), deferred=True
    )

    examination: Mapped[Examination] = relationship(back_populates="documents")
    extraction_runs: Mapped[list["ExtractionRun"]] = relationship(
        back_populates="document", passive_deletes="all"
    )


class Lesion(Record, Base):
    __tablename__ = "lesions"
    __table_args__ = (
        UniqueConstraint("patient_id", "id"),
        ForeignKeyConstraint(
            ["patient_id", "first_examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_lesions_first_exam",
        ),
        CheckConstraint(
            "selected_role IN ('unknown', 'target', 'non_target')", name="selected_role"
        ),
        CheckConstraint(
            "(selected_role = 'unknown' AND selected_by_id IS NULL AND selected_at IS NULL) OR "
            "(selected_role <> 'unknown' AND selected_by_id IS NOT NULL AND selected_at IS NOT NULL)",
            name="selection_requires_reviewer",
        ),
        Index("ix_lesions_first_exam", "patient_id", "first_examination_id"),
    )

    code: Mapped[str] = mapped_column(String(80), unique=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    first_examination_id: Mapped[int] = mapped_column()
    organ: Mapped[str] = mapped_column(String(40))
    location: Mapped[str | None] = mapped_column(Text)
    selected_role: Mapped[str] = mapped_column(String(20), server_default="unknown")
    selected_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    selected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    patient: Mapped[Patient] = relationship(back_populates="lesions")
    first_examination: Mapped[Examination] = relationship(
        foreign_keys=[first_examination_id]
    )
    selected_by: Mapped[User | None] = relationship()


class LesionMeasurement(Record, Base):
    __tablename__ = "lesion_measurements"
    __table_args__ = (
        UniqueConstraint("lesion_id", "examination_id"),
        ForeignKeyConstraint(
            ["patient_id", "lesion_id"],
            ["lesions.patient_id", "lesions.id"],
            name="fk_measurements_lesion",
        ),
        ForeignKeyConstraint(
            ["patient_id", "examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_measurements_exam",
        ),
        ForeignKeyConstraint(
            ["examination_id", "document_id"],
            ["medical_documents.examination_id", "medical_documents.id"],
            name="fk_measurements_document",
        ),
        CheckConstraint(
            "presence IN ('present', 'absent', 'uncertain', 'unknown')", name="presence"
        ),
        CheckConstraint(
            "reported_role IN ('target', 'non_target', 'unknown')", name="reported_role"
        ),
        CheckConstraint(
            "current_axis IN ('long', 'short', 'unknown')", name="current_axis"
        ),
        CheckConstraint(
            "previous_axis IN ('long', 'short', 'unknown')", name="previous_axis"
        ),
        CheckConstraint(
            "current_size_mm >= 0 AND current_size_mm <> 'NaN'::numeric",
            name="current_size",
        ),
        CheckConstraint(
            "previous_size_mm >= 0 AND previous_size_mm <> 'NaN'::numeric",
            name="previous_size",
        ),
        CheckConstraint(
            "source IN ('synthetic_reference', 'extraction', 'manual')", name="source"
        ),
        CheckConstraint(
            "jsonb_typeof(source_evidence) = 'object'", name="source_evidence_object"
        ),
        CheckConstraint(
            "review_status IN ('pending', 'validated', 'rejected')",
            name="review_status",
        ),
        Index("ix_measurements_exam_document", "examination_id", "document_id"),
    )

    patient_id: Mapped[int]
    lesion_id: Mapped[int] = mapped_column()
    examination_id: Mapped[int] = mapped_column()
    document_id: Mapped[int] = mapped_column()
    presence: Mapped[str] = mapped_column(String(20))
    reported_role: Mapped[str] = mapped_column(String(20), server_default="unknown")
    current_size_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    previous_size_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    current_axis: Mapped[str] = mapped_column(String(10), server_default="unknown")
    previous_axis: Mapped[str] = mapped_column(String(10), server_default="unknown")
    source: Mapped[str] = mapped_column(String(25))
    source_evidence: Mapped[dict] = mapped_column(JSONB)
    review_status: Mapped[str] = mapped_column(String(20), server_default="pending")

    lesion: Mapped[Lesion] = relationship(foreign_keys=[lesion_id])
    examination: Mapped[Examination] = relationship(foreign_keys=[examination_id])
    document: Mapped[MedicalDocument] = relationship(foreign_keys=[document_id])
