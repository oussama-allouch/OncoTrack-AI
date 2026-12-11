from io import BytesIO
from pathlib import Path
from random import Random

import reportlab
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas


FONT_FILE = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"


def write_digital_pdf(canvas: Canvas, text: str) -> None:
    page_width, page_height = A4
    y = page_height - 56
    for line in text.splitlines():
        if line:
            width = stringWidth(line, "Helvetica", 11)
            size = min(11, 11 * (page_width - 96) / width)
            canvas.setFont("Helvetica", size)
            canvas.drawString(48, y, line)
        y -= 18


def write_scanned_pdf(canvas: Canvas, text: str, random: Random) -> None:
    pixels_per_point = 2.5
    width, height = (round(dimension * pixels_per_point) for dimension in A4)
    image = Image.new("L", (width, height), 247)
    draw = ImageDraw.Draw(image)
    base_size = 27
    font = ImageFont.truetype(str(FONT_FILE), base_size)
    y = 118
    for line in text.splitlines():
        if line:
            max_width = width - 190
            line_width = font.getlength(line)
            line_font = font
            if line_width > max_width:
                line_font = ImageFont.truetype(
                    str(FONT_FILE), int(base_size * max_width / line_width)
                )
            draw.text((95, y), line, fill=38, font=line_font)
        y += 45

    image = image.rotate(
        random.uniform(-1.1, 1.1), Image.Resampling.BICUBIC, fillcolor=247
    )
    image = image.filter(ImageFilter.GaussianBlur(random.uniform(0.35, 0.75)))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=random.randint(77, 90))
    buffer.seek(0)
    canvas.drawImage(ImageReader(buffer), 0, 0, *A4)


def write_document(path: Path, document_format: str, text: str, scan_seed: int) -> None:
    if document_format == "txt":
        path.write_text(text, encoding="utf-8", newline="\n")
        return

    canvas = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(f"OncoTrack AI - {path.stem}")
    canvas.setAuthor("OncoTrack AI - synthetic data")
    if document_format == "scanned_pdf":
        write_scanned_pdf(canvas, text, Random(scan_seed))
    else:
        write_digital_pdf(canvas, text)
    canvas.showPage()
    canvas.save()
