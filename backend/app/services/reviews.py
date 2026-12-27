"""Human extraction review and patient-bound input for the existing research engines."""

import json

from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..api.schemas import DocumentView, ExamView, ReviewRequest, RunView, TargetRequest
from ..data import clinical, reviews
from ..extraction.validation import validate_extraction
from ..longitudinal import TrackingInput, track_patient
from ..models import ExtractionReview, ExtractionRun, Patient
from ..recist import AssessmentInput, assess_targets
from .analysis import context_checks
from .documents import reconstruct


def summary(row: ExtractionReview | None):
    if row is None:
        return None
    return {
        "id": row.id,
        "run_id": row.run_id,
        "reviewer_id": row.reviewer_id,
        "created_at": row.created_at,
        "status": row.status,
    }


def workspace(db: Session, patient_id: int):
    patient = clinical.required(db, Patient, patient_id)
    exams, documents = {}, {}
    for exam, document, run, review in reviews.workspace(db, patient_id):
        if exam.id not in exams:
            exams[exam.id] = {
                **ExamView.model_validate(exam).model_dump(mode="json"),
                "documents": [],
            }
        if document is None:
            continue
        if document.id not in documents:
            documents[document.id] = {
                **DocumentView.model_validate(document).model_dump(mode="json"),
                "runs": [],
            }
            exams[exam.id]["documents"].append(documents[document.id])
        if run:
            documents[document.id]["runs"].append(
                {
                    **RunView.model_validate(run).model_dump(mode="json"),
                    "review": summary(review),
                }
            )
    return {
        "patient_id": patient.id,
        "code": patient.code,
        "examinations": list(exams.values()),
    }


def detail(db: Session, run_id: int, revision: int | None):
    run = clinical.required(db, ExtractionRun, run_id)
    history = reviews.history(db, run.id)
    selected = history[0] if history else None
    if revision is not None:
        selected = next((item for item in history if item.id == revision), None)
        if selected is None:
            raise ApiError(404, "Unknown review revision")
    return {
        "history": [summary(item) for item in history],
        "review": {
            **summary(selected),
            "reason": selected.reason,
            "result": selected.result,
        }
        if selected
        else None,
    }


def review_run(db: Session, run_id: int, data: ReviewRequest, actor: int):
    run = reviews.lock_run(db, run_id, data.previous_id)
    original = run.result or {}
    if run.status != "succeeded" or not original.get("extraction"):
        raise ApiError(409, "Only completed extractions can be reviewed")
    document = reconstruct(run.document)
    if original["validation"]["document_sha256"] != document.sha256:
        raise ApiError(409, "The source document changed")
    report = data.extraction.model_dump(mode="json")
    if len({item["lesion_id"] for item in report["lesions"]}) != len(report["lesions"]):
        raise ApiError(422, "Duplicate lesion identifier")
    if any(not item["lesion_id"].strip() for item in report["lesions"]):
        raise ApiError(422, "Missing lesion identifier")
    if report["document_id"] != run.document.code:
        raise ApiError(422, "Wrong extraction document")
    # Original machine review flags are immutable, even in human snapshots.
    originals = {item["lesion_id"]: item for item in original["extraction"]["lesions"]}
    for lesion in report["lesions"]:
        prior = originals.get(lesion["lesion_id"], {})
        lesion["requires_review"] = prior.get("requires_review", False)
        lesion["review_reasons"] = prior.get("review_reasons", [])
    # Never trust client-supplied validation flags or source offsets.
    validation = validate_extraction(document, report, run.document.code)
    if (
        validation["normalized_text_sha256"]
        != original["validation"]["normalized_text_sha256"]
    ):
        raise ApiError(409, "The normalized document changed")
    context = context_checks(run.document, report)
    if data.status == "validated" and (
        validation["status"] not in {"pending", "review_required"}
        or not all(value is True for value in context.values())
    ):
        raise ApiError(422, "Resolve validation and document identity errors first")
    validation["human_review_status"] = data.status
    saved = reviews.save(
        db,
        ExtractionReview(
            run_id=run.id,
            reviewer_id=actor,
            status=data.status,
            reason=data.reason.strip(),
            result={
                "extraction": report,
                "validation": validation,
                "document_context": context,
            },
        ),
    )
    return summary(saved)


