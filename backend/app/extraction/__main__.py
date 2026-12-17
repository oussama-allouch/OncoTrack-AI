import argparse
import json
import sys
from os import getenv
from pathlib import Path

import pymupdf

from ..document_processing import process_document
from .llm import extract_llm
from .llm_client import DEFAULT_URL, LocalLlmClient
from .ner import extract_ner
from .regex import extract_regex


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract evidence-backed findings from French medical reports."
    )
    parser.add_argument("document", type=Path)
    parser.add_argument(
        "--document-id", help="Source identifier, defaults to the file stem"
    )
    parser.add_argument("--ocr-language", default="fra")
    parser.add_argument("--force-ocr", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--ner-model", type=Path, help="Path to a trained spaCy NER model"
    )
    mode.add_argument(
        "--llm", action="store_true", help="Extract with a configured local LLM"
    )
    mode.add_argument(
        "--rag-model",
        type=Path,
        help="Extract with a local LLM and Model2Vec retrieval",
    )
    args = parser.parse_args()
    pymupdf.set_messages(stream=sys.stderr)
    try:
        document = process_document(
            args.document, ocr_language=args.ocr_language, force_ocr=args.force_ocr
        )
        document_id = args.document_id or args.document.stem
        if args.llm or args.rag_model is not None:
            client = LocalLlmClient(
                model=getenv("ONCOTRACK_LLM_MODEL", ""),
                url=getenv("ONCOTRACK_LLM_URL", DEFAULT_URL),
                timeout=float(getenv("ONCOTRACK_LLM_TIMEOUT", "120")),
            )
            retrieve = None
            if args.rag_model is not None:
                try:
                    from ..knowledge.retrieval import KnowledgeIndex
                except ModuleNotFoundError as error:
                    if error.name not in {"faiss", "model2vec", "numpy"}:
                        raise
                    raise ValueError(
                        "Install backend/requirements-rag.txt to use retrieval"
                    ) from error
                retrieve = KnowledgeIndex.from_model(args.rag_model).search
            result = extract_llm(document, document_id, client, retrieve=retrieve)
        elif args.ner_model is None:
            result = extract_regex(document, document_id)
        else:
            try:
                import spacy
            except ModuleNotFoundError as error:
                if error.name != "spacy":
                    raise
                raise ValueError(
                    "Install backend/requirements-ner.txt to use NER"
                ) from error
            model = spacy.load(args.ner_model)
            if "ner" not in model.pipe_names:
                raise ValueError(
                    "The spaCy model must include an enabled ner component"
                )
            result = extract_ner(document, document_id, model)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Extraction failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
