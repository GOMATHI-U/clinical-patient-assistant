from app.validation import validate_preservation
from app.schemas import ClinicalExtraction, ClinicalFact

def test_flags_missing_value_unit():
    report = "Haemoglobin: 12.5 g/dL"
    explanation = "The report lists a haemoglobin result."
    extraction = ClinicalExtraction(facts=[
        ClinicalFact(category="test_result", name="Haemoglobin",
                     value="12.5", unit="g/dL",
                     evidence_quote="Haemoglobin: 12.5 g/dL")
    ])
    result = validate_preservation(report, explanation, extraction)
    assert result["missing_numeric_tokens"]

def test_no_missing_value_when_preserved():
    report = "Haemoglobin: 12.5 g/dL"
    explanation = "The haemoglobin result is 12.5 g/dL."
    extraction = ClinicalExtraction(facts=[])
    result = validate_preservation(report, explanation, extraction)
    assert not result["missing_numeric_tokens"]
