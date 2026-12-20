"""A single patient's dated, pending extraction results."""

from datetime import date
from typing import Self

from pydantic import Field, model_validator

from ..extraction.validation_schema import Extraction, StrictModel, Text


class TrackingInput(StrictModel):
    patient_id: Text
    reports: list[Extraction] = Field(min_length=1)

    @model_validator(mode="after")
    def check_timeline(self) -> Self:
        dates = set()
        documents = set()
        for report in self.reports:
            if report.patient_id != self.patient_id:
                raise ValueError("Each report must identify the requested patient")
            try:
                exam_date = date.fromisoformat(report.exam_date or "")
            except ValueError as error:
                raise ValueError("Each report needs an ISO examination date") from error
            if exam_date.isoformat() != report.exam_date:
                raise ValueError("Each report needs an ISO examination date")
            if exam_date in dates:
                raise ValueError(
                    "Multiple reports on one date require prior reconciliation"
                )
            if report.document_id in documents:
                raise ValueError("Duplicate document identifier")
            lesion_ids = {lesion.lesion_id for lesion in report.lesions}
            if len(lesion_ids) != len(report.lesions):
                raise ValueError("Duplicate report-local lesion identifier")
            dates.add(exam_date)
            documents.add(report.document_id)
        return self
