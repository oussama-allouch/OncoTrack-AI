"""Queries and transactions for the authenticated clinical API."""

from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..models import AuditLog, Examination, ExtractionRun, MedicalDocument, Patient


def required(db: Session, model, record_id: int):
    row = db.get(model, record_id)
    if row is None:
        raise ApiError(404, "Resource not found")
    return row


def audit(
    db: Session,
    actor: int,
    action: str,
    entity_type: str,
    entity_id: int,
    details: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor,
            action=action,
            entity_type=entity_type,
            entity_key=str(entity_id),
            details=details or {},
        )
    )


def persist(db: Session, row, actor: int, action: str, entity_type: str):
    db.add(row)
    db.flush()
    db.refresh(row)
    audit(db, actor, action, entity_type, row.id)
    db.commit()
    return row


def patients(db: Session, offset: int, limit: int, search: str | None = None):
    query = select(Patient)
    if search and search.strip():
        term = search.strip()
        query = query.where(
            or_(
                Patient.code.icontains(term, autoescape=True),
                Patient.cancer_context.icontains(term, autoescape=True),
            )
        )
    return db.scalars(query.order_by(Patient.id).offset(offset).limit(limit)).all()


def examinations(db: Session, patient_id: int, offset: int, limit: int):
    required(db, Patient, patient_id)
    return db.scalars(
        select(Examination)
        .where(Examination.patient_id == patient_id)
        .order_by(Examination.exam_date, Examination.id)
        .offset(offset)
        .limit(limit)
    ).all()


def documents(db: Session, examination_id: int, offset: int, limit: int):
    required(db, Examination, examination_id)
    return db.scalars(
        select(MedicalDocument)
        .where(MedicalDocument.examination_id == examination_id)
        .order_by(MedicalDocument.id)
        .offset(offset)
        .limit(limit)
    ).all()


def runs(db: Session, document_id: int, offset: int, limit: int):
    required(db, MedicalDocument, document_id)
    return db.scalars(
        select(ExtractionRun)
        .where(ExtractionRun.document_id == document_id)
        .order_by(ExtractionRun.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()


def selected_runs(
    db: Session, patient_id: int, run_ids: list[int]
) -> list[ExtractionRun]:
    rows = db.scalars(
        select(ExtractionRun)
        .join(MedicalDocument)
        .join(Examination)
        .where(Examination.patient_id == patient_id, ExtractionRun.id.in_(run_ids))
    ).all()
    if len(rows) != len(run_ids):
        raise ApiError(404, "Extraction run not found for this patient")
    return list(rows)


def statistics(db: Session) -> dict[str, int]:
    return {
        key: db.scalar(select(func.count(model.id)))
        for key, model in (
            ("patients", Patient),
            ("examinations", Examination),
            ("documents", MedicalDocument),
            ("extractions", ExtractionRun),
        )
    }


def create_patient(
    db: Session, code: str, cancer_context: str | None, actor: int
) -> Patient:
    row = Patient(code=code, cancer_context=cancer_context, is_synthetic=True)
    return persist(db, row, actor, "create_patient", "patient")


def update_patient(
    db: Session, patient_id: int, cancer_context: str | None, actor: int
) -> Patient:
    row = required(db, Patient, patient_id)
    row.cancer_context = cancer_context
    return persist(db, row, actor, "update_patient", "patient")


def create_exam(db: Session, patient_id: int, actor: int, **values) -> Examination:
    required(db, Patient, patient_id)
    row = Examination(patient_id=patient_id, **values)
    return persist(db, row, actor, "create_exam", "examination")


def lock_document(db: Session, document_id: int) -> MedicalDocument:
    row = db.scalar(
        select(MedicalDocument)
        .where(MedicalDocument.id == document_id)
        .with_for_update()
    )
    if row is None:
        raise ApiError(404, "Resource not found")
    return row


def save_run(
    db: Session,
    document_id: int,
    method: str,
    model_name: str | None,
    started_at: datetime,
    status: str,
    result: dict,
    actor: int,
    validation_event: AuditLog | None = None,
) -> ExtractionRun:
    if validation_event is not None:
        db.add(validation_event)
        db.flush()
        result["validation"]["audit_log_id"] = validation_event.id
    row = ExtractionRun(
        document_id=document_id,
        method=method,
        model_name=model_name,
        started_at=started_at,
        finished_at=datetime.now(timezone.utc),
        status=status,
        result=result,
    )
    db.add(row)
    db.flush()
    audit(
        db,
        actor,
        "extract_document",
        "extraction_run",
        row.id,
        {"method": method, "status": status},
    )
    db.commit()
    return row
