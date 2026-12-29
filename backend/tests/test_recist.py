import json
import subprocess
import sys
from decimal import Decimal, localcontext
from pathlib import Path

import pytest

from app.recist import AssessmentInput, assess_targets


ROOT = Path(__file__).resolve().parents[2]


def observation(lesion_id, organ, value, exam_id):
    axis = "petit axe" if organ == "lymph_node" else "grand axe"
    presence = "absent" if value == "absent" else "present"
    text = (
        f"Cible {lesion_id} a disparu."
        if presence == "absent"
        else f"Cible {lesion_id} trop petite pour être mesurée."
        if value is None
        else f"Cible {lesion_id} de {value} mm ({axis})."
    )

    def quote(excerpt):
        start = text.index(excerpt)
        return {
            "page": None,
            "start": start,
            "end": start + len(excerpt),
            "text": excerpt,
        }

    evidence = {"mention": quote(text), "presence": quote(text)}
    if value not in ("absent", None):
        evidence.update(current_size_mm=quote(f"{value} mm"), current_axis=quote(axis))
    return {
        "lesion_id": lesion_id,
        "document_id": f"DOC-{exam_id}",
        "review_status": "validated",
        "presence": presence,
        "current_size_mm": None if value in ("absent", None) else str(value),
        "current_axis": "unknown"
        if value in ("absent", None)
        else "short"
        if organ == "lymph_node"
        else "long",
        "source_evidence": evidence,
    }


def make_case(*values, organs=("lung",)):
    targets = [
        {
            "lesion_id": f"L{index}",
            "patient_id": "P001",
            "organ": organ,
            "selected_role": "target",
            "selected_by": "simulated-reviewer",
        }
        for index, organ in enumerate(organs, 1)
    ]
    examinations = []
    for index, sizes in enumerate(values, 1):
        exam_id = f"E{index}"
        examinations.append(
            {
                "examination_id": exam_id,
                "patient_id": "P001",
                "exam_date": f"2026-01-{index:02d}",
                "modality": "CT",
                "slice_thickness_mm": "5",
                "comparable": True,
                "new_lesions": False,
                "observations": [
                    observation(target["lesion_id"], target["organ"], value, exam_id)
                    for target, value in zip(targets, sizes, strict=True)
                ],
            }
        )
    return {
        "patient_id": "P001",
        "baseline_examination_id": "E1",
        "current_examination_id": examinations[-1]["examination_id"],
        "targets": targets,
        "examinations": examinations,
    }


def assess(data):
    case = AssessmentInput.model_validate_json(json.dumps(data))
    return assess_targets(case)


def blockers(result):
    return {issue["code"] for issue in result["blocking_reasons"]}


@pytest.mark.parametrize(
    ("sizes", "expected"),
    [
        ((100, 70), "PR"),
        ((100, "70.1"), "SD"),
        ((25, 30), "PD"),
        ((20, 24), "SD"),
        ((20, "24.9"), "SD"),
        ((50, "59.9"), "SD"),
        ((100, 50, 60), "PD"),
        ((100, "70.0001"), "SD"),
        ((25, "29.9999"), "SD"),
    ],
)
def test_r1_to_r6_and_precision_boundaries(sizes, expected):
    result = assess(make_case(*[(value,) for value in sizes]))
    assert result["category"] == expected
    assert result["scope"] == "target_lesions"
    assert result["review_status"] == "pending"
    assert not blockers(result)


def test_nadir_precedes_current_and_pd_has_priority_over_pr():
    result = assess(make_case((100,), (50,), (60,)))
    assert result["baseline_sum_mm"] == 100
    assert result["nadir_sum_mm"] == 50
    assert result["current_sum_mm"] == 60
    assert result["baseline_change_pct"] == -40
    assert result["nadir_change_pct"] == 20
    assert result["nadir_change_mm"] == 10
    assert result["nadir_examination_id"] == result["next_nadir_examination_id"] == "E2"
    assert (
        result["source_measurements"]["nadir"]["measurements"][0]["document_id"]
        == "DOC-E2"
    )


