
from pathlib import Path
import io
import os
import re

import fitz
import pytesseract

from PIL import Image, ImageOps, ImageEnhance
from docx import Document


SUPPORTED = {
    ".pdf",
    ".docx",
    ".txt",
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp"
}


def _configure_tesseract():
    """Configure Tesseract executable when a custom path is supplied."""
    cmd = os.getenv("TESSERACT_CMD")

    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd


def _preprocess_image(image: Image.Image) -> Image.Image:
    """
    Basic OCR preprocessing.
    Preserve the original image dimensions and improve contrast.
    """

    image = ImageOps.exif_transpose(image)
    image = image.convert("L")

    image = ImageOps.autocontrast(image)
    image = ImageEnhance.Contrast(image).enhance(1.5)

    return image


def _ocr_image(image: Image.Image) -> str:
    """Extract text from an image using Tesseract OCR."""

    _configure_tesseract()

    processed = _preprocess_image(image)

    text = pytesseract.image_to_string(
        processed,
        config="--psm 3"
    )

    return text.strip()


def _extract_pdf(data: bytes) -> tuple[str, str]:
    """
    Extract text page by page.
    Use OCR when a page has insufficient selectable text.
    """

    doc = fitz.open(stream=data, filetype="pdf")

    pages = []
    routes = set()

    try:
        for page_number, page in enumerate(doc, start=1):

            text = page.get_text("text").strip()

            if len(text) >= 30:
                pages.append(
                    f"[Page {page_number}]\n{text}"
                )
                routes.add("Digital PDF text extraction")

            else:
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                image = Image.open(
                    io.BytesIO(pix.tobytes("png"))
                )

                ocr_text = _ocr_image(image)

                pages.append(
                    f"[Page {page_number}]\n{ocr_text}"
                )

                routes.add("Scanned PDF OCR")

    finally:
        doc.close()

    extracted_text = "\n\n".join(pages).strip()

    return extracted_text, " + ".join(sorted(routes))


def _extract_docx(data: bytes) -> str:
    """Extract paragraphs and tables from DOCX documents."""

    doc = Document(io.BytesIO(data))

    sections = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()

        if text:
            sections.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]

            sections.append(" | ".join(cells))

    return "\n".join(sections).strip()


def extract_document(
    filename: str,
    data: bytes
) -> tuple[str, str]:
    """
    Main document processing function.

    Returns:
        extracted_text
        extraction_route
    """

    ext = Path(filename).suffix.lower()

    if ext not in SUPPORTED:
        raise ValueError(
            f"Unsupported file type: {ext}"
        )

    if not data:
        raise ValueError("Uploaded document is empty.")

    if ext == ".pdf":
        return _extract_pdf(data)

    if ext == ".docx":
        text = _extract_docx(data)

        if not text:
            raise ValueError(
                "No readable text was found in the DOCX document."
            )

        return text, "DOCX text extraction"

    if ext == ".txt":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("utf-8", errors="replace")

        if not text.strip():
            raise ValueError("No readable text found in TXT file.")

        return text.strip(), "TXT text extraction"

    try:
        image = Image.open(io.BytesIO(data))
        image.load()
        text = _ocr_image(image)

    except Exception as exc:
        raise ValueError(
            f"Unable to process image: {exc}"
        ) from exc

    if not text:
        raise ValueError(
            "OCR could not identify readable text in the image."
        )

    return text, "Image OCR"


def split_into_chunks(
    text: str,
    max_chars: int = 1100
) -> list[str]:
    """
    Split extracted text into chunks without exceeding max_chars.
    Preserve paragraph order.
    """

    if not text or not text.strip():
        return []

    if max_chars <= 0:
        raise ValueError("max_chars must be greater than zero.")

    paragraphs = [
        p.strip()
        for p in text.splitlines()
        if p.strip()
    ]

    chunks = []
    current = ""

    for paragraph in paragraphs:

        while len(paragraph) > max_chars:

            if current:
                chunks.append(current)
                current = ""

            chunks.append(paragraph[:max_chars])
            paragraph = paragraph[max_chars:]

        if not paragraph:
            continue

        candidate = (
            f"{current}\n{paragraph}".strip()
            if current
            else paragraph
        )

        if len(candidate) > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks
