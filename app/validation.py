
import re
from schemas import ClinicalExtraction


# Numeric values and common clinical units.
NUMBER_UNIT = re.compile(
    r"(?<![A-Za-z])"
    r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?"
    r"\s*(?:%|mg/dL|g/dL|mmol/L|µmol/L|umol/L|"
    r"mL/min(?:/1\.73m²)?|mmHg|bpm|kg|cm|mm|mL|mg|g|"
    r"IU/L|U/L|ng/mL|pg/mL|fL|/µL|/uL|10\^?\d+/L)?",
    re.IGNORECASE
)

# Common expressions indicating negation.
NEGATION_CUES = [
    "no evidence",
    "no sign",
    "not detected",
    "negative for",
    "absence of",
    "absent",
    "without evidence",
    "without signs",
    "not present",
    "no",
    "not",
    "negative"
]

# Expressions indicating uncertainty.
UNCERTAINTY_CUES = [
    "possible",
    "possibly",
    "may indicate",
    "might indicate",
    "suspected",
    "suggestive of",
    "uncertain",
    "cannot exclude",
    "not ruled out"
]


def normalize_text(text: str) -> str:
    """Normalize text for basic comparison."""

    if not text:
        return ""

    text = text.casefold()
    text = text.replace("μ", "µ")
    text = text.replace("–", "-").replace("—", "-")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def numeric_tokens(text: str) -> list[str]:
    """Extract normalized numeric values and nearby units."""

    found = []

    for match in NUMBER_UNIT.finditer(text or ""):
        token = normalize_text(match.group(0))
        token = re.sub(r"\s+", "", token)

        if re.search(r"\d", token):
            found.append(token)

    return found


def contains_text(source: str, target: str) -> bool:
    """Check whether target text occurs in source."""

    source = normalize_text(source)
    target = normalize_text(target)

    if not target:
        return True

    return target in source


def evidence_exists(report_text: str, quote: str) -> bool:
    """Check whether an evidence quotation exists in the source."""

    if not quote:
        return False

    return contains_text(report_text, quote)


def contains_any(text: str, phrases: list[str]) -> bool:
    """Check whether at least one phrase occurs in text."""

    text = normalize_text(text)

    return any(
        phrase in text
        for phrase in phrases
    )


