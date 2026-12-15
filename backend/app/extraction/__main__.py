import argparse
import json
import sys
from pathlib import Path

import pymupdf

from ..document_processing import process_document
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
    parser.add_argument(
        "--ner-model", type=Path, help="Path to a trained spaCy NER model"
    )
    args = parser.parse_args()
    pymupdf.set_messages(stream=sys.stderr)
    try:
        document = process_document(
            args.document, ocr_language=args.ocr_language, force_ocr=args.force_ocr
        )
        document_id = args.document_id or args.document.stem
        if args.ner_model is None:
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
