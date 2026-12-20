import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

from app.longitudinal import TrackingInput, track_patient


ROOT = Path(__file__).resolve().parents[2]


def lesion(
    local_id="L001",
    *,
    marker=None,
    site="segment VI",
    size=20,
    previous=None,
    axis="long",
    previous_axis="long",
    organ="liver",
    presence="present",
):
    def span(text):
        return {"page": None, "start": 0, "end": len(text), "text": text}

    evidence = {"mention": span("synthetic mention")}
    if size is not None:
        evidence.update(current_size_mm=span(f"{size} mm"), current_axis=span(axis))
    if previous is not None:
        evidence.update(
            previous_size_mm=span(f"{previous} mm"), previous_axis=span(previous_axis)
        )
    return {
        "lesion_id": local_id,
        "reported_lesion_id": marker,
        "organ": organ,
        "location": site,
        "lesion_type": "unknown",
        "presence": presence,
        "current_size_mm": size,
        "previous_size_mm": previous,
        "current_axis": axis if size is not None else "unknown",
        "previous_axis": previous_axis if previous is not None else "unknown",
        "source_evidence": evidence,
        "requires_review": False,
        "review_reasons": [],
    }


def report(day, *lesions, new=None):
    return {
        "schema_version": "0.1.0",
        "document_id": f"DOC{day}",
        "patient_id": "P001",
        "exam_date": f"2026-01-{day:02d}",
        "lesions": list(lesions),
        "new_lesions": new,
        "validation_status": "pending",
        "source_evidence": {},
    }


def track(*reports):
    return track_patient(
        TrackingInput.model_validate({"patient_id": "P001", "reports": list(reports)})
    )


def last(*reports):
    return track(*reports)["timeline"][-1]["observations"]


def test_chronology_reordered_mentions_and_provenance():
    first = report(
        1, lesion(marker="R1", size=40), lesion("L002", marker="R2", site="segment II")
    )
    second = report(
        2,
        lesion(marker="r2", site=" Segment  II ", size=25),
        lesion("L002", marker="r1", size=30),
    )
    case = track(second, first)
    assert case == track(first, second)
    second["lesions"].reverse()
    assert case == track(first, second)
    observations = case["timeline"][1]["observations"]
    assert [item["track_id"] for item in observations] == ["T002", "T001"]
    assert observations[1]["method"] == "reported_marker"
    assert Decimal(observations[1]["change"]["delta_mm"]) == -10
    assert Decimal(observations[1]["change"]["delta_percent"]) == -25
    assert observations[1]["change"]["reference"]["lesion_id"] == "L001"
    assert observations[1]["lesion"] == second["lesions"][0]
    assert [entry["document_id"] for entry in case["tracks"][0]["history"]] == [
        "DOC1",
        "DOC2",
    ]
    assert case["review_status"] == observations[1]["review_status"] == "pending"


def test_same_site_matches_by_previous_size_with_reordered_local_ids():
    first = report(1, lesion(size=20), lesion("L002", size=40))
    second = report(
        2, lesion(size=35, previous=40), lesion("L002", size=17, previous=20)
    )
    observations = last(first, second)
    assert [item["track_id"] for item in observations] == ["T002", "T001"]
    assert {item["method"] for item in observations} == {
        "site_and_previous_measurement"
    }


@pytest.mark.parametrize(
    "sizes,previous,axis",
    [
        ((20, 20), 20, "long"),
        ((20, 40), None, "long"),
        ((20, None), 20, "long"),
        ((20, 40), 20, "short"),
    ],
)
def test_ambiguous_same_site_never_uses_current_size(sizes, previous, axis):
    first = report(1, lesion(size=sizes[0]), lesion("L002", size=sizes[1]))
    second = report(2, lesion(size=20, previous=previous, previous_axis=axis))
    result = track(first, second)
    observation = result["timeline"][-1]["observations"][0]
    assert observation["status"] == "ambiguous"
    assert observation["candidate_track_ids"] == ["T001", "T002"]
    assert observation["track_id"] is observation["change"] is None
    assert result["timeline"][-1]["unresolved_track_ids"] == ["T001", "T002"]
    assert len(result["tracks"]) == 2


def test_multiple_observations_cannot_claim_one_track():
    result = track(report(1, lesion()), report(2, lesion(), lesion("L002")))
    assert [item["method"] for item in result["timeline"][-1]["observations"]] == [
        "competing_observations"
    ] * 2
    assert len(result["tracks"][0]["history"]) == 1


@pytest.mark.parametrize(
    "other",
    [
        lesion(marker="R1", site="segment II"),
        lesion(marker="R1", organ="lung"),
        lesion(marker="R2"),
    ],
)
def test_conflicting_markers_are_unresolved(other):
    observation = last(report(1, lesion(marker="R1")), report(2, other))[0]
    assert observation["status"] == "ambiguous"
    assert observation["candidate_track_ids"] == ["T001"]


