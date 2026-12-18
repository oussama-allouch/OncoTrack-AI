"""Strict input models for validating an existing extraction result."""

from typing import Annotated, Literal

from pydantic import Field

from .llm_schema import Axis, Millimeters, Organ, StrictModel


Text = Annotated[str, Field(min_length=1)]
LesionField = Literal[
    "mention",
    "reported_lesion_id",
    "organ",
    "location",
    "lesion_type",
    "presence",
    "current_size_mm",
    "previous_size_mm",
    "current_axis",
    "previous_axis",
]
ReportField = Literal["patient_id", "exam_date", "new_lesions"]
ReviewReason = Literal[
    "missing_measurement",
    "unclear_axis",
    "ambiguous_temporality",
    "ambiguous_association",
    "conflicting_evidence",
    "uncertain_presence",
    "ocr_uncertainty",
    "unknown_lesion_type",
]


class EvidenceSpan(StrictModel):
    page: Annotated[int, Field(ge=1)] | None
    start: Annotated[int, Field(ge=0)]
    end: Annotated[int, Field(ge=1)]
    text: Text


class ExtractedLesion(StrictModel):
    lesion_id: Text
    reported_lesion_id: Text | None
    organ: Organ
    location: Text | None
    lesion_type: Literal["target", "non_target", "unknown"]
    presence: Literal["present", "absent", "uncertain", "unknown"]
    current_size_mm: Millimeters | None
    previous_size_mm: Millimeters | None
    current_axis: Axis
    previous_axis: Axis
    source_evidence: dict[LesionField, EvidenceSpan]
    requires_review: bool
    review_reasons: list[ReviewReason]


class Extraction(StrictModel):
    schema_version: Literal["0.1.0"]
    document_id: Text
    patient_id: Text | None
    exam_date: Text | None
    lesions: list[ExtractedLesion]
    new_lesions: bool | None
    validation_status: Literal["pending"]
    source_evidence: dict[ReportField, EvidenceSpan]
