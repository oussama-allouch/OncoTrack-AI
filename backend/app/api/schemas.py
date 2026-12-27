from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..extraction.llm_schema import StrictModel
from ..extraction.validation_schema import Extraction


Code = Annotated[str, Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")]
Context = Annotated[
    str,
    Field(min_length=1, max_length=80, pattern=r"^[^\x00-\x20\x7f][^\x00-\x1f\x7f]*$"),
]
Method = Literal["regex", "ner", "llm", "llm_rag"]
RecordId = Annotated[int, Field(ge=1, le=2_147_483_647)]


class PatientCreate(StrictModel):
    code: Code
    cancer_context: Context | None = None


class PatientUpdate(StrictModel):
    cancer_context: Context | None


class ExamCreate(StrictModel):
    code: Code
    exam_date: str
    modality: Annotated[
        str, Field(min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    ] = "CT"
    slice_thickness_mm: (
        Annotated[Decimal, Field(strict=False, gt=0, max_digits=6, decimal_places=2)]
        | None
    ) = None
    is_baseline: bool = False

    @field_validator("exam_date")
    @classmethod
    def check_date(cls, value: str) -> str:
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError("Expected an ISO examination date")
        return value


class ExtractionRequest(StrictModel):
    method: Method = "regex"


class TimelineRequest(StrictModel):
    run_ids: Annotated[list[RecordId], Field(min_length=1, max_length=100)]

    @field_validator("run_ids")
    @classmethod
    def distinct_runs(cls, ids: list[int]) -> list[int]:
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate extraction run")
        return ids


class ReviewRequest(StrictModel):
    previous_id: RecordId | None
    status: Literal["draft", "validated", "rejected"]
    reason: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"\S")]
    extraction: Extraction


class ReviewedTimeline(StrictModel):
    review_ids: Annotated[list[RecordId], Field(min_length=1, max_length=100)]


class TargetRequest(ReviewedTimeline):
    targets: Annotated[dict[Code, list[Code | None]], Field(min_length=1, max_length=5)]
    confirmed: Literal[True]


class KnowledgeQuery(StrictModel):
    query: Annotated[str, Field(min_length=1, max_length=2000, pattern=r"\S")]
    limit: Annotated[int, Field(ge=1, le=10)] = 3


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class PatientView(View):
    code: str
    cancer_context: str | None
    is_synthetic: bool


class ExamView(View):
    code: str
    patient_id: int
    exam_date: date
    modality: str
    slice_thickness_mm: Decimal | None
    is_baseline: bool


class DocumentView(View):
    code: str
    examination_id: int
    filename: str
    format: str
    size_bytes: int
    sha256: str
    processing_status: str


class RunView(View):
    document_id: int
    method: Method
    status: str
    model_name: str | None
    started_at: datetime | None
    finished_at: datetime | None


class RunDetail(RunView):
    result: dict | None
