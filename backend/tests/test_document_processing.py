import json
import os
import subprocess
from hashlib import sha256
from pathlib import Path

import pymupdf
import pytest

from app.document_processing import (
    DocumentProcessingError,
    process_bytes,
    process_document,
)
from app.document_processing import processor


EXAMPLES = Path(__file__).resolve().parents[2] / "data/synthetic/examples"
DIGITAL_PDF = EXAMPLES / "DOC-P014-E02.pdf"
SCANNED_PDF = EXAMPLES / "DOC-P006-E02.pdf"


def _assert_line_positions(page):
    previous_end = previous_raw_end = 0
    for span in page.lines:
        assert previous_end <= span.start < span.end <= len(page.text)
        assert previous_raw_end <= span.raw_start < span.raw_end <= len(page.raw_text)
        assert page.text[span.start : span.end] in page.text.splitlines()
        previous_end, previous_raw_end = span.end, span.raw_end


def test_txt_preserves_reference_and_evidence_offsets():
    path = EXAMPLES / "DOC-P051-E02.txt"
    document = process_document(path)
    page = document.pages[0]
    assert document.format == "txt"
    assert document.sha256 == sha256(path.read_bytes()).hexdigest()
    assert page.page is None and page.source == "txt"
    annotations = (
        (EXAMPLES / "annotations.jsonl").read_text(encoding="utf-8").splitlines()
    )
    annotation = next(
        item for item in map(json.loads, annotations) if item["path"] == path.name
    )
    assert page.text == annotation["text"]
    for lesion in annotation["extraction"]["lesions"]:
        for span in lesion["source_evidence"].values():
            assert page.evidence(span["start"], span["end"]) == span
    _assert_line_positions(page)


def test_normalizes_unicode_and_line_endings_without_changing_the_measurement():
    raw_text = "\ufeff\r\n  Le\u0301sion\tde\u202f12,5\u00a0mm\r\n\r\n\r\n  Axe 20 × 10 mm  \r\n"
    page = process_bytes(raw_text.encode(), "example.TXT").pages[0]
    assert page.raw_text == raw_text
    assert page.text == "Lésion de 12,5 mm\n\nAxe 20 × 10 mm\n"
    assert process_bytes(page.text.encode(), "roundtrip.txt").pages[0].text == page.text
    first_line, second_line = page.lines
    assert (
        raw_text[first_line.raw_start : first_line.raw_end]
        == "  Le\u0301sion\tde\u202f12,5\u00a0mm"
    )
    assert page.evidence(second_line.start, second_line.end)["text"] == "Axe 20 × 10 mm"
    _assert_line_positions(page)
    with pytest.raises(ValueError, match="non-empty span"):
        page.evidence(3, len(page.text) + 1)


def test_reads_bom_marked_utf16():
    page = process_bytes("Nodule de 8 mm.\r\n".encode("utf-16"), "example.txt").pages[0]
    assert page.text == "Nodule de 8 mm.\n"


def test_reads_selectable_pdf_without_invoking_tesseract(monkeypatch):
    monkeypatch.setenv("TESSERACT_CMD", "missing-day05-ocr-executable")
    document = process_document(DIGITAL_PDF)
    (page,) = document.pages
    assert document.format == "pdf"
    assert page.page == 1 and page.source == "pdf_text"
    assert "Ce foyer a disparu au bilan courant." in page.text
    start = page.text.index("45 mm")
    assert page.evidence(start, start + 5) == {
        "page": 1,
        "start": start,
        "end": start + 5,
        "text": "45 mm",
    }
    _assert_line_positions(page)


