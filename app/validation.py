import re
from collections import Counter
from schemas import ClinicalExtraction

# Numeric value + nearby unit. This is a conservative flagging aid, not clinical verification.
NUMBER_UNIT = re.compile(
    r"(?<![A-Za-z])[-+]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:%|mg/dL|g/dL|mmol/L|µmol/L|umol/L|mL/min(?:/1\.73m²)?|"
    r"mmHg|bpm|kg|cm|mm|mL|mg|g|IU/L|U/L|ng/mL|pg/mL|fL|\/µL|\/uL|10\^?\d+\/L)?",
    re.IGNORECASE
)

def numeric_tokens(text: str) -> list[str]:
    found = []
    for match in NUMBER_UNIT.finditer(text):
        token = re.sub(r"\s+", "", match.group(0)).lower()
        if re.search(r"\d", token):
            found.append(token)
    return found

def validate_preservation(report_text: str, explanation: str,
                          extraction: ClinicalExtraction) -> dict:
    source_tokens = numeric_tokens(report_text)
    output_tokens = numeric_tokens(explanation)
    missing = []
    for token in sorted(set(source_tokens)):
        if token not in output_tokens:
            missing.append(token)

    evidence_issues = []
    for fact in extraction.facts:
        quote = (fact.evidence_quote or "").strip()
        if quote and quote.casefold() not in report_text.casefold():
            evidence_issues.append(
                f"Evidence quote for '{fact.name}' could not be matched exactly to the extracted report text."
            )

    return {
        "status": "Review recommended" if missing or evidence_issues else "No issues detected by these checks",
        "missing_numeric_tokens": missing,
        "evidence_quote_issues": evidence_issues,
        "note": (
            "Automated checks can miss semantic errors and may flag irrelevant numbers such as dates or identifiers. "
            "A clean result does not establish medical correctness; human review is required."
        )
    }
