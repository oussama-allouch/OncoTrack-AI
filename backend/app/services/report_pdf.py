"""Plain-text PDF rendering with page headers and searchable source excerpts."""

from textwrap import TextWrapper

import pymupdf

from ..api.errors import ApiError
from .documents import processing_lock


def render(report_id: int, content: str, review: str) -> bytes:
    if not processing_lock.acquire(timeout=3):
        raise ApiError(503, "Document processor busy; retry later")
    try:
        with pymupdf.open() as pdf:
            font = pymupdf.Font("cjk")
            width, height = pymupdf.paper_size("a4")
            wrapper = TextWrapper(width=82, replace_whitespace=False)
            lines = []
            for paragraph in (review + "\n\n" + content).expandtabs(4).splitlines():
                lines.extend(wrapper.wrap(paragraph) or [""])

            for start in range(0, len(lines), 50):
                page = pdf.new_page(width=width, height=height)
                font_name = "ReportText"
                page.insert_font(fontname=font_name, fontbuffer=font.buffer)
                page.insert_text(
                    (44, 47),
                    "OncoTrack AI  /  Recherche synthétique",
                    fontsize=14,
                    color=(0.03, 0.34, 0.30),
                    fontname=font_name,
                )
                page.draw_line((44, 59), (width - 44, 59), color=(0.15, 0.58, 0.51))
                y = 80
                for line in lines[start : start + 50]:
                    size = 10
                    length = font.text_length(line, fontsize=size)
                    if length > width - 88:
                        size *= (width - 88) / length
                    page.insert_text((44, y), line, fontsize=size, fontname=font_name)
                    y += 14
                page.insert_text(
                    (44, height - 37),
                    f"Synthèse #{report_id}  /  Page {page.number + 1}",
                    fontsize=9,
                    fontname=font_name,
                    color=(0.24, 0.34, 0.37),
                )
            pdf.set_metadata(
                {
                    "title": f"OncoTrack AI - Synthèse {report_id}",
                    "creator": "OncoTrack AI",
                }
            )
            pdf.subset_fonts()
            return pdf.tobytes(garbage=3, deflate=True)
    finally:
        processing_lock.release()
