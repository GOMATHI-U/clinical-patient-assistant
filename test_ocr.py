from dotenv import load_dotenv
load_dotenv()

import os
print("Tesseract path:", os.getenv("TESSERACT_CMD"))

import fitz
from pathlib import Path
from app.document import extract_document

# Convert our working PDF into an image
pdf = fitz.open("sample_report.pdf")
pix = pdf[0].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
pix.save("sample_report_scan.png")
pdf.close()

# Create a scanned PDF containing only the image
scanned_pdf = fitz.open()
page = scanned_pdf.new_page(width=pix.width, height=pix.height)
page.insert_image(page.rect, filename="sample_report_scan.png")
scanned_pdf.save("sample_scanned.pdf")
scanned_pdf.close()

# Test OCR on the PNG image
for filename in ["sample_report_scan.png", "sample_scanned.pdf"]:
    print(f"\n{'=' * 15} {filename} {'=' * 15}")

    text, route = extract_document(
        filename,
        Path(filename).read_bytes()
    )

    print("Extraction route:", route)
    print("Extracted text:")
    print(text)