def reviewed_timeline(db: Session, patient_id: int, ids: list[int]):
    rows = reviews.selected(db, patient_id, ids)
    reports = [row.result["extraction"] for row in rows]
    for row, report in zip(rows, reports, strict=True):
        if not all(
            value is True for value in context_checks(row.run.document, report).values()
        ):
            raise ApiError(409, "Patient or date does not match")
    try:
        case = TrackingInput.model_validate(
            {"patient_id": reports[0]["patient_id"], "reports": reports}
        )
    except ValueError:
        raise ApiError(
            422, "Select one reviewed extraction per examination date"
        ) from None
    return rows, track_patient(case)


def reviewed_assessment(
    db: Session, patient_id: int, request: TargetRequest, actor: int
):
    rows, timeline = reviewed_timeline(db, patient_id, request.review_ids)
    if [row.id for row in rows] != request.review_ids:
        raise ApiError(422, "Supply targets in chronological order")
    exams = [row.run.document.examination for row in rows]
    if len(exams) < 2 or not exams[0].is_baseline:
        raise ApiError(422, "Select the baseline and a subsequent examination")
    # Omitting an intermediate visit could silently change the nadir.
    expected = {
        exam.id
        for exam in exams[0].patient.examinations
        if exams[0].exam_date <= exam.exam_date <= exams[-1].exam_date
    }
    if expected != {exam.id for exam in exams}:
        raise ApiError(409, "Complete the examination history")
    patient = timeline["patient_id"]
    targets, visits = [], []
    for i, (row, exam) in enumerate(zip(rows, exams, strict=True)):
        report = row.result["extraction"]
        lesions = {item["lesion_id"]: item for item in report["lesions"]}
        observations = []
        used = set()
        for target_id, links in request.targets.items():
            if len(links) != len(rows) or links[0] != target_id:
                raise ApiError(422, "Incomplete target mapping")
            link = links[i]
            if link is None:
                continue  # The deterministic engine records a missing observation.
            lesion = lesions.get(link)
            if not lesion or link in used:
                raise ApiError(422, "Unknown or duplicate observation")
            used.add(link)
            if i == 0 and lesion["lesion_type"] == "non_target":
                raise ApiError(
                    422, "Reconcile an explicit non-target classification first"
                )
            if i == 0:
                targets.append(
                    {
                        "lesion_id": target_id,
                        "patient_id": patient,
                        "organ": lesion["organ"],
                        "selected_role": "target",
                        "selected_by": str(actor),
                    }
                )
            elif lesion["organ"] != next(
                t["organ"] for t in targets if t["lesion_id"] == target_id
            ):
                raise ApiError(422, "Reconcile the organ before associating lesions")
            observations.append(
                {
                    "lesion_id": target_id,
                    "document_id": report["document_id"],
                    "review_status": "validated",
                    **{
                        key: lesion[key]
                        for key in (
                            "presence",
                            "current_size_mm",
                            "current_axis",
                            "source_evidence",
                        )
                    },
                }
            )
        visits.append(
            {
                "examination_id": exam.code,
                "patient_id": patient,
                "exam_date": exam.exam_date.isoformat(),
                "modality": exam.modality,
                "slice_thickness_mm": str(exam.slice_thickness_mm)
                if exam.slice_thickness_mm is not None
                else None,
                "comparable": request.confirmed,
                "new_lesions": report["new_lesions"],
                "observations": observations,
            }
        )
    try:
        case = AssessmentInput.model_validate_json(
            json.dumps(
                {
                    "patient_id": patient,
                    "baseline_examination_id": exams[0].code,
                    "current_examination_id": exams[-1].code,
                    "targets": targets,
                    "examinations": visits,
                },
                allow_nan=False,
            )
        )
    except (ValueError, TypeError):
        raise ApiError(422, "Invalid measurements or acquisition metadata") from None
    return rows, assess_targets(case)


def assessment(db: Session, patient_id: int, request: TargetRequest, actor: int):
    rows, result = reviewed_assessment(db, patient_id, request, actor)
    clinical.audit(
        db,
        actor,
        "calculate_reviewed_recist",
        "patient",
        patient_id,
        {
            "review_ids": [row.id for row in rows],
            "category": result["category"],
            "targets": request.targets,
        },
    )
    db.commit()
    return result
