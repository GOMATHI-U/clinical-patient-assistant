# Intelligent Clinical Information Extraction and Patient Assistance System

A technology-independent research prototype implemented with Python and Streamlit.

## Research contribution

The prototype follows an **Extract → Structure → Simplify → Verify → Present** workflow.
Its distinguishing mechanism is a fact-preservation and evidence-traceability layer:
clinical facts are extracted with source quotations, generated explanations are checked
for potentially omitted numerical tokens, and document-grounded Q&A displays supporting
report excerpts.

This is an experimental prototype. Automated checks do not establish medical correctness.

## 1. Requirements

- Python 3.11 recommended
- A Google Gemini API key
- Tesseract OCR installed locally for scanned documents and image files
- Internet access for Gemini API requests

Install Tesseract:
- Windows: install the Tesseract OCR application and add its installation folder to PATH.
- macOS: `brew install tesseract`
- Ubuntu/Debian: `sudo apt install tesseract-ocr`

## 2. Setup

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then add your API key:

```text
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
```

On Windows, if Tesseract is not on PATH, set `TESSERACT_CMD` in `.env`.

## 3. Run

From the project root:

```bash
streamlit run app/main.py
```

## 4. Supported input

- PDF (digital text extraction; OCR fallback for pages with little/no extractable text)
- DOCX
- PNG, JPG/JPEG, TIFF, BMP (OCR)

## 5. Current modules

1. Document acquisition and text extraction
2. Text preprocessing (initial baseline)
3. Clinical information extraction into validated JSON structures
4. LLM-generated explanation, summary and glossary
5. TF-IDF report passage retrieval for document-based Q&A
6. Numeric-token preservation checks and evidence-quote checks
7. FRE and LIX readability assessment
8. JSON export

## 6. Important research limitations and next development tasks

- The current numeric-token checker is a baseline. It can flag dates, identifiers or irrelevant numbers and can miss semantic changes. Improve it by comparing typed clinical facts (test, value, unit, date, context) rather than all numbers in the report.
- Evidence-quote matching is exact-text matching and may fail when OCR introduces character errors.
- TF-IDF retrieval is a lightweight baseline. For longer or varied reports, evaluate sentence embeddings and compare retrieval quality.
- Q&A quotations are model-returned quotations and should be checked against the retrieved excerpts before display in the next iteration.
- Clinical entity extraction needs a manually annotated evaluation dataset and domain review.
- Add unit-aware comparison, negation handling, reference-range association, and explicit preservation checks for medication names.
- FRE and LIX are readability proxies, not patient comprehension measures.
- Do not claim the system detects all hallucinations or guarantees accuracy.
- Do not use identifiable patient records with an external API without appropriate authorisation, consent and privacy safeguards.

## 7. Evaluation plan

Create a small, manually annotated, de-identified or synthetic test set. For each report,
record the expected test names, values, units, medications and reported findings.
Compare extracted entities against this reference set using precision, recall and F1.
Separately assess generated explanations for:
- numerical value preservation
- unit preservation
- medication-name preservation
- finding/negation preservation
- unsupported statements
- omission of important facts

Report readability scores separately. If claiming improved patient comprehension,
conduct an appropriate user evaluation with ethics and supervision.

## 8. Suggested demo flow

1. Upload a synthetic digital PDF.
2. Show extracted source text.
3. Run clinical information extraction and inspect evidence quotations.
4. Generate explanation, summary and glossary.
5. Show validation flags and readability scores.
6. Ask a question whose answer is present in the report.
7. Ask a question whose answer is absent and demonstrate abstention.
8. Download the JSON result.

## Safety

This is an educational prototype for understanding report text. It does not diagnose,
recommend treatment, or replace a qualified healthcare professional. Use synthetic or
properly de-identified reports for demonstrations.
