import os
import json
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from document import extract_document
from clinical import (get_client, extract_clinical_facts,
                       generate_patient_explanation, answer_report_question)
from validation import validate_preservation
from metrics import readability

load_dotenv()
st.set_page_config(page_title="Clinical Report Assistant", page_icon="🩺", layout="wide")

st.title("Intelligent Clinical Information Extraction and Patient Assistance System")
st.caption("Prototype for understanding uploaded reports. Not a diagnostic or treatment tool.")

api_key = os.getenv("GEMINI_API_KEY", "")
model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

with st.sidebar:
    st.header("Configuration")
    st.write(f"Model: `{model}`")
    if not api_key:
        st.warning("Add GEMINI_API_KEY to your .env file to enable AI functions.")
    st.info("Use synthetic or properly de-identified reports for demonstrations.")

uploaded = st.file_uploader(
    "Upload a medical report",
    type=["pdf", "docx", "png", "jpg", "jpeg", "tif", "tiff", "bmp"]
)

if uploaded:
    if st.button("Process report", type="primary"):
        try:
            with st.spinner("Extracting document text..."):
                report_text, route = extract_document(uploaded.name, uploaded.getvalue())
            if not report_text.strip():
                st.error("No readable text was extracted. Try a clearer scan or a digital PDF.")
                st.stop()
            st.session_state["report_text"] = report_text
            st.session_state["filename"] = uploaded.name
            st.session_state["route"] = route
            st.session_state.pop("extraction", None)
            st.session_state.pop("explanation", None)
            st.success(f"Text extracted using: {route}")
        except Exception as exc:
            st.error(f"Document processing failed: {exc}")

if "report_text" in st.session_state:
    report_text = st.session_state["report_text"]
    st.subheader("1. Extracted source text")
    with st.expander("View extracted text", expanded=False):
        st.text_area("Original report text", report_text, height=220)

    if not api_key:
        st.stop()

    client = get_client(api_key)

    if st.button("Extract clinical information", type="primary"):
        try:
            with st.spinner("Identifying information explicitly stated in the report..."):
                extraction = extract_clinical_facts(client, model, report_text)
            st.session_state["extraction"] = extraction.model_dump()
            st.success("Structured extraction completed.")
        except Exception as exc:
            st.error(f"Extraction failed: {exc}")

    if "extraction" in st.session_state:
        extraction_data = st.session_state["extraction"]
        facts = extraction_data.get("facts", [])
        st.subheader("2. Structured clinical information")
        if facts:
            st.dataframe(pd.DataFrame(facts), use_container_width=True, hide_index=True)
        else:
            st.info("No structured facts were returned. Review the source text and extraction settings.")
        if extraction_data.get("uncertainties"):
            st.warning("Extraction uncertainties: " + "; ".join(extraction_data["uncertainties"]))

        from schemas import ClinicalExtraction
        extraction = ClinicalExtraction.model_validate(extraction_data)

        if st.button("Generate patient-friendly explanation"):
            try:
                with st.spinner("Generating explanation, summary and glossary..."):
                    explanation = generate_patient_explanation(client, model, report_text, extraction)
                st.session_state["explanation"] = explanation.model_dump()
            except Exception as exc:
                st.error(f"Generation failed: {exc}")

    if "explanation" in st.session_state and "extraction" in st.session_state:
        from schemas import ClinicalExtraction
        explanation = st.session_state["explanation"]
        extraction = ClinicalExtraction.model_validate(st.session_state["extraction"])
        st.subheader("3. Patient-friendly explanation")
        st.write(explanation["explanation"])
        st.subheader("4. Summary")
        st.write(explanation["summary"])

        st.subheader("5. Medical glossary")
        if explanation.get("glossary"):
            st.dataframe(
                pd.DataFrame([{"Term": k, "Explanation": v}
                              for k, v in explanation["glossary"].items()]),
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No glossary terms were generated.")

        st.subheader("6. Fact-preservation checks")
        validation = validate_preservation(report_text, explanation["explanation"], extraction)
        if validation["missing_numeric_tokens"] or validation["evidence_quote_issues"]:
            st.warning(validation["status"])
        else:
            st.success(validation["status"])
        c1, c2 = st.columns(2)
        c1.metric("Potentially omitted numeric tokens", len(validation["missing_numeric_tokens"]))
        c2.metric("Evidence quote mismatches", len(validation["evidence_quote_issues"]))
        if validation["missing_numeric_tokens"]:
            st.write("Numeric tokens requiring review:", ", ".join(validation["missing_numeric_tokens"]))
        if validation["evidence_quote_issues"]:
            for issue in validation["evidence_quote_issues"]:
                st.write("- " + issue)
        st.caption(validation["note"])

        st.subheader("7. Readability assessment")
        scores = readability(explanation["explanation"])
        a, b = st.columns(2)
        a.metric("Flesch Reading Ease", scores["Flesch Reading Ease"])
        b.metric("LIX", scores["LIX"])
        st.caption("Readability scores estimate textual complexity; they do not measure actual patient comprehension.")

        st.subheader("8. Ask a question about this report")
        question = st.text_input("Enter a question")
        if st.button("Ask"):
            if not question.strip():
                st.warning("Enter a question first.")
            else:
                try:
                    with st.spinner("Finding relevant report passages and preparing an answer..."):
                        result = answer_report_question(client, model, report_text, question)
                    st.write(result.answer)
                    if result.insufficient_evidence:
                        st.warning("The report may not contain enough information to answer this question.")
                    if result.evidence_quotes:
                        with st.expander("Supporting evidence from the report"):
                            for quote in result.evidence_quotes:
                                st.write(f"> {quote}")
                except Exception as exc:
                    st.error(f"Question answering failed: {exc}")

        export = {
            "source_file": st.session_state.get("filename"),
            "extraction": extraction_data,
            "explanation": explanation,
            "validation": validation,
            "readability": scores
        }
        st.download_button(
            "Download processing results (JSON)",
            data=json.dumps(export, indent=2),
            file_name="clinical_report_results.json",
            mime="application/json"
        )
