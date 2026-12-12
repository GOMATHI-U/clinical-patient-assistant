from pydantic import BaseModel, Field
from typing import Optional

class ClinicalFact(BaseModel):
    category: str = Field(description="test_result, medication, finding, diagnosis_as_reported, or other")
    name: str
    value: Optional[str] = None
    unit: Optional[str] = None
    context: Optional[str] = None
    evidence_quote: str = Field(description="Exact short quotation copied from the uploaded report")

class ClinicalExtraction(BaseModel):
    facts: list[ClinicalFact] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)

class PatientExplanation(BaseModel):
    explanation: str
    summary: str
    glossary: dict[str, str] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)

class QAResult(BaseModel):
    answer: str
    evidence_quotes: list[str] = Field(default_factory=list)
    insufficient_evidence: bool = False
