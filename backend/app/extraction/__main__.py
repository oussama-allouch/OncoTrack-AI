import argparse
import json
import sys
from pathlib import Path

import pymupdf

from ..document_processing import process_document
from .regex import extract_regex


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract evidence-backed findings with French regular expressions."
    )
    parser.add_argument("document", type=Path)
    parser.add_argument(
        "--document-id", help="Source identifier, defaults to the file stem"
    )
    parser.add_argument("--ocr-language", default="fra")
    parser.add_argument("--force-ocr", action="store_true")
    args = parser.parse_args()
    pymupdf.set_messages(stream=sys.stderr)
    try:
        document = process_document(
            args.document, ocr_language=args.ocr_language, force_ocr=args.force_ocr
        )
        result = extract_regex(document, args.document_id or args.document.stem)
    except ValueError as error:
        parser.exit(1, f"Extraction failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
