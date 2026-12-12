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

# Read API key from local .env or Streamlit Cloud Secrets
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

if not API_KEY:
    try:
        API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()
    except Exception:
        API_KEY = ""

# Read model configuration
MODEL = os.getenv("GEMINI_MODEL", "").strip()

if not MODEL:
    try:
        MODEL = st.secrets.get(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        ).strip()
    except Exception:
        MODEL = "gemini-3.5-flash-lite"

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
# PREMIUM UI DESIGN  (UI ONLY)
# ==========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&display=swap');

:root {
    --primary: #0A7C72;
    --primary-dark: #06494A;
    --pulse: #19C3A6;
    --ink: #0E2A2F;
    --muted: #6B8587;
    --border: #D9E8E3;
    --background: #F2F8F6;
    --coral: #E8575A;
}

html, body, [class*="css"] {
    font-family: 'Figtree', sans-serif;
}

/* ---------- ECG-paper background ---------- */

.stApp {
    background-color: var(--background);
    background-image:
        linear-gradient(rgba(10,124,114,0.085) 1px, transparent 1px),
        linear-gradient(90deg, rgba(10,124,114,0.085) 1px, transparent 1px),
        linear-gradient(rgba(10,124,114,0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(10,124,114,0.04) 1px, transparent 1px);
    background-size: 100px 100px, 100px 100px, 20px 20px, 20px 20px;
    background-attachment: fixed;
    color: var(--ink);
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stHeader"] {
    background: transparent !important;
}

.block-container {
    position: relative;
    z-index: 1;
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
    animation: page-in 0.55s ease both;
}

@keyframes page-in {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}

[data-testid="stElementContainer"]:has(.bg-layer),
[data-testid="element-container"]:has(.bg-layer) {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
}

.bg-layer {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
}

.bg-ecg {
    position: absolute;
    left: 0;
    bottom: 9%;
    width: 100%;
    height: 200px;
}

.ecg-base {
    fill: none;
    stroke: rgba(25,195,166,0.25);
    stroke-width: 1.6;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.bg-ecg .ecg-base {
    stroke: rgba(10,124,114,0.14);
}

.ecg-pulse {
    fill: none;
    stroke: #19C3A6;
    stroke-width: 2.6;
    stroke-linecap: round;
    stroke-linejoin: round;
    stroke-dasharray: 130 870;
    stroke-dashoffset: 130;
    filter: drop-shadow(0 0 4px rgba(25,195,166,0.85));
    animation: ecg-run 6s linear infinite;
}

@keyframes ecg-run {
    from { stroke-dashoffset: 130; }
    to   { stroke-dashoffset: -870; }
}

.fl {
    position: absolute;
    fill: rgba(10,124,114,0.10);
    animation: drift 28s ease-in-out infinite;
}

.f1 { left: 30%; top: 12%; width: 34px; animation-duration: 26s; }
.f2 { left: 62%; top: 22%; width: 22px; animation-duration: 32s; animation-delay: -6s; }
.f3 { left: 84%; top: 8%;  width: 40px; animation-duration: 30s; animation-delay: -12s; }
.f4 { left: 45%; top: 58%; width: 26px; animation-duration: 36s; animation-delay: -3s; }
.f5 { left: 92%; top: 54%; width: 30px; animation-duration: 29s; animation-delay: -18s; }

.cell {
    position: absolute;
    border-radius: 50%;
    border: 2px solid rgba(25,195,166,0.22);
    background: radial-gradient(circle at 35% 35%, rgba(25,195,166,0.20), transparent 62%);
    animation: drift 34s ease-in-out infinite;
}

.c1 { left: 24%; top: 70%; width: 74px; height: 74px; }
.c2 { left: 74%; top: 38%; width: 46px; height: 46px; animation-duration: 40s; animation-delay: -9s; }
.c3 { left: 55%; top: 6%;  width: 58px; height: 58px; animation-duration: 38s; animation-delay: -20s; }

@keyframes drift {
    0%   { transform: translate(0, 0) rotate(0deg); }
    50%  { transform: translate(18px, -34px) rotate(90deg); }
    100% { transform: translate(0, 0) rotate(180deg); }
}

/* ---------- Typography ---------- */

h1, h2, h3, h4 {
    font-family: 'Fraunces', serif !important;
    color: var(--ink);
    letter-spacing: -0.4px;
}

.page-kicker {
    color: var(--primary);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.7px;
    margin-bottom: 8px;
}

.page-title {
    font-family: 'Fraunces', serif;
    color: var(--ink);
    font-size: 40px;
    font-weight: 600;
    letter-spacing: -1.2px;
    line-height: 1.15;
}

.page-title::after {
    content: "";
    display: block;
    height: 14px;
    width: 0;
    margin-top: 12px;
    background: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 14'><path d='M0 7h28l4-5 5 10 4-5h55' fill='none' stroke='%2319C3A6' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/></svg>") no-repeat left center;
    animation: draw-line 1.1s 0.2s ease-out forwards;
}

@keyframes draw-line {
    from { width: 0; }
    to   { width: 96px; }
}

.page-description {
    color: #5F7A7D;
    font-size: 14.5px;
    line-height: 1.7;
    margin-top: 8px;
    margin-bottom: 25px;
    max-width: 780px;
}

.section-title {
    font-family: 'Fraunces', serif;
    font-size: 22px;
    font-weight: 600;
    color: var(--ink);
    margin-top: 28px;
    margin-bottom: 12px;
}

.section-description {
    font-size: 12.5px;
    color: #6F8689;
    margin-top: -7px;
    margin-bottom: 15px;
}

/* ---------- Sidebar (dark clinical panel) ---------- */

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #072326 0%, #0A3336 100%);
    border-right: 1px solid #124446;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.2rem;
}

[data-testid="stSidebar"] .stMarkdown,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #8FB5B0;
}

