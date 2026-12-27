"""Score complete, frozen test runs and publish aggregate research results."""

import argparse
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator, FormatChecker

from backend.app.extraction.validation import validate_extraction

from .benchmark_runs import (
    METHODS,
    digest,
    input_document,
    read_json,
    test_rows,
    tree_digest,
    write_json,
)
from .evaluate_regex import (
    DOCUMENT_FIELDS,
    FIELDS,
    ROOT,
    SIZE_FIELDS,
    Score,
    align_mentions,
    compare_fields,
    rate,
)


def known(value):
    return value is not None and value != "unknown"


def fraction(count, total):
    return {"count": count, "total": total, "rate": rate(count, total)}


def indexed_facts(report: dict):
    facts = {key: report[key] for key in DOCUMENT_FIELDS if known(report[key])}
    for index, lesion in enumerate(report["lesions"]):
        facts.update(
            {
                f"lesions[{index}].{key}": lesion[key]
                for key in FIELDS
                if known(lesion[key])
            }
        )
    return facts


def unsupported_count(facts: dict, issues: list[dict]) -> int:
    errors = {
        issue["path"].replace(".source_evidence.", ".").removeprefix("source_evidence.")
        for issue in issues
        if issue["severity"] == "error"
    }
    return sum(
        path in errors
        or (path.startswith("lesions[") and path.split(".")[0] + ".mention" in errors)
        for path in facts
    )


@dataclass
class Evaluation:
    reports: int = 0
    schema_valid: int = 0
    mentions: Score = field(default_factory=Score)
    fields: dict = field(default_factory=lambda: {key: Score() for key in FIELDS})
    paired_errors: dict = field(
        default_factory=lambda: {key: [] for key in SIZE_FIELDS}
    )
    document_scores: dict = field(
        default_factory=lambda: {key: Score() for key in DOCUMENT_FIELDS}
    )
    document_hits: Counter = field(default_factory=Counter)
    gold_fields: Counter = field(default_factory=Counter)
    missing_fields: Counter = field(default_factory=Counter)
    validation: Counter = field(default_factory=Counter)
    issues: Counter = field(default_factory=Counter)
    failures: Counter = field(default_factory=Counter)
    citations: Counter = field(default_factory=Counter)
    predictions: int = 0
    unsupported: int = 0
    timings: list = field(default_factory=list)

    def add(self, expected, predicted, pairs, validation, citations, failure, seconds):
        self.reports += 1
        self.timings.append(seconds)
        if failure:
            self.failures[failure] += 1
        else:
            self.schema_valid += 1
            self.validation[validation["status"]] += 1
            self.issues.update(issue["code"] for issue in validation["issues"])
            self.citations.update(item["chunk_id"] for item in citations)
            facts = indexed_facts(predicted)
            self.predictions += len(facts)
            self.unsupported += unsupported_count(facts, validation["issues"])

        report_fields = self.document_scores
        for name, score in report_fields.items():
            score.compare(predicted[name], expected[name])
            self.count_omissions(name, predicted[name], expected[name])
            self.document_hits[name] += int(
                not failure and predicted[name] == expected[name]
            )
        first, second = predicted["lesions"], expected["lesions"]
        self.mentions.tp += len(pairs)
        self.mentions.fp += len(first) - len(pairs)
        self.mentions.fn += len(second) - len(pairs)
        compare_fields(first, second, pairs, self.fields, self.paired_errors)
        aligned = {gold: first[prediction] for prediction, gold in pairs}
        for index, lesion in enumerate(second):
            partner = aligned.get(index, {})
            for name in FIELDS:
                self.count_omissions(name, partner.get(name), lesion[name])

    def count_omissions(self, name, predicted, expected):
        if known(expected):
            self.gold_fields[name] += 1
            self.missing_fields[name] += int(not known(predicted))

    def report(self):
        timings = self.timings
        return {
            "reports": self.reports,
            "schema_valid": fraction(self.schema_valid, self.reports),
            "failures": dict(self.failures.most_common()),
            "document_fields": {
                name: {
                    **score.report(),
                    "accuracy": fraction(self.document_hits[name], self.reports),
                }
                for name, score in self.document_scores.items()
            },
            "lesion_mentions": self.mentions.report(),
            "lesion_fields": {
                name: score.report() for name, score in self.fields.items()
            },
            "measurements": {
                name: {
                    "exact": fraction(self.fields[name].tp, self.gold_fields[name]),
                    "missing": fraction(
                        self.missing_fields[name], self.gold_fields[name]
                    ),
                    "paired_count": len(errors),
                    "mae_mm": rate(sum(errors), len(errors)),
                }
                for name, errors in self.paired_errors.items()
            },
            "missing_facts": fraction(
                self.missing_fields.total(), self.gold_fields.total()
            ),
            "unsupported_facts": fraction(self.unsupported, self.predictions),
            "validation_status": dict(self.validation.most_common()),
            "validation_issues": dict(self.issues.most_common()),
            "retrieved_chunks": dict(self.citations.most_common()),
            "timing_seconds": {
                "mean": rate(sum(timings), len(timings)),
                "median": round(median(timings), 6),
            },
        }


