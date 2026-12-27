"""Review revisions are serialized per extraction, never overwriting the model output."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..models import Examination, ExtractionReview, ExtractionRun, MedicalDocument
from . import clinical


def latest(db: Session, run_id: int) -> ExtractionReview | None:
    return db.scalar(
        select(ExtractionReview)
        .where(ExtractionReview.run_id == run_id)
        .order_by(ExtractionReview.id.desc())
        .limit(1)
    )


def lock_run(db: Session, run_id: int, expected: int | None) -> ExtractionRun:
    run = db.scalar(select(ExtractionRun).filter_by(id=run_id).with_for_update())
    if run is None:
        raise ApiError(404, "Extraction not found")
    current = latest(db, run_id)
    if (current.id if current else None) != expected:
        raise ApiError(409, "Review has changed. Reload before editing")
    return run


def workspace(db: Session, patient_id: int):
    # Fetch metadata only, without reading the deferred document and result blobs.
    last = (
        select(func.max(ExtractionReview.id))
        .where(ExtractionReview.run_id == ExtractionRun.id)
        .correlate(ExtractionRun)
        .scalar_subquery()
    )
    return db.execute(
        select(Examination, MedicalDocument, ExtractionRun, ExtractionReview)
        .outerjoin(MedicalDocument, MedicalDocument.examination_id == Examination.id)
        .outerjoin(ExtractionRun, ExtractionRun.document_id == MedicalDocument.id)
        .outerjoin(ExtractionReview, ExtractionReview.id == last)
        .where(Examination.patient_id == patient_id)
        .order_by(
            Examination.exam_date,
            Examination.id,
            MedicalDocument.id,
            ExtractionRun.id.desc(),
        )
    )


def history(db: Session, run_id: int):
    return db.scalars(
        select(ExtractionReview)
        .filter_by(run_id=run_id)
        .order_by(ExtractionReview.id.desc())
    ).all()


def selected(
    db: Session, patient_id: int, review_ids: list[int]
) -> list[ExtractionReview]:
    rows = db.execute(
        select(ExtractionReview, ExtractionRun)
        .join(ExtractionRun, ExtractionReview.run_id == ExtractionRun.id)
        .join(MedicalDocument, ExtractionRun.document_id == MedicalDocument.id)
        .join(Examination, Examination.id == MedicalDocument.examination_id)
        .where(
            Examination.patient_id == patient_id, ExtractionReview.id.in_(review_ids)
        )
        .order_by(Examination.exam_date, Examination.id)
        .with_for_update(of=ExtractionRun, read=True)
    ).all()
    if len(rows) != len(review_ids):
        raise ApiError(404, "Unknown patient review")
    for review, run in rows:
        if review.status != "validated" or latest(db, run.id).id != review.id:
            raise ApiError(409, "Select the current validated review for each report")
    return [review for review, _ in rows]


def save(db: Session, review: ExtractionReview):
    db.add(review)
    db.flush()
    clinical.audit(
        db,
        review.reviewer_id,
        "review_extraction",
        "extraction_run",
        review.run_id,
        {
            "review_id": review.id,
            "status": review.status,
            "fingerprint": review.result["validation"]["extraction_sha256"],
        },
    )
    db.commit()
    return review
