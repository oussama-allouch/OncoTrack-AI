"""Strict models for the LLM draft, before application provenance is added."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


Text = Annotated[str, Field(min_length=1, max_length=12_000)]
Millimeters = Annotated[float, Field(ge=0)]
Axis = Literal["long", "short", "unknown"]
Organ = Literal[
    "lung", "breast", "liver", "colon", "rectum", "lymph_node", "other", "unknown"
]


class StrictModel(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", allow_inf_nan=False, hide_input_in_errors=True
    )


class Quote(StrictModel):
    page: Annotated[int, Field(ge=1)] | None
    text: Text


class ReportEvidence(StrictModel):
    patient_id: Quote | None = None
    exam_date: Quote | None = None
    new_lesions: Quote | None = None


class LesionEvidence(StrictModel):
    mention: Quote
    reported_lesion_id: Quote | None = None
    organ: Quote | None = None
    location: Quote | None = None
    lesion_type: Quote | None = None
    presence: Quote | None = None
    current_size_mm: Quote | None = None
    previous_size_mm: Quote | None = None
    current_axis: Quote | None = None
    previous_axis: Quote | None = None


class LesionDraft(StrictModel):
    reported_lesion_id: Text | None = None
    organ: Organ = "unknown"
    location: Text | None = None
    lesion_type: Literal["target", "non_target", "unknown"] = "unknown"
    presence: Literal["present", "absent", "uncertain", "unknown"] = "unknown"
    current_size_mm: Millimeters | None = None
    previous_size_mm: Millimeters | None = None
    current_axis: Axis = "unknown"
    previous_axis: Axis = "unknown"
    source_evidence: LesionEvidence

    @model_validator(mode="after")
    def check_measurement_consistency(self) -> Self:
        if (self.current_size_mm is None and self.current_axis != "unknown") or (
            self.previous_size_mm is None and self.previous_axis != "unknown"
        ):
            raise ValueError("A known axis requires a measurement")
        if self.presence == "uncertain" and self.current_size_mm is not None:
            raise ValueError("Uncertain presence requires an unknown current size")
        if self.presence == "absent" and self.current_size_mm not in (None, 0):
            raise ValueError("An absent lesion cannot have a nonzero current size")
        return self


class ReportDraft(StrictModel):
    patient_id: Text | None = None
    exam_date: date | None = None
    new_lesions: bool | None = None
    lesions: list[LesionDraft]
    source_evidence: ReportEvidence
