import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import pymupdf

from . import DocumentProcessingError, process_document


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Read a local PDF or TXT report and emit page text as JSON."
    )
    parser.add_argument("document", type=Path)
    parser.add_argument(
        "--ocr-language",
        default="fra",
        help="Tesseract language code or + separated codes",
    )
    parser.add_argument(
        "--force-ocr",
        action="store_true",
        help="Run OCR on non-empty PDF pages even if they have a text layer",
    )
    args = parser.parse_args()
    pymupdf.set_messages(stream=sys.stderr)
    try:
        result = process_document(
            args.document, ocr_language=args.ocr_language, force_ocr=args.force_ocr
        )
    except DocumentProcessingError as error:
        parser.exit(1, f"Document processing failed: {error}\n")
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