def test_real_french_ocr_for_mixed_pdf_with_blank_page():
    try:
        languages = subprocess.run(
            [os.getenv("TESSERACT_CMD") or "tesseract", "--list-langs"],
            capture_output=True,
            check=True,
            timeout=5,
            text=True,
        ).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        pytest.skip("Requires Tesseract with the French language data")
    if "fra" not in languages:
        pytest.skip("Requires the French Tesseract language data (fra)")

    with (
        pymupdf.open() as mixed,
        pymupdf.open(DIGITAL_PDF) as digital,
        pymupdf.open(SCANNED_PDF) as scan,
    ):
        mixed.insert_pdf(digital)
        mixed.insert_pdf(scan)
        mixed.new_page()
        document = process_bytes(mixed.tobytes(), "mixed.pdf")

    assert [page.page for page in document.pages] == [1, 2, 3]
    assert [page.source for page in document.pages] == ["pdf_text", "ocr", "empty"]
    ocr_page = document.pages[1]
    assert "P006" in ocr_page.text and "1,1 cm" in ocr_page.text
    assert "nouvelle lésion signalée" in ocr_page.text.lower()
    assert document.pages[2].text == ""
    _assert_line_positions(ocr_page)
    start = ocr_page.text.index("1,1 cm")
    assert ocr_page.evidence(start, start + 6)["page"] == 2


def test_force_ocr_overrides_a_selectable_text_layer(monkeypatch):
    def ocr(page, language):
        assert page.number == 0 and language == "fra+eng"
        return " Résultat OCR \r\n"

    monkeypatch.setattr(processor, "_ocr_page", ocr)
    page = process_document(DIGITAL_PDF, ocr_language="fra+eng", force_ocr=True).pages[
        0
    ]
    assert page.source == "ocr"
    assert page.text == "Résultat OCR\n"


@pytest.mark.parametrize(
    ("content", "filename", "message"),
    [
        (b"report", "report.jpg", "Expected a .pdf or .txt"),
        (b"", "report.txt", "empty"),
        (b"\xff\x00", "report.txt", "Expected UTF-8"),
        (b"abc\x00def", "report.txt", "binary control characters"),
        (b"%PDF-1.7\n", "report.txt", "extension is TXT"),
        (b"report", "report.pdf", "valid PDF header"),
        (b"%PDF-1.7\ncorrupt", "report.pdf", "Could not read PDF"),
    ],
)
def test_rejects_invalid_documents(content, filename, message):
    with pytest.raises(DocumentProcessingError, match=message):
        process_bytes(content, filename)


def test_rejects_password_protected_pdf():
    with pymupdf.open() as pdf:
        pdf.new_page()
        data = pdf.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw="sample-only",
            owner_pw="sample-owner",
        )
    with pytest.raises(DocumentProcessingError, match="requires a password"):
        process_bytes(data, "protected.pdf")


def test_checks_document_and_render_limits(monkeypatch, tmp_path):
    monkeypatch.setattr(processor, "MAX_PAGES", 1)
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.new_page()
        with pytest.raises(DocumentProcessingError, match="between 1 and 1 pages"):
            process_bytes(pdf.tobytes(), "multipage.pdf")

    monkeypatch.setattr(processor, "MAX_OCR_PIXELS", 1)
    with pytest.raises(
        DocumentProcessingError, match="OCR on page 1:.*pixel raster limit"
    ):
        process_document(SCANNED_PDF)

    monkeypatch.setattr(processor, "MAX_TEXT_CHARACTERS", 4)
    with pytest.raises(DocumentProcessingError, match="text exceeds 4 characters"):
        process_bytes(b"12345", "report.txt")

    monkeypatch.setattr(processor, "MAX_FILE_BYTES", 4)
    local = tmp_path / "large.txt"
    local.write_bytes(b"12345")
    with pytest.raises(DocumentProcessingError, match="exceeds 4 bytes"):
        process_document(local)


def test_reports_missing_tesseract_for_scanned_page(monkeypatch):
    monkeypatch.setenv("TESSERACT_CMD", "missing-day05-ocr-executable")
    with pytest.raises(
        DocumentProcessingError, match="OCR on page 1: could not start Tesseract"
    ):
        process_document(SCANNED_PDF)


def test_reports_tesseract_timeout_with_page_number(monkeypatch):
    def timeout(args, **kwargs):
        assert kwargs["input"].startswith(b"\x89PNG")
        assert kwargs["timeout"] == processor.OCR_TIMEOUT_SECONDS
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr(processor.subprocess, "run", timeout)
    with pytest.raises(
        DocumentProcessingError, match="OCR on page 1: Tesseract exceeded"
    ):
        process_document(SCANNED_PDF)
