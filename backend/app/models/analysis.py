from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, Record
from .clinical import Examination, MedicalDocument, User


class ExtractionRun(Record, Base):
    __tablename__ = "extraction_runs"
    __table_args__ = (
        CheckConstraint("method IN ('regex', 'ner', 'llm', 'llm_rag')", name="method"),
        CheckConstraint(
            "status IN ('pending', 'running', 'succeeded', 'failed')", name="status"
        ),
        CheckConstraint("finished_at >= started_at", name="timestamps_in_order"),
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("medical_documents.id"), index=True
    )
    method: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default="pending")
    model_name: Mapped[str | None] = mapped_column(String(200))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True), deferred=True)

    document: Mapped[MedicalDocument] = relationship(back_populates="extraction_runs")
    entities: Mapped[list["ExtractedEntity"]] = relationship(
        back_populates="run", passive_deletes="all"
    )


class ExtractionReview(Record, Base):
    """A human decision on a new snapshot. Machine output stays immutable."""

    __tablename__ = "extraction_reviews"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'validated', 'rejected')", name="status"),
    )

    run_id: Mapped[int] = mapped_column(ForeignKey("extraction_runs.id"), index=True)
    run: Mapped[ExtractionRun] = relationship()
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(Text)
    result: Mapped[dict] = mapped_column(JSONB, deferred=True)


class ExtractedEntity(Record, Base):
    __tablename__ = "extracted_entities"
    __table_args__ = (
        CheckConstraint("page >= 1", name="positive_page"),
        CheckConstraint(
            "start_offset >= 0 AND end_offset > start_offset", name="valid_span"
        ),
        CheckConstraint(
            "entity_type IN ('LESION', 'ORGAN', 'ANATOMICAL_LOCATION', 'MEASUREMENT', 'UNIT', 'DATE', 'TEMPORAL_REFERENCE')",
            name="entity_type",
        ),
        Index("ix_extracted_entities_run_offset", "extraction_run_id", "start_offset"),
    )

    extraction_run_id: Mapped[int] = mapped_column(ForeignKey("extraction_runs.id"))
    entity_type: Mapped[str] = mapped_column(String(30))
    excerpt: Mapped[str] = mapped_column(Text)
    page: Mapped[int | None]
    start_offset: Mapped[int]
    end_offset: Mapped[int]

    run: Mapped[ExtractionRun] = relationship(back_populates="entities")


class RecistAssessment(Record, Base):
    __tablename__ = "recist_assessments"
    __table_args__ = (
        UniqueConstraint("examination_id", "id"),
        ForeignKeyConstraint(
            ["patient_id", "examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_recist_current_exam",
        ),
        ForeignKeyConstraint(
            ["patient_id", "baseline_examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_recist_baseline_exam",
        ),
        ForeignKeyConstraint(
            ["patient_id", "nadir_examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_recist_nadir_exam",
        ),
        CheckConstraint(
            "category IN ('CR', 'PR', 'SD', 'PD', 'NE')", name="target_category"
        ),
        CheckConstraint(
            "review_status IN ('pending', 'validated', 'rejected')",
            name="review_status",
        ),
        CheckConstraint(
            "baseline_sum_mm >= 0 AND nadir_sum_mm >= 0 AND current_sum_mm >= 0",
            name="non_negative_sums",
        ),
        Index("ix_recist_assessments_patient_exam", "patient_id", "examination_id"),
        Index(
            "ix_recist_assessments_baseline_exam",
            "patient_id",
            "baseline_examination_id",
        ),
        Index("ix_recist_assessments_nadir_exam", "patient_id", "nadir_examination_id"),
    )

    patient_id: Mapped[int]
    examination_id: Mapped[int] = mapped_column()
    baseline_examination_id: Mapped[int | None] = mapped_column()
    nadir_examination_id: Mapped[int | None] = mapped_column()
    category: Mapped[str] = mapped_column(String(2))
    baseline_sum_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    nadir_sum_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    current_sum_mm: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    explanation: Mapped[dict] = mapped_column(JSONB)
    review_status: Mapped[str] = mapped_column(String(20), server_default="pending")

    examination: Mapped[Examination] = relationship(foreign_keys=[examination_id])
    baseline_examination: Mapped[Examination | None] = relationship(
        foreign_keys=[baseline_examination_id]
    )
    nadir_examination: Mapped[Examination | None] = relationship(
        foreign_keys=[nadir_examination_id]
    )


class GeneratedReport(Record, Base):
    __tablename__ = "generated_reports"
    __table_args__ = (
        ForeignKeyConstraint(
            ["examination_id", "assessment_id"],
            ["recist_assessments.examination_id", "recist_assessments.id"],
            name="fk_reports_assessment_exam",
        ),
        CheckConstraint(
            "review_status IN ('pending', 'approved', 'rejected')", name="review_status"
        ),
        CheckConstraint(
            "review_status = 'pending' OR (reviewed_by_id IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="decision_requires_reviewer",
        ),
        Index(
            "ix_generated_reports_exam_assessment", "examination_id", "assessment_id"
        ),
    )

    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id"))
    assessment_id: Mapped[int | None] = mapped_column()
    content: Mapped[str] = mapped_column(Text)
    pdf_storage_key: Mapped[str | None] = mapped_column(Text)
    provenance: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    review_reason: Mapped[str | None] = mapped_column(Text)
    review_status: Mapped[str] = mapped_column(String(20), server_default="pending")
    reviewed_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    examination: Mapped[Examination] = relationship()
    assessment: Mapped[RecistAssessment | None] = relationship(
        foreign_keys=[assessment_id]
    )
    reviewed_by: Mapped[User | None] = relationship()
