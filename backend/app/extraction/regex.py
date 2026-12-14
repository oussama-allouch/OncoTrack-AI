from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from ..document_processing import ProcessedDocument, ProcessedPage
from . import patterns as rx


@dataclass(frozen=True)
class Clause:
    start: int
    text: str

    @property
    def end(self) -> int:
        return self.start + len(self.text)

    def evidence(
        self, page: ProcessedPage, span: tuple[int, int] | None = None
    ) -> dict:
        start, end = span or (0, len(self.text))
        return page.evidence(self.start + start, self.start + end)


@dataclass(frozen=True)
class Measurement:
    millimeters: Decimal
    role: str
    axis: str
    evidence: dict
    axis_evidence: dict | None


def clauses(paragraph: str, offset: int) -> list[Clause]:
    result = []
    start = 0
    ends = [match.start() for match in rx.SEPARATOR.finditer(paragraph)]
    for end in [*ends, len(paragraph)]:
        part = paragraph[start:end]
        if text := part.strip():
            result.append(Clause(offset + start + len(part) - len(part.lstrip()), text))
        start = end + 1
    return result


def findings(paragraph: list[Clause]) -> list[list[Clause]]:
    groups: list[list[Clause]] = []
    current: list[Clause] = []
    for clause in paragraph:
        text = clause.text
        lesion = rx.LESION.search(text)
        if lesion and not rx.HEADER.match(text):
            generic_negation = rx.NEGATED.search(
                text[: lesion.start()]
            ) and not rx.ABSENT.search(text)
            generic_summary = rx.NEW.search(text) and not (
                rx.ORGAN.search(text)
                or rx.LOCATION.search(text)
                or rx.MEASUREMENT.search(text)
            )
            if generic_negation or generic_summary:
                current = []
            elif current and rx.CONTINUATION.match(text):
                current.append(clause)
            else:
                current = [clause]
                groups.append(current)
        elif current and rx.CONTINUATION.match(text):
            current.append(clause)
        else:
            current = []
    return groups


def extract_measurements(
    page: ProcessedPage, clause: Clause, organ: str
) -> list[Measurement]:
    measurements = []
    tokens = list(rx.MEASUREMENT.finditer(clause.text))
    left = 0
    for index, token in enumerate(tokens):
        right = (
            tokens[index + 1].start() if index + 1 < len(tokens) else len(clause.text)
        )
        prefix = clause.text[left : token.start()]
        suffix = clause.text[token.end() : right]
        if rx.PARTIAL_DIMENSION.search(prefix):
            left = token.end()
            continue
        post_first = rx.POST_TEMPORAL.match(suffix)
        axis_offset = post_first.end() if post_first else 0
        after = rx.AXIS_AFTER.match(suffix[axis_offset:])
        before = rx.AXIS_BEFORE.search(prefix) if not after else None
        axis_match = after or before
        axis = "unknown"
        axis_evidence = None
        if axis_match:
            axis = (
                "short"
                if axis_match["axis"].lower().startswith(("petit", "court"))
                else "long"
            )
            axis_base = token.end() + axis_offset if after else left
            axis_start, axis_end = axis_match.span("axis")
            axis_evidence = clause.evidence(
                page, (axis_base + axis_start, axis_base + axis_end)
            )

        consumed = axis_offset + (after.end() if after else 0)
        post_after = (
            rx.POST_TEMPORAL.match(suffix[consumed:]) if not post_first else None
        )
        post_cue = post_first or post_after
        if post_after:
            consumed += post_after.end()
        pre_cues = list(rx.TEMPORAL.finditer(prefix))
        cue = post_cue or (pre_cues[-1] if pre_cues else None)
        role = cue.lastgroup if cue else "current"
        start, end = token.span()
        end += consumed
        if cue and not post_cue:
            start = left + cue.start()
        evidence = clause.evidence(page, (start, end))

        value = Decimal(token["value"].replace(",", "."))
        if first := token["first"]:
            if organ == "unknown" or axis_match:
                left = token.end() + consumed
                continue
            first_value = Decimal(first.replace(",", "."))
            axis = "short" if organ == "lymph_node" else "long"
            value = (
                min(first_value, value) if axis == "short" else max(first_value, value)
            )
            axis_evidence = clause.evidence(page, token.span())
        if token["unit"].lower() == "cm":
            value *= 10
        measurements.append(Measurement(value, role, axis, evidence, axis_evidence))
        left = token.end() + consumed
    return measurements


def choose_measurement(candidates: list[Measurement], organ: str) -> Measurement | None:
    if len(candidates) == 1:
        return candidates[0]
    expected = "short" if organ == "lymph_node" else "long"
    if (
        len(candidates) == 2
        and organ != "unknown"
        and {item.axis for item in candidates} == {"long", "short"}
    ):
        return next(item for item in candidates if item.axis == expected)
    return None


