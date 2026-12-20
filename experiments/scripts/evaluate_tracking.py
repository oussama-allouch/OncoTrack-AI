"""Measure longitudinal edges on annotated validation extractions only."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from backend.app.longitudinal import TrackingInput, track_patient

from .evaluate_regex import ROOT, rate


def evaluate(dataset: Path) -> dict:
    split = json.loads((dataset / "splits/validation.json").read_text(encoding="utf-8"))
    allowed = set(split["patient_ids"])
    patients = defaultdict(list)
    with (dataset / "annotations/reports.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["extraction"]["patient_id"] in allowed:
                patients[row["extraction"]["patient_id"]].append(row)
    if set(patients) != allowed:
        raise ValueError("Missing validation patients")

    expected, predicted = set(), set()
    statuses = Counter()
    documents = 0
    identity_matches = 0
    for patient_id, rows in sorted(patients.items()):
        rows.sort(key=lambda row: row["extraction"]["exam_date"])
        case = TrackingInput.model_validate(
            {
                "patient_id": patient_id,
                "reports": [row["extraction"] for row in rows],
            }
        )
        result = track_patient(case)
        last_gold = {}
        gold_by_observation = {}
        for row in rows:
            document_id = row["extraction"]["document_id"]
            links = row["lesion_links"]
            if set(links) != {
                lesion["lesion_id"] for lesion in row["extraction"]["lesions"]
            }:
                raise ValueError(f"Incomplete lesion links: {document_id}")
            if len(set(links.values())) != len(links):
                raise ValueError(f"Repeated reference lesion: {document_id}")
            for local_id, gold_id in links.items():
                observation = (patient_id, document_id, local_id)
                gold_by_observation[observation] = gold_id
                if gold_id in last_gold:
                    expected.add((last_gold[gold_id], observation))
                last_gold[gold_id] = observation
        for visit in result["timeline"]:
            documents += 1
            for observation in visit["observations"]:
                statuses[observation["status"]] += 1
                if observation["status"] == "matched":
                    reference = observation["change"]["reference"]
                    before = (
                        patient_id,
                        reference["document_id"],
                        reference["lesion_id"],
                    )
                    after = (
                        patient_id,
                        visit["document_id"],
                        observation["lesion"]["lesion_id"],
                    )
                    predicted.add((before, after))
                    identity_matches += int(
                        gold_by_observation[before] == gold_by_observation[after]
                    )

    tp = len(predicted & expected)
    fp = len(predicted - expected)
    fn = len(expected - predicted)
    return {
        "split": "validation",
        "input": "annotated_structured_extractions",
        "patients": len(patients),
        "documents": documents,
        "observations": sum(statuses.values()),
        "association_statuses": dict(sorted(statuses.items())),
        "proposed_links_with_same_reference_identity": identity_matches,
        "edges": {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": rate(tp, tp + fp),
            "recall": rate(tp, tp + fn),
            "f1": rate(2 * tp, 2 * tp + fp + fn),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(evaluate(args.dataset), indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
