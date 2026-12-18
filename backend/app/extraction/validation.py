"""Deterministic review of extraction claims against the normalized source."""

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from decimal import Decimal
from hashlib import sha256

from pydantic import ValidationError

from ..document_processing import ProcessedDocument
from ..knowledge.corpus import load_chunks
from . import patterns as rx
from .llm import verify_size
from .llm_client import LlmExtractionError
from .regex import (
    choose_measurement,
    clauses,
    extract_measurements,
    findings,
    parse_date,
)
from .validation_schema import EvidenceSpan, Extraction, ExtractedLesion


VERSION = "0.1.0"
DATE_TOKEN = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b")


def digest(value) -> str:
    canonical = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    )
    return sha256(canonical.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Issue:
    code: str
    path: str
    severity: str
    message: str


def overlaps(first: dict, second: EvidenceSpan) -> bool:
    return first["page"] == second.page and max(first["start"], second.start) < min(
        first["end"], second.end
    )


def contains_token(text: str, value: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(value)}(?!\w)", text, re.I))


class Validator:
    def __init__(self, document: ProcessedDocument):
        self.pages = {page.page: page for page in document.pages}
        self.issues: list[Issue] = []

    def add(
        self, code: str, path: str, message: str, *, severity: str = "error"
    ) -> None:
        self.issues.append(Issue(code, path, severity, message))

    def evidence(
        self, span: EvidenceSpan, path: str, mention: EvidenceSpan | None = None
    ) -> bool:
        page = self.pages.get(span.page)
        if page is None or not 0 <= span.start < span.end <= len(page.text):
            self.add(
                "invalid_evidence_span",
                path,
                "The page or offsets are outside the normalized document.",
            )
            return False
        if page.text[span.start : span.end] != span.text or not span.text.strip():
            self.add(
                "evidence_text_mismatch",
                path,
                "The quoted text differs from the normalized source.",
            )
            return False
        if mention is not None and (
            span.page != mention.page
            or not mention.start <= span.start < span.end <= mention.end
        ):
            self.add(
                "evidence_outside_mention",
                path,
                "The field evidence lies outside its lesion mention.",
            )
            return False
        return True

    def fields(
        self,
        record,
        path: str,
        fields: tuple[str, ...],
        mention: EvidenceSpan | None = None,
    ) -> dict[str, EvidenceSpan]:
        verified = {}
        for field in fields:
            span = record.source_evidence.get(field)
            field_path = f"{path}{field}"
            value = getattr(record, field)
            if span is None:
                unknown = (
                    field
                    in (
                        "organ",
                        "lesion_type",
                        "presence",
                        "current_axis",
                        "previous_axis",
                    )
                    and value == "unknown"
                )
                if value is not None and not unknown:
                    self.add(
                        "missing_evidence",
                        field_path,
                        "The reported value has no source evidence.",
                    )
            elif self.evidence(span, f"{path}source_evidence.{field}", mention):
                verified[field] = span
        return verified

    def metadata(self, report: Extraction) -> None:
        evidence = self.fields(report, "", ("patient_id", "exam_date", "new_lesions"))
        for field in ("patient_id", "exam_date"):
            if getattr(report, field) is None:
                self.add(
                    "missing_information",
                    field,
                    "The report identity or examination date is unknown.",
                    severity="review",
                )
        if report.patient_id is not None and "patient_id" in evidence:
            if not contains_token(evidence["patient_id"].text, report.patient_id):
                self.add(
                    "patient_id_mismatch",
                    "patient_id",
                    "The identifier does not occur in its evidence.",
                )
        if report.exam_date is not None:
            if parse_date(report.exam_date) != report.exam_date:
                self.add(
                    "invalid_exam_date",
                    "exam_date",
                    "Expected a valid ISO calendar date.",
                )
            elif "exam_date" in evidence and report.exam_date not in {
                parse_date(match[0])
                for match in DATE_TOKEN.finditer(evidence["exam_date"].text)
            }:
                self.add(
                    "date_mismatch",
                    "exam_date",
                    "The date does not match its evidence.",
                )

        identifiers = {
            match["value"].upper()
            for page in self.pages.values()
            for match in rx.PATIENT.finditer(page.text)
        }
        if len(identifiers) > 1:
            self.add(
                "conflicting_patient_ids",
                "patient_id",
                "The document contains multiple labeled patient identifiers.",
            )
        elif (
            identifiers
            and report.patient_id is not None
            and report.patient_id.upper() not in identifiers
        ):
            self.add(
                "patient_id_mismatch",
                "patient_id",
                "The identifier conflicts with the labeled identifier in the report.",
            )
        dates = {
            parse_date(match["value"])
            for page in self.pages.values()
            for match in rx.EXAM_DATE.finditer(page.text)
        } - {None}
        if len(dates) > 1:
            self.add(
                "ambiguous_exam_date",
                "exam_date",
                "Multiple labeled examination dates need disambiguation.",
                severity="review",
            )
        elif dates and report.exam_date is not None and report.exam_date not in dates:
            self.add(
                "date_mismatch",
                "exam_date",
                "The date conflicts with the labeled examination date.",
                severity="review",
            )
        new_assertions = set()
        for page in self.pages.values():
            for clause in clauses(page.text, 0):
                text = clause.text
                if rx.HEADER.match(text) or not rx.NEW.search(text):
                    continue
                cues = list(rx.TEMPORAL.finditer(text))
                if cues and cues[-1].lastgroup == "previous":
                    continue
                if not rx.UNCERTAIN.search(text):
                    new_assertions.add(not bool(rx.NEGATED.search(text)))
        if len(new_assertions) > 1:
            self.add(
                "conflicting_new_lesions",
                "new_lesions",
                "The report contains conflicting new-lesion indications.",
                severity="review",
            )
        if report.new_lesions is not None and "new_lesions" in evidence:
            text = evidence["new_lesions"].text
            if rx.NEW.search(text) and not rx.UNCERTAIN.search(text):
                if report.new_lesions != (not bool(rx.NEGATED.search(text))):
                    self.add(
                        "new_lesion_conflict",
                        "new_lesions",
                        "The new-lesion indication conflicts with its evidence.",
                    )
            else:
                self.add(
                    "unclear_new_lesions",
                    "new_lesions",
                    "The cited wording does not establish an unequivocal new-lesion indication.",
                    severity="review",
                )

    def measurement(
        self,
        lesion: ExtractedLesion,
        role: str,
        path: str,
        evidence: dict,
        candidates: list,
    ) -> None:
        size_field, axis_field = f"{role}_size_mm", f"{role}_axis"
        size, axis = getattr(lesion, size_field), getattr(lesion, axis_field)
        size_path, axis_path = f"{path}{size_field}", f"{path}{axis_field}"
        if size is None:
            if axis != "unknown":
                self.add(
                    "axis_without_measurement",
                    axis_path,
                    "A known axis requires a measurement.",
                )
            if role == "current" and lesion.presence == "present":
                self.add(
                    "missing_measurement",
                    size_path,
                    "A visible lesion has no current measurement.",
                    severity="review",
                )
            return
        if axis == "unknown":
            self.add(
                "unclear_axis",
                axis_path,
                "The measurement axis requires review.",
                severity="review",
            )
        elif (
            lesion.lesion_type == "target"
            and lesion.organ != "unknown"
            and axis != ("short" if lesion.organ == "lymph_node" else "long")
        ):
            self.add(
                "target_axis_review",
                axis_path,
                "Review the selected axis before using this target measurement.",
                severity="review",
            )
        if role == "current" and (
            (lesion.presence == "absent" and size != 0)
            or lesion.presence == "uncertain"
        ):
            self.add(
                "presence_measurement_conflict",
                size_path,
                "The current measurement contradicts the reported presence.",
            )
        span = evidence.get(size_field)
        if span is None:
            return
        if not rx.MEASUREMENT.search(span.text):
            self.add(
                "unsupported_unit",
                size_path,
                "The measurement evidence needs an explicit supported length unit (mm or cm).",
            )
            return
        try:
            verify_size(size, span.text, size_field)
        except LlmExtractionError:
            self.add(
                "measurement_mismatch",
                size_path,
                "The numeric value in millimeters differs from the cited measurement.",
            )
            return

        nearby = [item for item in candidates if overlaps(item.evidence, span)]
        same_value = [item for item in nearby if item.millimeters == Decimal(str(size))]
        matching = [item for item in same_value if item.role == role]
        if (
            same_value
            and not matching
            and any(rx.TEMPORAL.search(item.evidence["text"]) for item in same_value)
        ):
            self.add(
                "temporal_conflict",
                size_path,
                "The cited measurement has a conflicting explicit temporal role.",
            )
        elif not matching:
            self.add(
                "unclear_measurement_context",
                size_path,
                "The measurement context or selected dimension could not be confirmed.",
                severity="review",
            )
        else:
            options = [item for item in candidates if item.role == role]
            chosen = choose_measurement(options, lesion.organ)
            if chosen is None:
                self.add(
                    "ambiguous_measurement",
                    size_path,
                    "Multiple measurements compete for the same temporal role.",
                    severity="review",
                )
            elif chosen.millimeters != Decimal(str(size)):
                self.add(
                    "selected_dimension_conflict",
                    size_path,
                    "The extracted value differs from the selected explicit dimension.",
                )
            known_axes = {item.axis for item in matching if item.axis != "unknown"}
            if axis != "unknown" and known_axes and axis not in known_axes:
                self.add(
                    "axis_conflict",
                    axis_path,
                    "The axis contradicts the measurement context.",
                )

        if axis != "unknown" and axis_field in evidence:
            axis_text = evidence[axis_field].text
            explicit = {
                "short"
                if match["axis"].lower().startswith(("petit", "court"))
                else "long"
                for match in re.finditer(rx.AXIS, axis_text, re.I)
            }
            if explicit and axis not in explicit:
                self.add(
                    "axis_evidence_conflict",
                    axis_path,
                    "The axis contradicts its own source excerpt.",
                )
            elif not explicit and not (
                matching and any(item.axis == axis for item in matching)
            ):
                self.add(
                    "unconfirmed_axis",
                    axis_path,
                    "The cited field does not establish the asserted axis.",
                    severity="review",
                )

    def lesion(self, lesion: ExtractedLesion, index: int) -> None:
        path = f"lesions[{index}]."
        mention = lesion.source_evidence.get("mention")
        page = None
        if mention is None:
            self.add(
                "missing_mention",
                f"{path}source_evidence.mention",
                "The lesion requires a source mention.",
            )
        elif self.evidence(mention, f"{path}source_evidence.mention"):
            page = self.pages[mention.page]
        fields = (
            "reported_lesion_id",
            "organ",
            "location",
            "lesion_type",
            "presence",
            "current_size_mm",
            "previous_size_mm",
            "current_axis",
            "previous_axis",
        )
        evidence = self.fields(lesion, path, fields, mention)
        for field in ("organ", "lesion_type", "presence"):
            if getattr(lesion, field) == "unknown":
                self.add(
                    "missing_information",
                    f"{path}{field}",
                    "The observation has an unknown field.",
                    severity="review",
                )
        if lesion.presence == "uncertain":
            self.add(
                "uncertain_presence",
                f"{path}presence",
                "The lesion presence is uncertain.",
                severity="review",
            )
        if page is not None and page.source == "ocr":
            self.add(
                "ocr_uncertainty",
                f"{path}source_evidence.mention",
                "Evidence comes from OCR and requires review.",
                severity="review",
            )
        if lesion.review_reasons:
            self.add(
                "extractor_review",
                path.rstrip("."),
                "The extraction method reported review reasons.",
                severity="review",
            )
        if lesion.requires_review != bool(lesion.review_reasons) or len(
            set(lesion.review_reasons)
        ) != len(lesion.review_reasons):
            self.add(
                "inconsistent_review_flags",
                path.rstrip("."),
                "The original review flag and reasons are inconsistent.",
            )

        if (
            lesion.reported_lesion_id is not None
            and "reported_lesion_id" in evidence
            and not contains_token(
                evidence["reported_lesion_id"].text, lesion.reported_lesion_id
            )
        ):
            self.add(
                "reported_id_mismatch",
                f"{path}reported_lesion_id",
                "The reported lesion identifier does not occur in the evidence.",
            )
        if lesion.organ != "unknown" and "organ" in evidence:
            organs = {
                match.lastgroup for match in rx.ORGAN.finditer(evidence["organ"].text)
            }
            if organs and lesion.organ not in organs:
                self.add(
                    "organ_conflict",
                    f"{path}organ",
                    "The organ conflicts with the quoted anatomical wording.",
                )
        if (
            lesion.location is not None
            and "location" in evidence
            and lesion.location.casefold() not in evidence["location"].text.casefold()
        ):
            self.add(
                "location_review",
                f"{path}location",
                "The location differs from the wording of its excerpt.",
                severity="review",
            )
        if lesion.lesion_type != "unknown" and "lesion_type" in evidence:
            labels = {
                "non_target" if match[0].lower().startswith("non") else "target"
                for match in re.finditer(
                    rf"\b(?:{rx.ROLE_LABEL})\b", evidence["lesion_type"].text, re.I
                )
            }
            if labels and lesion.lesion_type not in labels:
                self.add(
                    "lesion_type_conflict",
                    f"{path}lesion_type",
                    "The extracted designation conflicts with the cited designation.",
                )
            elif not labels:
                self.add(
                    "unconfirmed_lesion_type",
                    f"{path}lesion_type",
                    "Review the designation in its context.",
                    severity="review",
                )

        candidates = []
        if page is not None:
            parts = clauses(mention.text, mention.start)
            candidates = [
                item
                for clause in parts
                for item in extract_measurements(page, clause, lesion.organ)
            ]
            groups = findings(parts)
            if len(groups) > 1 or any(
                len(list(rx.LESION.finditer(part.text))) > 1 for part in parts
            ):
                self.add(
                    "ambiguous_association",
                    path.rstrip("."),
                    "The cited passage may describe multiple lesions.",
                    severity="review",
                )
            if len(groups) > 1:
                scopes = [(group[0].start, group[-1].end) for group in groups]
                anchors = {
                    index
                    for index, (start, end) in enumerate(scopes)
                    for field in ("organ", "location", "reported_lesion_id")
                    if field in evidence
                    and start <= evidence[field].start < evidence[field].end <= end
                }
                if len(anchors) == 1:
                    for index, (start, end) in enumerate(scopes):
                        if index in anchors:
                            continue
                        for field in ("current_size_mm", "previous_size_mm"):
                            span = evidence.get(field)
                            if span and start <= span.start < span.end <= end:
                                self.add(
                                    "measurement_wrong_lesion",
                                    f"{path}{field}",
                                    "The measurement belongs to a different finding in the cited passage.",
                                )
            if len(parts) == 1 and (anchor := rx.LESION.search(parts[0].text)):
                prefix = parts[0].text[: anchor.start()]
                negation = rx.NEGATED.search(prefix)
                if (
                    negation
                    and prefix[negation.end() :].strip().casefold()
                    in ("", "nouvelle", "nouvelles", "nouveau", "nouveaux")
                    and not rx.ABSENT.search(parts[0].text)
                ):
                    self.add(
                        "negated_mention",
                        f"{path}presence",
                        "A generic negation does not establish an individual lesion.",
                    )
            if lesion.presence == "present" and rx.ABSENT.search(mention.text):
                self.add(
                    "presence_conflict",
                    f"{path}presence",
                    "The mention describes disappearance.",
                    severity="review",
                )
        for role in ("current", "previous"):
            self.measurement(lesion, role, path, evidence, candidates)

    def report(self, report: Extraction, expected_document_id: str) -> None:
        if report.document_id != expected_document_id:
            self.add(
                "document_id_mismatch",
                "document_id",
                "The extraction identifies a different document.",
            )
        if not any(page.text.strip() for page in self.pages.values()):
            self.add(
                "empty_source",
                "document_id",
                "The source has no normalized report text.",
            )
        self.metadata(report)
        ids = Counter(lesion.lesion_id for lesion in report.lesions)
        reported_ids = Counter(
            lesion.reported_lesion_id
            for lesion in report.lesions
            if lesion.reported_lesion_id
        )
        locations = Counter(
            (lesion.organ, lesion.location)
            for lesion in report.lesions
            if lesion.location
        )
        used_measurements = {}
        for index, lesion in enumerate(report.lesions):
            self.lesion(lesion, index)
            path = f"lesions[{index}]"
            if ids[lesion.lesion_id] > 1:
                self.add(
                    "duplicate_lesion_id",
                    f"{path}.lesion_id",
                    "Technical lesion identifiers must be unique within a report.",
                )
            if reported_ids[lesion.reported_lesion_id] > 1 or (
                not lesion.reported_lesion_id
                and locations[(lesion.organ, lesion.location)] > 1
            ):
                self.add(
                    "ambiguous_association",
                    path,
                    "The lesion identifier or location is shared by multiple observations.",
                    severity="review",
                )
            for field in ("current_size_mm", "previous_size_mm"):
                span = lesion.source_evidence.get(field)
                if span is not None and getattr(lesion, field) is not None:
                    key = (span.page, span.start, span.end)
                    if key in used_measurements and used_measurements[key] != index:
                        self.add(
                            "shared_measurement_evidence",
                            f"{path}.{field}",
                            "Multiple observations assign the same source span to their measurements.",
                        )
                    used_measurements[key] = index

    def knowledge(self, citations: list) -> None:
        chunks = {chunk.chunk_id: asdict(chunk) for chunk in load_chunks()}
        seen = set()
        for index, citation in enumerate(citations):
            path = f"knowledge_citations[{index}]"
            if not isinstance(citation, dict) or not isinstance(
                citation.get("chunk_id"), str
            ):
                self.add(
                    "invalid_knowledge_citation",
                    path,
                    "The reference has no valid passage identity.",
                )
                continue
            key = citation["chunk_id"]
            metadata = {
                name: value for name, value in citation.items() if name != "similarity"
            }
            score = citation.get("similarity")
            if (
                key in seen
                or metadata != chunks.get(key)
                or type(score) not in (int, float)
                or not -1 <= score <= 1
            ):
                self.add(
                    "invalid_knowledge_citation",
                    path,
                    "The reference does not match a unique passage of the curated corpus.",
                )
            seen.add(key)


def validate_extraction(
    document: ProcessedDocument, result, expected_document_id: str
) -> dict:
    checker = Validator(document)
    candidate = result
    is_rag = isinstance(result, dict) and "extraction" in result
    if is_rag:
        candidate = result["extraction"]
        if set(result) != {"extraction", "knowledge_citations"} or not isinstance(
            result.get("knowledge_citations"), list
        ):
            checker.add(
                "invalid_envelope",
                "",
                "Expected an extraction and its retrieved references.",
            )
        else:
            checker.knowledge(result["knowledge_citations"])
    report = None
    try:
        report = Extraction.model_validate(candidate)
    except ValidationError as error:
        for detail in error.errors(
            include_url=False, include_context=False, include_input=False
        ):
            path = ".".join(str(item) for item in detail["loc"])
            checker.add(
                "schema_error", path, f"Invalid extraction field ({detail['type']})."
            )
    if report is not None:
        checker.report(report, expected_document_id)

    issues = checker.issues
    status = (
        "invalid"
        if any(issue.severity == "error" for issue in issues)
        else "review_required"
        if issues
        else "pending"
    )
    lesion_reviews = []
    if report is not None:
        for index, lesion in enumerate(report.lesions):
            prefix = f"lesions[{index}]"
            codes = sorted(
                {
                    issue.code
                    for issue in issues
                    if issue.path == prefix or issue.path.startswith(prefix + ".")
                }
            )
            lesion_reviews.append(
                {
                    "lesion_id": lesion.lesion_id,
                    "requires_review": bool(codes),
                    "issue_codes": codes,
                }
            )
    return {
        "validator_version": VERSION,
        "status": status,
        "human_review_status": "pending",
        "structure_valid": report is not None,
        "document_sha256": document.sha256,
        "normalized_text_sha256": digest(
            [
                {"page": page.page, "source": page.source, "text": page.text}
                for page in document.pages
            ]
        ),
        "extraction_sha256": digest(result),
        "issues": [asdict(issue) for issue in issues],
        "lesion_reviews": lesion_reviews,
    }