def score_run(dataset: Path, run: Path):
    frozen = read_json(run / "frozen.json")
    if frozen["annotations_sha256"] != digest(
        dataset / "annotations/reports.jsonl"
    ) or frozen["test_split_sha256"] != digest(dataset / "splits/test.json"):
        raise ValueError("Scoring requires the frozen annotations and split")
    schema = ROOT / "docs/research/extraction.schema.json"
    if frozen["output_schema_sha256"] != digest(schema):
        raise ValueError("Scoring requires the frozen extraction contract")
    validator = Draft202012Validator(read_json(schema), format_checker=FormatChecker())
    _, rows = test_rows(dataset)
    cases = [
        (row["extraction"], input_document(row), row["template_id"]) for row in rows
    ]
    methods, examples, exact_by_report = {}, [], {}
    for method in METHODS:
        results = Evaluation()
        by_template = {name: Evaluation() for name in frozen["template_counts"]}
        exact_by_report[method] = []
        sampled = set()
        for gold, source, template in cases:
            key = gold["document_id"]
            raw = read_json(run / method / f"{key}.json")
            if raw["document_id"] != key:
                raise ValueError("Checkpoint does not match the report")
            result = raw.get("output")
            failure = raw.get("failure")
            predicted = (
                result if method != "llm_rag" else (result or {}).get("extraction")
            )
            if failure is None and (
                not validator.is_valid(predicted) or predicted["document_id"] != key
            ):
                failure = "invalid_output_schema"
            if failure:
                predicted = {field: None for field in DOCUMENT_FIELDS} | {"lesions": []}
            validation = (
                validate_extraction(source, result, key) if not failure else None
            )
            citations = (
                result.get("knowledge_citations", [])
                if method == "llm_rag" and not failure
                else []
            )
            pairs = align_mentions(predicted["lesions"], gold["lesions"])
            for aggregate in (results, by_template[template]):
                aggregate.add(
                    gold,
                    predicted,
                    pairs,
                    validation,
                    citations,
                    failure,
                    raw["seconds"],
                )

            count = sum(
                known(gold["lesions"][j]["current_size_mm"])
                and predicted["lesions"][i]["current_size_mm"]
                == gold["lesions"][j]["current_size_mm"]
                for i, j in pairs
            )
            exact_by_report[method].append(count)
            if failure and failure not in sampled:
                examples.append(
                    {
                        "method": method,
                        "document_id": key,
                        "template": template,
                        "error": failure,
                    }
                )
                sampled.add(failure)
            for i, j in pairs:
                current, expected = (
                    record[index]["current_size_mm"]
                    for record, index in (
                        (predicted["lesions"], i),
                        (gold["lesions"], j),
                    )
                )
                error = (
                    "missing_current_size" if current is None else "wrong_current_size"
                )
                if (
                    expected is not None
                    and current != expected
                    and error not in sampled
                ):
                    examples.append(
                        {
                            "method": method,
                            "document_id": key,
                            "template": template,
                            "error": error,
                            "expected_mm": expected,
                            "observed_mm": current,
                        }
                    )
                    sampled.add(error)
        methods[method] = {
            **results.report(),
            "by_template": {
                name: group.report() for name, group in by_template.items()
            },
        }

    paired = Counter(
        "improved" if rag > llm else "worsened" if rag < llm else "tied"
        for llm, rag in zip(
            exact_by_report["llm"], exact_by_report["llm_rag"], strict=True
        )
    )
    return {
        "version": 1,
        "configuration": frozen,
        "methods": methods,
        "paired_rag_comparison": {
            key: paired[key] for key in ("improved", "tied", "worsened")
        },
        "examples": examples,
    }


def frontend_results(result):
    configuration = result["configuration"]
    return {
        "dataset": {
            key: configuration[key]
            for key in ("patients", "reports", "dataset_seed", "template_counts")
        },
        "methods": {
            name: {
                key: method[key]
                for key in (
                    "schema_valid",
                    "lesion_mentions",
                    "measurements",
                    "missing_facts",
                    "unsupported_facts",
                    "timing_seconds",
                    "failures",
                )
            }
            for name, method in result["methods"].items()
        },
        "paired_rag_comparison": result["paired_rag_comparison"],
    }


def exact_ner_scores(dataset: Path, model: Path, configuration: dict) -> dict:
    """Score the seven spaCy token labels independently of lesion association."""
    import spacy
    from spacy.tokens import DocBin

    from .train_ner import annotated_doc, entity_scores

    if configuration["models"]["ner"]["sha256_tree"] != tree_digest(model):
        raise ValueError("Entity scoring requires the frozen spaCy model")
    _, rows = test_rows(dataset)
    nlp = spacy.load(model)
    corpus = DocBin(docs=(annotated_doc(nlp, row) for row in rows))
    with TemporaryDirectory() as directory:
        reference = Path(directory) / "test.spacy"
        corpus.to_disk(reference)
        return entity_scores(nlp, reference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frontend-output", type=Path)
    parser.add_argument(
        "--ner", type=Path, help="Also score exact spaCy entity boundaries"
    )
    args = parser.parse_args()
    result = score_run(args.dataset, args.runs)
    if args.ner:
        result["ner_exact_entities"] = exact_ner_scores(
            args.dataset, args.ner, result["configuration"]
        )
    write_json(args.output, result)
    if args.frontend_output:
        write_json(args.frontend_output, frontend_results(result))


if __name__ == "__main__":
    main()
