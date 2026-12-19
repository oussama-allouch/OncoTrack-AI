"""Input for a target-lesion assessment using reviewed observations."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field

from ..extraction.llm_schema import Axis, Organ, StrictModel
from ..extraction.validation_schema import EvidenceSpan, LesionField, Text


# Match the precision of the existing measurement column in PostgreSQL.
Size = Annotated[Decimal, Field(max_digits=12, decimal_places=4)]


class SelectedLesion(StrictModel):
    lesion_id: Text
    patient_id: Text
    organ: Organ
    selected_role: Literal["target", "non_target", "unknown"]
    selected_by: Text | None


class Observation(StrictModel):
    lesion_id: Text
    document_id: Text
    review_status: Literal["pending", "validated", "rejected"]
    presence: Literal["present", "absent", "uncertain", "unknown"]
    current_size_mm: Size | None
    current_axis: Axis
    source_evidence: dict[LesionField, EvidenceSpan]


class Examination(StrictModel):
    examination_id: Text
    patient_id: Text
    exam_date: date
    modality: Text
    slice_thickness_mm: Size | None
    comparable: bool
    new_lesions: bool | None = None
    observations: list[Observation]


class AssessmentInput(StrictModel):
    schema_version: Literal["0.1.0"] = "0.1.0"
    patient_id: Text
    baseline_examination_id: Text
    current_examination_id: Text
    targets: list[SelectedLesion]
    examinations: list[Examination]
