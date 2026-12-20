import json
from pathlib import Path

from experiments.scripts.evaluate_tracking import evaluate


def test_evaluation_counts_skipped_edges_and_excludes_test_patients(tmp_path):
    root = Path(__file__).resolve().parents[2]
    case = json.loads(
        (root / "data/synthetic/examples/longitudinal-tracking.json").read_text(
            encoding="utf-8"
        )
    )
    reports = case["reports"]
    # Remove the marker and location from one intermediate observation. Its
    # reference identity remains known, but the tracker must abstain.
    intermediate = next(
        item for item in reports[1]["lesions"] if not item["reported_lesion_id"]
    )
    known_location = intermediate["location"]
    intermediate["location"] = None
    (tmp_path / "splits").mkdir()
    (tmp_path / "annotations").mkdir()
    (tmp_path / "splits/validation.json").write_text(
        json.dumps({"patient_ids": [case["patient_id"]]})
    )
    rows = []
    for report in reports:
        links = {
            item["lesion_id"]: item["location"] or known_location
            for item in report["lesions"]
        }
        rows.append({"extraction": report, "lesion_links": links})
    # A malformed withheld report would fail if it were accidentally evaluated.
    rows.append({"extraction": {"patient_id": "held-out"}})
    (tmp_path / "annotations/reports.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
    )
    result = evaluate(tmp_path)
    assert result["patients"] == 1 and result["documents"] == 3
    # The unresolved mention also contends with the other same-organ track.
    assert result["association_statuses"] == {
        "ambiguous": 2,
        "first_observation": 2,
        "matched": 2,
    }
    assert result["proposed_links_with_same_reference_identity"] == 2
    assert result["edges"]["tp"] == 0
    assert result["edges"]["fp"] == 2
    assert result["edges"]["fn"] == 4