[data-testid="stSidebar"] strong {
    color: #FFFFFF;
}

[data-testid="stSidebar"] hr {
    border-color: #17484A !important;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 5px 6px 5px;
}

.brand-icon {
    width: 43px;
    height: 43px;
    border-radius: 14px;
    background: linear-gradient(135deg, #19C3A6, #0A7C72);
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-size: 23px;
    font-weight: 800;
    box-shadow: 0 0 0 0 rgba(25,195,166,0.5);
    animation: beat 2.4s ease-in-out infinite;
}

@keyframes beat {
    0%, 100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(25,195,166,0.45); }
    14%      { transform: scale(1.1); box-shadow: 0 0 0 8px rgba(25,195,166,0); }
    28%      { transform: scale(1); }
    42%      { transform: scale(1.07); }
    56%      { transform: scale(1); }
}

.brand-name {
    font-family: 'Fraunces', serif;
    font-size: 22px;
    font-weight: 700;
    color: #FFFFFF;
}

.brand-sub {
    font-size: 9px;
    letter-spacing: 1.5px;
    color: #6FA6A0;
    font-weight: 700;
}

.side-ecg {
    width: 100%;
    height: 30px;
    margin-bottom: 18px;
}

.nav-caption {
    color: #5E918B;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.7px;
    padding: 10px 5px;
}

[data-testid="stSidebar"] .stButton > button,
[data-testid="stSidebar"] .stDownloadButton > button {
    justify-content: flex-start;
    background: transparent;
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    color: #BBD8D3;
    box-shadow: none;
    text-align: left;
}

[data-testid="stSidebar"] .stButton > button p,
[data-testid="stSidebar"] .stDownloadButton > button p {
    color: inherit;
}

[data-testid="stSidebar"] .stButton > button:hover,
[data-testid="stSidebar"] .stDownloadButton > button:hover {
    background: rgba(25,195,166,0.10);
    border-color: rgba(25,195,166,0.25);
    color: #FFFFFF;
    transform: translateX(3px);
}

[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, rgba(25,195,166,0.22), rgba(25,195,166,0.04));
    border: 1px solid rgba(25,195,166,0.18);
    border-left: 3px solid #19C3A6;
    color: #FFFFFF;
    box-shadow: none;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover,
[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"]:hover {
    background: linear-gradient(90deg, rgba(25,195,166,0.30), rgba(25,195,166,0.08));
    color: #FFFFFF;
}

/* ---------- Hero ---------- */

