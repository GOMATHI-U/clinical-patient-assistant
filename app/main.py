
import os
import json
import html
import streamlit as st
import pandas as pd
from dotenv import load_dotenv

from document import extract_document
from clinical import (
    get_client,
    extract_clinical_facts,
    generate_patient_explanation,
    answer_report_question,
)
from validation import validate_preservation
from metrics import readability
from schemas import ClinicalExtraction


# ==========================================================
# CONFIGURATION
# ==========================================================

load_dotenv()

st.set_page_config(
    page_title="Clarity | Clinical Intelligence",
    page_icon="✚",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_KEY = os.getenv("GEMINI_API_KEY", "")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

PAGES = [
    ("⌂", "Dashboard"),
    ("⇧", "Upload Report"),
    ("▦", "Clinical Analysis"),
    ("✧", "Simplified Report"),
    ("◉", "Ask Your Report"),
    ("✓", "Verification"),
    ("▥", "Evaluation"),
]

DEFAULTS = {
    "page": "Dashboard",
    "report_text": "",
    "filename": "",
    "route": "",
    "extraction": None,
    "explanation": None,
    "validation": None,
    "readability": None,
    "qa_history": [],
    "current_question": "",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================================
# PREMIUM UI DESIGN
# ==========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

:root {
    --primary: #087F78;
    --primary-dark: #075D59;
    --ink: #17383D;
    --muted: #788D90;
    --border: #E3ECE9;
    --background: #F5F8F7;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: var(--background);
    color: var(--ink);
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.2rem;
}

h1, h2, h3, h4 {
    font-family: 'Manrope', sans-serif !important;
    color: var(--ink);
    letter-spacing: -0.5px;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 5px 25px 5px;
}

.brand-icon {
    width: 43px;
    height: 43px;
    border-radius: 14px;
    background: linear-gradient(135deg, #0C988A, #075D59);
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-size: 23px;
    font-weight: 800;
}

.brand-name {
    font-family: Manrope;
    font-size: 20px;
    font-weight: 800;
    color: #17383D;
}

.brand-sub {
    font-size: 9px;
    letter-spacing: 1.5px;
    color: #8A9B9D;
    font-weight: 700;
}

.nav-caption {
    color: #9AA9AA;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.7px;
    padding: 10px 5px;
}

.page-kicker {
    color: var(--primary);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.7px;
    margin-bottom: 8px;
}

.page-title {
    font-family: Manrope;
    color: #17383D;
    font-size: 36px;
    font-weight: 800;
    letter-spacing: -1.5px;
    line-height: 1.2;
}

.page-description {
    color: #778B8E;
    font-size: 14px;
    line-height: 1.7;
    margin-top: 8px;
    margin-bottom: 25px;
    max-width: 780px;
}

.hero {
    background: linear-gradient(120deg, #E4F4EF, #F1F8F6);
    border: 1px solid #D8EAE4;
    border-radius: 22px;
    padding: 30px;
    margin-bottom: 22px;
}

.hero-label {
    color: #087F78;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
}

.hero-title {
    font-family: Manrope;
    color: #17383D;
    font-size: 29px;
    font-weight: 800;
    line-height: 1.3;
    margin-top: 10px;
}

.hero-description {
    color: #66817F;
    font-size: 14px;
    line-height: 1.8;
    max-width: 680px;
    margin-top: 10px;
}

.section-title {
    font-family: Manrope;
    font-size: 19px;
    font-weight: 800;
    color: #17383D;
    margin-top: 26px;
    margin-bottom: 12px;
}

.section-description {
    font-size: 12px;
    color: #829396;
    margin-top: -7px;
    margin-bottom: 15px;
}

.metric-card {
    background: white;
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 19px;
    min-height: 120px;
    box-shadow: 0 3px 12px rgba(23,56,61,0.025);
}

.metric-label {
    color: #829396;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.7px;
}

.metric-value {
    color: #17383D;
    font-family: Manrope;
    font-size: 28px;
    font-weight: 800;
    margin-top: 10px;
}

.metric-description {
    color: #93A1A2;
    font-size: 11px;
    margin-top: 3px;
}

.surface {
    background: white;
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 20px;
}

.callout {
    background: #EDF7F3;
    border-left: 3px solid #087F78;
    border-radius: 0 12px 12px 0;
    padding: 15px;
    color: #58736F;
    font-size: 13px;
    line-height: 1.7;
    margin: 15px 0;
}

.pill {
    display: inline-block;
    padding: 5px 11px;
    border-radius: 30px;
    background: #E6F4EF;
    color: #08776F;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.5px;
}

.stepper {
    display: flex;
    align-items: center;
    background: white;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 17px;
    margin: 20px 0;
}

.step {
    display: flex;
    align-items: center;
    gap: 9px;
    flex: 1;
}

.step-circle {
    width: 30px;
    height: 30px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #EDF1F0;
    color: #809193;
    font-weight: 800;
    font-size: 12px;
}

.step-circle.active {
    background: #087F78;
    color: white;
}

.step-circle.done {
    background: #DDF2E9;
    color: #08776F;
}

.step-label {
    color: #809193;
    font-size: 11px;
    font-weight: 700;
}

.step-label.active {
    color: #087F78;
}

.step-line {
    height: 1px;
    background: #E4ECE9;
    flex: 1;
    margin: 0 10px;
}

.stButton > button {
    border-radius: 11px;
    border: 1px solid #DFE9E6;
    background: white;
    color: #36575A;
    font-weight: 700;
    min-height: 42px;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    border-color: #087F78;
    color: #087F78;
    background: #F0F8F5;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #0B9185, #08736D);
    color: white;
    border: none;
    box-shadow: 0 5px 14px rgba(8,127,120,0.16);
}

.stButton > button[kind="primary"]:hover {
    background: #075D59;
    color: white;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 15px;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 13px;
    overflow: hidden;
}

div[data-testid="stFileUploader"] {
    background: white;
    border: 1px dashed #A8C9C0;
    border-radius: 16px;
    padding: 15px;
}

.stTextArea textarea, .stTextInput input {
    border-radius: 10px !important;
}

.chat-question {
    background: #E8F5F0;
    border: 1px solid #D9EBE4;
    border-radius: 15px 15px 3px 15px;
    padding: 13px 16px;
    margin: 12px 0 12px 12%;
}

.footer {
    color: #9AA8A9;
    font-size: 11px;
    border-top: 1px solid #E3ECE9;
    margin-top: 40px;
    padding-top: 15px;
}

#MainMenu, footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def header(kicker, title, description):
    st.markdown(
        f"""
        <div class="page-kicker">{html.escape(kicker)}</div>
        <div class="page-title">{html.escape(title)}</div>
        <div class="page-description">{html.escape(description)}</div>
        """,
        unsafe_allow_html=True,
    )


def section(title, description=None):
    st.markdown(
        f'<div class="section-title">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )
    if description:
        st.markdown(
            f'<div class="section-description">{html.escape(description)}</div>',
            unsafe_allow_html=True,
        )


def metric_card(label, value, description):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{html.escape(str(label))}</div>
            <div class="metric-value">{html.escape(str(value))}</div>
            <div class="metric-description">{html.escape(str(description))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_client_safely():
    if not API_KEY:
        st.error("Gemini API key is missing. Check your .env file.")
        return None

    try:
        return get_client(API_KEY)
    except Exception as exc:
        st.error(f"Could not initialize Gemini: {exc}")
        return None


def get_extraction():
    if not st.session_state.extraction:
        return None

    return ClinicalExtraction.model_validate(
        st.session_state.extraction
    )


def run_validation():
    extraction = get_extraction()

    if not extraction or not st.session_state.explanation:
        return None

    return validate_preservation(
        st.session_state.report_text,
        st.session_state.explanation["explanation"],
        extraction,
    )


def navigate(page):
    st.session_state.page = page
    st.rerun()


def clear_report():
    for key, value in {
        "report_text": "",
        "filename": "",
        "route": "",
        "extraction": None,
        "explanation": None,
        "validation": None,
        "readability": None,
        "qa_history": [],
        "current_question": "",
    }.items():
        st.session_state[key] = value


def workflow_step():
    if not st.session_state.report_text:
        return 0
    if not st.session_state.extraction:
        return 1
    if not st.session_state.explanation:
        return 2
    if not st.session_state.validation:
        return 3
    return 4


def show_stepper():
    current = workflow_step()
    steps = ["Upload", "Extract", "Simplify", "Verify"]

    output = '<div class="stepper">'

    for i, label in enumerate(steps):
        state = (
            "done" if i < current
            else "active" if i == current
            else ""
        )

        symbol = "✓" if i < current else str(i + 1)

        output += f"""
        <div class="step">
            <div class="step-circle {state}">{symbol}</div>
            <div class="step-label {'active' if i == current else ''}">
                {label}
            </div>
        </div>
        """

        if i < len(steps) - 1:
            output += '<div class="step-line"></div>'

    output += "</div>"

    st.markdown(output, unsafe_allow_html=True)


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.markdown("""
    <div class="brand">
        <div class="brand-icon">✚</div>
        <div>
            <div class="brand-name">Clarity.</div>
            <div class="brand-sub">CLINICAL INTELLIGENCE</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="nav-caption">WORKSPACE</div>',
        unsafe_allow_html=True,
    )

    for icon, page in PAGES:

        active = st.session_state.page == page

        if st.button(
            f"{icon}     {page}",
            key=f"nav_{page}",
            use_container_width=True,
            type="primary" if active else "secondary",
        ):
            navigate(page)

    st.divider()

    st.markdown(
        '<div class="nav-caption">SYSTEM STATUS</div>',
        unsafe_allow_html=True,
    )

    if API_KEY:
        st.success("AI service configured")
    else:
        st.warning("Gemini API key not configured")

    st.caption(f"Model: {MODEL}")

    if st.session_state.filename:

        st.divider()
        st.caption("CURRENT DOCUMENT")
        st.markdown(f"**{st.session_state.filename}**")

        if st.button("＋ New report", use_container_width=True):
            clear_report()
            st.rerun()

    if st.session_state.extraction and st.session_state.explanation:

        st.divider()

        export_data = {
            "source_file": st.session_state.filename,
            "extraction": st.session_state.extraction,
            "explanation": st.session_state.explanation,
            "validation": st.session_state.validation,
            "readability": st.session_state.readability,
        }

        st.download_button(
            "↓ Export JSON",
            data=json.dumps(
                export_data,
                indent=2,
                ensure_ascii=False,
            ),
            file_name="clinical_report_results.json",
            mime="application/json",
            use_container_width=True,
        )

    st.divider()

    st.caption("PRIVACY FIRST")
    st.caption(
        "Use synthetic or properly de-identified reports "
        "for demonstrations."
    )


# ==========================================================
# DASHBOARD
# ==========================================================

if st.session_state.page == "Dashboard":

    header(
        "YOUR CLINICAL WORKSPACE",
        "Medical reports, made clearer.",
        "An intelligent workspace for understanding clinical information through structured extraction, simplified explanations and evidence review.",
    )

    st.markdown("""
    <div class="hero">
        <div class="hero-label">CLINICAL REPORT INTELLIGENCE</div>
        <div class="hero-title">
            From complex reports<br>to clearer understanding.
        </div>
        <div class="hero-description">
            Extract important clinical facts, understand technical
            medical terminology and review generated explanations
            against the original report.
        </div>
        <br>
        <span class="pill">EXTRACT</span>
        &nbsp;
        <span class="pill">EXPLAIN</span>
        &nbsp;
        <span class="pill">VERIFY</span>
    </div>
    """, unsafe_allow_html=True)

    show_stepper()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "Report",
            "Loaded" if st.session_state.report_text else "Not loaded",
            "Current document status",
        )

    with c2:
        count = (
            len(st.session_state.extraction.get("facts", []))
            if st.session_state.extraction else 0
        )

        metric_card(
            "Clinical facts",
            count,
            "Facts extracted",
        )

    with c3:
        metric_card(
            "Explanation",
            "Ready" if st.session_state.explanation else "Pending",
            "Patient-friendly report",
        )

    with c4:
        metric_card(
            "Verification",
            "Complete" if st.session_state.validation else "Pending",
            "Preliminary evidence checks",
        )

    section("Explore your workspace", "Choose a module to continue.")

    modules = [
        ("01", "Upload Report", "Upload PDF, DOCX and image reports."),
        ("02", "Clinical Analysis", "Extract structured clinical information."),
        ("03", "Simplified Report", "Understand medical terminology."),
        ("04", "Ask Your Report", "Ask questions about report content."),
        ("05", "Verification", "Review potential preservation issues."),
        ("06", "Evaluation", "Review readability and evaluation metrics."),
    ]

    columns = st.columns(3)

    for i, (number, title, description) in enumerate(modules):

        with columns[i % 3]:

            with st.container(border=True):

                st.caption(number)
                st.markdown(f"**{title}**")
                st.caption(description)

                if st.button(
                    "Open module →",
                    key=f"module_{number}",
                    use_container_width=True,
                ):
                    navigate(title)

    st.markdown("""
    <div class="callout">
        This application supports understanding of information
        already present in a medical report. It does not provide
        diagnosis or treatment recommendations.
    </div>
    """, unsafe_allow_html=True)


# ==========================================================
# UPLOAD REPORT
# ==========================================================

elif st.session_state.page == "Upload Report":

    header(
        "DOCUMENT INTAKE",
        "Upload your medical report.",
        "Start by adding a report. The system will extract its text before clinical analysis.",
    )

    show_stepper()

    left, right = st.columns([1.5, 0.8], gap="large")

    with left:

        with st.container(border=True):

            st.subheader("Add your document")

            st.caption(
                "Drag and drop your document or browse your computer."
            )

            uploaded = st.file_uploader(
                "Choose report",
                type=[
                    "pdf", "docx", "png", "jpg",
                    "jpeg", "tif", "tiff", "bmp",
                ],
                label_visibility="collapsed",
            )

            st.caption("PDF · DOCX · PNG · JPG · TIFF · BMP")

            if uploaded:

                st.markdown(f"**{uploaded.name}**")
                st.caption(f"{uploaded.size / 1024:.1f} KB")

                if st.button(
                    "Extract document text →",
                    type="primary",
                    use_container_width=True,
                ):

                    try:

                        with st.spinner("Reading your document..."):

                            report_text, route = extract_document(
                                uploaded.name,
                                uploaded.getvalue(),
                            )

                        if not report_text or not report_text.strip():

                            st.error(
                                "No readable text was extracted. "
                                "Try a clearer scan or digital PDF."
                            )

                        else:

                            st.session_state.report_text = report_text
                            st.session_state.filename = uploaded.name
                            st.session_state.route = route

                            st.session_state.extraction = None
                            st.session_state.explanation = None
                            st.session_state.validation = None
                            st.session_state.readability = None
                            st.session_state.qa_history = []

                            st.success("Document extracted successfully.")
                            st.rerun()

                    except Exception as exc:
                        st.error(f"Document processing failed: {exc}")

    with right:

        with st.container(border=True):

            st.subheader("Processing workflow")

            st.markdown("""
            **01 · Read**

            Extract text from the uploaded document.

            **02 · Structure**

            Identify explicitly reported clinical facts.

            **03 · Explain**

            Generate a patient-friendly explanation.

            **04 · Verify**

            Review selected information against the source.
            """)

        st.markdown("""
        <div class="callout">
            For privacy, use synthetic or properly de-identified
            documents during development and demonstrations.
        </div>
        """, unsafe_allow_html=True)

    if st.session_state.report_text:

        section("Current document")

        st.success(
            f"{st.session_state.filename} · {st.session_state.route}"
        )

        with st.expander("Preview extracted text"):
            st.text_area(
                "Source text",
                st.session_state.report_text,
                height=260,
                disabled=True,
            )


# ==========================================================
# CLINICAL ANALYSIS
# ==========================================================

elif st.session_state.page == "Clinical Analysis":

    header(
        "STRUCTURED EXTRACTION",
        "Clinical facts, clearly organized.",
        "Review the clinical information identified in the original report.",
    )

    show_stepper()

    if not st.session_state.report_text:

        st.info("Upload a report before starting clinical analysis.")

        if st.button("Go to Upload Report →", type="primary"):
            navigate("Upload Report")

    else:

        st.markdown(
            f'<span class="pill">SOURCE · {html.escape(st.session_state.filename)}</span>',
            unsafe_allow_html=True,
        )

        if st.button(
            "✧ Extract clinical information",
            type="primary",
        ):

            client = get_client_safely()

            if client:

                try:

                    with st.spinner("Extracting clinical facts..."):

                        extraction = extract_clinical_facts(
                            client,
                            MODEL,
                            st.session_state.report_text,
                        )

                    st.session_state.extraction = extraction.model_dump()
                    st.session_state.explanation = None
                    st.session_state.validation = None

                    st.success("Extraction completed.")
                    st.rerun()

                except Exception as exc:
                    st.error(f"Extraction failed: {exc}")

        if st.session_state.extraction:

            facts = st.session_state.extraction.get("facts", [])
            uncertainties = st.session_state.extraction.get(
                "uncertainties", []
            )

            c1, c2 = st.columns(2)

            with c1:
                metric_card(
                    "Extracted facts",
                    len(facts),
                    "Structured clinical information",
                )

            with c2:
                metric_card(
                    "Uncertainties",
                    len(uncertainties),
                    "Items requiring review",
                )

            section("Extracted clinical facts")

            if facts:

                st.dataframe(
                    pd.DataFrame(facts),
                    use_container_width=True,
                    hide_index=True,
                )

            else:
                st.info("No clinical facts were returned.")

            if uncertainties:

                section("Extraction uncertainties")

                for item in uncertainties:
                    st.warning(str(item))

            with st.expander("View original report"):
                st.text(st.session_state.report_text)


# ==========================================================
# SIMPLIFIED REPORT
# ==========================================================

elif st.session_state.page == "Simplified Report":

    header(
        "PATIENT-FRIENDLY EXPLANATION",
        "Understand your report.",
        "Transform technical clinical language into a simpler explanation while retaining the reported information.",
    )

    show_stepper()

    if not st.session_state.report_text:

        st.info("Upload a report first.")

    elif not st.session_state.extraction:

        st.info("Extract clinical information before generating an explanation.")

        if st.button("Go to Clinical Analysis →", type="primary"):
            navigate("Clinical Analysis")

    else:

        extraction = get_extraction()

        if st.button(
            "✧ Generate patient-friendly explanation",
            type="primary",
        ):

            client = get_client_safely()

            if client:

                try:

                    with st.spinner("Generating explanation and glossary..."):

                        result = generate_patient_explanation(
                            client,
                            MODEL,
                            st.session_state.report_text,
                            extraction,
                        )

                    st.session_state.explanation = result.model_dump()
                    st.session_state.validation = None
                    st.session_state.readability = None

                    st.success("Explanation generated.")
                    st.rerun()

                except Exception as exc:
                    st.error(f"Generation failed: {exc}")

        if st.session_state.explanation:

            explanation = st.session_state.explanation

            section("Simplified explanation")

            with st.container(border=True):
                st.write(explanation.get("explanation", ""))

            section("Key summary")

            with st.container(border=True):
                st.write(explanation.get("summary", ""))

            section("Medical glossary")

            glossary = explanation.get("glossary", {})

            if glossary:

                glossary_df = pd.DataFrame([
                    {
                        "Medical term": term,
                        "Simple explanation": meaning,
                    }
                    for term, meaning in glossary.items()
                ])

                st.dataframe(
                    glossary_df,
                    use_container_width=True,
                    hide_index=True,
                )

            else:
                st.info("No glossary terms were generated.")

            st.markdown("""
            <div class="callout">
                AI-generated explanations may contain errors or omit
                context. Compare the explanation with the original
                report and seek clarification from a qualified
                healthcare professional.
            </div>
            """, unsafe_allow_html=True)


# ==========================================================
# ASK YOUR REPORT
# ==========================================================

elif st.session_state.page == "Ask Your Report":

    header(
        "DOCUMENT-GROUNDED QUESTIONS",
        "Ask about your report.",
        "Ask questions about the information contained in your uploaded report.",
    )

    if not st.session_state.report_text:

        st.info("Upload a report to start asking questions.")

    else:

        st.markdown(
            f'<span class="pill">SOURCE · {html.escape(st.session_state.filename)}</span>',
            unsafe_allow_html=True,
        )

        section("Suggested questions")

        suggestions = [
            "Which test results are listed?",
            "What haemoglobin value is mentioned?",
            "Which medications are named?",
        ]

        cols = st.columns(3)

        for col, prompt in zip(cols, suggestions):

            with col:

                if st.button(
                    prompt,
                    key=f"suggest_{prompt}",
                    use_container_width=True,
                ):

                    st.session_state.current_question = prompt
                    st.rerun()

        question = st.text_area(
            "Your question",
            value=st.session_state.current_question,
            placeholder="Ask something about the uploaded report...",
            height=90,
        )

        if st.button(
            "Send question ↑",
            type="primary",
            use_container_width=True,
        ):

            if not question.strip():

                st.warning("Enter a question first.")

            else:

                client = get_client_safely()

                if client:

                    try:

                        with st.spinner("Finding supporting report information..."):

                            result = answer_report_question(
                                client,
                                MODEL,
                                st.session_state.report_text,
                                question.strip(),
                            )

                        st.session_state.qa_history.append({
                            "question": question.strip(),
                            "answer": result.answer,
                            "insufficient": result.insufficient_evidence,
                            "quotes": result.evidence_quotes,
                        })

                        st.session_state.current_question = ""
                        st.rerun()

                    except Exception as exc:
                        st.error(f"Question answering failed: {exc}")

        if st.session_state.qa_history:

            section("Conversation")

            for item in reversed(st.session_state.qa_history):

                st.markdown(
                    f"""
                    <div class="chat-question">
                        <strong>You</strong><br>
                        {html.escape(str(item["question"]))}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                with st.container(border=True):

                    st.caption("CLARITY · REPORT ASSISTANT")
                    st.write(item["answer"])

                    if item["insufficient"]:
                        st.warning(
                            "The report may not contain enough information "
                            "to answer this question."
                        )

                    if item["quotes"]:

                        with st.expander("Supporting report evidence"):

                            for quote in item["quotes"]:
                                st.markdown(f"> {quote}")


# ==========================================================
# VERIFICATION
# ==========================================================

elif st.session_state.page == "Verification":

    header(
        "FACT-PRESERVATION REVIEW",
        "Check the generated explanation.",
        "Inspect potential differences between the original report and its simplified explanation.",
    )

    show_stepper()

    if not st.session_state.report_text:

        st.info("Upload a report first.")

    elif not st.session_state.explanation:

        st.info("Generate a simplified explanation first.")

    else:

        if st.button(
            "✓ Run verification",
            type="primary",
        ):

            try:

                with st.spinner("Checking fact preservation..."):

                    st.session_state.validation = run_validation()

                st.rerun()

            except Exception as exc:
                st.error(f"Verification failed: {exc}")

        validation = st.session_state.validation

        if validation:

            missing = validation.get(
                "missing_numeric_tokens", []
            )

            quote_issues = validation.get(
                "evidence_quote_issues", []
            )

            if missing or quote_issues:
                st.warning(validation.get("status", "Review potential issues."))
            else:
                st.success(validation.get("status", "No issues flagged."))

            c1, c2 = st.columns(2)

            with c1:
                metric_card(
                    "Numeric tokens flagged",
                    len(missing),
                    "Potential omissions to inspect",
                )

            with c2:
                metric_card(
                    "Evidence quote issues",
                    len(quote_issues),
                    "Quotation mismatches to inspect",
                )

            section("Review findings")

            if missing:

                st.markdown("**Numeric tokens requiring review**")

                for token in missing:
                    st.warning(str(token))

            else:
                st.success("No numeric-token omissions were flagged.")

            if quote_issues:

                st.markdown("**Evidence quotation issues**")

                for issue in quote_issues:
                    st.write(f"• {issue}")

            else:
                st.success("No quotation issues were flagged.")

            st.caption(validation.get("note", ""))

            st.markdown("""
            <div class="callout">
                These are preliminary safeguards, not proof of
                clinical correctness. They do not detect every
                unsupported statement, altered fact or missing context.
            </div>
            """, unsafe_allow_html=True)


# ==========================================================
# EVALUATION
# ==========================================================

elif st.session_state.page == "Evaluation":

    header(
        "SYSTEM EVALUATION",
        "Measure the generated text.",
        "Review readability indicators and the evaluation information currently available.",
    )

    if not st.session_state.explanation:

        st.info("Generate a patient-friendly explanation first.")

    else:

        explanation_text = st.session_state.explanation.get(
            "explanation", ""
        )

        scores = readability(explanation_text)

        st.session_state.readability = scores

        section(
            "Readability assessment",
            "These metrics estimate text complexity, not actual patient comprehension.",
        )

        c1, c2 = st.columns(2)

        with c1:
            metric_card(
                "Flesch Reading Ease",
                scores.get("Flesch Reading Ease", "—"),
                "Higher generally indicates easier text",
            )

        with c2:
            metric_card(
                "LIX",
                scores.get("LIX", "—"),
                "Lower generally indicates easier text",
            )

        chart_data = pd.DataFrame({
            "Metric": [
                "Flesch Reading Ease",
                "LIX",
            ],
            "Score": [
                float(scores.get("Flesch Reading Ease", 0) or 0),
                float(scores.get("LIX", 0) or 0),
            ],
        })

        section("Readability visualization")

        st.bar_chart(
            chart_data.set_index("Metric"),
            use_container_width=True,
        )

        section("Clinical extraction evaluation")

        if st.session_state.extraction:

            facts = st.session_state.extraction.get("facts", [])

            metric_card(
                "Extracted facts",
                len(facts),
                "Current system output",
            )

        st.markdown("""
        <div class="callout">
            Precision, recall and F1 require manually annotated
            ground-truth facts. Do not report these metrics until
            actual evaluation has been performed.
        </div>
        """, unsafe_allow_html=True)

        section("Fact-preservation evaluation")

        if st.session_state.validation:

            validation = st.session_state.validation

            c1, c2 = st.columns(2)

            with c1:
                metric_card(
                    "Numeric tokens flagged",
                    len(validation.get("missing_numeric_tokens", [])),
                    "Potential omissions",
                )

            with c2:
                metric_card(
                    "Quotation issues",
                    len(validation.get("evidence_quote_issues", [])),
                    "Evidence mismatches",
                )

        else:

            st.info("Run verification to display available checks.")


# ==========================================================
# FOOTER
# ==========================================================

st.markdown("""
<div class="footer">
    CLARITY · CLINICAL REPORT INTELLIGENCE
    <span style="float:right">
        For report understanding only · Not for diagnosis or treatment
    </span>
</div>
""", unsafe_allow_html=True)