@pytest.mark.parametrize(("size", "category"), [("9.9", "CR"), (10, "PR")])
def test_r7_r8_anatomical_complete_response_with_residual_node(size, category):
    result = assess(
        make_case((25, 15), ("absent", size), organs=("lung", "lymph_node"))
    )
    assert result["category"] == category
    assert result["current_sum_mm"] == Decimal(str(size))
    contributions = result["source_measurements"]["current"]["measurements"]
    assert (
        contributions[0]["measured_mm"] is None
        and contributions[0]["effective_mm"] == 0
    )
    assert contributions[0]["derived_zero"] is True
    assert contributions[1]["effective_mm"] == Decimal(str(size))


def test_r9_subthreshold_node_fluctuation_preserves_complete_response():
    result = assess(make_case((15,), (3,), (9,), organs=("lymph_node",)))
    assert result["category"] == "CR"
    assert result["nadir_change_pct"] == 200


@pytest.mark.parametrize(
    ("organ", "baseline", "expected"),
    [
        ("lymph_node", "14.9", "NE"),
        ("lymph_node", 15, "SD"),
        ("lung", "9.9", "NE"),
        ("lung", 10, "SD"),
    ],
)
def test_r10_r11_baseline_eligibility(organ, baseline, expected):
    result = assess(make_case((baseline,), (baseline,), organs=(organ,)))
    assert result["category"] == expected
    if expected == "NE":
        assert "baseline_ineligible" in blockers(result)


@pytest.mark.parametrize("organ", ["lung", "lymph_node"])
def test_r10_r11_maximum_two_per_organ(organ):
    result = assess(make_case((20, 20, 20), (20, 20, 20), organs=(organ,) * 3))
    assert result["category"] == "NE"
    assert "organ_target_limit" in blockers(result)


def test_r11_maximum_five_targets():
    result = assess(
        make_case(
            (20,) * 6,
            (20,) * 6,
            organs=("lung", "liver", "colon", "breast", "rectum", "lymph_node"),
        )
    )
    assert result["category"] == "NE"
    assert "target_count" in blockers(result)


def test_r12_zero_baseline_is_not_evaluable():
    result = assess(make_case(("absent",), (12,)))
    assert result["category"] == "NE"
    assert "baseline_ineligible" in blockers(result)
    assert result["baseline_change_pct"] is None


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("current_axis", "short", "invalid_axis"),
        ("review_status", "pending", "unvalidated_observation"),
        ("current_size_mm", None, "missing_measurement"),
        ("current_size_mm", "-1", "invalid_measurement"),
        ("presence", "uncertain", "uncertain_presence"),
        ("presence", "absent", "absence_conflict"),
        ("source_evidence", {}, "missing_provenance"),
    ],
)
def test_r12_observation_abstentions(field, value, reason):
    case = make_case((30,), (22,))
    case["examinations"][1]["observations"][0][field] = value
    result = assess(case)
    assert result["category"] == "NE"
    assert reason in blockers(result)
    assert result["current_sum_mm"] is None


def test_r12_known_incomplete_visit_blocks_nadir_even_with_valid_current_measurement():
    result = assess(make_case((30,), (None,), (22,)))
    assert result["category"] == "NE"
    assert "missing_measurement" in blockers(result)
    assert result["current_sum_mm"] == 22
    assert result["nadir_sum_mm"] is None


def test_r13_zero_nadir_with_persistent_absence_and_reappearance():
    absence = assess(make_case((30,), ("absent",), ("absent",)))
    assert absence["category"] == "CR" and absence["nadir_sum_mm"] == 0
    assert absence["nadir_change_pct"] is None
    reappearance = assess(make_case((30,), ("absent",), (12,)))
    assert reappearance["category"] == "NE"
    assert "target_reappearance" in blockers(reappearance)
    assert reappearance["nadir_change_pct"] is None


def test_node_crossing_normal_threshold_requires_review():
    result = assess(make_case((15,), (9,), (10,), organs=("lymph_node",)))
    assert result["category"] == "NE"
    assert "target_reappearance" in blockers(result)


