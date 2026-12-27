from experiments.scripts.evaluate_benchmark import Evaluation, unsupported_count
from experiments.scripts.evaluate_regex import DOCUMENT_FIELDS, FIELDS


def extraction(current, previous, *, new_lesions=None):
    lesion = dict.fromkeys(FIELDS)
    lesion.update(organ="lung", current_size_mm=current, previous_size_mm=previous)
    return dict.fromkeys(DOCUMENT_FIELDS) | {
        "lesions": [lesion],
        "new_lesions": new_lesions,
    }


def test_failed_reports_count_in_measurement_recall_and_json_coverage():
    reference = extraction(20, 25, new_lesions=False)
    empty = dict.fromkeys(DOCUMENT_FIELDS) | {"lesions": []}
    prediction = extraction(20, 24, new_lesions=False)
    scores = Evaluation()
    scores.add(reference, empty, [], None, [], "unresolved_quote", 2)
    scores.add(
        reference,
        prediction,
        [(0, 0)],
        {"status": "pending", "issues": []},
        [],
        None,
        1,
    )
    result = scores.report()
    assert result["schema_valid"] == {"count": 1, "total": 2, "rate": 0.5}
    assert result["failures"] == {"unresolved_quote": 1}
    assert result["measurements"]["current_size_mm"]["exact"] == {
        "count": 1,
        "total": 2,
        "rate": 0.5,
    }
    assert result["measurements"]["previous_size_mm"] == {
        "exact": {"count": 0, "total": 2, "rate": 0.0},
        "missing": {"count": 1, "total": 2, "rate": 0.5},
        "paired_count": 1,
        "mae_mm": 1,
    }
    assert result["document_fields"]["new_lesions"]["tp"] == 1
    assert result["unsupported_facts"]["total"] == 4


def test_unsupported_counts_unique_value_claims_and_ignores_review_only_flags():
    facts = {
        "new_lesions": False,
        "lesions[0].organ": "liver",
        "lesions[0].current_size_mm": 10,
        "lesions[1].organ": "lung",
    }
    issues = [
        {"severity": "error", "path": "lesions[0].source_evidence.mention"},
        {"severity": "error", "path": "lesions[0].current_size_mm"},
        {"severity": "error", "path": "source_evidence.new_lesions"},
        {"severity": "review", "path": "lesions[1].organ"},
    ]
    assert unsupported_count(facts, issues) == 3
