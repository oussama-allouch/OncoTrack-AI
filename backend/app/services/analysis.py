"""Connect persisted source documents to the existing extraction and tracking services."""

import re
from datetime import datetime, timezone
from functools import lru_cache
from os import getenv
from pathlib import Path
from threading import Lock

from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..data import clinical
from ..extraction import extract_regex
from ..extraction.llm import extract_llm
from ..extraction.llm_client import DEFAULT_URL, LocalLlmClient
from ..extraction.ner import extract_ner
from ..extraction.validation import validate_extraction
from ..extraction.validation_audit import validation_event
from ..longitudinal import TrackingInput, track_patient
from ..models import MedicalDocument, Patient
from .documents import reconstruct


analysis_lock = Lock()


def configured_path(name: str) -> Path:
    value = getenv(name)
    if not value or not Path(value).is_dir():
        raise ApiError(503, "Requested local model is not configured")
    return Path(value).resolve()


@lru_cache(maxsize=2)
def ner_model(path: Path):
    import spacy

    model = spacy.load(path)
    if "ner" not in model.pipe_names:
        raise ValueError("Expected an enabled NER component")
    return model


@lru_cache(maxsize=2)
def knowledge_model(path: Path):
    from ..knowledge.retrieval import KnowledgeIndex

    return KnowledgeIndex.from_model(path)


def search_knowledge(query: str, limit: int) -> list[dict]:
    if not analysis_lock.acquire(blocking=False):
        raise ApiError(503, "Analysis service busy; retry later")
    try:
        return knowledge_model(configured_path("ONCOTRACK_RAG_MODEL")).search(
            query, limit=limit
        )
    except (ImportError, OSError, ValueError, RuntimeError):
        raise ApiError(503, "Local knowledge retrieval unavailable") from None
    finally:
        analysis_lock.release()


def _extract(document, document_id: str, method: str) -> tuple[dict, str | None]:
    if method == "regex":
        return extract_regex(document, document_id), None
    if method == "ner":
        path = configured_path("ONCOTRACK_NER_MODEL")
        return extract_ner(document, document_id, ner_model(path)), path.name[:200]
    client = LocalLlmClient(
        model=getenv("ONCOTRACK_LLM_MODEL", ""),
        url=getenv("ONCOTRACK_LLM_URL", DEFAULT_URL),
        timeout=float(getenv("ONCOTRACK_LLM_TIMEOUT", "120")),
    )
    retrieve = None
    if method == "llm_rag":
        retrieve = knowledge_model(configured_path("ONCOTRACK_RAG_MODEL")).search
    return extract_llm(document, document_id, client, retrieve=retrieve), client.model[
        :200
    ]


def _patient_code(patient: Patient) -> str:
    # Day 04 namespaces imported synthetic IDs by corpus fingerprint.
    if patient.is_synthetic:
        return re.sub(r"^DEMO-[0-9a-f]{16}-", "", patient.code)
    return patient.code


def context_checks(row: MedicalDocument, extraction: dict) -> dict:
    exam = row.examination
    patient_id, exam_date = extraction.get("patient_id"), extraction.get("exam_date")
    return {
        "patient_id_match": patient_id == _patient_code(exam.patient)
        if patient_id is not None
        else None,
        "exam_date_match": exam_date == exam.exam_date.isoformat()
        if exam_date is not None
        else None,
    }


def extract(db: Session, document_id: int, method: str, actor: int):
    row = clinical.required(db, MedicalDocument, document_id)
    document = reconstruct(row)
    if not analysis_lock.acquire(blocking=False):
        raise ApiError(503, "Analysis service busy; retry later")
    started = datetime.now(timezone.utc)
    try:
        try:
            result, model_name = _extract(document, row.code, method)
            validation = validate_extraction(document, result, row.code)
        except (ApiError, ImportError, OSError, ValueError, RuntimeError):
            clinical.save_run(
                db,
                row.id,
                method,
                None,
                started,
                "failed",
                {"error": "Extraction unavailable or failed"},
                actor,
            )
            raise ApiError(
                503, "Extraction unavailable or failed; see run history"
            ) from None
        envelope = result if "extraction" in result else {"extraction": result}
        result = {
            **envelope,
            "validation": validation,
            "document_context": context_checks(row, envelope["extraction"]),
        }
        return clinical.save_run(
            db,
            row.id,
            method,
            model_name,
            started,
            "succeeded",
            result,
            actor,
            validation_event(validation, actor),
        )
    finally:
        analysis_lock.release()


def timeline(db: Session, patient_id: int, run_ids: list[int], actor: int) -> dict:
    patient = clinical.required(db, Patient, patient_id)
    rows = clinical.selected_runs(db, patient_id, run_ids)
    reports = []
    for row in rows:
        result = row.result or {}
        extraction = result.get("extraction")
        validation = result.get("validation", {})
        if (
            row.status != "succeeded"
            or not extraction
            or validation.get("status") not in {"pending", "review_required"}
        ):
            raise ApiError(409, "Each run needs a structurally valid extraction")
        if context_checks(row.document, extraction) != {
            "patient_id_match": True,
            "exam_date_match": True,
        }:
            raise ApiError(
                409, "Reconcile report patient and examination date before tracking"
            )
        reports.append(extraction)
    try:
        result = track_patient(
            TrackingInput.model_validate(
                {"patient_id": _patient_code(patient), "reports": reports}
            )
        )
    except ValueError:
        raise ApiError(
            422, "Selected reports do not form a valid patient timeline"
        ) from None
    clinical.audit(
        db, actor, "track_patient", "patient", patient.id, {"run_ids": sorted(run_ids)}
    )
    db.commit()
    return {**result, "patient_record_id": patient.id, "run_ids": sorted(run_ids)}
