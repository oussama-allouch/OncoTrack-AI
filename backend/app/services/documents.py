"""Store source bytes and their normalized page coordinates transactionally."""

from dataclasses import asdict
from hashlib import sha256
from math import isfinite
from os import getenv
from pathlib import Path
from threading import Lock
from uuid import uuid4

import pymupdf
from sqlalchemy.orm import Session

from ..api.errors import ApiError
from ..data import clinical
from ..document_processing import (
    DocumentProcessingError,
    ProcessedDocument,
    ProcessedPage,
    process_bytes,
)
from ..document_processing.processor import MAX_FILE_BYTES, MAX_PAGES
from ..document_processing.text import LineSpan
from ..models import Examination, MedicalDocument


processing_lock = Lock()
DEFAULT_DATASET = Path(__file__).resolve().parents[3] / "data/generated"


def validate_upload(filename: str, media_type: str) -> None:
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".txt"}:
        raise ApiError(415, "Only PDF and TXT documents are supported")
    expected = "application/pdf" if suffix == ".pdf" else "text/plain"
    if media_type.split(";", 1)[0].strip().lower() not in {
        expected,
        "application/octet-stream",
    }:
        raise ApiError(415, "Content-Type does not match the document extension")


def _process(content: bytes, filename: str) -> ProcessedDocument:
    if not processing_lock.acquire(blocking=False):
        raise ApiError(503, "Document processor busy; retry later")
    try:
        result = process_bytes(content, filename)
        if any("\x00" in page.raw_text or "\x00" in page.text for page in result.pages):
            raise DocumentProcessingError("NUL character in extracted text")
        return result
    except DocumentProcessingError:
        raise ApiError(
            422, "Document could not be processed as a valid PDF or TXT"
        ) from None
    finally:
        processing_lock.release()


def _format(document: ProcessedDocument) -> str:
    if document.format == "txt":
        return "txt"
    return (
        "scanned_pdf"
        if any(page.source == "ocr" for page in document.pages)
        else "digital_pdf"
    )


def upload(
    db: Session,
    examination_id: int,
    filename: str,
    content: bytes,
    media_type: str,
    actor: int,
) -> MedicalDocument:
    clinical.required(db, Examination, examination_id)
    validate_upload(filename, media_type)
    document = _process(content, filename)
    key = uuid4().hex
    row = MedicalDocument(
        code=f"DOC-{key}",
        examination_id=examination_id,
        filename=filename,
        storage_key=f"db:{key}",
        format=_format(document),
        size_bytes=len(content),
        sha256=document.sha256,
        processing_status="processed",
        file_content=content,
        processed_payload=asdict(document),
    )
    return clinical.persist(db, row, actor, "upload_document", "document")


def source_bytes(row: MedicalDocument) -> bytes:
    content = row.file_content
    if content is None:
        # Seeded documents retain their original dataset-relative storage keys.
        # Never follow an arbitrary path or substitute canonical annotation text.
        if not row.examination.patient.is_synthetic or row.storage_key.startswith(
            "db:"
        ):
            raise ApiError(409, "Source file unavailable")
        root = Path(getenv("ONCOTRACK_DATASET_DIR", str(DEFAULT_DATASET))).resolve()
        try:
            relative = Path(row.storage_key)
            path = (root / relative).resolve()
            if (
                relative.is_absolute()
                or not path.is_relative_to(root)
                or not path.is_file()
            ):
                raise OSError
            with path.open("rb") as stream:
                content = stream.read(MAX_FILE_BYTES + 1)
        except (OSError, ValueError):
            raise ApiError(409, "Source file unavailable") from None
    if (
        len(content) > MAX_FILE_BYTES
        or len(content) != row.size_bytes
        or sha256(content).hexdigest() != row.sha256
    ):
        raise ApiError(409, "Source document fingerprint mismatch")
    return content


def preview_page(row: MedicalDocument, page_number: int) -> bytes:
    """Render a verified PDF page into a bounded, non-interactive PNG."""
    if row.format not in {"digital_pdf", "scanned_pdf"}:
        raise ApiError(415, "Visual preview requires a PDF document")
    content = source_bytes(row)
    # A canceled browser request may still be finishing its short render.
    # Wait briefly for that render while keeping long OCR work bounded.
    if not processing_lock.acquire(timeout=3):
        raise ApiError(503, "Document processor busy; retry later")
    try:
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            if pdf.needs_pass or not 1 <= pdf.page_count <= MAX_PAGES:
                raise ApiError(422, "PDF cannot be previewed")
            if not 1 <= page_number <= pdf.page_count:
                raise ApiError(404, "PDF page not found")
            page = pdf[page_number - 1]
            longest = max(page.rect.width, page.rect.height)
            if not isfinite(longest) or longest <= 0:
                raise ApiError(422, "Invalid PDF page dimensions")
            scale = min(2.0, 1600 / longest)
            matrix = pymupdf.Matrix(scale, scale)
            bounds = (page.rect * matrix).irect
            if not (0 < bounds.width <= 1602 and 0 < bounds.height <= 1602):
                raise ApiError(422, "Invalid PDF page dimensions")
            return page.get_pixmap(
                matrix=matrix, colorspace=pymupdf.csRGB, alpha=False, annots=False
            ).tobytes("png")
    except (RuntimeError, ValueError, OverflowError):
        raise ApiError(422, "PDF page could not be rendered") from None
    finally:
        processing_lock.release()


def reconstruct(row: MedicalDocument) -> ProcessedDocument:
    payload = row.processed_payload
    if row.processing_status != "processed" or payload is None:
        raise ApiError(409, "Process the source document first")
    if payload["sha256"] != row.sha256:
        raise ApiError(409, "Processed document fingerprint mismatch")
    pages = tuple(
        ProcessedPage(
            page["page"],
            page["source"],
            page["raw_text"],
            page["text"],
            tuple(LineSpan(**span) for span in page["lines"]),
        )
        for page in payload["pages"]
    )
    return ProcessedDocument(payload["format"], payload["sha256"], pages)


def process_existing(db: Session, document_id: int, actor: int) -> dict:
    row = clinical.lock_document(db, document_id)
    if row.processing_status == "processed" and row.processed_payload is not None:
        return asdict(reconstruct(row))
    content = source_bytes(row)
    try:
        processed = _process(content, row.filename)
    except ApiError as error:
        if error.status_code == 422:
            row.processing_status = "failed"
            clinical.persist(db, row, actor, "process_document_failed", "document")
        raise
    row.file_content = content
    row.processed_payload = asdict(processed)
    row.processing_status = "processed"
    # Preserve the original dataset's format label for already-seeded records.
    clinical.persist(db, row, actor, "process_document", "document")
    return asdict(processed)
