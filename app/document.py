from pathlib import Path
import io
import os
import fitz
import pytesseract
from PIL import Image
from docx import Document

SUPPORTED = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

def _ocr_image(image: Image.Image) -> str:
    cmd = os.getenv("TESSERACT_CMD")
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    return pytesseract.image_to_string(image)

def extract_document(filename: str, data: bytes) -> tuple[str, str]:
    """Return (extracted_text, extraction_route). OCR is used as a fallback for scanned PDFs."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type: {ext}")

    if ext == ".pdf":
        doc = fitz.open(stream=data, filetype="pdf")
        pages = []
        routes = []
        for page in doc:
            text = page.get_text("text").strip()
            if len(text) >= 30:
                pages.append(text)
                routes.append("digital PDF text extraction")
            else:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                pages.append(_ocr_image(image).strip())
                routes.append("OCR on scanned PDF page")
        doc.close()
        return "\n\n".join(pages).strip(), " + ".join(sorted(set(routes))) or "PDF extraction"

    if ext == ".docx":
        doc = Document(io.BytesIO(data))
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        for table in doc.tables:
            for row in table.rows:
                text += "\n" + " | ".join(cell.text for cell in row.cells)
        return text.strip(), "DOCX text extraction"

    image = Image.open(io.BytesIO(data)).convert("RGB")
    return _ocr_image(image).strip(), "OCR on image"

def split_into_chunks(text: str, max_chars: int = 1100) -> list[str]:
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(current) + len(para) + 1 > max_chars and current:
            chunks.append(current)
            current = para
        else:
            current = f"{current}\n{para}".strip()
    if current:
        chunks.append(current)
    return chunks or [text[:max_chars]]
