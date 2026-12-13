import codecs
import os
import re
import subprocess
from hashlib import sha256
from pathlib import Path

import pymupdf

from .text import PageSource, ProcessedDocument, ProcessedPage, normalize_page


MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_PAGES = 100
MAX_TEXT_CHARACTERS = 1_000_000
MAX_OCR_PIXELS = 16_000_000
OCR_DPI = 300
OCR_TIMEOUT_SECONDS = 30
SUPPORTED_SUFFIXES = {".pdf", ".txt"}


class DocumentProcessingError(ValueError):
    """The document could not be converted to page text."""


def process_document(
    path: Path, *, ocr_language: str = "fra", force_ocr: bool = False
) -> ProcessedDocument:
    """Read a local report with an input size bound."""
    _validate_suffix(path.suffix.lower())
    if not path.is_file():
        raise DocumentProcessingError("Expected a readable local file")
    try:
        with path.open("rb") as stream:
            content = stream.read(MAX_FILE_BYTES + 1)
    except OSError as error:
        raise DocumentProcessingError("Could not read the local file") from error
    return process_bytes(
        content, path.name, ocr_language=ocr_language, force_ocr=force_ocr
    )


def process_bytes(
    content: bytes, filename: str, *, ocr_language: str = "fra", force_ocr: bool = False
) -> ProcessedDocument:
    """Convert PDF or TXT bytes into page-local evidence coordinates."""
    suffix = Path(filename).suffix.lower()
    _validate_suffix(suffix)
    if not content:
        raise DocumentProcessingError("The document is empty")
    if len(content) > MAX_FILE_BYTES:
        raise DocumentProcessingError(f"The document exceeds {MAX_FILE_BYTES} bytes")
    digest = sha256(content).hexdigest()

    if suffix == ".txt":
        if content.startswith(b"%PDF-"):
            raise DocumentProcessingError(
                "The document content is PDF but the extension is TXT"
            )
        raw_text = _decode_txt(content)
        _check_text_size(len(raw_text))
        return ProcessedDocument(
            "txt", digest, (normalize_page(raw_text, None, "txt"),)
        )

    if not content.startswith(b"%PDF-"):
        raise DocumentProcessingError("The document does not have a valid PDF header")
    if not re.fullmatch(r"[a-z][a-z0-9_]*(?:\+[a-z][a-z0-9_]*)*", ocr_language):
        raise DocumentProcessingError("Invalid Tesseract language code")
    return ProcessedDocument("pdf", digest, _read_pdf(content, ocr_language, force_ocr))


def _validate_suffix(suffix: str) -> None:
    if suffix not in SUPPORTED_SUFFIXES:
        raise DocumentProcessingError("Expected a .pdf or .txt file")


def _decode_txt(content: bytes) -> str:
    encoding = "utf-8"
    if content.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = "utf-16"
    try:
        text = content.decode(encoding)
    except UnicodeDecodeError as error:
        raise DocumentProcessingError(
            "Expected UTF-8 or BOM-marked UTF-16 text"
        ) from error
    if re.search(r"[\x00-\x08\x0e-\x1b\x1f]", text):
        raise DocumentProcessingError(
            "The TXT document contains binary control characters"
        )
    return text


def _check_text_size(size: int) -> None:
    if size > MAX_TEXT_CHARACTERS:
        raise DocumentProcessingError(
            f"Extracted text exceeds {MAX_TEXT_CHARACTERS} characters"
        )


def _read_pdf(
    content: bytes, language: str, force_ocr: bool
) -> tuple[ProcessedPage, ...]:
    pages: list[ProcessedPage] = []
    text_size = 0
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            if document.needs_pass:
                raise DocumentProcessingError("The PDF requires a password")
            if not 1 <= document.page_count <= MAX_PAGES:
                raise DocumentProcessingError(
                    f"The PDF must contain between 1 and {MAX_PAGES} pages"
                )
            for number, page in enumerate(document, start=1):
                raw_text, source = _read_pdf_page(page, language, force_ocr)
                text_size += len(raw_text)
                _check_text_size(text_size)
                pages.append(normalize_page(raw_text, number, source))
    except DocumentProcessingError:
        raise
    except (RuntimeError, ValueError) as error:
        raise DocumentProcessingError(
            f"Could not read PDF page {len(pages) + 1}"
        ) from error
    return tuple(pages)


def _read_pdf_page(
    page: pymupdf.Page, language: str, force_ocr: bool
) -> tuple[str, PageSource]:
    if not force_ocr:
        raw_text = page.get_text("text", sort=True)
        if any(character.isalnum() for character in raw_text):
            return raw_text, "pdf_text"
    if not page.get_bboxlog():
        return "", "empty"

    try:
        return _ocr_page(page, language), "ocr"
    except DocumentProcessingError as error:
        raise DocumentProcessingError(
            f"OCR on page {page.number + 1}: {error}"
        ) from error


def _ocr_page(page: pymupdf.Page, language: str) -> str:
    scale = OCR_DPI / 72
    bounds = (page.rect * pymupdf.Matrix(scale, scale)).irect
    if not 0 < bounds.width * bounds.height <= MAX_OCR_PIXELS:
        raise DocumentProcessingError(
            f"the page exceeds the {MAX_OCR_PIXELS}-pixel raster limit"
        )
    image = page.get_pixmap(
        dpi=OCR_DPI, colorspace=pymupdf.csGRAY, alpha=False, annots=False
    )
    executable = os.getenv("TESSERACT_CMD") or "tesseract"
    try:
        result = subprocess.run(
            [executable, "stdin", "stdout", "-l", language, "--dpi", str(OCR_DPI)],
            input=image.tobytes("png"),
            capture_output=True,
            timeout=OCR_TIMEOUT_SECONDS,
            check=True,
        )
    except subprocess.TimeoutExpired as error:
        raise DocumentProcessingError(
            f"Tesseract exceeded {OCR_TIMEOUT_SECONDS} seconds"
        ) from error
    except subprocess.CalledProcessError as error:
        raise DocumentProcessingError(
            f"Tesseract exited with status {error.returncode}. Check the {language} language data"
        ) from error
    except OSError as error:
        raise DocumentProcessingError(
            "could not start Tesseract. Check PATH or TESSERACT_CMD"
        ) from error
    try:
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise DocumentProcessingError("Tesseract returned invalid UTF-8") from error