def test_unresolved_prior_reappearance_prevents_establishing_nadir():
    result = assess(make_case((30,), ("absent",), (12,), ("absent",)))
    assert result["category"] == "NE"
    assert result["nadir_sum_mm"] is None
    assert any(
        issue["code"] == "target_reappearance" and issue["examination_id"] == "E3"
        for issue in result["blocking_reasons"]
    )


@pytest.mark.parametrize(
    ("new", "warning"), [(True, "new_lesions_reported"), (None, "new_lesions_unknown")]
)
def test_r14_new_lesion_warning_is_independent_of_target_category(new, warning):
    case = make_case((40,), (28,))
    case["examinations"][1]["new_lesions"] = new
    result = assess(case)
    assert result["category"] == "PR"
    assert result["new_lesions"] is new
    assert warning in {issue["code"] for issue in result["warnings"]}


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("patient_id", "P002", "examination_patient_mismatch"),
        ("slice_thickness_mm", "5.01", "incomparable_examination"),
        ("slice_thickness_mm", None, "incomparable_examination"),
        ("modality", "MRI", "incomparable_examination"),
        ("comparable", False, "incomparable_examination"),
        ("exam_date", "2026-01-01", "invalid_chronology"),
    ],
)
def test_incomparable_history(field, value, reason):
    case = make_case((30,), (22,))
    case["examinations"][1][field] = value
    result = assess(case)
    assert result["category"] == "NE" and reason in blockers(result)


def test_explicit_selection_and_duplicate_observation_are_checked():
    case = make_case((30,), (22,))
    case["targets"][0]["selected_by"] = None
    assert "unconfirmed_selection" in blockers(assess(case))
    case["targets"][0]["selected_by"] = "simulated-reviewer"
    case["examinations"][1]["observations"] *= 2
    assert "duplicate_observation" in blockers(assess(case))


def test_missing_or_duplicate_examination_references():
    case = make_case((30,), (22,))
    case["current_examination_id"] = "E3"
    assert "missing_reference_examination" in blockers(assess(case))
    case["current_examination_id"] = "E2"
    case["examinations"].append(case["examinations"][1])
    assert "duplicate_examination" in blockers(assess(case))


def test_future_visits_are_excluded_and_current_visit_updates_next_nadir():
    case = make_case((100,), (70,), (20,))
    case["current_examination_id"] = "E2"
    case["examinations"].reverse()
    result = assess(case)
    assert result["category"] == "PR"
    assert result["nadir_examination_id"] == "E1"
    assert result["next_nadir_examination_id"] == "E2"
    assert result["next_nadir_sum_mm"] == 70
    assert [row["examination_id"] for row in result["comparison_sums"]] == ["E1", "E2"]


def test_internal_provenance_requires_consistent_spans():
    case = make_case((30,), (22,))
    case["examinations"][1]["observations"][0]["source_evidence"]["current_size_mm"][
        "text"
    ] = "21 mm"
    assert "invalid_provenance" in blockers(assess(case))


def test_decimal_calculation_is_independent_of_caller_context():
    raw = make_case((100,), ("70.0001",))
    case = AssessmentInput.model_validate_json(json.dumps(raw))
    expected = assess_targets(case)
    with localcontext(prec=2):
        assert assess_targets(case) == expected
    assert expected["category"] == "SD"


def test_display_rounding_does_not_change_category():
    result = assess(make_case((200,), ("140.0001",)))
    assert result["baseline_change_pct"] == Decimal("-30.0000")
    assert result["category"] == "SD"


def test_cli_on_committed_synthetic_case():
    example = ROOT / "data/synthetic/examples/recist-assessment.json"
    result = json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "app.recist", str(example)], cwd=ROOT / "backend"
        )
    )
    assert result["category"] == "PD"
    assert Decimal(result["baseline_sum_mm"]) == 100
    assert Decimal(result["nadir_sum_mm"]) == 50
    assert Decimal(result["current_sum_mm"]) == 60
