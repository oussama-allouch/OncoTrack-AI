import json

import pytest

from backend.app.document_processing import ProcessedDocument
from backend.app.document_processing.text import normalize_page
from backend.app.extraction.ner import extract_ner


@pytest.fixture
def nlp():
    spacy = pytest.importorskip("spacy")
    return spacy.blank("fr")


def test_ner_associates_measurements_and_evidence_within_each_page(nlp):
    first = normalize_page(
        "Examen du 2024-06-10. Nodule pulmonaire du lobe supérieur droit "
        "(cible), 1,2 cm grand axe contre 16 mm grand axe. "
        "Masse hépatique (cible), 8 mm grand axe.",
        1,
        "pdf_text",
    )
    second = normalize_page(
        "Nodule pulmonaire (cible), 18 mm grand axe.", 2, "pdf_text"
    )
    ruler = nlp.add_pipe("entity_ruler")
    ruler.add_patterns(
        [
            {"label": label, "pattern": phrase}
            for label, phrase in (
                ("DATE", "2024-06-10"),
                ("LESION", "Nodule"),
                ("ORGAN", "pulmonaire"),
                ("ANATOMICAL_LOCATION", "lobe supérieur droit"),
                ("MEASUREMENT", "1,2"),
                ("UNIT", "cm"),
                ("MEASUREMENT", "16"),
                ("UNIT", "mm"),
                ("MEASUREMENT", "18"),
            )
        ]
    )
    result = extract_ner(ProcessedDocument("pdf", "", (first, second)), "DEMO", nlp)
    assert result["exam_date"] == "2024-06-10"
    assert result["validation_status"] == "pending"
    first_lesion, second_lesion = result["lesions"]
    assert first_lesion["organ"] == "lung"
    assert first_lesion["location"] == "lobe supérieur droit"
    assert first_lesion["current_size_mm"] == 12
    assert first_lesion["previous_size_mm"] == 16
    assert second_lesion["current_size_mm"] == 18
    assert second_lesion["previous_size_mm"] is None
    for lesion, page in zip(result["lesions"], (first, second), strict=True):
        for evidence in lesion["source_evidence"].values():
            assert evidence["page"] == page.page
            assert evidence["text"] == page.text[evidence["start"] : evidence["end"]]


def test_ner_requires_amount_and_unit_and_respects_negation(nlp):
    page = normalize_page(
        "Pas de Nodule pulmonaire. Nodule pulmonaire (cible), 22 mm grand axe.",
        None,
        "txt",
    )
    ruler = nlp.add_pipe("entity_ruler")
    ruler.add_patterns(
        [
            {"label": "LESION", "pattern": "Nodule"},
            {"label": "MEASUREMENT", "pattern": "22"},
        ]
    )
    result = extract_ner(ProcessedDocument("txt", "", (page,)), "DEMO", nlp)
    (lesion,) = result["lesions"]
    assert lesion["organ"] == "unknown"
    assert lesion["current_size_mm"] is None
    assert "missing_measurement" in lesion["review_reasons"]


def test_annotation_preparation_rejects_bad_spans(nlp):
    from experiments.scripts.train_ner import annotated_doc

    row = {
        "format": "pdf",
        "text": "Nodule à 12 mm\n",
        "extraction": {"document_id": "DEMO"},
        "entities": [
            {"label": "LESION", "page": 1, "start": 0, "end": 6, "text": "Nodule"}
        ],
    }
    assert annotated_doc(nlp, row).ents[0].text == "Nodule"
    row["entities"][0].update(end=5, text="Nodul")
    with pytest.raises(ValueError, match="Unaligned LESION span"):
        annotated_doc(nlp, row)
    row["entities"][0]["page"] = 2
    with pytest.raises(ValueError, match="Invalid LESION span"):
        annotated_doc(nlp, row)


def test_corpus_preparation_rejects_patient_overlap(nlp, tmp_path):
    from experiments.scripts.train_ner import prepare

    splits = tmp_path / "splits"
    splits.mkdir()
    for name, patient in (("train", "P001"), ("validation", "P002"), ("test", "P001")):
        (splits / f"{name}.json").write_text(
            json.dumps({"patient_ids": [patient], "exam_count": 1}), encoding="utf-8"
        )
    with pytest.raises(ValueError, match="Patient P001 occurs more than once"):
        prepare(nlp, tmp_path, tmp_path / "output")
