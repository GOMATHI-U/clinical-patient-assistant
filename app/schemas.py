
from pydantic import BaseModel, Field
from typing import Optional, Literal


class ClinicalFact(BaseModel):
    category: Literal[
    "test_result",
    "medication",
    "finding",
    "diagnosis_as_reported",
    "other"
    ]

    name: str = Field(
        description="Name of the clinical test, medication, or finding"
    )

    value: Optional[str] = Field(
        default=None,
        description="Reported value or result, exactly as stated"
    )

    unit: Optional[str] = Field(
        default=None,
        description="Unit associated with the reported value"
    )

    context: Optional[str] = Field(
        default=None,
        description="Additional clinical context from the report"
    )

    date: Optional[str] = Field(
        default=None,
        description="Date associated with this clinical fact, if stated"
    )

    reference_range: Optional[str] = Field(
        default=None,
        description="Reference range, if stated in the report"
    )

    medication_dose: Optional[str] = Field(
        default=None,
        description="Medication dose, if explicitly stated"
    )

    medication_frequency: Optional[str] = Field(
        default=None,
        description="Medication frequency, if explicitly stated"
    )

    polarity: Optional[Literal[
        "positive", "negative", "not_applicable", "uncertain"
    ]] = Field(
        default=None,
        description="Whether the reported finding is positive, negative, or uncertain"
    )

    certainty: Optional[Literal[
        "certain", "possible", "uncertain"
    ]] = Field(
        default=None,
        description="Certainty expressed in the original report"
    )

    evidence_quote: str = Field(
        description="Exact short quotation copied from the uploaded report"
    )


class ClinicalExtraction(BaseModel):
    facts: list[ClinicalFact] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)

class GlossaryItem(BaseModel):
    term: str = Field(
        description="Medical term or abbreviation from the report"
    )
    definition: str = Field(
        description="Simple, patient-friendly explanation of the term"
    )

class PatientExplanation(BaseModel):
    explanation: str = Field(
        description="Detailed patient-friendly explanation of the report"
    )

    summary: str = Field(
        description="Short summary of the report"
    )

    glossary: list[GlossaryItem] = Field(
        default_factory=list,
        description="List of medical terms and their simple explanations"
    )

    limitations: list[str] = Field(
        default_factory=list,
        description="Limitations and important informational disclaimers"
    )

class QAResult(BaseModel):
    answer: str
    evidence_quotes: list[str] = Field(default_factory=list)
    insufficient_evidence: bool = False
