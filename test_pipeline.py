
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# STEP 1: Load environment variables
load_dotenv()

# STEP 2: Allow imports from app/
APP_DIR = Path(__file__).resolve().parent / "app"
sys.path.insert(0, str(APP_DIR))

from document import extract_document
from clinical import (
    get_client,
    extract_clinical_facts,
    generate_patient_explanation
)

# STEP 3: Configuration
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

if not MODEL:
    raise ValueError("GEMINI_MODEL is missing from .env")


# STEP 4: Document extraction
file_path = Path("sample_scanned.pdf")

if not file_path.exists():
    raise FileNotFoundError(file_path)

report_text, extraction_route = extract_document(
    file_path.name,
    file_path.read_bytes()
)

print("\n========== DOCUMENT EXTRACTION ==========")
print("Route:", extraction_route)
print(report_text)


# STEP 5: Gemini connection
client = get_client(API_KEY)


# STEP 6: Clinical fact extraction
extraction = extract_clinical_facts(
    client,
    MODEL,
    report_text
)

print("\n========== CLINICAL FACTS ==========")

for index, fact in enumerate(extraction.facts, start=1):
    print(f"\nFact {index}")
    print("Category:", fact.category)
    print("Name:", fact.name)
    print("Value:", fact.value)
    print("Unit:", fact.unit)
    print("Date:", fact.date)
    print("Reference Range:", fact.reference_range)
    print("Medication Dose:", fact.medication_dose)
    print("Medication Frequency:", fact.medication_frequency)
    print("Polarity:", fact.polarity)
    print("Certainty:", fact.certainty)
    print("Context:", fact.context)
    print("Evidence:", fact.evidence_quote)


# STEP 7: Display uncertainties
print("\n========== UNCERTAINTIES ==========")

if extraction.uncertainties:
    for uncertainty in extraction.uncertainties:
        print("-", uncertainty)
else:
    print("No uncertainties reported by the extraction model.")


# STEP 8: Generate patient-friendly explanation
explanation = generate_patient_explanation(
    client,
    MODEL,
    report_text,
    extraction
)

print("\n========== PATIENT-FRIENDLY EXPLANATION ==========")
print(explanation.explanation)

print("\n========== SUMMARY ==========")
print(explanation.summary)

print("\n========== GLOSSARY ==========")

for item in explanation.glossary:
    print(f"{item.term}: {item.definition}")
        
print("\n========== LIMITATIONS ==========")

for limitation in explanation.limitations:
    print("-", limitation)


# STEP 9: Save structured extraction
output_path = Path("extraction_result.json")

output_path.write_text(
    extraction.model_dump_json(indent=4),
    encoding="utf-8"
)

print("\nSaved structured output to:", output_path)
