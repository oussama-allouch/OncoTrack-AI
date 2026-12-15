"""Evaluate the Day 06 regex baseline on the synthetic validation split."""

import argparse
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from backend.app.document_processing import ProcessedDocument
from backend.app.document_processing.text import normalize_page
from backend.app.extraction import extract_regex


ROOT = Path(__file__).resolve().parents[2]
FIELDS = (
    "organ",
    "location",
    "presence",
    "lesion_type",
    "reported_lesion_id",
    "current_size_mm",
    "previous_size_mm",
    "current_axis",
    "previous_axis",
)
SIZE_FIELDS = ("current_size_mm", "previous_size_mm")
DOCUMENT_FIELDS = ("patient_id", "exam_date", "new_lesions")


@dataclass
class Score:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    def compare(self, predicted, expected) -> None:
        if predicted == expected and expected not in (None, "unknown"):
            self.tp += 1
        elif predicted != expected:
            self.fp += int(predicted not in (None, "unknown"))
            self.fn += int(expected not in (None, "unknown"))

    def report(self) -> dict:
        return {
            "tp": self.tp,
            "fp": self.fp,
            "fn": self.fn,
            "precision": rate(self.tp, self.tp + self.fp),
            "recall": rate(self.tp, self.tp + self.fn),
            "f1": rate(2 * self.tp, 2 * self.tp + self.fp + self.fn),
        }


def rate(numerator: int | float, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def overlaps(predicted: dict, expected: dict) -> bool:
    first, second = (row["source_evidence"]["mention"] for row in (predicted, expected))
    return first["page"] == second["page"] and max(
        first["start"], second["start"]
    ) < min(first["end"], second["end"])


def align_mentions(
    predicted: list[dict], expected: list[dict]
) -> list[tuple[int, int]]:
    edges = [
        (i, j)
        for i, prediction in enumerate(predicted)
        for j, gold in enumerate(expected)
        if overlaps(prediction, gold)
    ]
    left = Counter(i for i, _ in edges)
    right = Counter(j for _, j in edges)
    return [(i, j) for i, j in edges if left[i] == right[j] == 1]


def compare_fields(
    predicted: list[dict],
    expected: list[dict],
    pairs: list[tuple[int, int]],
    scores: dict,
    errors: dict,
) -> None:
    predicted_ids = {i for i, _ in pairs}
    expected_ids = {j for _, j in pairs}
    for i, j in pairs:
        for field in FIELDS:
            scores[field].compare(predicted[i][field], expected[j][field])
        for field in SIZE_FIELDS:
            first, second = predicted[i][field], expected[j][field]
            if first is not None and second is not None:
                errors[field].append(abs(first - second))
    for i, prediction in enumerate(predicted):
        if i not in predicted_ids:
            for field in FIELDS:
                scores[field].compare(prediction[field], None)
    for j, gold in enumerate(expected):
        if j not in expected_ids:
            for field in FIELDS:
                scores[field].compare(None, gold[field])


def evaluate(
    dataset: Path,
    *,
    method: str = "regex",
    extractor: Callable[[ProcessedDocument, str], dict] = extract_regex,
) -> dict:
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    split = json.loads((dataset / "splits/validation.json").read_text(encoding="utf-8"))
    allowed = set(split["patient_ids"])
    schema = json.loads(
        (ROOT / "docs/research/extraction.schema.json").read_text(encoding="utf-8")
    )
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    seen = set()
    observed_patients = set()
    hits = Counter()
    mentions = Score()
    scores = {key: Score() for key in FIELDS}
    errors = {key: [] for key in SIZE_FIELDS}
    with (dataset / "annotations/reports.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            expected = row["extraction"]
            if expected["patient_id"] not in allowed:
                continue
            document_id = expected["document_id"]
            if document_id in seen:
                raise ValueError(f"Duplicate validation document: {document_id}")
            seen.add(document_id)
            observed_patients.add(expected["patient_id"])
            is_txt = row["format"] == "txt"
            page = normalize_page(
                row["text"], None if is_txt else 1, "txt" if is_txt else "pdf_text"
            )
            if page.text != row["text"]:
                raise ValueError(f"Reference text is not normalized: {document_id}")
            document = ProcessedDocument("txt" if is_txt else "pdf", "", (page,))
            predicted = extractor(document, document_id)
            validator.validate(predicted)
            for field in DOCUMENT_FIELDS:
                hits[field] += int(predicted[field] == expected[field])
            first, second = (result["lesions"] for result in (predicted, expected))
            pairs = align_mentions(first, second)
            mentions.tp += len(pairs)
            mentions.fp += len(first) - len(pairs)
            mentions.fn += len(second) - len(pairs)
            compare_fields(first, second, pairs, scores, errors)

    if not seen or len(seen) != split["exam_count"] or allowed != observed_patients:
        raise ValueError(
            "Validation annotations do not match the declared patient split"
        )
    return {
        "method": method,
        "split": "validation",
        "input": "canonical_reference_text",
        "dataset_version": manifest["dataset_version"],
        "seed": manifest["seed"],
        "patients": len(allowed),
        "reports": len(seen),
        "schema_valid_reports": len(seen),
        "document_fields": {
            field: {"correct": hits[field], "accuracy": rate(hits[field], len(seen))}
            for field in DOCUMENT_FIELDS
        },
        "lesion_mentions": mentions.report(),
        "lesion_fields": {field: score.report() for field, score in scores.items()},
        "measurement_mae_mm": {
            field: {
                "paired_values": len(values),
                "mae_mm": rate(sum(values), len(values)),
            }
            for field, values in errors.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/generated")
    parser.add_argument(
        "--output", type=Path, help="Optional path for the aggregate metrics JSON"
    )
    args = parser.parse_args()
    output = json.dumps(evaluate(args.dataset), indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8", newline="\n")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