def test_duplicate_marker_in_first_report_abstains():
    result = track(report(1, lesion(marker="R1"), lesion("L002", marker="r1")))
    assert result["tracks"] == []
    assert {item["method"] for item in result["timeline"][0]["observations"]} == {
        "duplicate_reported_marker"
    }


def test_missing_visit_and_first_observation_do_not_imply_disease_status():
    first = report(1, lesion(marker="R1"), new=False)
    second = report(2, lesion(site="segment II"), new=None)
    third = report(3, lesion(marker="R1", size=18, previous=20), new=True)
    result = track(first, second, third)
    assert result["timeline"][1]["not_observed_track_ids"] == ["T001"]
    assert result["timeline"][1]["observations"][0]["status"] == "first_observation"
    assert [visit["new_lesions"] for visit in result["timeline"]] == [False, None, True]
    change = result["timeline"][2]["observations"][0]["change"]
    assert change["reference"]["document_id"] == "DOC1"
    assert change["reason"] == "observation_gap"
    assert change["delta_mm"] is change["delta_percent"] is None


def test_unknown_anatomy_is_unresolved_without_explicit_marker():
    observation = last(
        report(1, lesion()), report(2, lesion(site=None, organ="unknown"))
    )[0]
    assert observation["status"] == "ambiguous"
    assert observation["candidate_track_ids"] == ["T001"]
    assert (
        last(report(1, lesion(site=None, organ="unknown")))[0]["method"]
        == "insufficient_identity"
    )


@pytest.mark.parametrize(
    "current,reason",
    [
        (lesion(marker="R1", presence="absent", size=None), "unusable_measurement"),
        (lesion(marker="R1", presence="uncertain", size=None), "unusable_measurement"),
        (lesion(marker="R1", axis="short"), "axis_mismatch"),
        (lesion(marker="R1", previous=30), "historical_measurement_conflict"),
        (lesion(marker="R1", axis="unknown"), "unusable_measurement"),
    ],
)
def test_changes_abstain_when_measurements_not_comparable(current, reason):
    observation = last(report(1, lesion(marker="R1")), report(2, current))[0]
    assert observation["status"] == "matched"
    assert observation["change"]["reason"] == reason
    assert (
        observation["change"]["delta_mm"]
        is observation["change"]["delta_percent"]
        is None
    )
    assert observation["lesion"]["presence"] == current["presence"]


def test_historical_size_conflict_without_marker_abstains():
    observation = last(report(1, lesion()), report(2, lesion(previous=30)))[0]
    assert observation["status"] == "ambiguous"
    assert observation["method"] == "historical_size_conflict"


def test_explicit_zero_and_zero_reference():
    first = report(1, lesion(marker="R1", size=20))
    second = report(2, lesion(marker="R1", presence="absent", size=0))
    third = report(3, lesion(marker="R1", size=10))
    result = track(first, second, third)
    change = result["timeline"][1]["observations"][0]["change"]
    assert Decimal(change["delta_percent"]) == -100
    change = result["timeline"][2]["observations"][0]["change"]
    assert Decimal(change["delta_mm"]) == 10
    assert change["delta_percent"] is None and change["reason"] == "zero_reference"


def test_missing_measurement_evidence_blocks_change():
    current = lesion(marker="R1")
    del current["source_evidence"]["current_size_mm"]
    assert (
        last(report(1, lesion(marker="R1")), report(2, current))[0]["change"]["reason"]
        == "unusable_measurement"
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda a, b: b.update(patient_id="P002"),
        lambda a, b: b.update(patient_id=None),
        lambda a, b: b.update(exam_date=None),
        lambda a, b: b.update(exam_date="2026-02-30"),
        lambda a, b: b.update(exam_date="20260102"),
        lambda a, b: b.update(exam_date=a["exam_date"]),
        lambda a, b: b.update(document_id=a["document_id"]),
        lambda a, b: b["lesions"].append(b["lesions"][0]),
    ],
)
def test_invalid_timelines_are_rejected(mutate):
    first, second = report(1, lesion()), report(2, lesion())
    mutate(first, second)
    with pytest.raises(ValueError):
        track(first, second)


def test_cli_on_committed_example():
    path = ROOT / "data/synthetic/examples/longitudinal-tracking.json"
    result = subprocess.run(
        [sys.executable, "-m", "app.longitudinal", str(path)],
        cwd=ROOT / "backend",
        capture_output=True,
        text=True,
        check=True,
    )
    output = json.loads(result.stdout)
    assert output["patient_id"] == "P051"
    assert len(output["timeline"]) == 3
    assert output["review_status"] == "pending"
    assert any(
        item["status"] == "matched"
        for visit in output["timeline"]
        for item in visit["observations"]
    )
