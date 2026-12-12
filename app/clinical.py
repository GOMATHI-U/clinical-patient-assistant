import json
from google import genai
from google.genai import types
from schemas import ClinicalExtraction, PatientExplanation, QAResult
from document import split_into_chunks
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def get_client(api_key: str):
    return genai.Client(api_key=api_key)

def _json_call(client, model: str, prompt: str, schema_model):
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema_model,
            temperature=0.1,
        ),
    )
    return schema_model.model_validate_json(response.text)

def extract_clinical_facts(client, model: str, report_text: str) -> ClinicalExtraction:
    prompt = f"""
You are extracting information, not diagnosing.
Extract only facts explicitly stated in the supplied medical report.
Do not infer a diagnosis, interpret whether a result is normal, or recommend treatment.
Capture test names, reported values, units, medications, and findings/diagnoses already written in the report.
For every fact, include a short exact evidence_quote copied verbatim from the report.
If uncertain, place the uncertainty in uncertainties instead of guessing.
Return an empty facts list if no supported facts are found.

REPORT:
{report_text[:24000]}
"""
    return _json_call(client, model, prompt, ClinicalExtraction)

def generate_patient_explanation(client, model: str, report_text: str,
                                 extraction: ClinicalExtraction) -> PatientExplanation:
    facts_json = extraction.model_dump_json(indent=2)
    prompt = f"""
Create a patient-friendly explanation using ONLY the source report and structured facts below.
Preserve every clinically relevant number, unit, date, medication name and reported finding that you mention.
Do not add diagnoses, causal claims, prognoses, or treatment recommendations.
Do not convert a value into "normal" or "abnormal" unless the report itself explicitly says so.
If the report does not explain a term, define it cautiously as a general language explanation, not as a conclusion about this patient.
The explanation must clearly state that it is informational and not medical advice.
Create a concise summary and a glossary of technical terms actually present in the report.
If information is unclear, say so rather than guessing.

SOURCE REPORT:
{report_text[:18000]}

STRUCTURED FACTS:
{facts_json}
"""
    return _json_call(client, model, prompt, PatientExplanation)

def retrieve_evidence(report_text: str, question: str, top_k: int = 4) -> list[str]:
    chunks = split_into_chunks(report_text)
    if len(chunks) == 1:
        return chunks
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    matrix = vectorizer.fit_transform(chunks + [question])
    scores = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
    indices = scores.argsort()[::-1][:min(top_k, len(chunks))]
    return [chunks[i] for i in indices if scores[i] > 0] or chunks[:2]

def answer_report_question(client, model: str, report_text: str, question: str) -> QAResult:
    evidence = retrieve_evidence(report_text, question)
    evidence_text = "\n\n--- REPORT EXCERPT ---\n".join(evidence)
    prompt = f"""
Answer the user's question using ONLY the report excerpts below.
Do not use outside medical knowledge to make patient-specific claims.
If the excerpts do not contain enough information, say:
"The uploaded report does not provide enough information to answer this question."
Do not diagnose, prescribe, or recommend treatment.
Return the exact short report quotations that support the answer in evidence_quotes.
QUESTION: {question}

REPORT EXCERPTS:
{evidence_text}
"""
    return _json_call(client, model, prompt, QAResult)