def observation(page: ProcessedPage, group: list[Clause], lesion_number: int) -> dict:
    heading = group[0]
    evidence = {"mention": page.evidence(heading.start, group[-1].end)}
    reasons = set()
    organ_match = rx.ORGAN.search(heading.text)
    organ = organ_match.lastgroup if organ_match else "unknown"
    if organ_match:
        evidence["organ"] = heading.evidence(page, organ_match.span())
    location = rx.LOCATION.search(heading.text)
    if location:
        evidence["location"] = heading.evidence(page, location.span())
    identifier = rx.REPORTED_ID.search(heading.text)
    if identifier:
        evidence["reported_lesion_id"] = heading.evidence(page, identifier.span())
    role = rx.ROLE.search(heading.text)
    lesion_type = "unknown"
    if role:
        designation = role[role.lastgroup].lower()
        lesion_type = "non_target" if designation.startswith("non") else "target"
        evidence["lesion_type"] = heading.evidence(page, role.span())
    else:
        reasons.add("unknown_lesion_type")

    candidates = [
        item for clause in group for item in extract_measurements(page, clause, organ)
    ]
    if sum(1 for _ in rx.LESION.finditer(heading.text)) > 1:
        candidates = []
        reasons.add("ambiguous_association")

    selected = {}
    for temporal_role in ("current", "previous"):
        options = [item for item in candidates if item.role == temporal_role]
        selected[temporal_role] = choose_measurement(options, organ)
        if options and not selected[temporal_role]:
            reasons.add(
                "ambiguous_temporality"
                if all(item.axis == "unknown" for item in options)
                else "conflicting_evidence"
            )

    joined = " ".join(clause.text for clause in group)
    if rx.UNCERTAIN.search(joined):
        presence = "uncertain"
        reasons.add("uncertain_presence")
    elif rx.ABSENT.search(joined):
        presence = "absent"
    elif selected["current"] or rx.PRESENT.search(joined) or not selected["previous"]:
        presence = "present"
    else:
        presence = "unknown"
    if presence != "unknown":
        evidence["presence"] = evidence["mention"]
    if presence in {"absent", "uncertain"} and selected["current"]:
        if presence == "uncertain" or selected["current"].millimeters != 0:
            reasons.add("conflicting_evidence")
            selected["current"] = None
    if presence == "present" and not selected["current"]:
        reasons.add("missing_measurement")
    if page.source == "ocr":
        reasons.add("ocr_uncertainty")

    result = {
        "lesion_id": f"L{lesion_number:03d}",
        "reported_lesion_id": identifier["value"] if identifier else None,
        "organ": organ,
        "location": location[0] if location else None,
        "lesion_type": lesion_type,
        "presence": presence,
        "source_evidence": evidence,
    }
    for temporal_role, item in selected.items():
        size_key, axis_key = f"{temporal_role}_size_mm", f"{temporal_role}_axis"
        result[size_key] = float(item.millimeters) if item else None
        result[axis_key] = item.axis if item else "unknown"
        if item:
            evidence[size_key] = item.evidence
            if item.axis_evidence:
                evidence[axis_key] = item.axis_evidence
            else:
                reasons.add("unclear_axis")
    result.update(requires_review=bool(reasons), review_reasons=sorted(reasons))
    return result


def parse_date(value: str) -> str | None:
    try:
        parsed = (
            datetime.strptime(value, "%d/%m/%Y").date()
            if "/" in value
            else date.fromisoformat(value)
        )
    except ValueError:
        return None
    return parsed.isoformat()


def extract_regex(document: ProcessedDocument, document_id: str) -> dict:
    """Return a Day 02 extraction result from the document's normalized pages."""
    if not document_id.strip():
        raise ValueError("document_id must identify the source document")
    metadata = {"patient_id": {}, "exam_date": {}, "new_lesions": {}}
    lesions = []
    for page in document.pages:
        page_groups = []
        previous_ocr_heading = None
        for match in rx.PATIENT.finditer(page.text):
            metadata["patient_id"][match["value"].upper()] = page.evidence(
                *match.span("value")
            )
        for match in rx.EXAM_DATE.finditer(page.text):
            if parsed := parse_date(match["value"]):
                metadata["exam_date"][parsed] = page.evidence(*match.span("value"))
        for paragraph in rx.PARAGRAPH.finditer(page.text):
            parts = clauses(paragraph[0], paragraph.start())
            for clause in parts:
                if not rx.HEADER.match(clause.text) and rx.NEW.search(clause.text):
                    cues = list(rx.TEMPORAL.finditer(clause.text))
                    if cues and cues[-1].lastgroup == "previous":
                        continue
                    value = (
                        None
                        if rx.UNCERTAIN.search(clause.text)
                        else not bool(rx.NEGATED.search(clause.text))
                    )
                    metadata["new_lesions"][value] = clause.evidence(page)
            if (
                previous_ocr_heading
                and len(parts) == 1
                and rx.OCR_MEASUREMENT_LINE.match(parts[0].text)
                and rx.MEASUREMENT.search(parts[0].text)
                and not rx.LESION.search(parts[0].text)
            ):
                previous_ocr_heading.append(parts[0])
                previous_ocr_heading = None
                continue

            groups = findings(parts)
            page_groups.extend(groups)
            previous_ocr_heading = None
            if page.source == "ocr" and groups:
                last = groups[-1]
                if (
                    len(last) == 1
                    and last[0] == parts[-1]
                    and not rx.MEASUREMENT.search(last[0].text)
                ):
                    previous_ocr_heading = last

        for group in page_groups:
            lesions.append(observation(page, group, len(lesions) + 1))

    repeated_locations = Counter(
        (lesion["organ"], lesion["location"])
        for lesion in lesions
        if lesion["location"]
    )
    for lesion in lesions:
        if (
            not lesion["reported_lesion_id"]
            and repeated_locations[(lesion["organ"], lesion["location"])] > 1
        ):
            lesion["requires_review"] = True
            lesion["review_reasons"] = sorted(
                {*lesion["review_reasons"], "ambiguous_association"}
            )

    result = {
        "schema_version": "0.1.0",
        "document_id": document_id,
        "lesions": lesions,
        "validation_status": "pending",
        "source_evidence": {},
    }
    for field, possibilities in metadata.items():
        value = next(iter(possibilities)) if len(possibilities) == 1 else None
        result[field] = value
        if possibilities:
            result["source_evidence"][field] = next(iter(possibilities.values()))
    return result