.hero {
    position: relative;
    overflow: hidden;
    background:
        radial-gradient(800px 320px at 88% -10%, rgba(25,195,166,0.30), transparent 62%),
        linear-gradient(120deg, #06383A, #0A5754);
    border: 1px solid #0E6A64;
    border-radius: 24px;
    padding: 36px;
    margin-bottom: 22px;
    box-shadow: 0 22px 44px -22px rgba(6,73,74,0.6);
}

.hero-ecg {
    position: absolute;
    right: 0;
    top: 0;
    width: 62%;
    height: 100%;
    z-index: 0;
}

.hero-ecg .ecg-base {
    stroke: rgba(25,195,166,0.22);
}

.hero-label,
.hero-title,
.hero-description,
.hero .pill {
    position: relative;
    z-index: 1;
}

.hero-label {
    color: #5FE0C8;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
}

.hero-label::before {
    content: "";
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #19C3A6;
    margin-right: 9px;
    animation: blink 1.4s ease-in-out infinite;
}

@keyframes blink {
    0%, 100% { opacity: 1; box-shadow: 0 0 8px #19C3A6; }
    50%      { opacity: 0.25; box-shadow: none; }
}

.hero-title {
    font-family: 'Fraunces', serif;
    color: #FFFFFF;
    font-size: 36px;
    font-weight: 600;
    line-height: 1.2;
    letter-spacing: -0.8px;
    margin-top: 12px;
}

.hero-description {
    color: #A9D0CA;
    font-size: 14.5px;
    line-height: 1.8;
    max-width: 560px;
    margin-top: 12px;
}

.hero .pill {
    background: rgba(25,195,166,0.12);
    border: 1px solid rgba(25,195,166,0.5);
    color: #7BEBD4;
}

/* ---------- Cards ---------- */

.metric-card {
    position: relative;
    background: rgba(255,255,255,0.92);
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 19px;
    min-height: 120px;
    box-shadow: 0 3px 12px rgba(23,56,61,0.04);
    overflow: hidden;
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.metric-card::before {
    content: "";
    position: absolute;
    left: 0;
    top: 0;
    height: 3px;
    width: 42px;
    background: linear-gradient(90deg, #19C3A6, #0A7C72);
    border-radius: 0 0 3px 0;
    transition: width 0.35s ease;
}

.metric-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 14px 26px -12px rgba(10,124,114,0.28);
}

.metric-card:hover::before {
    width: 100%;
}

.metric-label {
    color: #6F8689;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.7px;
}

.metric-value {
    color: var(--ink);
    font-family: 'Fraunces', serif;
    font-size: 30px;
    font-weight: 600;
    margin-top: 10px;
}

.metric-description {
    color: #8A9FA0;
    font-size: 11.5px;
    margin-top: 3px;
}

.surface {
    background: white;
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 20px;
}

.callout {
    background: rgba(232,246,241,0.95);
    border-left: 3px solid var(--primary);
    border-radius: 0 12px 12px 0;
    padding: 15px 18px;
    color: #476863;
    font-size: 13px;
    line-height: 1.7;
    margin: 15px 0;
}

.callout::before {
    content: "✚";
    color: var(--primary);
    font-weight: 800;
    margin-right: 10px;
}

.pill {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 30px;
    background: #E0F3EE;
    color: #08776F;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.5px;
}

/* ---------- Stepper ---------- */

.stepper {
    display: flex;
    align-items: center;
    background: rgba(255,255,255,0.92);
    border: 1px solid var(--border);
    border-radius: 16px;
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
    background: #EAF1EF;
    color: #809193;
    font-weight: 800;
    font-size: 12px;
}

.step-circle.active {
    background: var(--primary);
    color: white;
    animation: ring 2s ease-out infinite;
}

@keyframes ring {
    0%   { box-shadow: 0 0 0 0 rgba(25,195,166,0.55); }
    70%  { box-shadow: 0 0 0 10px rgba(25,195,166,0); }
    100% { box-shadow: 0 0 0 0 rgba(25,195,166,0); }
}

.step-circle.done {
    background: #19C3A6;
    color: #04403B;
}

.step-label {
    color: #809193;
    font-size: 11.5px;
    font-weight: 700;
}

.step-label.active {
    color: var(--primary);
}

.step-line {
    height: 2px;
    background: repeating-linear-gradient(90deg, #C9DDD7 0 6px, transparent 6px 11px);
    flex: 1;
    margin: 0 10px;
}

/* ---------- Controls ---------- */

.stButton > button,
.stDownloadButton > button {
    border-radius: 12px;
    border: 1px solid #D3E4DF;
    background: white;
    color: #2F5558;
    font-weight: 700;
    min-height: 42px;
    transition: all 0.2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: var(--primary);
    color: var(--primary);
    background: #EDF8F5;
    transform: translateY(-1px);
}

.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #12A895, #08736D);
    color: white;
    border: none;
    box-shadow: 0 6px 16px rgba(8,127,120,0.25);
}

.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
    background: linear-gradient(135deg, #0E9484, #06524F);
    color: white;
    box-shadow: 0 10px 22px rgba(8,127,120,0.32);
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

[data-testid="stAlert"] {
    border-radius: 12px;
}

[data-testid="stExpander"] {
    background: rgba(255,255,255,0.9);
    border: 1px solid var(--border);
    border-radius: 14px;
}

div[data-testid="stFileUploader"] {
    background: rgba(255,255,255,0.95);
    border: 1.5px dashed #8FC7BA;
    border-radius: 16px;
    padding: 15px;
    transition: border-color 0.25s ease, box-shadow 0.25s ease;
}

div[data-testid="stFileUploader"]:hover {
    border-color: #19C3A6;
    box-shadow: 0 0 0 4px rgba(25,195,166,0.12);
}

.stTextArea textarea, .stTextInput input {
    border-radius: 10px !important;
    background: rgba(255,255,255,0.95) !important;
}

.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 3px rgba(25,195,166,0.18) !important;
}

.chat-question {
    background: #DDF3EC;
    border: 1px solid #C9E8DE;
    border-radius: 16px 16px 3px 16px;
    padding: 13px 16px;
    margin: 12px 0 12px 12%;
}

.footer {
    color: #8FA3A4;
    font-size: 11px;
    border-top: 1px solid #D9E8E3;
    margin-top: 40px;
    padding-top: 15px;
}

#MainMenu, footer {
    visibility: hidden;
}

@media (max-width: 768px) {
    .page-title { font-size: 30px; }
    .hero { padding: 24px; }
    .hero-title { font-size: 27px; }
    .hero-ecg { width: 100%; opacity: 0.5; }
    .stepper { flex-wrap: wrap; gap: 10px; }
    .chat-question { margin-left: 0; }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
    .page-title::after { width: 96px; }
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def html_block(markup):
    """Strip indentation/blank lines so Markdown never treats HTML as code."""
    return "\n".join(
        line.strip() for line in markup.splitlines() if line.strip()
    )


def render_background():
    beat = (
        "h120 q15 -20 30 0 h20 l10 10 l15 -90 l20 140 "
        "l12 -60 h30 q20 -30 40 0 h103"
    )
    path = f"M0 100 {beat} {beat} {beat} {beat}"
    cross = '<path d="M9 2h6v7h7v6h-7v7H9v-7H2V9h7z"/>'

    st.markdown(
        html_block(f"""
        <div class="bg-layer">
        <svg class="bg-ecg" viewBox="0 0 1600 200" preserveAspectRatio="xMinYMid slice" aria-hidden="true">
        <path class="ecg-base" d="{path}"/>
        <path class="ecg-pulse" pathLength="1000" d="{path}"/>
        </svg>
        <svg class="fl f1" viewBox="0 0 24 24" aria-hidden="true">{cross}</svg>
        <svg class="fl f2" viewBox="0 0 24 24" aria-hidden="true">{cross}</svg>
        <svg class="fl f3" viewBox="0 0 24 24" aria-hidden="true">{cross}</svg>
        <svg class="fl f4" viewBox="0 0 24 24" aria-hidden="true">{cross}</svg>
        <svg class="fl f5" viewBox="0 0 24 24" aria-hidden="true">{cross}</svg>
        <span class="cell c1"></span>
        <span class="cell c2"></span>
        <span class="cell c3"></span>
        </div>
        """),
        unsafe_allow_html=True,
    )


render_background()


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
        st.error(
            "Gemini API key is missing. Configure GEMINI_API_KEY "
            "in your local .env file or Streamlit Cloud Secrets."
        )
        return None

    try:
        return get_client(API_KEY)
    except Exception as exc:
        st.error(f"Could not initialize Gemini: {exc}")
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

    st.markdown(html_block("""
    <div class="brand">
    <div class="brand-icon">✚</div>
    <div>
    <div class="brand-name">Clarity.</div>
    <div class="brand-sub">CLINICAL INTELLIGENCE</div>
    </div>
    </div>
    <svg class="side-ecg" viewBox="0 0 220 30" preserveAspectRatio="none" aria-hidden="true">
    <path class="ecg-base" d="M0 15 h24 l4 4 l6 -14 l8 22 l5 -12 h14 q6 -6 12 0 h36 l4 4 l6 -14 l8 22 l5 -12 h14 q6 -6 12 0 h30"/>
    <path class="ecg-pulse" pathLength="1000" d="M0 15 h24 l4 4 l6 -14 l8 22 l5 -12 h14 q6 -6 12 0 h36 l4 4 l6 -14 l8 22 l5 -12 h14 q6 -6 12 0 h30"/>
    </svg>
    """), unsafe_allow_html=True)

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

    hero_beat = (
        "h50 q10 -14 20 0 h20 l8 8 l12 -72 l16 110 "
        "l10 -46 h24 q16 -24 32 0"
    )
    hero_path = f"M0 110 h30 {hero_beat} {hero_beat} {hero_beat}"

    st.markdown(html_block(f"""
    <div class="hero">
    <svg class="hero-ecg" viewBox="0 0 600 220" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
    <path class="ecg-base" d="{hero_path}"/>
    <path class="ecg-pulse" pathLength="1000" d="{hero_path}"/>
    </svg>
    <div class="hero-label">CLINICAL REPORT INTELLIGENCE</div>
    <div class="hero-title">From complex reports<br>to clearer understanding.</div>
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
    """), unsafe_allow_html=True)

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
                    "pdf", "docx", "txt", "png", "jpg",
                    "jpeg", "tif", "tiff", "bmp",
                ],
                label_visibility="collapsed",
            )

            st.caption("PDF · DOCX · TXT · PNG · JPG · TIFF · BMP")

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

            glossary = explanation.get("glossary", [])

            if glossary:

                # Current schema: list of GlossaryItem dicts.
                # Old dictionary format is still supported.
                if isinstance(glossary, dict):
                    glossary_rows = [
                        {
                            "Medical term": term,
                            "Simple explanation": meaning,
                        }
                        for term, meaning in glossary.items()
                    ]
                else:
                    glossary_rows = [
                        {
                            "Medical term": item.get("term", ""),
                            "Simple explanation": item.get("definition", ""),
                        }
                        for item in glossary
                    ]

                glossary_df = pd.DataFrame(glossary_rows)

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

        if st.button("✓ Run verification", type="primary"):

            try:
                with st.spinner("Checking fact preservation..."):
                    st.session_state.validation = run_validation()

                st.rerun()

            except Exception as exc:
                st.error(f"Verification failed: {exc}")

        validation = st.session_state.validation

        if validation:

            # Collect every validation category
            issue_categories = {
                "Numeric tokens": "missing_numeric_tokens",
                "Evidence quotations": "evidence_quote_issues",
                "Missing clinical facts": "missing_facts",
                "Source value mismatches": "source_value_issues",
                "Fact name mismatches": "fact_name_issues",
                "Negation issues": "negation_issues",
                "Uncertainty issues": "uncertainty_issues",
                "Additional review flags": "review_flags",
            }

            total_issues = sum(
                len(validation.get(key, []) or [])
                for key in issue_categories.values()
            )

            if total_issues:
                st.warning(
                    f"{total_issues} potential issue(s) require review."
                )
            else:
                st.success(
                    "No issues detected by these checks."
                )

            c1, c2, c3 = st.columns(3)

            with c1:
                metric_card(
                    "Total findings",
                    total_issues,
                    "Items requiring inspection",
                )

            with c2:
                metric_card(
                    "Numeric tokens flagged",
                    len(validation.get("missing_numeric_tokens", [])),
                    "Potential omissions",
                )

            with c3:
                metric_card(
                    "Evidence quote issues",
                    len(validation.get("evidence_quote_issues", [])),
                    "Quotation mismatches",
                )

            section("Detailed review findings")

            for label, key in issue_categories.items():

                findings = validation.get(key, []) or []

                with st.expander(
                    f"{label} ({len(findings)})",
                    expanded=bool(findings),
                ):

                    if findings:
                        for finding in findings:
                            st.warning(str(finding))
                    else:
                        st.success("No issues flagged.")

            st.caption(validation.get("note", ""))

            st.markdown("""
            <div class="callout">
                These are preliminary rule-based safeguards, not proof
                of clinical correctness. Human review is still required.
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

            issue_categories = [
                "missing_numeric_tokens",
                "evidence_quote_issues",
                "missing_facts",
                "source_value_issues",
                "fact_name_issues",
                "negation_issues",
                "uncertainty_issues",
                "review_flags",
            ]

            total_issues = sum(
                len(validation.get(key, []) or [])
                for key in issue_categories
            )

            c1, c2, c3 = st.columns(3)

            with c1:
                metric_card(
                    "Total findings",
                    total_issues,
                    "Potential issues for review",
                )

            with c2:
                metric_card(
                    "Numeric tokens flagged",
                    len(validation.get("missing_numeric_tokens", [])),
                    "Potential omissions",
                )

            with c3:
                metric_card(
                    "Missing facts",
                    len(validation.get("missing_facts", [])),
                    "Potentially omitted facts",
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