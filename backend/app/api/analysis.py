import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..recist import AssessmentInput, assess_targets
from ..services.analysis import search_knowledge
from .auth import Authenticated, Db
from .errors import ApiError
from .schemas import KnowledgeQuery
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
