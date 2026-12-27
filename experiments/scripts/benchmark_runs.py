"""Freeze and run the four extractors on canonical text from the held-out split."""

import argparse
import json
import os
import platform
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
from http.client import HTTPConnection
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from backend.app.document_processing import ProcessedDocument
from backend.app.document_processing.text import normalize_page
from backend.app.extraction import extract_regex
from backend.app.extraction.llm import KNOWLEDGE_PROMPT, SYSTEM_PROMPT, extract_llm
from backend.app.extraction.llm_client import LlmExtractionError, LocalLlmClient
from backend.app.extraction.llm_schema import ReportDraft
from backend.app.extraction.ner import extract_ner
from backend.app.knowledge.corpus import DEFAULT_CORPUS

from .evaluate_regex import ROOT


METHODS = ("regex", "ner", "llm", "llm_rag")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def tree_digest(path: Path) -> str:
    if not path.is_dir():
        raise ValueError(f"Missing local directory: {path.name}")
    entries = [
        [item.relative_to(path).as_posix(), digest(item)]
        for item in sorted(path.rglob("*"))
        if item.is_file() and "__pycache__" not in item.parts
    ]
    return sha256(json.dumps(entries).encode()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def test_rows(dataset: Path):
    names = ("train", "validation", "test")
    splits = {name: read_json(dataset / f"splits/{name}.json") for name in names}
    patients = {name: set(split["patient_ids"]) for name, split in splits.items()}
    templates = {name: set(split["template_ids"]) for name, split in splits.items()}
    if sum(map(len, patients.values())) != len(set.union(*patients.values())):
        raise ValueError("Patient leakage across declared splits")
    if templates["test"] & (templates["train"] | templates["validation"]):
        raise ValueError("A test template occurs in a development split")
    test = splits["test"]
    selected = []
    ids = set()
    actual = Counter()
    with (dataset / "annotations/reports.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            report = row["extraction"]
            patient = report["patient_id"]
            split = next((name for name in names if patient in patients[name]), None)
            if split is None or row["template_id"] not in templates[split]:
                raise ValueError(
                    "Annotation contradicts the declared patient/template split"
                )
            if report["document_id"] in ids:
                raise ValueError("Duplicate annotation document")
            ids.add(report["document_id"])
            actual[split] += 1
            if split == "test":
                selected.append(row)
    if (
        not selected
        or any(actual[name] != splits[name]["exam_count"] for name in names)
        or {row["extraction"]["patient_id"] for row in selected} != patients["test"]
        or {row["template_id"] for row in selected} != templates["test"]
    ):
        raise ValueError("Annotation counts disagree with the split")
    return test, selected


def input_document(row) -> ProcessedDocument:
    is_txt = row["format"] == "txt"
    page = normalize_page(
        row["text"], None if is_txt else 1, "txt" if is_txt else "pdf_text"
    )
    if page.text != row["text"]:
        raise ValueError("Reference text is not normalized")
    return ProcessedDocument(
        "txt" if is_txt else "pdf", sha256(page.text.encode()).hexdigest(), (page,)
    )


def failure_code(error: LlmExtractionError) -> str:
    message = str(error)
    if "source page" in message or "unknown source page" in message:
        return "wrong_source_page"
    if "unique source quote" in message:
        return "unresolved_quote"
    if "does not match its source quote" in message:
        return "measurement_quote_mismatch"
    if "Pydantic" in message:
        return "invalid_llm_schema"
    if "timed out" in message:
        return "timeout"
    if "complete JSON" in message:
        return "incomplete_llm_answer"
    if "HTTP" in message or "local LLM server" in message:
        return "server_error"
    return "llm_extraction_error"


def server_properties(client: LocalLlmClient, model: Path):
    connection = HTTPConnection(client.host, client.port, timeout=10)
    try:
        connection.request("GET", "/props")
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("Expected a running llama.cpp server")
        props = json.loads(response.read(2**20))
    finally:
        connection.close()
    if (
        not props.get("model_path")
        or Path(props["model_path"]).resolve() != model.resolve()
    ):
        raise ValueError("The server's active GGUF does not match --llm-file")
    defaults = props.get("default_generation_settings", {})
    params = defaults.get("params", defaults)
    return {
        "build": props.get("build_info", "unavailable"),
        "slots": props.get("total_slots"),
        "context_per_slot": defaults.get("n_ctx"),
        "seed": params.get("seed"),
    }


def benchmark(args):
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    import faiss
    import spacy

    from backend.app.knowledge.retrieval import KnowledgeIndex

    manifest = read_json(args.dataset / "manifest.json")
    if manifest.get("synthetic") is not True:
        raise ValueError("The experiment requires the synthetic dataset")
    split, rows = test_rows(args.dataset)
    client = LocalLlmClient(args.llm_alias, args.llm_url, timeout=args.timeout)
    properties = server_properties(client, args.llm_file)
    if properties["slots"] is not None and args.workers > properties["slots"]:
        raise ValueError("The worker count exceeds the inference server slots")
    if properties["seed"] in (None, 4294967295):
        raise ValueError("Start the inference server with an explicit --seed")
    frozen = {
        "input": "canonical_reference_text",
        "split": "test",
        "dataset_version": manifest["dataset_version"],
        "dataset_seed": manifest["seed"],
        "annotations_sha256": digest(args.dataset / "annotations/reports.jsonl"),
        "test_split_sha256": digest(args.dataset / "splits/test.json"),
        "patients": len(split["patient_ids"]),
        "reports": len(rows),
        "template_counts": dict(
            sorted(Counter(row["template_id"] for row in rows).items())
        ),
        "models": {
            "ner": {"name": args.ner.name, "sha256_tree": tree_digest(args.ner)},
            "llm": {"name": args.llm_file.name, "sha256": digest(args.llm_file)},
            "rag": {"name": args.rag.name, "sha256_tree": tree_digest(args.rag)},
        },
        "extraction_sha256_tree": tree_digest(ROOT / "backend/app/extraction"),
        "output_schema_sha256": digest(ROOT / "docs/research/extraction.schema.json"),
        "llm_schema_sha256": sha256(
            json.dumps(ReportDraft.model_json_schema(), sort_keys=True).encode()
        ).hexdigest(),
        "llm_prompt_sha256": sha256(SYSTEM_PROMPT.encode()).hexdigest(),
        "rag_instruction_sha256": sha256(KNOWLEDGE_PROMPT.encode()).hexdigest(),
        "knowledge_sha256": digest(DEFAULT_CORPUS),
        "runtime": {
            **properties,
            "backend": args.device,
            "workers_per_llm_mode": args.workers,
            "temperature": 0,
            "max_tokens": 4096,
            "timeout_seconds": args.timeout,
            "rag_top_k": 3,
            "python": platform.python_version(),
            "spacy": version("spacy"),
            "model2vec": version("model2vec"),
            "faiss_cpu": version("faiss-cpu"),
        },
    }
    args.output.mkdir(parents=True, exist_ok=True)
    config = args.output / "frozen.json"
    if config.exists() and read_json(config) != frozen:
        raise ValueError("Checkpoint configuration differs. Use a new output folder")
    write_json(config, frozen)
    print(
        f"Frozen run: {len(rows)} reports, {len(split['patient_ids'])} patients",
        flush=True,
    )
    model = spacy.load(args.ner)
    faiss.omp_set_num_threads(1)
    index = KnowledgeIndex.from_model(args.rag)
    documents = [
        (row["extraction"]["document_id"], input_document(row)) for row in rows
    ]
    if any(not re.fullmatch(r"DOC-[A-Za-z0-9_-]+", key) for key, _ in documents):
        raise ValueError("Invalid synthetic document identifier")

    def attempt(item, extractor):
        doc_id, document = item
        start = perf_counter()
        try:
            result = {"output": extractor(document, doc_id)}
        except LlmExtractionError as error:
            result = {"failure": failure_code(error)}
        return {
            "document_id": doc_id,
            **result,
            "seconds": round(perf_counter() - start, 6),
        }

    for method, extractor in [
        ("regex", extract_regex),
        ("ner", lambda doc, key: extract_ner(doc, key, model)),
        ("llm", lambda doc, key: extract_llm(doc, key, client)),
        (
            "llm_rag",
            lambda doc, key: extract_llm(doc, key, client, retrieve=index.search),
        ),
    ]:
        folder = args.output / method
        folder.mkdir(exist_ok=True)
        pending = [
            (key, doc)
            for key, doc in documents
            if not (folder / f"{key}.json").is_file()
        ]
        workers = args.workers if method in {"llm", "llm_rag"} else 1

        def save(item):
            result = attempt(item, extractor)
            write_json(folder / f"{result['document_id']}.json", result)
            return result

        with ThreadPoolExecutor(max_workers=workers) as executor:
            for count, _ in enumerate(
                executor.map(save, pending), len(documents) - len(pending) + 1
            ):
                if count % 5 == 0 or count == len(documents):
                    print(f"{method}: {count}/{len(documents)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ner", type=Path, required=True)
    parser.add_argument("--rag", type=Path, required=True)
    parser.add_argument("--llm-file", type=Path, required=True)
    parser.add_argument("--llm-url", required=True)
    parser.add_argument("--llm-alias", required=True)
    parser.add_argument(
        "--device", required=True, help="Hardware description for the run record"
    )
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=2)
    benchmark(parser.parse_args())


if __name__ == "__main__":
    main()
