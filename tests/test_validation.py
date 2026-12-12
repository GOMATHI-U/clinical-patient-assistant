import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_DIR = PROJECT_ROOT / "app"

sys.path.insert(0, str(APP_DIR))

from schemas import ClinicalExtraction, ClinicalFact
from validation import validate_preservation

# Synthetic report
report_text = """
SAMPLE MEDICAL REPORT

Haemoglobin: 12 g/dL
WBC Count: 7500 cells/uL
Blood Glucose: 95 mg/dL

Impression: No evidence of acute infection.

Medication: Example Medicine
Dose: 500 mg
Frequency: Twice daily
"""

# Synthetic extracted facts
extraction = ClinicalExtraction(
    facts=[
        ClinicalFact(
            category="test_result",
            name="Haemoglobin",
            value="12",
            unit="g/dL",
            evidence_quote="Haemoglobin: 12 g/dL"
        ),
        ClinicalFact(
            category="test_result",
            name="WBC Count",
            value="7500",
            unit="cells/uL",
            evidence_quote="WBC Count: 7500 cells/uL"
        ),
        ClinicalFact(
            category="test_result",
            name="Blood Glucose",
            value="95",
            unit="mg/dL",
            evidence_quote="Blood Glucose: 95 mg/dL"
        ),
        ClinicalFact(
            category="finding",
            name="acute infection",
            polarity="negative",
            evidence_quote="No evidence of acute infection."
        ),
        ClinicalFact(
            category="medication",
            name="Example Medicine",
            medication_dose="500 mg",
            medication_frequency="Twice daily",
            evidence_quote=(
                "Medication: Example Medicine\n"
                "Dose: 500 mg\n"
                "Frequency: Twice daily"
            )
        )
    ]
)

# Test 1: Correct explanation
correct_explanation = """
The report shows Haemoglobin of 12 g/dL,
WBC Count of 7500 cells/uL,
and Blood Glucose of 95 mg/dL.

There is no evidence of acute infection.

The medication listed is Example Medicine,
with a dose of 500 mg, taken Twice daily.
"""

print("\n========== TEST 1: CORRECT EXPLANATION ==========")

result = validate_preservation(
    report_text,
    correct_explanation,
    extraction
)

print(result)


# Test 2: Missing medication details
incorrect_explanation = """
The report shows Haemoglobin of 12 g/dL,
WBC Count of 7500 cells/uL,
and Blood Glucose of 95 mg/dL.

There is no evidence of acute infection.

Example Medicine is listed.
"""

print("\n========== TEST 2: MISSING MEDICATION DETAILS ==========")

result = validate_preservation(
    report_text,
    incorrect_explanation,
    extraction
)

print(result)


# Test 3: Negation removed
negation_test = """
The report shows Haemoglobin of 12 g/dL,
WBC Count of 7500 cells/uL,
and Blood Glucose of 95 mg/dL.

There is evidence of acute infection.

Example Medicine is listed at 500 mg,
taken Twice daily.
"""

print("\n========== TEST 3: NEGATION TEST ==========")

result = validate_preservation(
    report_text,
    negation_test,
    extraction
)

print(result)
