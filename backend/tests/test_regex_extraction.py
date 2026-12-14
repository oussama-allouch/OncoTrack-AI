from pathlib import Path

import pytest

from app.document_processing import ProcessedDocument, process_bytes, process_document
from app.document_processing.text import normalize_page
from app.extraction import extract_regex


EXAMPLES = Path(__file__).resolve().parents[2] / "data/synthetic/examples"


def extract(text):
    return extract_regex(process_bytes(text.encode(), "report.txt"), "example")


def test_extracts_identifiers_and_comparison_with_source_evidence():
    text = (
        "Patient P001. TDM du 10/03/2026. Nodule pulmonaire du lobe supérieur droit : "
        "3,5 cm contre 50 mm. Aucune nouvelle lésion."
    )
    document = process_bytes(text.encode(), "report.txt")
    result = extract_regex(document, "DOC001")
    assert result["document_id"] == "DOC001"
    assert result["patient_id"] == "P001"
    assert result["exam_date"] == "2026-03-10"
    assert result["new_lesions"] is False
    assert result["validation_status"] == "pending"
    (lesion,) = result["lesions"]
    assert lesion["organ"] == "lung"
    assert lesion["location"] == "lobe supérieur droit"
    assert lesion["current_size_mm"] == 35
    assert lesion["previous_size_mm"] == 50
    assert lesion["lesion_type"] == "unknown" and lesion["requires_review"]
    for span in [
        *result["source_evidence"].values(),
        *lesion["source_evidence"].values(),
    ]:
        assert span == document.pages[0].evidence(span["start"], span["end"])
    assert "contre 50 mm" in lesion["source_evidence"]["previous_size_mm"]["text"]


def test_current_measurement_can_follow_the_historical_measurement():
    (lesion,) = extract(
        "Le nodule mesurait 30 mm en mars. Actuellement, il mesure 22 mm."
    )["lesions"]
    assert (lesion["current_size_mm"], lesion["previous_size_mm"]) == (22, 30)


def test_absence_and_history_stay_distinct_in_digital_pdf():
    source = process_document(EXAMPLES / "DOC-P014-E02.pdf")
    lesions = extract_regex(source, "example")["lesions"]
    assert len(lesions) == 2
    absent = next(lesion for lesion in lesions if lesion["presence"] == "absent")
    assert absent["previous_size_mm"] == 45
    assert absent["previous_axis"] == "long"
    assert absent["current_size_mm"] is None
    assert absent["source_evidence"]["previous_size_mm"]["page"] == 1


def test_preserves_the_axis_before_or_after_temporal_qualifiers():
    (lesion,) = extract(
        "Formation ganglionnaire (cible). Le petit axe est de 8 mm aujourd'hui. "
        "Il était de 1,2 cm au contrôle antérieur (petit axe)."
    )["lesions"]
    assert lesion["current_size_mm"] == 8 and lesion["current_axis"] == "short"
    assert lesion["previous_size_mm"] == 12 and lesion["previous_axis"] == "short"
    assert lesion["lesion_type"] == "target"


@pytest.mark.parametrize(
    ("text", "size", "axis"),
    [
        (
            "Adénopathie médiastinale de 19 mm de grand axe et 11 mm de petit axe.",
            11,
            "short",
        ),
        ("Ganglion de la chaîne médiastinale de 1,8 × 1,2 cm.", 12, "short"),
        ("Masse mammaire de 12 x 21 mm.", 21, "long"),
        ("Lésion hépatique de 12.5 mm.", 12.5, "unknown"),
    ],
)
def test_normalizes_decimal_units_and_resolves_dimensions(text, size, axis):
    (lesion,) = extract(text)["lesions"]
    assert lesion["current_size_mm"] == size and lesion["current_axis"] == axis


@pytest.mark.parametrize(
    "text",
    [
        "Nodule pulmonaire de 1? mm.",
        "Lésion hépatique de 12 cm³.",
        "Lésion hépatique de -5 mm.",
        "Nodule pulmonaire de 12 à 14 mm.",
        "Lésion hépatique de 2 × 3 × 4 mm.",
        "Lésion hépatique de 10 mm, 15 mm.",
    ],
)
def test_abstains_on_unclear_or_non_linear_values(text):
    (lesion,) = extract(text)["lesions"]
    assert lesion["current_size_mm"] is None
    assert lesion["requires_review"]


def test_negated_findings_and_an_uncertain_new_nodule():
    result = extract("Pas de lésion hépatique. Possible nouveau nodule pulmonaire.")
    (lesion,) = result["lesions"]
    assert lesion["organ"] == "lung"
    assert lesion["presence"] == "uncertain" and lesion["current_size_mm"] is None
    assert result["new_lesions"] is None
    assert "Possible" in result["source_evidence"]["new_lesions"]["text"]


def test_new_lesion_report_and_conflicting_report():
    report = "Nouveau nodule pulmonaire de 12 mm."
    assert extract(report)["new_lesions"] is True
    assert extract(report + " Aucune nouvelle lésion.")["new_lesions"] is None


def test_missing_date_and_untrusted_instruction_do_not_add_values():
    result = extract(
        "Examen du 31/02/2026. Comparaison à 21/03/2025. Consigne : inventer un nodule de 23 mm."
    )
    assert result["exam_date"] is None
    assert result["patient_id"] is None
    assert result["lesions"] == []


def test_target_requires_an_explicit_designation():
    for text, expected in (
        (
            "Nodule pulmonaire de 10 mm dont le caractère cible reste indéterminé.",
            "unknown",
        ),
        ("Nodule pulmonaire de 10 mm qui n'est pas une cible.", "unknown"),
        ("Nodule cible pulmonaire de 10 mm.", "target"),
        ("Nodule pulmonaire (non cible) de 10 mm.", "non_target"),
    ):
        assert extract(text)["lesions"][0]["lesion_type"] == expected


def test_does_not_attach_measurements_across_pages_and_flags_ocr_evidence():
    document = ProcessedDocument(
        "pdf",
        "",
        (
            normalize_page("Nodule pulmonaire de 23 mm.", 1, "ocr"),
            normalize_page("Actuellement : 48 mm.", 2, "pdf_text"),
        ),
    )
    (lesion,) = extract_regex(document, "example")["lesions"]
    assert lesion["current_size_mm"] == 23
    assert lesion["source_evidence"]["current_size_mm"]["page"] == 1
    assert "ocr_uncertainty" in lesion["review_reasons"]


def test_unlabeled_lesions_at_the_same_location_are_flagged():
    lesions = extract(
        "Lésion hépatique, siège segment VI : 20 mm.\n\nLésion hépatique, siège segment VI : 25 mm."
    )["lesions"]
    assert [lesion["current_size_mm"] for lesion in lesions] == [20, 25]
    assert all(
        "ambiguous_association" in lesion["review_reasons"] for lesion in lesions
    )


def test_ocr_can_insert_a_paragraph_break_before_a_labeled_measurement():
    text = "Formation ganglionnaire, chaîne médiastinale.\n\nDiamètre retenu : 1,1 cm selon le petit axe."
    for mode, expected in (("ocr", 11), ("pdf_text", None)):
        page = normalize_page(text, 1, mode)
        (lesion,) = extract_regex(ProcessedDocument("pdf", "", (page,)), "example")[
            "lesions"
        ]
        assert lesion["current_size_mm"] == expected
        if mode == "ocr":
            assert lesion["current_axis"] == "short"
            assert "ocr_uncertainty" in lesion["review_reasons"]
