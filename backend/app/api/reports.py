"""Authenticated generation, review, and PDF export of research summaries."""

from typing import Annotated, Literal

from fastapi import APIRouter, Response
from pydantic import Field

from ..data import clinical
from ..data import reports as report_data
from ..extraction.llm_schema import StrictModel
from ..models import Patient
from ..services import reports
from .auth import Authenticated, Db
from .clinical import Id, Limit, Offset
from .schemas import RecordId, TargetRequest


router = APIRouter(tags=["Reports"])


class ExaminationDraft(StrictModel):
    review_id: RecordId


class ReportDecision(StrictModel):
    status: Literal["approved", "rejected"]
    reason: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"\S")]


@router.get("/patients/{patient_id}/reports")
def list_reports(
    patient_id: Id,
    db: Db,
    principal: Authenticated,
    offset: Offset = 0,
    limit: Limit = 50,
):
    clinical.required(db, Patient, patient_id)
    return [dict(row) for row in report_data.for_patient(db, patient_id, offset, limit)]


@router.post("/patients/{patient_id}/reports", status_code=201)
def generate_report(
    patient_id: Id,
    data: ExaminationDraft | TargetRequest,
    db: Db,
    principal: Authenticated,
):
    selection = data.review_id if isinstance(data, ExaminationDraft) else data
    return reports.view(reports.create(db, patient_id, selection, principal.user.id))


@router.get("/reports/{report_id}")
def report_detail(report_id: Id, db: Db, principal: Authenticated):
    return reports.view(report_data.get(db, report_id))


@router.post("/reports/{report_id}/decision")
def review_report(
    report_id: Id, data: ReportDecision, db: Db, principal: Authenticated
):
    return reports.view(
        reports.decide(db, report_id, data.status, data.reason, principal.user.id)
    )


@router.get(
    "/reports/{report_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def report_pdf(report_id: Id, db: Db, principal: Authenticated):
    return Response(
        reports.pdf(db, report_id, principal.user.id),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="oncotrack-synthese-{report_id}.pdf"'
        },
    )
