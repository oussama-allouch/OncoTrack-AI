from dataclasses import dataclass
from typing import Literal
from unicodedata import normalize


PageSource = Literal["txt", "pdf_text", "ocr", "empty"]
LINE_ENDINGS = "\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029"


@dataclass(frozen=True)
class LineSpan:
    start: int
    end: int
    raw_start: int
    raw_end: int


@dataclass(frozen=True)
class ProcessedPage:
    page: int | None
    source: PageSource
    raw_text: str
    text: str
    lines: tuple[LineSpan, ...]

    def evidence(self, start: int, end: int) -> dict[str, int | str | None]:
        """Return a Day 02 evidence span in normalized page coordinates."""
        if not 0 <= start < end <= len(self.text):
            raise ValueError(
                "Evidence offsets must identify a non-empty span on this page"
            )
        return {
            "page": self.page,
            "start": start,
            "end": end,
            "text": self.text[start:end],
        }


@dataclass(frozen=True)
class ProcessedDocument:
    format: Literal["txt", "pdf"]
    sha256: str
    pages: tuple[ProcessedPage, ...]


def normalize_page(
    raw_text: str, page: int | None, source: PageSource
) -> ProcessedPage:
    pieces: list[str] = []
    spans: list[LineSpan] = []
    raw_start = 0
    normalized_start = 0
    blank_line = False
    for raw_line in raw_text.splitlines(keepends=True):
        content = raw_line.rstrip(LINE_ENDINGS)
        raw_end = raw_start + len(content)
        line = content.removeprefix("\ufeff") if raw_start == 0 else content
        line = " ".join(normalize("NFC", line).split())
        if line:
            if blank_line:
                pieces.append("\n")
                normalized_start += 1
            end = normalized_start + len(line)
            spans.append(LineSpan(normalized_start, end, raw_start, raw_end))
            pieces.append(line + "\n")
            normalized_start = end + 1
            blank_line = False
        elif pieces:
            blank_line = True
        raw_start += len(raw_line)

    return ProcessedPage(page, source, raw_text, "".join(pieces), tuple(spans))
