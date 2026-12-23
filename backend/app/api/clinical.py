from dataclasses import asdict
from datetime import date
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Body, Header, Path, Query, Response

from ..data import clinical
from ..document_processing.processor import MAX_PAGES
from ..models import Examination, ExtractionRun, MedicalDocument, Patient
from ..services import analysis, documents
from .auth import Admin, Authenticated, Db
from .schemas import (
    DocumentView,
    ExamCreate,
    ExamView,
    ExtractionRequest,
    PatientCreate,
    PatientUpdate,
    PatientView,
    RunDetail,
    RunView,
    TimelineRequest,
)


router = APIRouter(tags=["Patients and documents"])
Id = Annotated[int, Path(ge=1, le=2_147_483_647)]
Offset = Annotated[int, Query(ge=0, le=2_147_483_647)]
Limit = Annotated[int, Query(ge=1, le=100)]


@router.get("/stats")
def stats(db: Db, principal: Authenticated) -> dict[str, int]:
    return clinical.statistics(db)


@router.get("/patients", response_model=list[PatientView])
def list_patients(
    db: Db,
    principal: Authenticated,
    offset: Offset = 0,
    limit: Limit = 50,
    q: Annotated[str | None, Query(max_length=80)] = None,
):
    return clinical.patients(db, offset, limit, q)


@router.post("/patients", response_model=PatientView, status_code=201)
def add_patient(data: PatientCreate, db: Db, principal: Admin):
    return clinical.create_patient(
        db, data.code, data.cancer_context, principal.user.id
    )


@router.get("/patients/{patient_id}", response_model=PatientView)
def get_patient(patient_id: Id, db: Db, principal: Authenticated):
    return clinical.required(db, Patient, patient_id)


@router.patch("/patients/{patient_id}", response_model=PatientView)
def edit_patient(patient_id: Id, data: PatientUpdate, db: Db, principal: Admin):
    return clinical.update_patient(
        db, patient_id, data.cancer_context, principal.user.id
    )


@router.get("/patients/{patient_id}/examinations", response_model=list[ExamView])
def list_exams(
    patient_id: Id,
    db: Db,
    principal: Authenticated,
    offset: Offset = 0,
    limit: Limit = 50,
):
    return clinical.examinations(db, patient_id, offset, limit)


@router.post(
    "/patients/{patient_id}/examinations", response_model=ExamView, status_code=201
)
def add_exam(patient_id: Id, data: ExamCreate, db: Db, principal: Admin):
    values = data.model_dump()
    values["exam_date"] = date.fromisoformat(data.exam_date)
    return clinical.create_exam(db, patient_id, principal.user.id, **values)


@router.get("/examinations/{examination_id}", response_model=ExamView)
def get_exam(examination_id: Id, db: Db, principal: Authenticated):
    return clinical.required(db, Examination, examination_id)


@router.get(
    "/examinations/{examination_id}/documents", response_model=list[DocumentView]
)
def list_documents(
    examination_id: Id,
    db: Db,
    principal: Authenticated,
    offset: Offset = 0,
    limit: Limit = 50,
):
    return clinical.documents(db, examination_id, offset, limit)


@router.post(
    "/examinations/{examination_id}/documents",
    response_model=DocumentView,
    status_code=201,
)
def upload_document(
    examination_id: Id,
    db: Db,
    principal: Authenticated,
    content: Annotated[bytes, Body(media_type="application/octet-stream")],
    filename: Annotated[
        str,
        Header(
            alias="X-Filename",
            min_length=1,
            max_length=255,
            pattern=r"^[A-Za-z0-9][A-Za-z0-9_. -]*$",
        ),
    ],
    content_type: Annotated[
        str, Header(alias="Content-Type")
    ] = "application/octet-stream",
):
    return documents.upload(
        db, examination_id, filename, content, content_type, principal.user.id
    )


@router.get("/documents/{document_id}", response_model=DocumentView)
def get_document(document_id: Id, db: Db, principal: Authenticated):
    return clinical.required(db, MedicalDocument, document_id)


@router.get("/documents/{document_id}/content", response_class=Response)
def download_document(document_id: Id, db: Db, principal: Authenticated):
    row = clinical.required(db, MedicalDocument, document_id)
    return Response(
        documents.source_bytes(row),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(row.filename, safe="")
        },
    )


@router.post("/documents/{document_id}/process")
def process_document(document_id: Id, db: Db, principal: Authenticated):
    return documents.process_existing(db, document_id, principal.user.id)


@router.get(
    "/documents/{document_id}/preview/{page}",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
def preview_document(
    document_id: Id,
    page: Annotated[int, Path(ge=1, le=MAX_PAGES)],
    db: Db,
    principal: Authenticated,
):
    row = clinical.required(db, MedicalDocument, document_id)
    return Response(documents.preview_page(row, page), media_type="image/png")


@router.get("/documents/{document_id}/text")
def document_text(document_id: Id, db: Db, principal: Authenticated):
    return asdict(
        documents.reconstruct(clinical.required(db, MedicalDocument, document_id))
    )


@router.get("/documents/{document_id}/extractions", response_model=list[RunView])
def list_runs(
    document_id: Id,
    db: Db,
    principal: Authenticated,
    offset: Offset = 0,
    limit: Limit = 50,
):
    return clinical.runs(db, document_id, offset, limit)


@router.post(
    "/documents/{document_id}/extractions", response_model=RunDetail, status_code=201
)
def run_extraction(
    document_id: Id, data: ExtractionRequest, db: Db, principal: Authenticated
):
    return analysis.extract(db, document_id, data.method, principal.user.id)


@router.get("/extractions/{run_id}", response_model=RunDetail)
def extraction_detail(run_id: Id, db: Db, principal: Authenticated):
    return clinical.required(db, ExtractionRun, run_id)


@router.post("/patients/{patient_id}/timeline")
def patient_timeline(
    patient_id: Id, data: TimelineRequest, db: Db, principal: Authenticated
):
    return analysis.timeline(db, patient_id, data.run_ids, principal.user.id)