def validate_preservation(
    report_text: str,
    explanation: str,
    extraction: ClinicalExtraction
) -> dict:

    report_text = report_text or ""
    explanation = explanation or ""

    # --------------------------------------------------
    # 1. Numeric preservation
    # --------------------------------------------------

    source_tokens = set(numeric_tokens(report_text))
    output_tokens = set(numeric_tokens(explanation))

    missing_numeric_tokens = sorted(
        source_tokens - output_tokens
    )

    # --------------------------------------------------
    # 2. Evidence quotation validation
    # --------------------------------------------------

    evidence_quote_issues = []

    for fact in extraction.facts:

        quote = (fact.evidence_quote or "").strip()

        if not evidence_exists(report_text, quote):
            evidence_quote_issues.append(
                f"Evidence quotation for '{fact.name}' "
                "could not be matched to the original report."
            )

    # --------------------------------------------------
    # 3. Clinical fact name and value preservation
    # --------------------------------------------------

    missing_facts = []
    source_value_issues = []
    fact_name_issues = []

    for fact in extraction.facts:

        fact_name = fact.name or "Unnamed clinical fact"

        value = (fact.value or "").strip()
        unit = (fact.unit or "").strip()

        # Check extracted fact name against explanation.
        if fact_name and not contains_text(explanation, fact_name):
            fact_name_issues.append(
                f"Clinical fact '{fact_name}' "
                "was not found in the explanation."
            )

        # Check extracted value against original report.
        if value and not contains_text(report_text, value):
            source_value_issues.append(
                f"Extracted value '{value}' for '{fact_name}' "
                "could not be found in the original report."
            )

        # Check extracted unit against original report.
        if unit and not contains_text(report_text, unit):
            source_value_issues.append(
                f"Extracted unit '{unit}' for '{fact_name}' "
                "could not be found in the original report."
            )

        # Check value preservation in explanation.
        if value and not contains_text(explanation, value):
            missing_facts.append(
                f"Value '{value}' for '{fact_name}' "
                "is missing from the explanation."
            )

        # Check unit preservation in explanation.
        if unit and not contains_text(explanation, unit):
            missing_facts.append(
                f"Unit '{unit}' for '{fact_name}' "
                "is missing from the explanation."
            )

        # --------------------------------------------------
        # 4. Medication preservation
        # --------------------------------------------------

        dose = (fact.medication_dose or "").strip()
        frequency = (fact.medication_frequency or "").strip()

        if fact.category == "medication":

            if not contains_text(report_text, fact_name):
                source_value_issues.append(
                    f"Medication name '{fact_name}' "
                    "could not be found in the original report."
                )

            if not contains_text(explanation, fact_name):
                missing_facts.append(
                    f"Medication name '{fact_name}' "
                    "is missing from the explanation."
                )

        if dose:

            if not contains_text(report_text, dose):
                source_value_issues.append(
                    f"Medication dose '{dose}' for '{fact_name}' "
                    "could not be found in the original report."
                )

            if not contains_text(explanation, dose):
                missing_facts.append(
                    f"Medication dose '{dose}' for '{fact_name}' "
                    "is missing from the explanation."
                )

        if frequency:

            if not contains_text(report_text, frequency):
                source_value_issues.append(
                    f"Medication frequency '{frequency}' for "
                    f"'{fact_name}' could not be found in the original report."
                )

            if not contains_text(explanation, frequency):
                missing_facts.append(
                    f"Medication frequency '{frequency}' for "
                    f"'{fact_name}' is missing from the explanation."
                )

    # --------------------------------------------------
    # 5. Negation preservation
    # --------------------------------------------------

    negation_issues = []

    for fact in extraction.facts:

        if fact.polarity == "negative":

            evidence = fact.evidence_quote or ""

            source_has_negation = contains_any(
                evidence,
                NEGATION_CUES
            )

            explanation_has_negation = contains_any(
                explanation,
                NEGATION_CUES
            )

            if source_has_negation and not explanation_has_negation:
                negation_issues.append(
                    f"Negative finding for '{fact.name}' "
                    "may have lost its negation in the explanation."
                )

        elif fact.polarity == "positive":

            if contains_any(explanation, NEGATION_CUES):
                negation_issues.append(
                    f"Positive finding for '{fact.name}' "
                    "requires manual review for possible negation changes."
                )

    # --------------------------------------------------
    # 6. Uncertainty preservation
    # --------------------------------------------------

    uncertainty_issues = []

    for fact in extraction.facts:

        if fact.certainty in ["possible", "uncertain"]:

            evidence = fact.evidence_quote or ""

            source_has_uncertainty = contains_any(
                evidence,
                UNCERTAINTY_CUES
            )

            explanation_has_uncertainty = contains_any(
                explanation,
                UNCERTAINTY_CUES
            )

            if source_has_uncertainty and not explanation_has_uncertainty:
                uncertainty_issues.append(
                    f"Uncertainty associated with '{fact.name}' "
                    "may not have been retained."
                )

    # --------------------------------------------------
    # 7. Extraction uncertainties
    # --------------------------------------------------

    review_flags = []

    for uncertainty in extraction.uncertainties:
        review_flags.append(
            f"Extraction uncertainty: {uncertainty}"
        )

    # --------------------------------------------------
    # 8. Overall status
    # --------------------------------------------------

    has_issues = any([
        missing_numeric_tokens,
        evidence_quote_issues,
        missing_facts,
        source_value_issues,
        fact_name_issues,
        negation_issues,
        uncertainty_issues,
        review_flags
    ])

    return {

        "status": (
            "Review recommended"
            if has_issues
            else "No issues detected by these checks"
        ),

        "missing_numeric_tokens": missing_numeric_tokens,

        "evidence_quote_issues": evidence_quote_issues,

        "missing_facts": missing_facts,

        "source_value_issues": source_value_issues,

        "fact_name_issues": fact_name_issues,

        "negation_issues": negation_issues,

        "uncertainty_issues": uncertainty_issues,

        "review_flags": review_flags,

        "human_review_required": True,

        "note": (
            "These automated checks identify possible omissions, "
            "source mismatches, and preservation issues. They do not "
            "establish clinical correctness or detect every semantic "
            "contradiction. OCR accuracy and clinical meaning require "
            "human review. A clean result does not establish medical "
            "correctness."
        )
    }
