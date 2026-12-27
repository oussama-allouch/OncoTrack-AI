"""Queries and atomic writes for sourced report snapshots."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..models import Examination, GeneratedReport
from .clinical import audit


def for_patient(db: Session, patient_id: int, offset: int, limit: int):
    return (
        db.execute(
            select(
                GeneratedReport.id,
                GeneratedReport.created_at,
                GeneratedReport.review_status,
                Examination.code.label("examination_code"),
                Examination.exam_date,
            )
            .join(Examination)
            .where(Examination.patient_id == patient_id)
            .order_by(GeneratedReport.id.desc())
            .offset(offset)
            .limit(limit)
        )
        .mappings()
        .all()
    )


def get(db: Session, report_id: int, *, lock: bool = False) -> GeneratedReport:
    statement = select(GeneratedReport).where(GeneratedReport.id == report_id)
    if lock:
        statement = statement.with_for_update()
    row = db.scalar(statement)
    if row is None:
        raise ApiError(404, "Report not found")
    return row


def save(db: Session, row: GeneratedReport, actor: int, action: str, details: dict):
    db.add(row)
    db.flush()
    audit(db, actor, action, "generated_report", row.id, details)
    db.commit()
    return row
