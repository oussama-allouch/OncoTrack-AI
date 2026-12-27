import json

from fastapi import APIRouter, Path
from fastapi.responses import JSONResponse

from ..recist import AssessmentInput, assess_targets
from ..services.analysis import search_knowledge
from .auth import Authenticated, Db
from .errors import ApiError
from .schemas import KnowledgeQuery, ReviewRequest, ReviewedTimeline, TargetRequest
from ..services import reviews
from ..data import clinical


router = APIRouter(tags=["Analysis"])


@router.post("/knowledge/search")
def knowledge_search(data: KnowledgeQuery, principal: Authenticated):
    return {"citations": search_knowledge(data.query, data.limit)}


@router.post("/analysis/recist")
def recist(data: dict, db: Db, principal: Authenticated):
    # Validate the same JSON representation as the standalone CLI. Strict dates
    # and Decimal fields intentionally accept their JSON string representations.
    try:
        case = AssessmentInput.model_validate_json(json.dumps(data, allow_nan=False))
    except (ValueError, TypeError):
        raise ApiError(422, "Invalid RECIST assessment input") from None
    result = assess_targets(case)
    # The supplied case is an experimental calculation. It cannot certify or
    # mutate a persisted clinical review status.
    clinical.audit(
        db,
        principal.user.id,
        "calculate_recist",
        "experimental_assessment",
        principal.user.id,
        {"category": result["category"]},
    )
    db.commit()
    return JSONResponse(json.loads(json.dumps(result, default=str)))


@router.get("/patients/{patient_id}/analysis")
def workspace(
    db: Db, principal: Authenticated, patient_id: int = Path(ge=1, le=2147483647)
):
    return reviews.workspace(db, patient_id)


@router.get("/extractions/{run_id}/reviews")
def review_history(
    db: Db,
    principal: Authenticated,
    run_id: int = Path(ge=1, le=2147483647),
    revision: int | None = None,
):
    return reviews.detail(db, run_id, revision)


@router.post("/extractions/{run_id}/reviews", status_code=201)
def save_review(
    data: ReviewRequest,
    db: Db,
    principal: Authenticated,
    run_id: int = Path(ge=1, le=2147483647),
):
    return reviews.review_run(db, run_id, data, principal.user.id)


@router.post("/patients/{patient_id}/reviewed-timeline")
def reviewed_timeline(
    data: ReviewedTimeline,
    db: Db,
    principal: Authenticated,
    patient_id: int = Path(ge=1, le=2147483647),
):
    _, result = reviews.reviewed_timeline(db, patient_id, data.review_ids)
    clinical.audit(
        db,
        principal.user.id,
        "track_reviews",
        "patient",
        patient_id,
        {"review_ids": data.review_ids},
    )
    db.commit()
    return result


@router.post("/patients/{patient_id}/analysis/recist")
def reviewed_recist(
    data: TargetRequest,
    db: Db,
    principal: Authenticated,
    patient_id: int = Path(ge=1, le=2147483647),
):
    return reviews.assessment(db, patient_id, data, principal.user.id)
