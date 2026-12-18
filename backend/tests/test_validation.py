import json
import subprocess
import sys
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

import pytest

from app.document_processing import process_bytes
from app.extraction import extract_regex
from app.extraction.validation import validate_extraction
from app.knowledge.corpus import load_chunks


BACKEND = Path(__file__).resolve().parents[1]
TEXT = (
    "Patient P001. TDM du 10/03/2026. Nodule pulmonaire (cible) : "
    "3,5 cm grand axe contre 50 mm grand axe. Aucune nouvelle lésion."
)


def make_result(text=TEXT):
    document = process_bytes(text.encode("utf-8"), "synthetic.txt")
    return document, extract_regex(document, "DEMO")


def check(document, result):
    return validate_extraction(document, result, "DEMO")


def codes(report):
    return {issue["code"] for issue in report["issues"]}


def test_valid_conversion_and_provenance_are_reproducible():
    document, result = make_result()
    original = deepcopy(result)
    validation = check(document, result)
    assert validation == check(document, result)
    assert validation["status"] == "pending"
    assert validation["human_review_status"] == "pending"
    assert validation["issues"] == []
    assert validation["document_sha256"] == document.sha256
    assert (
        len(validation["normalized_text_sha256"])
        == len(validation["extraction_sha256"])
        == 64
    )
    assert result == original


@pytest.mark.parametrize("value", [-1, float("inf"), float("nan"), "35", True])
def test_rejects_invalid_number_types_or_values(value):
    document, result = make_result()
    result["lesions"][0]["current_size_mm"] = value
    validation = check(document, result)
    assert validation["status"] == "invalid"
    assert "schema_error" in codes(validation)


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"page": 1}, "invalid_evidence_span"),
        ({"end": 999}, "invalid_evidence_span"),
        ({"text": "wrong"}, "evidence_text_mismatch"),
    ],
)
def test_invalid_span_coordinates_and_text(change, code):
    document, result = make_result()
    result["lesions"][0]["source_evidence"]["current_size_mm"].update(change)
    validation = check(document, result)
    assert validation["status"] == "invalid" and code in codes(validation)
    assert validation["lesion_reviews"][0]["requires_review"]


def test_inconsistent_units_and_temporal_roles():
    document, result = make_result()
    lesion = result["lesions"][0]
    lesion["current_size_mm"] = 3.5
    assert "measurement_mismatch" in codes(check(document, result))
    lesion["current_size_mm"] = 50
    lesion["source_evidence"]["current_size_mm"] = lesion["source_evidence"][
        "previous_size_mm"
    ]
    assert "temporal_conflict" in codes(check(document, result))


def test_check_preserves_missing_fields_and_produces_review_flags():
    document, result = make_result(
        "Patient P001. Nodule pulmonaire trop petit pour être mesuré."
    )
    validation = check(document, result)
    assert result["lesions"][0]["current_size_mm"] is None
    assert validation["status"] == "review_required"
    assert {"missing_measurement", "missing_information"} <= codes(validation)


def test_unknown_text_does_not_replace_nullable_identifier():
    document, result = make_result("Nodule pulmonaire de 12 mm.")
    result["patient_id"] = "unknown"
    assert "missing_evidence" in codes(check(document, result))


def test_unmeasured_volume_is_not_a_length():
    document, result = make_result("Lésion hépatique de 12 cm³.")
    lesion = result["lesions"][0]
    lesion["current_size_mm"] = 120
    start = document.pages[0].text.index("12 cm³")
    lesion["source_evidence"]["current_size_mm"] = document.pages[0].evidence(
        start, start + len("12 cm³")
    )
    assert "unsupported_unit" in codes(check(document, result))


def test_mistaken_association_and_duplicate_identity():
    document, result = make_result(
        "Nodule pulmonaire de 12 mm. Masse hépatique de 22 mm."
    )
    first, second = result["lesions"]
    first["current_size_mm"] = 22
    first["source_evidence"]["current_size_mm"] = second["source_evidence"][
        "current_size_mm"
    ]
    first["lesion_id"] = second["lesion_id"]
    assert {
        "evidence_outside_mention",
        "duplicate_lesion_id",
        "shared_measurement_evidence",
    } <= codes(check(document, result))


def test_broad_mention_cannot_reassign_a_measurement_from_another_finding():
    document, result = make_result(
        "Nodule pulmonaire de 12 mm. Masse hépatique de 22 mm."
    )
    first, second = result["lesions"]
    first["current_size_mm"] = 22
    first["source_evidence"]["current_size_mm"] = second["source_evidence"][
        "current_size_mm"
    ]
    first["source_evidence"]["mention"] = document.pages[0].evidence(
        0, len(document.pages[0].text.rstrip())
    )
    result["lesions"] = [first]
    assert "measurement_wrong_lesion" in codes(check(document, result))


def test_generic_negation_cannot_support_an_individual_lesion():
    _, result = make_result("Nodule pulmonaire.")
    negated = process_bytes(b"Pas de nodule pulmonaire.", "test.txt")
    lesion = result["lesions"][0]
    lesion["source_evidence"] = {
        "mention": negated.pages[0].evidence(0, len(negated.pages[0].text.rstrip())),
        "organ": negated.pages[0].evidence(14, 24),
        "presence": negated.pages[0].evidence(0, len(negated.pages[0].text.rstrip())),
    }
    assert "negated_mention" in codes(check(negated, result))


def test_conflicting_patient_presence_and_axis_evidence():
    document, result = make_result()
    result["patient_id"] = "P002"
    lesion = result["lesions"][0]
    lesion["presence"] = "absent"
    lesion["current_axis"] = "short"
    assert {
        "patient_id_mismatch",
        "presence_measurement_conflict",
        "axis_conflict",
    } <= codes(check(document, result))


def test_rag_citation_provenance_is_verified():
    document, result = make_result()
    citation = {**asdict(load_chunks()[0]), "similarity": 0.4}
    envelope = {"extraction": result, "knowledge_citations": [citation]}
    assert check(document, envelope)["status"] == "pending"
    citation["text"] += " Changed."
    assert "invalid_knowledge_citation" in codes(check(document, envelope))


def test_cli_can_validate_an_existing_result_and_report_invalid_exit(tmp_path):
    source = tmp_path / "report.txt"
    source.write_text(TEXT, encoding="utf-8")
    command = [
        sys.executable,
        "-m",
        "app.extraction",
        str(source),
        "--document-id",
        "DEMO",
    ]
    verified = json.loads(
        subprocess.check_output([*command, "--validate"], cwd=BACKEND)
    )
    assert verified["validation"]["status"] == "pending"
    saved = tmp_path / "extraction.json"
    result = verified["extraction"]
    result["lesions"][0]["current_size_mm"] = 123
    saved.write_text(json.dumps(result), encoding="utf-16")
    response = subprocess.run(
        [*command, "--validate-json", str(saved)],
        cwd=BACKEND,
        capture_output=True,
        check=False,
    )
    assert response.returncode == 2
    invalid = json.loads(response.stdout)
    assert "measurement_mismatch" in codes(invalid["validation"])
    assert invalid["extraction"] == result
