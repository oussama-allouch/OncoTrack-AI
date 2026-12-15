"""Train and evaluate a French spaCy NER model on synthetic oncology reports."""

import argparse
import json
from collections import Counter
from pathlib import Path
from random import Random

import spacy
from spacy.language import Language
from spacy.tokens import Doc, DocBin
from spacy.training import Example
from spacy.util import fix_random_seed, minibatch

from backend.app.document_processing.text import normalize_page
from backend.app.extraction.ner import extract_ner

from .evaluate_regex import ROOT, Score, evaluate


LABELS = (
    "ANATOMICAL_LOCATION",
    "DATE",
    "LESION",
    "MEASUREMENT",
    "ORGAN",
    "TEMPORAL_REFERENCE",
    "UNIT",
)
SEED = 7
EPOCHS = 12
BATCH_SIZE = 16
DROPOUT = 0.2


def annotated_doc(nlp: Language, row: dict) -> Doc:
    document_id = row["extraction"]["document_id"]
    page = None if row["format"] == "txt" else 1
    normalized = normalize_page(
        row["text"], page, "txt" if page is None else "pdf_text"
    )
    if normalized.text != row["text"]:
        raise ValueError(f"Reference text is not normalized: {document_id}")
    doc = nlp.make_doc(normalized.text)
    spans = []
    for entity in row["entities"]:
        start, end, label = entity["start"], entity["end"], entity["label"]
        if (
            entity["page"] != page
            or label not in LABELS
            or not 0 <= start < end <= len(doc.text)
            or doc.text[start:end] != entity["text"]
        ):
            raise ValueError(f"Invalid {label} span {start}:{end} in {document_id}")
        span = doc.char_span(start, end, label=label, alignment_mode="strict")
        if span is None:
            raise ValueError(f"Unaligned {label} span {start}:{end} in {document_id}")
        spans.append(span)
    try:
        doc.ents = spans
    except ValueError as error:
        raise ValueError(f"Overlapping annotations in {document_id}") from error
    return doc


def prepare(nlp: Language, dataset: Path, output: Path) -> dict:
    manifests = {
        split: json.loads(
            (dataset / f"splits/{split}.json").read_text(encoding="utf-8")
        )
        for split in ("train", "validation", "test")
    }
    split_by_patient = {}
    for split, manifest in manifests.items():
        for patient in manifest["patient_ids"]:
            if patient in split_by_patient:
                raise ValueError(
                    f"Patient {patient} occurs more than once in the splits"
                )
            split_by_patient[patient] = split

    bins = {split: DocBin() for split in ("train", "validation")}
    document_ids = set()
    patients = {split: set() for split in bins}
    labels = {split: Counter() for split in bins}
    with (dataset / "annotations/reports.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            patient = row["extraction"]["patient_id"]
            if patient not in split_by_patient:
                raise ValueError(f"Unknown patient in annotations: {patient}")
            split = split_by_patient[patient]
            document_id = row["extraction"]["document_id"]
            if document_id in document_ids:
                raise ValueError(f"Duplicate annotated document: {document_id}")
            document_ids.add(document_id)
            if split in bins:
                doc = annotated_doc(nlp, row)
                bins[split].add(doc)
                patients[split].add(patient)
                labels[split].update(entity.label_ for entity in doc.ents)

    summary = {}
    for split, corpus in bins.items():
        manifest = manifests[split]
        if (
            patients[split] != set(manifest["patient_ids"])
            or len(corpus) != manifest["exam_count"]
        ):
            raise ValueError(f"Prepared corpus does not match the {split} split")
        summary[split] = {
            "patients": len(patients[split]),
            "reports": len(corpus),
            "entities_by_label": {label: labels[split][label] for label in LABELS},
        }
    if set(labels["train"]) != set(LABELS):
        raise ValueError("Training annotations must cover every NER label")
    output.mkdir(parents=True, exist_ok=True)
    for split, corpus in bins.items():
        corpus.to_disk(output / f"{split}.spacy")
    return summary


def train(nlp: Language, corpus: Path) -> None:
    recognizer = nlp.add_pipe("ner")
    for label in LABELS:
        recognizer.add_label(label)
    docs = list(DocBin().from_disk(corpus).get_docs(nlp.vocab))

    def examples(batch):
        return [Example(nlp.make_doc(doc.text), doc) for doc in batch]

    optimizer = nlp.initialize(lambda: examples(docs))
    rng = Random(SEED)
    for _ in range(EPOCHS):
        rng.shuffle(docs)
        for batch in minibatch(docs, size=BATCH_SIZE):
            nlp.update(examples(batch), sgd=optimizer, drop=DROPOUT)


def entity_scores(nlp: Language, corpus: Path) -> dict:
    reference_docs = list(DocBin().from_disk(corpus).get_docs(nlp.vocab))
    scores = {label: Score() for label in LABELS}
    predictions = nlp.pipe(doc.text for doc in reference_docs)
    for reference, prediction in zip(reference_docs, predictions, strict=True):
        gold = {
            (entity.label_, entity.start_char, entity.end_char)
            for entity in reference.ents
        }
        found = {
            (entity.label_, entity.start_char, entity.end_char)
            for entity in prediction.ents
        }
        for label, *_ in gold & found:
            scores[label].tp += 1
        for label, *_ in found - gold:
            scores[label].fp += 1
        for label, *_ in gold - found:
            scores[label].fn += 1
    micro = Score(
        tp=sum(score.tp for score in scores.values()),
        fp=sum(score.fp for score in scores.values()),
        fn=sum(score.fn for score in scores.values()),
    )
    return {
        "micro": micro.report(),
        "by_label": {label: scores[label].report() for label in LABELS},
    }


def run(dataset: Path, output: Path) -> dict:
    spacy.require_cpu()
    fix_random_seed(SEED)
    nlp = spacy.blank("fr")
    summary = prepare(nlp, dataset, output)
    train(nlp, output / "train.spacy")
    nlp.to_disk(output / "model")
    model = spacy.load(output / "model")
    return {
        "model": {
            "library": "spaCy",
            "version": spacy.__version__,
            "language": model.lang,
            "components": model.pipe_names,
            "seed": SEED,
            "epochs": EPOCHS,
            "batch_size": BATCH_SIZE,
            "dropout": DROPOUT,
        },
        "preparation": summary,
        "entity_metrics": entity_scores(model, output / "validation.spacy"),
        "structured_extraction": evaluate(
            dataset,
            method="spacy_ner",
            extractor=lambda doc, doc_id: extract_ner(doc, doc_id, model),
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/generated")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "experiments/artifacts/ner"
    )
    parser.add_argument(
        "--results", type=Path, help="Optional path for aggregate validation metrics"
    )
    args = parser.parse_args()
    report = json.dumps(run(args.dataset, args.output), indent=2) + "\n"
    if args.results:
        args.results.parent.mkdir(parents=True, exist_ok=True)
        args.results.write_text(report, encoding="utf-8", newline="\n")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
