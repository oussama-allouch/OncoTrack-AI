from typing import Literal

from fastapi import APIRouter, Response, status
from psycopg import Error
from pydantic import BaseModel

from app.core.database import check_database

router = APIRouter(prefix="/health", tags=["Health"])


class Liveness(BaseModel):
    status: Literal["ok"]


class Readiness(BaseModel):
    status: Literal["ready", "unavailable"]
    database: Literal["ok", "unavailable"]


@router.get("", response_model=Liveness)
def liveness() -> Liveness:
    return Liveness(status="ok")


@router.get(
    "/ready",
    response_model=Readiness,
    responses={503: {"model": Readiness, "description": "PostgreSQL unavailable"}},
)
def readiness(response: Response) -> Readiness:
    try:
        check_database()
    except Error:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Readiness(status="unavailable", database="unavailable")

    return Readiness(status="ready", database="ok")
