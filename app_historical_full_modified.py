
import os
import re
import textwrap
import warnings
import base64
import html as html_lib
import gc
import io
import zipfile

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as st_components
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

try:
    from scipy import stats
except Exception:
    stats = None

warnings.filterwarnings("ignore")


# Early HTML escape helper used by the bilingual landing page
def html_escape(value):
    return html_lib.escape(str(value))

# =====================================================
# Page configuration
# =====================================================

st.set_page_config(
    page_title="USJ Exit Survey 2022-2025",
    page_icon="📊",
    layout="wide"
)

# =====================================================
# Institutional colors close to USJ / UAQ identity
# =====================================================

# Institutional color palette based on the USJ 150 logo
USJ_BLUE = "#232B69"
USJ_BLUE_2 = "#2F3D8E"
USJ_LIGHT_BLUE = "#EEF2FF"
USJ_RED = "#C72243"
USJ_DARK_RED = "#9F1731"
USJ_GREEN = "#2E7D32"
USJ_ORANGE = "#C9852B"
USJ_GOLD = "#A99786"
USJ_GRAY = "#F7F8FC"
USJ_TEXT = "#1B2A41"

# Professional institutional palettes using the USJ logo colors
PLOTLY_SEQ = [
    USJ_BLUE,
    USJ_RED,
    USJ_GOLD,
    USJ_BLUE_2,
    "#6F7FB8",
    "#B7A897",
    "#5A638C",
    "#D35A70",
    "#8894C8",
    "#7A6A5E",
]

# Continuous scale used for satisfaction percentages.
PLOTLY_CONT = [
    [0.00, USJ_DARK_RED],
    [0.35, USJ_RED],
    [0.55, USJ_GOLD],
    [0.75, "#D8DEFF"],
    [0.90, USJ_BLUE_2],
    [1.00, USJ_BLUE],
]

PLOTLY_DIVERGING = [
    [0.00, USJ_RED],
    [0.35, "#E8CCD2"],
    [0.50, "#F7F8FC"],
    [0.70, "#D8DEFF"],
    [1.00, USJ_BLUE],
]

RESPONSE_COLORS = {
    "Très insatisfaisante": USJ_DARK_RED,
    "Très insatisfaisant": USJ_DARK_RED,
    "Insatisfaisante": USJ_RED,
    "Insatisfait": USJ_RED,
    "Pas du tout d’accord": USJ_DARK_RED,
    "Pas d’accord": USJ_RED,
    "Satisfaisante": USJ_BLUE_2,
    "Satisfait": USJ_BLUE_2,
    "D’accord": USJ_BLUE_2,
    "Très satisfaisante": USJ_GREEN,
    "Très satisfait": USJ_GREEN,
    "Tout à fait d’accord": USJ_GREEN,
    "Pas au courant": "#8A94A6",
    "Oui": USJ_GREEN,
    "Non": USJ_DARK_RED,
}

# =====================================================
# Global CSS
# =====================================================

st.markdown(
    f"""
    <style>
    .main {{
        background-color: #FFFFFF;
    }}

    h1, h2, h3 {{
        color: {USJ_BLUE};
        font-family: Candara, Arial, sans-serif;
    }}

    div[data-testid="stMetric"] {{
        background-color: white;
        padding: 18px;
        border-radius: 18px;
        box-shadow: 0 4px 16px rgba(0,0,0,0.06);
    }}

    .stRadio > div {{
        background: linear-gradient(135deg, #F7F9FC 0%, #EEF4FF 100%);
        padding: 12px 14px;
        border-radius: 18px;
        border: 1px solid #D9E4F5;
        box-shadow: 0 6px 18px rgba(0, 27, 117, 0.06);
    }}

    .stRadio label {{
        font-family: Candara, Arial, sans-serif !important;
        font-size: 14px !important;
        color: {USJ_TEXT} !important;
    }}

    .stRadio div[role="radiogroup"] label[data-baseweb="radio"] > div:first-child {{
        border-color: #B9C7DE !important;
    }}

    /* Unified capsule navigation used by Exit Survey, Factbook and Course Unit Evaluation */
    div[data-testid="stRadio"] > div[role="radiogroup"] {{
        display:inline-flex !important;
        flex-wrap:wrap !important;
        gap:8px !important;
        align-items:center !important;
        background:linear-gradient(135deg,#FFFFFF 0%,#F3F7FF 100%) !important;
        border:1px solid #D5E0F2 !important;
        border-radius:22px !important;
        padding:8px 12px !important;
        box-shadow:0 8px 20px rgba(35,43,105,0.08) !important;
        width:auto !important;
        max-width:100% !important;
    }}
    div[data-testid="stRadio"] label[data-baseweb="radio"] {{
        margin:0 !important;
        padding:6px 10px !important;
        border-radius:999px !important;
        transition:all 0.16s ease !important;
    }}
    div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {{
        background:#FFFFFF !important;
        box-shadow:0 3px 10px rgba(35,43,105,0.07) !important;
    }}
    div[data-testid="stRadio"] label[data-baseweb="radio"] p {{
        font-family:Candara, Arial, sans-serif !important;
        font-size:15px !important;
        font-weight:750 !important;
        color:{USJ_TEXT} !important;
        margin:0 !important;
    }}

    .stSelectbox label, .stRadio > label, .stButton button {{
        font-family: Candara, Arial, sans-serif !important;
        color: {USJ_TEXT} !important;
        font-weight: 700 !important;
    }}

    div[data-baseweb="select"] > div {{
        background-color: #F3F6FB !important;
        border: 1px solid #D8E2F0 !important;
        border-radius: 12px !important;
        min-height: 44px !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.85);
    }}

    div[data-baseweb="select"] span {{
        color: {USJ_TEXT} !important;
        font-family: Candara, Arial, sans-serif !important;
    }}

    div[data-baseweb="select"] input {{
        pointer-events: none !important;
        caret-color: transparent !important;
        color: transparent !important;
    }}

    /* Dropdowns: show full long labels without the large empty panel */
    div[data-baseweb="select"] [class*="valueContainer"],
    div[data-baseweb="select"] [class*="singleValue"] {{
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        line-height: 1.25 !important;
    }}

    div[data-baseweb="popover"] {{
        width: max-content !important;
        min-width: 280px !important;
        max-width: 92vw !important;
    }}

    div[data-baseweb="popover"] > div,
    div[data-baseweb="popover"] [data-baseweb="menu"],
    div[data-baseweb="popover"] ul[role="listbox"],
    div[data-baseweb="popover"] div[role="listbox"] {{
        width: max-content !important;
        min-width: 280px !important;
        max-width: 92vw !important;
    }}

    div[data-baseweb="popover"] div[role="option"],
    div[data-baseweb="popover"] li[role="option"] {{
        width: 100% !important;
        max-width: 92vw !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        height: auto !important;
        min-height: 42px !important;
        line-height: 1.28 !important;
        padding-top: 8px !important;
        padding-bottom: 8px !important;
        overflow-wrap: anywhere !important;
        word-break: normal !important;
    }}

    div[data-baseweb="popover"] div[role="option"] *,
    div[data-baseweb="popover"] li[role="option"] * {{
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        line-height: 1.28 !important;
        max-width: 92vw !important;
        overflow-wrap: anywhere !important;
    }}

    button[kind="secondary"], button[kind="primary"], .stButton button {{
        border-radius: 18px !important;
        border: 1px solid {USJ_BLUE_2} !important;
        background: {USJ_BLUE_2} !important;
        color: #FFFFFF !important;
        box-shadow: 0 5px 14px rgba(35, 43, 105, 0.18) !important;
        min-height: 42px !important;
        font-weight: 900 !important;
    }}

    button[kind="secondary"] *, button[kind="primary"] *, .stButton button * {{
        color: #FFFFFF !important;
    }}

    button[kind="secondary"]:hover, button[kind="primary"]:hover, .stButton button:hover {{
        border-color: {USJ_BLUE} !important;
        color: #FFFFFF !important;
        background: {USJ_BLUE} !important;
        box-shadow: 0 7px 18px rgba(35, 43, 105, 0.26) !important;
    }}

    button[kind="secondary"]:hover *, button[kind="primary"]:hover *, .stButton button:hover * {{
        color: #FFFFFF !important;
    }}


    /* Factbook internal navigation: make st.tabs look like the Exit Survey / UE navigation capsule */
    div[data-testid="stTabs"] > div[role="tablist"] {{
        background: linear-gradient(135deg, #F7F9FC 0%, #EEF4FF 100%) !important;
        padding: 8px 12px !important;
        border-radius: 18px !important;
        border: 1px solid #D9E4F5 !important;
        box-shadow: 0 6px 18px rgba(0, 27, 117, 0.06) !important;
        gap: 8px !important;
        margin-bottom: 18px !important;
        overflow-x: auto !important;
        white-space: nowrap !important;
    }}

    div[data-testid="stTabs"] button[role="tab"] {{
        border-radius: 999px !important;
        padding: 8px 14px !important;
        min-height: 38px !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: {USJ_TEXT} !important;
        font-family: Candara, Arial, sans-serif !important;
        font-weight: 700 !important;
        line-height: 1.15 !important;
    }}

    div[data-testid="stTabs"] button[role="tab"] p,
    div[data-testid="stTabs"] button[role="tab"] span {{
        color: inherit !important;
        font-family: Candara, Arial, sans-serif !important;
        font-weight: 700 !important;
    }}

    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
        background: #FFFFFF !important;
        border-color: #C9D6EA !important;
        color: {USJ_RED} !important;
        box-shadow: 0 4px 12px rgba(0, 27, 117, 0.08) !important;
    }}

    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"]::before {{
        content: "";
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: {USJ_RED};
        margin-right: 8px;
        box-shadow: inset 0 0 0 3px #FFFFFF;
        vertical-align: middle;
    }}

    div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{
        display: none !important;
    }}

    div[data-testid="stTabs"] div[role="tabpanel"] {{
        padding-top: 6px !important;
    }}

    .control-panel {{
        background: linear-gradient(135deg, #FFFFFF 0%, #F7FAFF 58%, #EEF5FF 100%);
        border: 1px solid #D8E3F3;
        border-radius: 24px;
        padding: 20px 24px 16px 24px;
        margin: 12px 0 18px 0;
        box-shadow: 0 10px 28px rgba(0, 27, 117, 0.08);
    }}

    .control-title {{
        color: {USJ_BLUE};
        font-size: 22px;
        font-weight: 900;
        margin: 0 0 4px 0;
        font-family: Candara, Arial, sans-serif;
    }}

    .control-subtitle {{
        color: #5F6B7A;
        font-size: 14px;
        margin: 0 0 14px 0;
        line-height: 1.45;
        font-family: Candara, Arial, sans-serif;
    }}

    .data-chip-row {{
        display:flex;
        flex-wrap:wrap;
        gap:10px;
        margin-top:8px;
        margin-bottom:8px;
    }}

    .data-chip {{
        display:inline-flex;
        align-items:center;
        gap:7px;
        background:#FFFFFF;
        border:1px solid #D7E2F2;
        border-radius:999px;
        padding:7px 12px;
        color:{USJ_TEXT};
        font-size:13px;
        font-weight:700;
        box-shadow:0 3px 10px rgba(0,27,117,0.05);
        font-family: Candara, Arial, sans-serif;
    }}

    .data-chip strong {{
        color:{USJ_BLUE};
    }}

    .respondent-card {{
        background: linear-gradient(135deg, {USJ_BLUE} 0%, {USJ_BLUE_2} 100%);
        color:white;
        border-radius:18px;
        padding:16px 18px;
        margin-top:12px;
        margin-bottom:16px;
        box-shadow:0 8px 22px rgba(0,27,117,0.16);
        font-family: Candara, Arial, sans-serif;
        display:flex;
        justify-content:space-between;
        align-items:center;
    }}

    .respondent-card .label {{
        font-size:14px;
        opacity:0.92;
        font-weight:700;
    }}

    .respondent-card .value {{
        font-size:28px;
        font-weight:900;
        letter-spacing:0.2px;
    }}

    .nav-title {{
        margin-top: 8px;
        margin-bottom: 6px;
        font-family: Candara, Arial, sans-serif;
        color:{USJ_BLUE};
        font-size:16px;
        font-weight:900;
    }}

    .block-container {{
        padding-top: 1.2rem;
        padding-bottom: 1.5rem;
    }}
    </style>
    """,
    unsafe_allow_html=True
)

# =====================================================
# General helpers
# =====================================================

def find_excel_file():
    possible_files = [
        "Exit_Survey_all-data.xlsx",
        "Exit_Survey_all_data.xlsx",
        "Exit_Survey_Historical_Common_Questions.xlsx",
        "Exit survey all-data.xlsx",
        "Exit survey all data.xlsx",
    ]

    for file in possible_files:
        if os.path.exists(file):
            stat = os.stat(file)
            return file, stat.st_mtime, stat.st_size

    st.error("Excel file not found. Please upload the historical file to GitHub.")
    st.write("Available files:")
    st.write(os.listdir("."))
    st.stop()


@st.cache_data(show_spinner=False)
def load_data(file_path, file_mtime, file_size):
    """
    Load the Excel file with automatic cache invalidation.

    Streamlit normally keeps cached data even after a file is modified.
    By passing the file modification time and file size as cache arguments,
    the dashboard reloads the Excel automatically whenever a new version is
    uploaded to GitHub or replaced in the app directory.
    """
    df = pd.read_excel(file_path)
    df.columns = df.columns.astype(str).str.strip()
    return df




# =====================================================
# Factbook Section 1 helpers
# =====================================================

FACTBOOK_SECTION1_FILE_CANDIDATES = [
    "FB24-25 1. Effectifs étudiants HS 27-1-2026.xlsx",
    "FB24-25 1. Effectifs etudiants HS 27-1-2026.xlsx",
    "Factbook_Effectifs_Etudiants_2024_2025.xlsx",
    "Factbook_Section1_Effectifs_Etudiants.xlsx",
    "factbook_section1.xlsx",
]

FACTBOOK_YEARS = ["2019-2020", "2020-2021", "2021-2022", "2022-2023", "2023-2024", "2024-2025"]


FACTBOOK_SECTION1_TITLES = {
    "1.1": "1.1. Effectifs étudiants et Équivalent Temps Plein (ETP) par Institution : Formations diplômantes",
    "1.2": "1.2. Effectifs étudiants et Équivalent Temps Plein (ETP) par Institution : DU et Certificats",
    "1.3": "1.3. Effectifs étudiants semestre 1 par campus",
    "1.4": "1.4. Effectifs étudiants semestre 1 et ETP semestre 1 par niveau académique",
    "1.5": "1.5. Effectifs étudiants semestre 1 par programme : 1er cycle d'une formation",
    "1.6": "1.6. Effectifs étudiants semestre 1 par programme : Master",
    "1.7": "1.7. Effectifs étudiants semestre 1 par programme : PhD",
    "1.8": "1.8. Effectifs étudiants semestre 1 par programme : Autres programmes",
    "1.9": "1.9. Effectifs étudiants semestre 1 des programmes en Arabe",
    "1.10": "1.10. Effectifs étudiants semestre 1 des programmes en Anglais",
    "1.11": "1.11. Effectifs nouveaux étudiants USJ par programme : 1er cycle d'une formation",
    "1.12": "1.12. Effectifs nouveaux inscrits dans un programme de PhD",
    "1.13": "1.13. Effectifs étudiants DU et Certificats par programme",
}


def find_factbook_section1_file():
    """Find the Section 1 Factbook Excel file without touching the Exit Survey file."""
    for file_name in FACTBOOK_SECTION1_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    # Fallback: look for a likely local Excel file containing the Section 1 title.
    for file_name in os.listdir("."):
        lower = file_name.lower()
        if lower.endswith((".xlsx", ".xls")) and "effectifs" in lower and ("étudiants" in lower or "etudiants" in lower):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    return None, None, None


def _fb_is_blank(value):
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except Exception:
        pass
    return str(value).replace("\u00a0", " ").strip() in {"", "nan", "None", "NaT", "<NA>"}


def _fb_clean_cell(value):
    if _fb_is_blank(value):
        return np.nan
    if isinstance(value, str):
        cleaned = value.replace("\u00a0", " ").strip()
        return np.nan if cleaned == "" else cleaned
    return value


def _fb_apply_cell_function(df, func):
    """Apply a function cell-by-cell with pandas 2.x/3.x compatibility.

    DataFrame.applymap() is removed in recent pandas versions used by
    Streamlit Cloud/Python 3.14. DataFrame.map() is the replacement.
    The fallback keeps the app compatible with older pandas versions.
    """
    if hasattr(df, "map"):
        return df.map(func)
    return df.applymap(func)


def _fb_clean_dataframe(df):
    df = df.copy()
    df = _fb_apply_cell_function(df, _fb_clean_cell)
    df = df.dropna(how="all").dropna(axis=1, how="all")
    return df


def _fb_numeric_columns(df):
    df = df.copy()
    for col in df.columns:
        col_label = str(col).strip()
        if (
            col_label in FACTBOOK_YEARS
            or col_label == "% Var"
            or "% Var" in col_label
            or "2023-2024" in col_label
            or "2024-2025" in col_label
            or col_label == "Crédits"
        ):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _fb_fill_metadata(df, columns):
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = df[col].ffill()
    return df


def _fb_fix_total_rows(df):
    df = df.copy()
    if "Institution" in df.columns and "Champ disciplinaire" in df.columns:
        total_mask = df["Institution"].isna() & df["Champ disciplinaire"].astype(str).str.startswith("Total", na=False)
        df.loc[total_mask, "Institution"] = df.loc[total_mask, "Champ disciplinaire"]
    if "Programme" in df.columns and "Champ disciplinaire" in df.columns:
        total_mask = df["Programme"].isna() & df["Champ disciplinaire"].astype(str).str.startswith("Total", na=False)
        df.loc[total_mask, "Programme"] = df.loc[total_mask, "Champ disciplinaire"]
    return df


def _fb_parse_two_row_header(file_path, sheet_name, header_row=0, data_start=2):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_clean_dataframe(raw)

    top = list(raw.iloc[header_row])
    sub = list(raw.iloc[header_row + 1])

    groups = []
    current = None
    for value in top:
        if not _fb_is_blank(value):
            current = str(value).strip()
        groups.append(current)

    columns = []
    base_columns = {"Champ disciplinaire", "Acronyme", "Institution", "Programme", "Diplôme", "Crédits"}
    for group, sub_value in zip(groups, sub):
        group_label = None if _fb_is_blank(group) else str(group).strip()
        sub_label = None if _fb_is_blank(sub_value) else str(sub_value).strip()
        if group_label in base_columns:
            columns.append(group_label)
        elif sub_label:
            columns.append(f"{group_label} {sub_label}" if group_label else sub_label)
        elif group_label:
            columns.append(group_label)
        else:
            columns.append(f"Colonne {len(columns) + 1}")

    df = raw.iloc[data_start:].copy()
    df.columns = columns[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])
    df = _fb_numeric_columns(df)
    return df


def _fb_parse_program_sheet(file_path, sheet_name, program_type):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_clean_dataframe(raw)
    headers = [str(value).strip() if not _fb_is_blank(value) else f"Colonne {i + 1}" for i, value in enumerate(raw.iloc[1])]
    df = raw.iloc[2:].copy()
    df.columns = headers[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])
    df = _fb_numeric_columns(df)
    df["Type de programme"] = program_type
    return df


def _fb_parse_campus_sheet(file_path, sheet_name):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)
    rows = []
    i = 0

    while i < len(raw):
        first = raw.iat[i, 0] if raw.shape[1] > 0 else np.nan
        if not _fb_is_blank(first) and str(first).strip().startswith("Campus"):
            campus = str(first).strip()
            if i + 1 >= len(raw):
                break
            headers = [_fb_clean_cell(value) for value in raw.iloc[i + 1].tolist()]
            i += 2

            while i < len(raw):
                first_cell = raw.iat[i, 0] if raw.shape[1] > 0 else np.nan
                if not _fb_is_blank(first_cell) and str(first_cell).strip().startswith("Campus"):
                    break
                if all(_fb_is_blank(value) for value in raw.iloc[i].tolist()):
                    i += 1
                    break
                if not _fb_is_blank(first_cell) and str(first_cell).strip() == "Acronyme":
                    i += 1
                    continue

                values = raw.iloc[i].tolist()[:len(headers)]
                row = {headers[j]: values[j] for j in range(len(headers)) if not _fb_is_blank(headers[j])}
                if not all(_fb_is_blank(value) for value in row.values()):
                    if _fb_is_blank(row.get("Institution")) and not _fb_is_blank(row.get("Acronyme")) and str(row.get("Acronyme")).startswith("Total"):
                        total_label = str(row.get("Acronyme")).strip()
                        row["Institution"] = total_label
                        row["Acronyme"] = np.nan
                        if "Beyrouth" in total_label:
                            campus = total_label
                    row["Campus"] = campus
                    rows.append(row)
                i += 1
            continue
        i += 1

    df = pd.DataFrame(rows)
    df = _fb_clean_dataframe(df)
    df = _fb_numeric_columns(df)
    return df


def _fb_parse_level_sheet(file_path, sheet_name):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)
    rows = []
    i = 0

    while i < len(raw):
        label = raw.iat[i, 1] if raw.shape[1] > 1 else np.nan
        if not _fb_is_blank(label) and str(label).strip() in {"Effectifs étudiants semestre 1", "ETP semestre 1"}:
            indicator = str(label).strip()
            headers = [_fb_clean_cell(value) for value in raw.iloc[i + 1, 1:9].tolist()]
            i += 2
            while i < len(raw):
                name = raw.iat[i, 1] if raw.shape[1] > 1 else np.nan
                if _fb_is_blank(name):
                    break
                values = raw.iloc[i, 1:9].tolist()
                row = {headers[j]: values[j] for j in range(len(headers)) if not _fb_is_blank(headers[j])}
                row["Indicateur"] = indicator
                rows.append(row)
                i += 1
            continue
        i += 1

    df = pd.DataFrame(rows)
    df = _fb_clean_dataframe(df)
    df = _fb_numeric_columns(df)
    return df


@st.cache_data(show_spinner=False)
def load_factbook_section1(file_path, file_mtime, file_size):
    """Load only Section 1 of the Factbook from the provided Excel workbook."""
    formations_diplomantes = _fb_parse_two_row_header(file_path, "1.1. Eff Prog Dip", header_row=0, data_start=2)
    du_certificats = _fb_parse_two_row_header(file_path, "1.2. Eff DU-Cert", header_row=1, data_start=3)
    campus = _fb_parse_campus_sheet(file_path, "1.3. Eff Campus")
    niveau = _fb_parse_level_sheet(file_path, "1.4.Eff. Ni")

    program_sheets = [
        ("1.5. Effectif par prog 1er cycl", FACTBOOK_SECTION1_TITLES["1.5"]),
        ("1.6. Master", FACTBOOK_SECTION1_TITLES["1.6"]),
        ("1.7 Doctorat", FACTBOOK_SECTION1_TITLES["1.7"]),
        ("1.8 Eff", FACTBOOK_SECTION1_TITLES["1.8"]),
        ("1.9 Ar", FACTBOOK_SECTION1_TITLES["1.9"]),
        ("1.10 Ang", FACTBOOK_SECTION1_TITLES["1.10"]),
        ("1.11 Eff Nouv ét 1er cycle", FACTBOOK_SECTION1_TITLES["1.11"]),
        ("1.12 Eff nouv. ét PhD", FACTBOOK_SECTION1_TITLES["1.12"]),
    ]
    programmes = pd.concat(
        [_fb_parse_program_sheet(file_path, sheet, label) for sheet, label in program_sheets],
        ignore_index=True
    )
    du_certificats_programmes = _fb_parse_two_row_header(file_path, "1.13. Effectif par prog Du Cer", header_row=1, data_start=3)
    du_certificats_programmes["Type de programme"] = FACTBOOK_SECTION1_TITLES["1.13"]

    return {
        "formations_diplomantes": formations_diplomantes,
        "du_certificats": du_certificats,
        "campus": campus,
        "niveau": niveau,
        "programmes": programmes,
        "du_certificats_programmes": du_certificats_programmes,
    }


# =====================================================
# Factbook Section 2 helpers
# =====================================================

FACTBOOK_SECTION2_FILE_CANDIDATES = [
    "FB24-25 2. Effectifs diplômés HS 27-1-2026.xlsx",
    "FB24-25 2. Effectifs diplomés HS 27-1-2026.xlsx",
    "FB24-25 2. Effectifs diplomes HS 27-1-2026.xlsx",
    "Factbook_Effectifs_Diplomes_2024_2025.xlsx",
    "Factbook_Section2_Effectifs_Diplomes.xlsx",
    "factbook_section2.xlsx",
]

FACTBOOK_SECTION2_TITLES = {
    "2.1": "2.1. Effectifs diplômés par programme : 1er cycle d'une formation",
    "2.2": "2.2. Effectifs diplômés par programme : Master",
    "2.3": "2.3. Effectifs diplômés par programme : PhD",
    "2.4": "2.4. Effectifs diplômés par programme : Autres programmes",
    "2.5": "Effectifs diplômés par niveau académique",
}


def find_factbook_section2_file():
    """Find the Section 2 Factbook Excel file without touching the Exit Survey file."""
    for file_name in FACTBOOK_SECTION2_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    # Fallback for deployment when the filename is slightly normalized by the repository.
    for file_name in os.listdir("."):
        lower = file_name.lower()
        normalized = lower.replace("ô", "o").replace("é", "e").replace("è", "e")
        if lower.endswith((".xlsx", ".xls")) and "effectifs" in normalized and "diplom" in normalized:
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    return None, None, None


def _fb_parse_graduate_program_sheet(file_path, sheet_name, section_title, header_row=1):
    """Parse Section 2 programme sheets and normalize the programme label."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_clean_dataframe(raw)

    headers = [str(value).strip() if not _fb_is_blank(value) else f"Colonne {i + 1}" for i, value in enumerate(raw.iloc[header_row])]
    df = raw.iloc[header_row + 1:].copy()
    df.columns = headers[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])

    if "Diplôme" in df.columns:
        df = df.rename(columns={"Diplôme": "Programme"})

    if "Programme" in df.columns:
        footnote_mask = df["Programme"].astype(str).str.strip().str.startswith("*")
        df = df[~footnote_mask].copy()

    df = _fb_numeric_columns(df)
    df["Sous-section"] = section_title
    return df


def _fb_parse_graduate_level_sheet(file_path, sheet_name):
    """Parse Section 2 academic-level graduate totals."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    header_row = None
    for i in range(len(raw)):
        row_values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        if "Niveau académique" in row_values:
            header_row = i
            break

    if header_row is None:
        return pd.DataFrame()

    first_valid_col = None
    for j, value in enumerate(raw.iloc[header_row].tolist()):
        if not _fb_is_blank(value) and str(value).strip() == "Niveau académique":
            first_valid_col = j
            break

    if first_valid_col is None:
        return pd.DataFrame()

    headers = [_fb_clean_cell(value) for value in raw.iloc[header_row, first_valid_col:first_valid_col + 9].tolist()]
    df = raw.iloc[header_row + 1:, first_valid_col:first_valid_col + len(headers)].copy()
    df.columns = headers[:len(df.columns)]
    df = _fb_clean_dataframe(df)

    if "Niveau académique" in df.columns:
        df = df[~df["Niveau académique"].astype(str).str.strip().str.startswith("*")].copy()

    df = _fb_numeric_columns(df)
    return df


@st.cache_data(show_spinner=False)
def load_factbook_section2(file_path, file_mtime, file_size):
    """Load only Section 2 of the Factbook from the provided Excel workbook."""
    program_sheets = [
        ("2.1 Eff diplômés 1er cycle form", FACTBOOK_SECTION2_TITLES["2.1"], 2),
        ("2.2. Effectifs diplômés Master", FACTBOOK_SECTION2_TITLES["2.2"], 1),
        ("2.3. Effectifs diplômés PhD", FACTBOOK_SECTION2_TITLES["2.3"], 1),
        ("2.4 Autres", FACTBOOK_SECTION2_TITLES["2.4"], 1),
    ]

    programmes = pd.concat(
        [_fb_parse_graduate_program_sheet(file_path, sheet, label, header_row=header_row) for sheet, label, header_row in program_sheets],
        ignore_index=True
    )
    niveau = _fb_parse_graduate_level_sheet(file_path, "2.5 par niveau")

    return {
        "programmes": programmes,
        "niveau": niveau,
    }




# =====================================================
# Factbook Section 3 helpers
# =====================================================

FACTBOOK_SECTION3_FILE_CANDIDATES = [
    "FB24-25 3. Retention HS 27-1-2026.xlsx",
    "FB24-25 3. Rétention HS 27-1-2026.xlsx",
    "Factbook_Retention_2024_2025.xlsx",
    "Factbook_Section3_Retention.xlsx",
    "factbook_section3.xlsx",
]

FACTBOOK_SECTION3_TITLES = {
    "3.1": "3.1. Taux de rétention : Cohorte Semestre 1 - 2024-2025",
    "3.2": "3.2. Évolution du taux de rétention dans un même programme",
    "3.3": "3.3. Évolution du taux de rétention à l'USJ",
}


def find_factbook_section3_file():
    """Find the Section 3 Factbook Excel file without touching the other Factbook files."""
    for file_name in FACTBOOK_SECTION3_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    for file_name in os.listdir("."):
        lower = file_name.lower()
        normalized = lower.replace("é", "e").replace("è", "e").replace("ê", "e")
        if lower.endswith((".xlsx", ".xls")) and ("retention" in normalized or "rétention" in lower):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    return None, None, None


def _fb_parse_retention_cohort_sheet(file_path, sheet_name):
    """Parse Section 3.1: retention rates for the 2024-2025 cohort."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    header_row = None
    for i in range(len(raw)):
        row_values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        if "Champ disciplinaire" in row_values and "Acronyme" in row_values and "Programme" in row_values:
            header_row = i
            break

    if header_row is None:
        return pd.DataFrame()

    headers = [str(value).strip() if not _fb_is_blank(value) else f"Colonne {i + 1}" for i, value in enumerate(raw.iloc[header_row])]
    df = raw.iloc[header_row + 1:].copy()
    df.columns = headers[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])

    if "Programme" in df.columns:
        df = df[~df["Programme"].astype(str).str.strip().str.startswith("*")].copy()

    df = _fb_numeric_columns(df)
    return df


def _fb_parse_retention_evolution_sheet(file_path, sheet_name, section_title):
    """Parse Section 3.2 or 3.3: evolution of retention rates by programme."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    header_row = None
    year_row = None
    for i in range(len(raw) - 1):
        row_values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        next_values = [str(v).strip() for v in raw.iloc[i + 1].tolist() if not _fb_is_blank(v)]
        if "Champ disciplinaire" in row_values and "Acronyme" in row_values and any(y in next_values for y in FACTBOOK_YEARS):
            header_row = i
            year_row = i + 1
            break

    if header_row is None or year_row is None:
        return pd.DataFrame()

    headers = []
    for j in range(raw.shape[1]):
        top = raw.iat[header_row, j]
        bottom = raw.iat[year_row, j]
        if not _fb_is_blank(bottom) and str(bottom).strip() in FACTBOOK_YEARS:
            headers.append(str(bottom).strip())
        elif not _fb_is_blank(top):
            label = str(top).strip()
            if label == "Intitulé du programme":
                label = "Programme"
            headers.append(label)
        else:
            headers.append(f"Colonne {j + 1}")

    df = raw.iloc[year_row + 1:].copy()
    df.columns = headers[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])

    if "Programme" in df.columns:
        df = df[~df["Programme"].astype(str).str.strip().str.startswith("*")].copy()

    df = _fb_numeric_columns(df)
    df["Sous-section"] = section_title
    return df


@st.cache_data(show_spinner=False)
def load_factbook_section3(file_path, file_mtime, file_size):
    """Load only Section 3 of the Factbook from the provided Excel workbook."""
    cohort = _fb_parse_retention_cohort_sheet(file_path, "3.1 Retention par programme")
    evolution_programme = _fb_parse_retention_evolution_sheet(
        file_path,
        "3.2 Evolution par prog",
        FACTBOOK_SECTION3_TITLES["3.2"],
    )
    evolution_usj = _fb_parse_retention_evolution_sheet(
        file_path,
        "3.3 Evolution USJ",
        FACTBOOK_SECTION3_TITLES["3.3"],
    )

    return {
        "cohort": cohort,
        "evolution_programme": evolution_programme,
        "evolution_usj": evolution_usj,
    }


def fb_format_rate(value, digits=1):
    """Format a rate/percentage value stored either as a proportion, percentage, or percent string."""
    if _fb_is_blank(value):
        return ""
    raw_value = str(value).replace("\u00a0", " ").strip()
    has_percent_symbol = raw_value.endswith("%")
    numeric = pd.to_numeric(raw_value.replace("%", "").replace(" ", "").replace(",", "."), errors="coerce")
    if pd.isna(numeric):
        return "NA"
    pct_value = float(numeric)
    if not has_percent_symbol and abs(pct_value) <= 1.5:
        pct_value *= 100
    return f"{pct_value:.{digits}f}%"


def fb_rate_delta_info(current_value, previous_value):
    """Return evolution in percentage points for retention-rate heatmaps."""
    current_value = pd.to_numeric(current_value, errors="coerce")
    previous_value = pd.to_numeric(previous_value, errors="coerce")
    if pd.isna(current_value) or pd.isna(previous_value):
        return "", USJ_TEXT

    current_pct = float(current_value) * 100 if abs(float(current_value)) <= 1.5 else float(current_value)
    previous_pct = float(previous_value) * 100 if abs(float(previous_value)) <= 1.5 else float(previous_value)
    delta = current_pct - previous_pct

    if abs(delta) < 0.05:
        return "= 0.0 pt", "#6B7280"
    if delta > 0:
        return f"▲ +{delta:.1f} pts", USJ_GREEN
    return f"▼ {delta:.1f} pts", USJ_RED



# =====================================================
# Factbook Section 4 helpers
# =====================================================

FACTBOOK_SECTION4_FILE_CANDIDATES = [
    "FB24-25 4. Taux de diplomation HS 27-1-2026.xlsx",
    "FB24-25 4. Taux diplomation HS 27-1-2026.xlsx",
    "Factbook_Taux_Diplomation_2024_2025.xlsx",
    "Factbook_Section4_Taux_Diplomation.xlsx",
    "factbook_section4.xlsx",
]

FACTBOOK_SECTION4_TITLES = {
    "4.1": "4.1. Taux de diplomation par programme : Diplomation à temps (100% de la durée du programme)",
    "4.2": "4.2. Taux de diplomation par programme : Diplomation après 150% de la durée du programme",
}

FACTBOOK_DIPLOMATION_YEARS = [
    "2014-2015",
    "2015-2016",
    "2016-2017",
    "2017-2018",
    "2018-2019",
    "2019-2020",
    "2020-2021",
    "2021-2022",
]


def find_factbook_section4_file():
    """Find the Section 4 Factbook Excel file without touching the other Factbook files."""
    for file_name in FACTBOOK_SECTION4_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    for file_name in os.listdir("."):
        lower = file_name.lower()
        normalized = lower.replace("é", "e").replace("è", "e").replace("ê", "e")
        if lower.endswith((".xlsx", ".xls")) and ("diplomation" in normalized or "diplome" in normalized):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    return None, None, None


def _fb_parse_diplomation_sheet(file_path, sheet_name, section_title):
    """Parse Section 4 sheets with paired cohort size (n) and diplomation-rate (%) columns."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    header_row = None
    for i in range(len(raw)):
        row_values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        if "Champ disciplinaire" in row_values and "Acronyme" in row_values and "Programme" in row_values:
            header_row = i
            break

    if header_row is None:
        return pd.DataFrame()

    year_row = header_row + 1
    metric_row = header_row + 2

    columns = []
    current_year = None
    for j in range(raw.shape[1]):
        top = raw.iat[header_row, j]
        year_value = raw.iat[year_row, j] if year_row < len(raw) else np.nan
        metric_value = raw.iat[metric_row, j] if metric_row < len(raw) else np.nan

        if not _fb_is_blank(year_value) and str(year_value).strip() in FACTBOOK_DIPLOMATION_YEARS:
            current_year = str(year_value).strip()

        metric_label = None if _fb_is_blank(metric_value) else str(metric_value).strip().lower()
        if current_year and metric_label in {"n", "%"}:
            columns.append(f"Cohorte {current_year}" if metric_label == "n" else f"Taux {current_year}")
        elif not _fb_is_blank(top):
            label = str(top).strip()
            if label.strip().lower() == "crédits" or label.strip().lower() == "crédits" or label.strip().lower() == "crédits":
                label = "Crédits"
            if label.strip().lower() == " crédits":
                label = "Crédits"
            columns.append(label)
        else:
            columns.append(f"Colonne {j + 1}")

    df = raw.iloc[metric_row + 1:].copy()
    df.columns = columns[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])

    if "Programme" in df.columns:
        df = df[~df["Programme"].astype(str).str.strip().str.startswith("*")].copy()

    for col in df.columns:
        if col == "Crédits" or str(col).startswith("Cohorte ") or str(col).startswith("Taux "):
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["Sous-section"] = section_title
    return df


@st.cache_data(show_spinner=False)
def load_factbook_section4(file_path, file_mtime, file_size):
    """Load only Section 4 of the Factbook from the provided Excel workbook."""
    diplomation_100 = _fb_parse_diplomation_sheet(
        file_path,
        "4.1 Evolution Taux à temps ",
        FACTBOOK_SECTION4_TITLES["4.1"],
    )
    diplomation_150 = _fb_parse_diplomation_sheet(
        file_path,
        "4.2 Evolution Taux 150%",
        FACTBOOK_SECTION4_TITLES["4.2"],
    )

    return {
        "diplomation_100": diplomation_100,
        "diplomation_150": diplomation_150,
    }


def _fb_diplomation_years(data):
    return [year for year in FACTBOOK_DIPLOMATION_YEARS if f"Taux {year}" in data.columns]


def _fb_diplomation_latest_year(data):
    years = _fb_diplomation_years(data)
    return years[-1] if years else None


def _fb_add_diplomation_heatmap_annotations(fig, matrix, value_font_size=14, delta_font_size=10, dark_threshold=0.55):
    """Add rate labels with two decimals and evolution indicators inside diplomation heatmaps."""
    numeric = matrix.apply(pd.to_numeric, errors="coerce")
    values_pct = numeric.apply(lambda col: col.map(lambda v: np.nan if pd.isna(v) else (float(v) * 100 if abs(float(v)) <= 1.5 else float(v))))
    values_flat = values_pct.to_numpy(dtype=float)
    min_value = np.nanmin(values_flat) if np.isfinite(values_flat).any() else 0
    max_value = np.nanmax(values_flat) if np.isfinite(values_flat).any() else 100
    value_range = max_value - min_value if max_value != min_value else 1
    columns = numeric.columns.tolist()

    for row_label in numeric.index.tolist():
        for col_index, col_label in enumerate(columns):
            value = numeric.loc[row_label, col_label]
            if pd.isna(value):
                continue

            value_pct = float(value) * 100 if abs(float(value)) <= 1.5 else float(value)
            intensity = (value_pct - min_value) / value_range
            value_color = "#FFFFFF" if intensity >= dark_threshold else USJ_BLUE

            if col_index == 0:
                fig.add_annotation(
                    x=col_label,
                    y=row_label,
                    text=f"<b>{fb_format_rate(value, digits=2)}</b>",
                    showarrow=False,
                    font=dict(family="Candara, Arial", size=value_font_size, color=value_color),
                )
                continue

            previous_col = columns[col_index - 1]
            previous_value = numeric.loc[row_label, previous_col]
            delta_text, delta_color = fb_rate_delta_info(value, previous_value)

            fig.add_annotation(
                x=col_label,
                y=row_label,
                text=f"<b>{fb_format_rate(value, digits=2)}</b>",
                showarrow=False,
                yshift=9,
                font=dict(family="Candara, Arial", size=value_font_size, color=value_color),
            )
            if delta_text:
                fig.add_annotation(
                    x=col_label,
                    y=row_label,
                    text=f"<b>{delta_text}</b>",
                    showarrow=False,
                    yshift=-12,
                    font=dict(family="Candara, Arial", size=delta_font_size, color=delta_color),
                    bgcolor="rgba(255,255,255,0.82)",
                    bordercolor="rgba(216,226,240,0.85)",
                    borderwidth=1,
                    borderpad=2,
                )
    return fig


def fb_add_rate_heatmap_annotations(fig, matrix, value_font_size=15, delta_font_size=12, dark_threshold=0.55):
    """Add readable retention-rate labels and point changes inside a heatmap."""
    numeric = matrix.apply(pd.to_numeric, errors="coerce")
    values_pct = numeric.apply(lambda col: col.map(lambda v: np.nan if pd.isna(v) else (float(v) * 100 if abs(float(v)) <= 1.5 else float(v))))
    values_flat = values_pct.to_numpy(dtype=float)
    min_value = np.nanmin(values_flat) if np.isfinite(values_flat).any() else 0
    max_value = np.nanmax(values_flat) if np.isfinite(values_flat).any() else 100
    value_range = max_value - min_value if max_value != min_value else 1
    columns = numeric.columns.tolist()

    for row_label in numeric.index.tolist():
        for col_index, col_label in enumerate(columns):
            value = numeric.loc[row_label, col_label]
            if pd.isna(value):
                continue

            value_pct = float(value) * 100 if abs(float(value)) <= 1.5 else float(value)
            intensity = (value_pct - min_value) / value_range
            value_color = "#FFFFFF" if intensity >= dark_threshold else USJ_BLUE

            if col_index == 0:
                fig.add_annotation(
                    x=col_label,
                    y=row_label,
                    text=f"<b>{fb_format_rate(value)}</b>",
                    showarrow=False,
                    font=dict(family="Candara, Arial", size=value_font_size, color=value_color),
                )
                continue

            previous_col = columns[col_index - 1]
            previous_value = numeric.loc[row_label, previous_col]
            delta_text, delta_color = fb_rate_delta_info(value, previous_value)

            fig.add_annotation(
                x=col_label,
                y=row_label,
                text=f"<b>{fb_format_rate(value)}</b>",
                showarrow=False,
                yshift=9,
                font=dict(family="Candara, Arial", size=value_font_size, color=value_color),
            )
            if delta_text:
                fig.add_annotation(
                    x=col_label,
                    y=row_label,
                    text=f"<b>{delta_text}</b>",
                    showarrow=False,
                    yshift=-12,
                    font=dict(family="Candara, Arial", size=delta_font_size, color=delta_color),
                    bgcolor="rgba(255,255,255,0.80)",
                    bordercolor="rgba(216,226,240,0.85)",
                    borderwidth=1,
                    borderpad=2,
                )
    return fig

def fb_format_number(value, digits=0):
    if pd.isna(value):
        return "NA"
    if abs(float(value) - round(float(value))) < 0.000001 and digits == 0:
        return f"{int(round(float(value))):,}".replace(",", " ")
    return f"{float(value):,.{digits}f}".replace(",", " ")


def fb_format_pct(value):
    if pd.isna(value):
        return "NA"
    pct_value = float(value) * 100
    # Keep tiny variations readable: -0.02% should not become -0.0%.
    if 0 < abs(pct_value) < 0.1:
        return f"{pct_value:.2f}%"
    return f"{pct_value:.1f}%"


def fb_text_number(value, digits=0):
    """Readable number label for Plotly text."""
    return "" if pd.isna(value) else fb_format_number(value, digits=digits)


def fb_heatmap_delta_info(current_value, previous_value):
    """Return a compact colored delta label for heatmap cells.

    The first displayed year has no previous value, so it stays blank.
    Later years show the percentage change versus the previous year using:
    ▲ positive, ▼ negative, = stable.
    """
    current_value = pd.to_numeric(current_value, errors="coerce")
    previous_value = pd.to_numeric(previous_value, errors="coerce")

    if pd.isna(current_value) or pd.isna(previous_value):
        return "", USJ_TEXT

    if abs(float(current_value) - float(previous_value)) < 0.000001:
        return "= 0.0%", "#6B7280"

    if abs(float(previous_value)) < 0.000001:
        if current_value > previous_value:
            return "▲", USJ_GREEN
        return "▼", USJ_RED

    pct_change = (float(current_value) - float(previous_value)) / abs(float(previous_value)) * 100
    if pct_change > 0:
        return f"▲ +{pct_change:.1f}%", USJ_GREEN
    return f"▼ {pct_change:.1f}%", USJ_RED


def fb_add_heatmap_value_annotations(fig, matrix, value_font_size=15, delta_font_size=12, dark_threshold=0.55):
    """Add readable values and percentage-change indicators inside a heatmap.

    Values are shown for every cell. From the second year onward, a second
    line shows the evolution versus the previous year with a green up arrow,
    red down arrow, or grey equality sign.
    """
    numeric = matrix.apply(pd.to_numeric, errors="coerce")
    values_flat = numeric.to_numpy(dtype=float)
    min_value = np.nanmin(values_flat) if np.isfinite(values_flat).any() else 0
    max_value = np.nanmax(values_flat) if np.isfinite(values_flat).any() else 1
    value_range = max_value - min_value if max_value != min_value else 1
    columns = numeric.columns.tolist()

    for row_label in numeric.index.tolist():
        for col_index, col_label in enumerate(columns):
            value = numeric.loc[row_label, col_label]
            if pd.isna(value):
                continue

            intensity = (float(value) - min_value) / value_range
            value_color = "#FFFFFF" if intensity >= dark_threshold else USJ_BLUE

            if col_index == 0:
                fig.add_annotation(
                    x=col_label,
                    y=row_label,
                    text=f"<b>{fb_format_number(value)}</b>",
                    showarrow=False,
                    font=dict(family="Candara, Arial", size=value_font_size, color=value_color),
                )
                continue

            previous_col = columns[col_index - 1]
            previous_value = numeric.loc[row_label, previous_col]
            delta_text, delta_color = fb_heatmap_delta_info(value, previous_value)

            fig.add_annotation(
                x=col_label,
                y=row_label,
                text=f"<b>{fb_format_number(value)}</b>",
                showarrow=False,
                yshift=9,
                font=dict(family="Candara, Arial", size=value_font_size, color=value_color),
            )
            if delta_text:
                fig.add_annotation(
                    x=col_label,
                    y=row_label,
                    text=f"<b>{delta_text}</b>",
                    showarrow=False,
                    yshift=-12,
                    font=dict(family="Candara, Arial", size=delta_font_size, color=delta_color),
                    bgcolor="rgba(255,255,255,0.78)",
                    bordercolor="rgba(216,226,240,0.85)",
                    borderwidth=1,
                    borderpad=2,
                )
    return fig


def fb_force_integer_trace_text(fig, orientation="v"):
    """Force Factbook chart labels to display rounded whole numbers only.

    Some Factbook values, especially ETP values, may be stored as decimal numbers
    in the Excel file. The dashboard should display them as rounded counts in
    labels, while keeping the underlying values unchanged for plotting.
    """
    for trace in fig.data:
        values = None
        if orientation == "h" and hasattr(trace, "x"):
            values = trace.x
        elif hasattr(trace, "y"):
            values = trace.y
        elif hasattr(trace, "x"):
            values = trace.x

        if values is None:
            continue

        labels = []
        for value in values:
            try:
                numeric_value = pd.to_numeric(value, errors="coerce")
            except Exception:
                numeric_value = np.nan
            labels.append("" if pd.isna(numeric_value) else fb_format_number(numeric_value, digits=0))

        trace.text = labels

    fig.update_traces(texttemplate="%{text}")
    return fig


def fb_add_value_padding(fig, data, value_col, orientation="h", extra_ratio=0.18):
    """Add visual padding so outside value labels are not clipped."""
    if value_col not in data.columns:
        return fig
    values = pd.to_numeric(data[value_col], errors="coerce")
    max_value = values.max()
    min_value = values.min()
    if pd.isna(max_value):
        return fig
    if orientation == "h":
        right = max_value * (1 + extra_ratio) if max_value > 0 else max_value + 1
        left = min(0, min_value * (1 + extra_ratio)) if pd.notna(min_value) else 0
        fig.update_xaxes(range=[left, right], automargin=True)
    else:
        top = max_value * (1 + extra_ratio) if max_value > 0 else max_value + 1
        bottom = min(0, min_value * (1 + extra_ratio)) if pd.notna(min_value) else 0
        fig.update_yaxes(range=[bottom, top], automargin=True)
    return fig


def fb_move_legend_below(fig, bottom_margin=130):
    """Place long legends below the plot to avoid covering bars/lines."""
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.24,
            xanchor="left",
            x=0,
            title=None,
            font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        ),
        margin=dict(l=80, r=90, t=105, b=bottom_margin),
    )
    return fig


def fb_polish_horizontal_bar(fig, data, value_col, left_margin=300, right_margin=110, bottom_margin=130, showlegend=True):
    """Improve Factbook horizontal bars: readable labels, no clipped values, no legend overlap."""
    fb_force_integer_trace_text(fig, orientation="h")
    fb_add_value_padding(fig, data, value_col, orientation="h", extra_ratio=0.24)
    fig.update_traces(
        textfont=dict(size=15, family="Candara, Arial", color=USJ_TEXT),
        insidetextfont=dict(size=15, family="Candara, Arial", color="white"),
        outsidetextfont=dict(size=15, family="Candara, Arial", color=USJ_TEXT),
        cliponaxis=False,
    )
    fig.update_yaxes(automargin=True, tickfont=dict(size=13, family="Candara, Arial", color=USJ_TEXT))
    fig.update_xaxes(automargin=True, tickfont=dict(size=13, family="Candara, Arial", color=USJ_TEXT))
    fig.update_layout(
        margin=dict(l=left_margin, r=right_margin, t=115, b=bottom_margin if showlegend else 75),
        uniformtext_minsize=13,
        uniformtext_mode="show",
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
    )
    if showlegend:
        fb_move_legend_below(fig, bottom_margin=bottom_margin)
        fig.update_layout(margin=dict(l=left_margin, r=right_margin, t=105, b=bottom_margin))
    else:
        fig.update_layout(showlegend=False)
    return fig


def fb_polish_vertical_bar(fig, data, value_col, bottom_margin=85):
    """Improve Factbook vertical bars and keep value labels visible."""
    fb_force_integer_trace_text(fig, orientation="v")
    fb_add_value_padding(fig, data, value_col, orientation="v", extra_ratio=0.22)
    fig.update_traces(
        textfont=dict(size=15, family="Candara, Arial", color=USJ_TEXT),
        cliponaxis=False,
    )
    fig.update_xaxes(automargin=True, tickfont=dict(size=13, family="Candara, Arial", color=USJ_TEXT))
    fig.update_yaxes(automargin=True, tickfont=dict(size=13, family="Candara, Arial", color=USJ_TEXT))
    fig.update_layout(
        margin=dict(l=80, r=90, t=115, b=bottom_margin),
        uniformtext_minsize=13,
        uniformtext_mode="show",
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
    )
    return fig


def fb_polish_line(fig, data, value_col, bottom_margin=145):
    """Improve Factbook line charts: readable labels, less overlap, and legend outside the plot area."""
    fb_force_integer_trace_text(fig, orientation="v")
    fb_add_value_padding(fig, data, value_col, orientation="v", extra_ratio=0.22)

    label_positions = [
        "top center", "bottom center", "middle right", "middle left",
        "top right", "bottom right", "top left", "bottom left",
    ]
    for trace_index, trace in enumerate(fig.data):
        try:
            n_points = len(trace.x)
        except Exception:
            n_points = 0
        if n_points:
            trace.textposition = [label_positions[(trace_index + i) % len(label_positions)] for i in range(n_points)]
        trace.mode = "lines+markers+text"
        trace.texttemplate = "%{text}"
        trace.textfont = dict(size=14, family="Candara, Arial", color=USJ_TEXT)
        trace.marker = dict(size=8)
        trace.line = dict(width=2.8)
        trace.cliponaxis = False

    fig.update_xaxes(automargin=True, tickfont=dict(size=13, family="Candara, Arial", color=USJ_TEXT))
    fig.update_yaxes(automargin=True, tickfont=dict(size=13, family="Candara, Arial", color=USJ_TEXT))
    fb_move_legend_below(fig, bottom_margin=bottom_margin)
    current_height = fig.layout.height if fig.layout.height else 0
    fig.update_layout(
        height=max(current_height, 900),
        margin=dict(l=90, r=120, t=130, b=bottom_margin),
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        hovermode="x unified",
    )
    return fig


def _fb_is_percent_column(column_name):
    label = str(column_name).lower()
    return (
        "%" in label
        or "pourcentage" in label
        or "percent" in label
        or "rétention" in label
        or "retention" in label
        or "taux" in label
    )


def _fb_is_numeric_like(value):
    if _fb_is_blank(value):
        return False
    try:
        float(str(value).replace(" ", "").replace("%", "").replace(",", "."))
        return True
    except Exception:
        return False


def _fb_table_value(value, column_name):
    """Format Factbook table values with the same polished presentation logic used in the dashboard."""
    if _fb_is_blank(value):
        return ""

    if isinstance(value, str):
        raw = value.replace("\u00a0", " ").strip()
        if raw in {"NA", "N/A", ""} or raw.endswith("%"):
            return raw
    else:
        raw = value

    if _fb_is_percent_column(column_name):
        try:
            numeric = float(str(raw).replace(" ", "").replace("%", "").replace(",", "."))
            # Factbook variation columns are usually stored as proportions in the Excel.
            if abs(numeric) <= 1.5:
                return fb_format_pct(numeric)
            return f"{numeric:.1f}%"
        except Exception:
            return str(raw)

    if _fb_is_numeric_like(raw):
        try:
            numeric = float(str(raw).replace(" ", "").replace("%", "").replace(",", "."))
            return f"{int(round(numeric)):,}".replace(",", " ")
        except Exception:
            pass

    return str(raw)


def _fb_is_negative_percent_value(value, column_name):
    """Return True when a Factbook percentage/variation value is negative.

    This is used only for display styling so that negative % Var cells are
    highlighted in red without changing the underlying data.
    """
    if not _fb_is_percent_column(column_name) or _fb_is_blank(value):
        return False
    try:
        raw = str(value).replace("\u00a0", " ").strip()
        raw = raw.replace(" ", "").replace("%", "").replace(",", ".")
        if raw.upper() in {"NA", "N/A", ""}:
            return False
        return float(raw) < 0
    except Exception:
        return False


def _fb_table_is_total_row(row):
    text = " ".join(str(v) for v in row.values if not _fb_is_blank(v)).strip().lower()
    return text.startswith("total") or " total " in f" {text} "


def render_factbook_table(df, title, note=None, max_height=560, hide_columns=None, percent_2_dec_cols=None, column_widths=None):
    """Render Factbook tables with the same USJ-styled card/table design used in the Exit Survey pages."""
    display_title = fbt(title)
    display_note = fbt(note) if note else note
    if df is None or df.empty:
        st.info(fbt("Aucune donnée disponible pour") + f" {display_title}.")
        return

    table = df.copy()
    percent_2_dec_cols = set(percent_2_dec_cols or [])

    # Section 5 demographic percentage columns must always be shown with 2 decimals.
    # This covers gender and nationality tables even when they are rendered through
    # the generic Factbook table function.
    section5_title_tokens = ["5.", "Répartition genre", "Nationalité", "Profil démographique"]
    if any(token in str(title) for token in section5_title_tokens):
        percent_2_dec_cols.update([col for col in table.columns if _fb_is_percent_column(col)])

    # Columns used internally for filtering/section separation should not appear
    # in the visual Factbook tables.
    default_hidden_columns = {"Type de programme", "Diplôme"}
    hide_columns = default_hidden_columns.union(set(hide_columns or []))

    table = table[[col for col in table.columns if col not in hide_columns]]
    table = table.dropna(how="all").copy()

    if table.empty:
        st.info(fbt("Aucune donnée disponible pour") + f" {display_title}.")
        return

    numeric_cols = [col for col in table.columns if col in percent_2_dec_cols or pd.to_numeric(table[col], errors="coerce").notna().mean() >= 0.55 or _fb_is_percent_column(col)]

    header_html = "".join(
        f"<th class='{'num-col' if col in numeric_cols else 'text-col'}'>{html_escape(fbt(col))}</th>"
        for col in table.columns
    )

    body_rows = []
    for _, row in table.iterrows():
        row_class = "total-row" if _fb_table_is_total_row(row) else ""
        cells = []
        for col in table.columns:
            cls_parts = ["num-cell" if col in numeric_cols else "text-cell"]
            if _fb_is_negative_percent_value(row[col], col):
                cls_parts.append("negative-pct")
            cls = " ".join(cls_parts)
            if col in percent_2_dec_cols:
                display_value = fb_format_rate(row[col], digits=2)
            else:
                display_value = _fb_table_value(row[col], col)
            cells.append(f"<td class='{cls}'>{html_escape(display_value)}</td>")
        body_rows.append(f"<tr class='{row_class}'>" + "".join(cells) + "</tr>")

    note_html = f"<div class='fb-table-note'>{html_escape(display_note)}</div>" if display_note else ""
    row_count = len(table)
    row_label = fbt("1 ligne") if row_count == 1 else f"{row_count} {fbt('lignes')}"

    column_widths = column_widths or {}
    if column_widths:
        width_css = "\n".join(
            f"th:nth-child({idx}), td:nth-child({idx}) {{ width:{column_widths.get(col)}; }}"
            for idx, col in enumerate(table.columns, start=1)
            if col in column_widths and column_widths.get(col)
        )
    else:
        width_css = """
        th:nth-child(1), td:nth-child(1) { width:11%; }
        th:nth-child(2), td:nth-child(2) { width:6%; }
        th:nth-child(3), td:nth-child(3) { width:13%; }
        """

    # For very small filtered tables, do not create an internal scrollbar.
    # A one-row table should appear as a complete professional card, not as a cropped scroll box.
    if row_count <= 3:
        estimated_row_height = 88 if len(table.columns) >= 8 else 70
        component_height = min(430, 120 + 62 + estimated_row_height * row_count + 45)
        scroll_css = """
            max-height:none;
            overflow-y:visible;
            overflow-x:hidden;
        """
    else:
        scroll_height = min(max_height, max(260, 58 * row_count + 62))
        component_height = min(max_height + 145, scroll_height + 150)
        scroll_css = f"""
            max-height:{scroll_height}px;
            overflow-y:auto;
            overflow-x:hidden;
        """

    table_html = f"""
    <html>
    <head>
    <style>
        body {{
            margin:0;
            background:white;
            font-family:Candara, Arial, sans-serif;
            color:{USJ_TEXT};
        }}
        .fb-table-card {{
            background:#FFFFFF;
            border:1px solid #DDE5F0;
            border-radius:18px;
            overflow:hidden;
            box-shadow:0 8px 22px rgba(0,27,117,0.08);
            margin:4px 0 0 0;
        }}
        .fb-table-titlebar {{
            display:flex;
            justify-content:space-between;
            align-items:flex-end;
            gap:12px;
            padding:16px 18px 12px 18px;
            background:linear-gradient(135deg, #FFFFFF 0%, #F7F9FC 100%);
            border-bottom:1px solid #E6ECF3;
        }}
        .fb-table-title {{
            color:{USJ_BLUE};
            font-size:20px;
            font-weight:900;
            line-height:1.2;
        }}
        .fb-table-note {{
            color:#667085;
            font-size:13px;
            margin-top:5px;
            line-height:1.35;
        }}
        .fb-table-pill {{
            background:{USJ_LIGHT_BLUE};
            color:{USJ_BLUE};
            border:1px solid #D8E2F0;
            border-radius:999px;
            padding:7px 12px;
            font-size:13px;
            font-weight:900;
            white-space:nowrap;
        }}
        .fb-table-scroll {{
            {scroll_css}
            background:white;
        }}
        table {{
            width:100%;
            min-width:100%;
            table-layout:fixed;
            border-collapse:separate;
            border-spacing:0;
            font-size:13px;
        }}
        thead th {{
            position:sticky;
            top:0;
            z-index:3;
            background:{USJ_BLUE};
            color:white;
            padding:9px 10px;
            border-right:1px solid rgba(255,255,255,0.22);
            border-bottom:1px solid {USJ_BLUE};
            font-weight:900;
            vertical-align:middle;
            text-align:center;
            white-space:normal;
            overflow-wrap:anywhere;
            word-break:normal;
            line-height:1.22;
        }}
        thead th:first-child {{
            left:0;
            z-index:4;
        }}
        tbody td {{
            padding:8px 10px;
            border-bottom:1px solid #E6ECF3;
            border-right:1px solid #EEF2F8;
            vertical-align:middle;
            background:#FFFFFF;
            line-height:1.24;
            white-space:normal;
            overflow-wrap:anywhere;
            word-break:normal;
        }}
        tbody tr:nth-child(even) td {{ background:#FBFCFE; }}
        tbody tr:hover td {{ background:#F3F6FF; }}
        tbody td:first-child {{
            position:sticky;
            left:0;
            z-index:2;
            background:inherit;
            font-weight:900;
            color:{USJ_BLUE};
        }}
        .text-col, .text-cell {{ text-align:left; vertical-align:middle; }}
        .num-col, .num-cell {{
            text-align:center;
            vertical-align:middle;
            white-space:normal;
            overflow-wrap:anywhere;
            font-weight:800;
        }}
        .num-col {{
            vertical-align:middle;
        }}
        .negative-pct {{
            color:{USJ_RED} !important;
            font-weight:900 !important;
        }}
        .total-row td {{
            background:#EEF2FF !important;
            color:{USJ_BLUE};
            font-weight:900;
            border-top:2px solid #D8E2F0;
        }}
        {width_css}
        .total-row td:first-child {{ background:#EEF2FF !important; }}
    </style>
    </head>
    <body>
        <div class='fb-table-card'>
            <div class='fb-table-titlebar'>
                <div>
                    <div class='fb-table-title'>{html_escape(display_title)}</div>
                    {note_html}
                </div>
                <div class='fb-table-pill'>{row_label}</div>
            </div>
            <div class='fb-table-scroll'>
                <table>
                    <thead><tr>{header_html}</tr></thead>
                    <tbody>{''.join(body_rows)}</tbody>
                </table>
            </div>
        </div>
    </body>
    </html>
    """
    st_components.html(table_html, height=component_height, scrolling=False)


def recode_series(series, mapping):
    return (
        series.astype(str)
        .str.strip()
        .replace(mapping)
        .replace({"nan": np.nan, "None": np.nan, "NaT": np.nan, "<NA>": np.nan})
    )


def normalize_year_column(df):
    df = df.copy()
    if "Année" in df.columns and "Year" not in df.columns:
        df = df.rename(columns={"Année": "Year"})
    if "Year" not in df.columns:
        st.error("The historical dataset must contain a 'Year' or 'Année' column.")
        st.stop()
    df["Year"] = df["Year"].astype(str).str.strip()
    return df


def kpi_color_percentage(value_pct):
    if pd.isna(value_pct):
        return "#777777"
    elif value_pct < 50:
        return USJ_RED
    elif value_pct <= 75:
        return USJ_BLUE
    else:
        return USJ_GREEN


def pct_from_mean(value):
    if pd.isna(value):
        return np.nan
    return value / 4 * 100


def safe_pct(value):
    return "NA" if pd.isna(value) else f"{value:.1f}%"


def safe_num(value, digits=1):
    return "NA" if pd.isna(value) else f"{value:.{digits}f}"


def calculate_recommendation_rate(data, column):
    if column not in data.columns:
        return np.nan
    valid = data[column].dropna().astype(str).str.strip()
    if len(valid) == 0:
        return np.nan
    return valid.eq("Oui").sum() / len(valid) * 100


def clean_component_name(name):
    return (
        name
        .replace("Score ", "")
        .replace("score ", "")
        .strip()
        .capitalize()
    )


def filter_options(data, column):
    if column not in data.columns:
        return ["Tous"]
    values = sorted(data[column].dropna().astype(str).unique())
    return ["Tous"] + values


def year_filter_options(data, column="Year"):
    """Year filter without Tous to avoid combined-year results in the dashboard."""
    if column not in data.columns:
        return []
    return sorted(data[column].dropna().astype(str).unique())


def summary_box(text, color=USJ_BLUE, background="#F7F9FC"):
    st.html(
        f"""
        <div style="
            background-color:{background};
            border-left:6px solid {color};
            padding:18px 20px;
            border-radius:16px;
            margin-top:18px;
            margin-bottom:20px;
            font-family:Candara, Arial, sans-serif;
            font-size:16px;
            line-height:1.65;
            color:{USJ_TEXT};
            box-shadow:0 4px 14px rgba(0,0,0,0.04);
        ">
            {text}
        </div>
        """
    )


def section_header(title, subtitle=None):
    title = fbt(title)
    subtitle = fbt(subtitle) if subtitle else subtitle
    subtitle_html = f"<p style='margin-top:4px;color:#5F6B7A;font-size:16px;'>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"""
        <div style="margin-top:12px;margin-bottom:14px;">
            <h2 style="color:{USJ_BLUE}; margin-bottom:0;">{title}</h2>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def kpi_card(title, value, subtitle="Score de satisfaction", delta=None):
    value_pct = np.nan if pd.isna(value) else value / 4 * 100
    color = kpi_color_percentage(value_pct)
    display_value = "NA" if pd.isna(value_pct) else f"{value_pct:.1f}%"

    delta_html = ""
    if delta is not None and pd.notna(delta):
        arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "●")
        delta_color = USJ_GREEN if delta > 0 else (USJ_RED if delta < 0 else "#777777")
        delta_html = f"""
        <div style="font-size:13px; color:{delta_color}; font-weight:700; margin-top:6px;">
            {arrow} {delta:+.1f} pts vs année précédente
        </div>
        """

    st.markdown(
        f"""
        <div style="
            background-color:white;
            border-radius:20px;
            padding:22px;
            box-shadow:0 6px 20px rgba(0,0,0,0.08);
            border-left:8px solid {color};
            min-height:155px;
        ">
            <div style="font-size:15px; color:#303742; font-weight:700;">{title}</div>
            <div style="font-size:40px; color:{color}; font-weight:900; margin-top:8px;">{display_value}</div>
            <div style="font-size:13px; color:#667085; margin-top:4px;">{subtitle}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def percent_card(title, value, subtitle="Pourcentage", delta=None):
    color = kpi_color_percentage(value)
    display_value = "NA" if pd.isna(value) else f"{value:.1f}%"

    delta_html = ""
    if delta is not None and pd.notna(delta):
        arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "●")
        delta_color = USJ_GREEN if delta > 0 else (USJ_RED if delta < 0 else "#777777")
        delta_html = f"""
        <div style="font-size:13px; color:{delta_color}; font-weight:700; margin-top:6px;">
            {arrow} {delta:+.1f} pts vs année précédente
        </div>
        """

    st.markdown(
        f"""
        <div style="
            background-color:white;
            border-radius:20px;
            padding:22px;
            box-shadow:0 6px 20px rgba(0,0,0,0.08);
            border-left:8px solid {color};
            min-height:155px;
        ">
            <div style="font-size:15px; color:#303742; font-weight:700;">{title}</div>
            <div style="font-size:40px; color:{color}; font-weight:900; margin-top:8px;">{display_value}</div>
            <div style="font-size:13px; color:#667085; margin-top:4px;">{subtitle}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def insight_card(title, value, subtitle, color=USJ_BLUE):
    title = fbt(title)
    subtitle = fbt(subtitle)
    st.markdown(
        f"""
        <div style="
            background:linear-gradient(135deg, #FFFFFF 0%, #F7F9FC 100%);
            border:1px solid #DDE5F0;
            border-radius:20px;
            padding:20px;
            min-height:135px;
            box-shadow:0 5px 18px rgba(0,0,0,0.06);
        ">
            <div style="font-size:14px; font-weight:800; color:{USJ_TEXT};">{title}</div>
            <div style="font-size:32px; font-weight:900; color:{color}; margin-top:8px;">{value}</div>
            <div style="font-size:13px; color:#667085; margin-top:5px;">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def importance_card(title, value, subtitle):
    color = kpi_color_percentage(value)
    display_value = "NA" if pd.isna(value) else f"{value:.1f}%"

    st.markdown(
        f"""
        <div style="
            background-color:white;
            border-radius:18px;
            padding:22px;
            box-shadow:0 4px 14px rgba(0,0,0,0.08);
            border-left:7px solid {color};
            min-height:155px;
        ">
            <div style="font-size:15px; color:#444; font-weight:700;">{title}</div>
            <div style="font-size:36px; color:{color}; font-weight:900; margin-top:8px;">{display_value}</div>
            <div style="font-size:13px; color:#777; margin-top:4px;">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def cronbach_alpha(data):
    data = data.dropna()
    if data.shape[0] < 5 or data.shape[1] < 2:
        return np.nan

    item_variances = data.var(axis=0, ddof=1)
    total_variance = data.sum(axis=1).var(ddof=1)
    n_items = data.shape[1]

    if total_variance == 0:
        return np.nan

    return (n_items / (n_items - 1)) * (1 - item_variances.sum() / total_variance)


def alpha_interpretation(alpha):
    if pd.isna(alpha):
        return "Non calculable"
    elif alpha >= 0.90:
        return "Excellente cohérence interne"
    elif alpha >= 0.80:
        return "Bonne cohérence interne"
    elif alpha >= 0.70:
        return "Cohérence interne acceptable"
    elif alpha >= 0.60:
        return "Cohérence interne modérée"
    else:
        return "Cohérence interne faible"


def theme_layout(fig, height=480, showlegend=True):
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family="Candara, Arial", size=13, color=USJ_TEXT),
        title=dict(font=dict(size=20, color=USJ_BLUE), x=0.01),
        margin=dict(l=30, r=30, t=70, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1) if showlegend else dict(),
        paper_bgcolor="white",
        plot_bgcolor="white",
        hoverlabel=dict(bgcolor="white", font_size=13, font_family="Candara, Arial"),
        coloraxis_colorbar=dict(tickfont=dict(family="Candara, Arial", color=USJ_TEXT)),
    )
    fig.update_xaxes(showgrid=False, linecolor="#D9E1EC")
    fig.update_yaxes(gridcolor="#E6ECF3", linecolor="#D9E1EC")
    return fig


# =====================================================
# Survey sections and preprocessing
# =====================================================

@st.cache_data(show_spinner=False)
def prepare_data(file_path, file_mtime, file_size):
    df_original = normalize_year_column(load_data(file_path, file_mtime, file_size))
    df_coded = df_original.copy()

    # Correct known historical availability issue caused by the merged Excel.
    # Questions 9d_a to 9d_e did not exist in the 2022-2023 questionnaire.
    # They must therefore be blank for 2022-2023 and excluded from denominators.
    stage_impact_9d_items = [
        "9d_a- L'expérience de stage a permis d'améliorer : La capacité à travailler en équipe",
        "9d_b- L'expérience de stage a permis d'améliorer : L'appréciation des valeurs éthiques",
        "9d_c- L'expérience de stage a permis d'améliorer :Le développement professionnel",
        "9d_d- L'expérience de stage a permis d'améliorer :Les compétences en matière de gestion du temps",
        "9d_e- L'expérience de stage a permis d'améliorer :Le lien entre la théorie et la pratique",
    ]
    year_norm = df_original["Year"].astype(str).str.strip().str.replace("–", "-", regex=False).str.replace("/", "-", regex=False).str.replace("_", "-", regex=False)
    mask_2022_2023 = year_norm.eq("2022-2023")
    for col in stage_impact_9d_items:
        if col in df_original.columns:
            df_original.loc[mask_2022_2023, col] = np.nan
        if col in df_coded.columns:
            df_coded.loc[mask_2022_2023, col] = np.nan

    if "Faculté_Institut_g" in df_coded.columns:
        df_coded["Faculté_Institut_g"] = df_coded["Faculté_Institut_g"].replace({"ELFS": "ESTS"})
        df_original["Faculté_Institut_g"] = df_original["Faculté_Institut_g"].replace({"ELFS": "ESTS"})

    satisfaction_mapping_f = {
        "Très insatisfaisante": 1,
        "Insatisfaisante": 2,
        "Satisfaisante": 3,
        "Très satisfaisante": 4
    }

    satisfaction_mapping_m = {
        "Très insatisfaisant": 1,
        "Insatisfait": 2,
        "Satisfait": 3,
        "Très satisfait": 4
    }

    accord_mapping = {
        "Pas du tout d’accord": 1,
        "Pas d’accord": 2,
        "D’accord": 3,
        "Tout à fait d’accord": 4
    }

    vie_mapping = {
        "Pas au courant": np.nan,
        "Très insatisfaisante": 1,
        "Insatisfaisante": 2,
        "Satisfaisante": 3,
        "Très satisfaisante": 4
    }

    binary_mapping = {
        "Non": 0,
        "Oui": 1
    }

    enseignement_items = [
        "1_a- La qualité de l'enseignement dans les unités d’enseignement obligatoires",
        "1_b- La qualité de l'enseignement dans les unités d’enseignement optionnelles",
        "1_c- La qualité de l'enseignement dans les cours de langue",
        "1_d- Usage de méthodes pédagogiques actives",
        "1_e- Usage des outils technologiques par les enseignants",
        "1_f- La pertinence du programme",
        "1_g- La charge de travail du programme",
        "1_h- La qualité des expériences labo/labo informatique"
    ]

    accompagnement_items = [
        "2a- Qualité du conseil et de l'orientation académique",
        "2b- Qualité du conseil et de l'orientation administratif",
        "2c- Disponibilité & interaction avec les enseignants",
        "2d- Disponibilité & interaction avec le personnel administratif"
    ]

    competences_items = [
        "5_a- Améliorer les compétences numériques",
        "5_b- Améliorer les capacités de travail en équipe",
        "5_c- Travailler avec des personnes d'origines et de cultures variées",
        "5_d- Développer les capacités d'analyse et de résolution de problèmes",
        "5_e- Développer une réflexion personnelle",
        "5_f- Développer les compétences en matière de communication écrite",
        "5_g- Développer les compétences en matière de communication orale",
        "5_h- Développer les capacités de planification",
        "5_i- Développer la capacité d’apprendre tout au long de la vie",
        "5_j- Acquérir des compétences entrepreneuriales"
    ]

    experience_items = [
        "41_a- Votre expérience académique à l’USJ",
        "41_b- Votre expérience de la vie étudiante à l’USJ",
        "41_c- Vos opportunités de développement personnel",
        "41_d- Votre acquisition des compétences nécessaires"
    ]

    services_items = [
        "28_a-Processus d’admission",
        "28_b-Service d'aide psychologique",
        "28_c-Service de l’insertion professionnelle",
        "28_d-Service étudiant d’information et d’orientation",
        "28_e-Service social",
        "28_f-Service de la vie étudiante",
        "28_g-USJ en mission",
        "28_h-O7",
        "28_i-Service du sport",
        "28_j-Service de soins (Centre de soins dentaires, …)",
        "28_k-Aumônerie et pastorale"
    ]

    vie_items = [
        col for col in [
            "29_a- Activités organisées par la pastorale / l’Aumônerie",
            "29_b- Activités sociales par campus / Événements et clubs étudiants",
            "29_c- Vie sur le campus, environnement et ambiance sociales",
            "29_d- Liberté d'expression et respect des croyances religieuses d’autrui",
            "29_e- Activités sportives",
            "29_f- Clubs étudiants",
            "29_g- Leadership et bénévolat (O7/USJ en mission)",
            "29_h- Activités du Service de la vie étudiante"
        ]
        if col in df_coded.columns
    ]

    infrastructures_items = [
        "40_a- Accès aux ordinateurs",
        "40_b- Accès aux logiciels",
        "40_c- Accès à une connexion Internet/WiFi fiable et rapide sur le campus",
        "40_d- Aménagement des installations pour les personnes handicapées ou ayant des besoins particuliers",
        "40_e- Salles de cours",
        "40_f- Laboratoires et laboratoires informatiques",
        "40_g- Ressources des bibliothèques",
        "40_h- Gym et Installations sportives",
        "40_i- Qualité des aliments et variété du menu de la cafeteria",
        "40_j- Modernité et propreté des installations et équipements",
        "40_k- Espace extérieur",
        "40_l- Dortoirs",
        "40_m- Parking"
    ]

    financial_items = [
        "26- satisfait par les frais de scolarité à l’USJ par rapport à la qualité de l’enseignement ?",
        "27- satisfait par les frais de scolarité à l’USJ par rapport à ceux d’autres universités ?"
    ]

    section_definitions = {
        "Enseignement et apprentissage": {"items": enseignement_items, "mapping": satisfaction_mapping_f, "score": "Score enseignement et apprentissage"},
        "Accompagnement et encadrement": {"items": accompagnement_items, "mapping": satisfaction_mapping_f, "score": "Score accompagnement et encadrement"},
        "Développement des compétences": {"items": competences_items, "mapping": accord_mapping, "score": "Score développement des compétences"},
        "Expérience globale USJ": {"items": experience_items, "mapping": satisfaction_mapping_f, "score": "Score expérience globale USJ"},
        "Services de l’USJ": {"items": services_items, "mapping": satisfaction_mapping_f, "score": "Score services USJ"},
        "Vie étudiante et activités": {"items": vie_items, "mapping": vie_mapping, "score": "Score vie étudiante et activités"},
        "Infrastructures et équipements": {"items": infrastructures_items, "mapping": satisfaction_mapping_f, "score": "Score infrastructures et équipements"},
        "Perception financière": {"items": financial_items, "mapping": satisfaction_mapping_m, "score": None},
    }

    components = {}

    for section, details in section_definitions.items():
        existing = [col for col in details["items"] if col in df_coded.columns]
        for col in existing:
            df_coded[col] = pd.to_numeric(recode_series(df_original[col], details["mapping"]), errors="coerce")

        if details["score"] is not None and existing:
            df_coded[details["score"]] = df_coded[existing].mean(axis=1, skipna=True)

        components[section] = existing

    q42 = "42-Quel est le niveau de votre satisfaction globale à l’Université ?"
    q43 = "43-Recommanderiez-vous l’USJ à un proche ou à un ami ?"
    q26 = "26- satisfait par les frais de scolarité à l’USJ par rapport à la qualité de l’enseignement ?"
    q27 = "27- satisfait par les frais de scolarité à l’USJ par rapport à ceux d’autres universités ?"

    if q42 in df_original.columns:
        df_coded["Score satisfaction globale"] = pd.to_numeric(
            recode_series(df_original[q42], satisfaction_mapping_m),
            errors="coerce"
        )
    else:
        df_coded["Score satisfaction globale"] = np.nan

    if q43 in df_original.columns:
        df_coded[q43] = df_original[q43].astype(str).str.strip().replace({"nan": np.nan})
    else:
        df_coded[q43] = np.nan

    if q26 in df_original.columns:
        df_coded["Score frais / qualité enseignement"] = pd.to_numeric(
            recode_series(df_original[q26], satisfaction_mapping_m),
            errors="coerce"
        )
    else:
        df_coded["Score frais / qualité enseignement"] = np.nan

    if q27 in df_original.columns:
        df_coded["Score frais / autres universités"] = pd.to_numeric(
            recode_series(df_original[q27], satisfaction_mapping_m),
            errors="coerce"
        )
    else:
        df_coded["Score frais / autres universités"] = np.nan

    score_columns = [
        "Score satisfaction globale",
        "Score enseignement et apprentissage",
        "Score accompagnement et encadrement",
        "Score développement des compétences",
        "Score expérience globale USJ",
        "Score services USJ",
        "Score vie étudiante et activités",
        "Score infrastructures et équipements",
        "Score frais / qualité enseignement",
        "Score frais / autres universités"
    ]

    for col in score_columns:
        if col not in df_coded.columns:
            df_coded[col] = np.nan

    return df_original, df_coded, components, q42, q43, q26, q27


@st.cache_data(show_spinner=False)
def train_satisfaction_importance(model_sat, feature_columns):
    X = model_sat[feature_columns]
    y = model_sat["Score satisfaction globale"]

    rf = RandomForestRegressor(
        n_estimators=250,
        random_state=42,
        max_depth=5,
        n_jobs=-1
    )

    rf.fit(X, y)
    return rf.feature_importances_


@st.cache_data(show_spinner=False)
def train_recommendation_importance(model_rec, feature_columns):
    X = model_rec[feature_columns]
    y = model_rec["Recommandation"]

    rf = RandomForestClassifier(
        n_estimators=250,
        random_state=42,
        max_depth=5,
        class_weight="balanced",
        n_jobs=-1
    )

    rf.fit(X, y)
    return rf.feature_importances_


# =====================================================
# Analysis helpers
# =====================================================

SCORE_COLUMNS = [
    "Score satisfaction globale",
    "Score enseignement et apprentissage",
    "Score accompagnement et encadrement",
    "Score développement des compétences",
    "Score expérience globale USJ",
    "Score services USJ",
    "Score vie étudiante et activités",
    "Score infrastructures et équipements",
    "Score frais / qualité enseignement",
    "Score frais / autres universités"
]

SCORE_LABELS = {
    "Score satisfaction globale": "Satisfaction globale",
    "Score enseignement et apprentissage": "Enseignement et apprentissage",
    "Score accompagnement et encadrement": "Accompagnement et encadrement",
    "Score développement des compétences": "Développement des compétences",
    "Score expérience globale USJ": "Expérience globale USJ",
    "Score services USJ": "Services de l’USJ",
    "Score vie étudiante et activités": "Vie étudiante et activités",
    "Score infrastructures et équipements": "Infrastructures et équipements",
    "Score frais / qualité enseignement": "Frais / qualité enseignement",
    "Score frais / autres universités": "Frais / autres universités",
}

OTHER_QUESTION_LABELS = {
    "3- ‎Dans votre institution (Faculté, Institut ou École), vous a-t-on assigné un tuteur ?": "3-Dans votre institution, vous a-t-on assigné un tuteur ?",
    "6- Etudié à l'étranger dans le cadre du programme d'échange ou d'une période de mobilité sortante durant votre parcours à l’USJ": "6-Avez-vous étudié à l'étranger dans le cadre d’un programme d’échange ou d’une mobilité sortante durant votre parcours à l’USJ ?",

    "7_a- Présentation du CV": "7_a-Avez-vous été formé à l’USJ à : Présentation du CV",
    "7_b- Recherche en ligne": "7_b-Avez-vous été formé à l’USJ à : Recherche d’emploi en ligne",
    "7_c- Entretien d'embauche": "7_c-Avez-vous été formé à l’USJ à : Entretien d’embauche",


    "8-Membre de la plateforme interactive de L’USJ et la Fédération des Associations des Anciens lancé pour fédérer et animer le réseau des Alumni": "8-Êtes-vous membre de la plateforme interactive de l’USJ et de la Fédération des Associations des Anciens, lancée pour fédérer et animer le réseau Alumni ?",

    "Membre de la plateforme interactive de L’USJ et la Fédération des Associations des Anciens lancé pour fédérer et animer le réseau des Alumni": "8-Êtes-vous membre de la plateforme interactive de l’USJ et de la Fédération des Associations des Anciens, lancée pour fédérer et animer le réseau Alumni ?",
    
    "9- Avez-vous réalisé un stage durant votre parcours à l’USJ ?": "9-Avez-vous réalisé un stage durant votre parcours à l’USJ ?",
    "9a- L’université vous aidé à trouver un stage": "9a-L’Université vous a-t-elle aidé à trouver un stage ?",
    "9b_a- Canaux d’accès à votre stage : Service de l’insertion professionnelle de l’USJ": "9b_a-Par quel canal avez-vous accédé à votre stage ? Service de l’insertion professionnelle de l’USJ",
    "9b_b- Canaux d’accès à votre stage : Institution USJ / enseignants": "9b_b-Par quel canal avez-vous accédé à votre stage ? Institution USJ / enseignants",
    "9b_c- Canaux d’accès à votre stage : Réseau des anciens / Plateforme AlumniUSJ": "9b_c-Par quel canal avez-vous accédé à votre stage ? Réseau des anciens / Plateforme AlumniUSJ",
    "9b_d- Canaux d’accès à votre stage : Participation à des concours USJ": "9b_d-Par quel canal avez-vous accédé à votre stage ? Participation à des concours USJ",
    "9b_e- Canaux d’accès à votre stage : Sites Web de l'entreprise": "9b_e-Par quel canal avez-vous accédé à votre stage ? Sites web de l’entreprise",
    "9b_f- Canaux d’accès à votre stage :Médias sociaux": "9b_f-Par quel canal avez-vous accédé à votre stage ? Médias sociaux",
    "9b_g- Canaux d’accès à votre stage : Services de recrutement / Portails de recrutement": "9b_g-Par quel canal avez-vous accédé à votre stage ? Services ou portails de recrutement",
    "9b_h- Canaux d’accès à votre stage : Relations personnelles et familiales": "9b_h-Par quel canal avez-vous accédé à votre stage ? Relations personnelles et familiales",
    "9c- Êtes-vous satisfait de la qualité de votre stage ?": "9c-Êtes-vous satisfait de la qualité de votre stage ?",

    "9d_a- L'expérience de stage a permis d'améliorer : La capacité à travailler en équipe": "9d_a-L’expérience de stage a-t-elle permis d’améliorer la capacité à travailler en équipe ?",
    "9d_b- L'expérience de stage a permis d'améliorer : L'appréciation des valeurs éthiques": "9d_b-L’expérience de stage a-t-elle permis d’améliorer l’appréciation des valeurs éthiques ?",
    "9d_c- L'expérience de stage a permis d'améliorer :Le développement professionnel": "9d_c-L’expérience de stage a-t-elle permis d’améliorer le développement professionnel ?",
    "9d_d- L'expérience de stage a permis d'améliorer :Les compétences en matière de gestion du temps": "9d_d-L’expérience de stage a-t-elle permis d’améliorer les compétences en gestion du temps ?",
    "9d_e- L'expérience de stage a permis d'améliorer :Le lien entre la théorie et la pratique": "9d_e-L’expérience de stage a-t-elle permis de renforcer le lien entre la théorie et la pratique ?",

    "11-Avez-vous pris des cours d’anglais à l’USJ et comment évaluez-vous votre apprentissage ?": "11-Avez-vous pris des cours d’anglais à l’USJ et comment évaluez-vous votre apprentissage ?",
    "12- Avez-vous contacté le Service de l’insertion professionnelle de l’USJ ?": "12-Avez-vous contacté le Service de l’insertion professionnelle de l’USJ ?",
    "12_a- Vous a-t-il proposé un stage?": "12_a-Le Service de l’insertion professionnelle vous a-t-il proposé un stage ?",
    "12_a- Vous a-t-il proposé un stage ?": "12_a-Le Service de l’insertion professionnelle vous a-t-il proposé un stage ?",
    "12_b- Vous a-t-il proposé un emploi ?": "12_b-Le Service de l’insertion professionnelle vous a-t-il proposé un emploi ?",
    "12_b- Vous a-t-il proposé un emploi?": "12_b-Le Service de l’insertion professionnelle vous a-t-il proposé un emploi ?",
    "13-Avez-vous participé au Job Fair organisé par le Service ?": "13-Avez-vous participé au Job Fair organisé par le Service de l’insertion professionnelle ?",

    "14_a- Recherche d’emploi": "14_a-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Recherche d’emploi",
    "14_b- Compétences en entretien": "14_b-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Compétences en entretien",
    "14_c- Compétences en communication": "14_c-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Compétences en communication",
    "14_d- Compétences en présentation": "14_d-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Compétences en présentation",
    "14_e- Compétences en leadership": "14_e-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Compétences en leadership",
    "14_f- Connaissance de soi / prise de décision de carrière": "14_f-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Connaissance de soi et prise de décision de carrière",
    "14_g- Démarrez votre propre entreprise": "14_g-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Démarrer votre propre entreprise",
    "14_h- Comment créer et gérer une «persona» publique sur les réseaux sociaux": "14_h-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Créer et gérer une persona publique sur les réseaux sociaux",
    "14_i- Créez votre propre blog": "14_i-Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ? Créer votre propre blog",

    "15-De manière générale, êtes-vous satisfait des formations que vous avez suivies au Service de l’insertion professionnelle de l’USJ ?": "15-De manière générale, êtes-vous satisfait des formations suivies au Service de l’insertion professionnelle de l’USJ ?",

    "10_autre- Autres test d'anglais": "10_autre-Précisez l’autre test d’anglais normalisé passé",
    "10a_a- Raison: Pour s'inscrire à un programme de master/Doctorat": "10a_a-Pour quelle raison avez-vous passé un test d’anglais ? S’inscrire à un programme de master/doctorat",
    "10a_b- Raison: Pour postuler à un emploi": "10a_b-Pour quelle raison avez-vous passé un test d’anglais ? Postuler à un emploi",
    "10a_c- Raison: Pour faire une demande de visa": "10a_c-Pour quelle raison avez-vous passé un test d’anglais ? Faire une demande de visa",
    "10a_d- Raison: Requis par la faculté/institution": "10a_d-Pour quelle raison avez-vous passé un test d’anglais ? Requis par la faculté/institution",
    "10b- Obtenu le score requis dès la première fois que vous avez passé le test ?": "10b-Avez-vous obtenu le score requis dès la première tentative au test d’anglais ?",
    "10c_a-Avez-vous utilisé: Cours d'entraînement pour le test": "10c_a-Avez-vous utilisé des cours d’entraînement pour le test ?",
    "10c_b-Avez-vous utilisé: Cours pour améliorer les compétences en anglais (en dehors de l'USJ)": "10c_b-Avez-vous utilisé des cours pour améliorer vos compétences en anglais hors USJ ?",
    "10c_c-Avez-vous utilisé:Tuteur particulier": "10c_c-Avez-vous utilisé un tuteur particulier pour préparer le test ?",
    "10c_d-Avez-vous utilisé:Etudes individuelles": "10c_d-Avez-vous utilisé des études individuelles pour préparer le test ?",
    "10c_e-Avez-vous utilisé:Cours USJ": "10c_e-Avez-vous utilisé des cours USJ pour préparer le test ?",

    "16_a-À l’USJ, dans la même discipline": "16_a-Envisagez-vous de poursuivre vos études à l’USJ dans la même discipline ?",
    "16_b-À l’USJ, dans une autre discipline": "16_b-Envisagez-vous de poursuivre vos études à l’USJ dans une autre discipline ?",
    "16_c-Dans une autre université au Liban": "16_c-Envisagez-vous de poursuivre vos études dans une autre université au Liban ?",
    "16_d- Dans une autre université à l'étranger": "16_d-Envisagez-vous de poursuivre vos études dans une autre université à l’étranger ?",

    "17- Exercer une activité rémunérée": "17-Avez-vous exercé une activité rémunérée durant votre parcours à l’USJ ?",

    "21_a- Evaluation: La réputation de l’USJ m’a aidé à trouver un travail dont je suis satisfait": "21_a-Dans quelle mesure la réputation de l’USJ vous a-t-elle aidé à trouver un travail dont vous êtes satisfait ?",
    "21_b- Evaluation: Mon diplôme m’a aidé à trouver un travail dont je suis satisfait": "21_b-Dans quelle mesure votre diplôme vous a-t-il aidé à trouver un travail dont vous êtes satisfait ?",
    "21_c- Evaluation: Mon travail actuel est en adéquation avec mon domaine de formation": "21_c-Dans quelle mesure votre travail actuel est-il en adéquation avec votre domaine de formation ?",

    "22-Prévoyez-vous de quitter le Liban ?": "22-Prévoyez-vous de quitter le Liban ?",

    "24- Bénéficier d'une aide financière accordée par le Service social sur base de critères sociaux": "24-Avez-vous bénéficié d’une aide financière accordée par le Service social sur base de critères sociaux ?",
    "24a- Dans quelle mesure en êtes-vous satisfait ?": "24a-Dans quelle mesure êtes-vous satisfait de cette aide financière ?",
    "25- Bénéficier d'une bourse accordée par l’USJ sur base de critères non sociaux": "25-Avez-vous bénéficié d’une bourse accordée par l’USJ sur base de critères non sociaux ?",
    "25a- Dans quelle mesure en êtes-vous satisfait ?": "25a-Dans quelle mesure êtes-vous satisfait de cette bourse ?",

    "30_a- Au niveau de la Faculté / du Département": "30_a- Êtes-vous satisfait du niveau d'implication des étudiants dans le processus de prise de décision à l’USJ ? Au niveau de la Faculté ou du Département",
    "30_b- Au niveau de l’Université": "30_b- Êtes-vous satisfait du niveau d'implication des étudiants dans le processus de prise de décision à l’USJ ? Au niveau de l’Université",

    "31-Êtes-vous étudiant en situation de handicap ?": "31-Êtes-vous étudiant en situation de handicap ?",

    "32_a- De type ; Déficience intellectuelle": "32_a-De quel type de handicap s’agit-il ? Déficience intellectuelle",
    "32_b- De type ; Déficience motrice": "32_b-De quel type de handicap s’agit-il ? Déficience motrice",
    "32_c- De type ; Déficience auditive": "32_c-De quel type de handicap s’agit-il ? Déficience auditive",
    "32_d- De type ; Déficience visuelle": "32_d-De quel type de handicap s’agit-il ? Déficience visuelle",
    "32_e- De type ; Trouble d'apprentissage": "32_e-De quel type de handicap s’agit-il ? Trouble d’apprentissage",
    "32_f- De type ; Trouble de communication": "32_f-De quel type de handicap s’agit-il ? Trouble de communication",
    "32_g- De type ; Trouble de comportement": "32_g-De quel type de handicap s’agit-il ? Trouble de comportement",
    "33-Avez-vous eu besoin d’un service au sein de votre établissement ?": "33-Avez-vous eu besoin d’un service au sein de votre établissement ?",
    "33-Avez-vous eu besoin d’un service au sein de votre établissement ?": "33-Avez-vous eu besoin d’un service au sein de votre établissement ?",
    "33a- De quels types de service ?": "33a-De quels types de service avez-vous eu besoin au sein de votre établissement ?",
    "33a- De quels types de service ?  ": "33a-De quels types de service avez-vous eu besoin au sein de votre établissement ?",
    "33b- À qui vous adressez-vous pour obtenir ces services ?": "33b-À qui vous adressez-vous pour obtenir ces services ?",
    "33c- Ont-ils été mis à votre disposition ?": "33c-Ces services ont-ils été mis à votre disposition ?",
    "34- Êtes-vous globalement satisfait de vos conditions d’études et d’accueil ?": "34-Êtes-vous globalement satisfait de vos conditions d’études et d’accueil ?",
    "34- Êtes-vous globalement satisfait de vos conditions d'etudes et d'accueil ?": "34-Êtes-vous globalement satisfait de vos conditions d’études et d’accueil ?",
    "34-Êtes-vous globalement satisfait de vos conditions d’études et d’accueil ?": "34-Êtes-vous globalement satisfait de vos conditions d’études et d’accueil ?",

    "35-Consultez-vous le site de l'USJ ?": "35-Consultez-vous le site web de l’USJ ?",
    "36-Suivez-vous les pages et comptes USJ sur les réseaux sociaux (Facebook, Linkedln, Twitter, YouTube, Instagram, …) ?": "36-Suivez-vous les pages et comptes de l’USJ sur les réseaux sociaux ?",
    "37-À quelle fréquence visitez-vous les pages et comptes USJ sur les réseaux sociaux": "37-À quelle fréquence visitez-vous les pages et comptes de l’USJ sur les réseaux sociaux ?",
    "38-Suivez-vous les pages et comptes de la Fédération des Associations des Anciens USJ sur les réseaux sociaux": "38-Suivez-vous les pages et comptes de la Fédération des Associations des Anciens USJ sur les réseaux sociaux ?",
    "39-À quelle fréquence visitez-vous les pages et comptes de la Fédération des Associations des Anciens USJ sur les réseaux sociaux": "39-À quelle fréquence visitez-vous les pages et comptes de la Fédération des Associations des Anciens USJ sur les réseaux sociaux ?",

    "22a_a- Raisons de départ: Poursuivre des études": "22a_a-Pour quelles raisons prévoyez-vous de quitter le Liban ? Poursuivre des études",
    "22a_b- Raisons de départ: Travailler": "22a_b-Pour quelles raisons prévoyez-vous de quitter le Liban ? Travailler",
    "22a_c- Raisons de départ: Emigrer": "22a_c-Pour quelles raisons prévoyez-vous de quitter le Liban ? Émigrer",
    "22a_d- Raisons de départ: Rejoindre ou accompagner un membre de la famille": "22a_d-Pour quelles raisons prévoyez-vous de quitter le Liban ? Rejoindre ou accompagner un membre de la famille",
    "22a_e- Raisons de départ: Crise économique de 2019": "22a_e-Pour quelles raisons prévoyez-vous de quitter le Liban ? Crise économique de 2019",
    "22a_f- Raisons de départ: Absence de sécurité": "22a_f-Pour quelles raisons prévoyez-vous de quitter le Liban ? Absence de sécurité",
    "22a_autre- Raisons de départ: Autre": "22a_autre-Pour quelles raisons prévoyez-vous de quitter le Liban ? Autre",
    "23- Vers quel pays prévoyez-vous partir ?": "23-Vers quel pays prévoyez-vous partir ?",
    "23_autre- Autre pays": "23_autre-Vers quel pays prévoyez-vous partir ? Autre pays",

    "44_a- Financé vos études à l’USJ : Parents": "44-Comment avez-vous financé vos études à l’USJ ? (2024-2025)",
  
}



def clean_other_question_label(question):
    """Return a complete, readable label for complementary questions."""
    q = str(question).strip()
    q_norm = normalize_question_key(q)

    if q_norm.startswith("8"):
        return "8-Êtes-vous membre de la plateforme interactive de l’USJ et de la Fédération des Associations des Anciens, lancée pour fédérer et animer le réseau Alumni ?"

    if "realise un stage" in q_norm or "stage durant votre parcours" in q_norm:
        return "9-Avez-vous réalisé un stage durant votre parcours à l’USJ ?"

    if q_norm.startswith("11"):
        return "11-Avez-vous pris des cours d’anglais à l’USJ et comment évaluez-vous votre apprentissage ?"

    if q_norm.startswith(normalize_question_key("12_a-")):
        return "12_a-Le Service de l’insertion professionnelle vous a-t-il proposé un stage ?"

    if q_norm.startswith(normalize_question_key("12_b-")):
        return "12_b-Le Service de l’insertion professionnelle vous a-t-il proposé un emploi ?"

    if q_norm.startswith("12"):
        return "12-Avez-vous contacté le Service de l’insertion professionnelle de l’USJ ?"

    return OTHER_QUESTION_LABELS.get(q, score_question_label(q))


def normalize_question_key(value):
    """Normalize column labels for robust matching despite accents, spaces and NBSP."""
    import unicodedata
    text = str(value).strip().replace("\u00a0", " ")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    text = text.replace("’", "'")
    return text.strip()


def is_yes_response(value):
    """Detect affirmative answers used for skip-pattern eligibility.

    This includes standard Oui/Yes responses and extended affirmative responses
    such as "Oui, à temps plein", "Oui, à temps partiel" and
    "Oui, occasionnellement". This is required for conditional questions such
    as Q21, which should be answered only by respondents who declared an
    employment activity in Q17.
    """
    if pd.isna(value):
        return False
    text = normalize_question_key(value)
    return text in {"oui", "yes", "y"} or text.startswith("oui") or text.startswith("yes")


def is_english_test_response(value):
    """Eligibility for Q10 follow-up questions.

    Q10 follow-up questions are applicable to respondents who passed a standardized
    English test. Only the explicit negative answer is excluded from the denominator.
    This keeps TOEFL, IELTS, TOEIC and other affirmative test responses in the base.
    """
    if pd.isna(value):
        return False
    text = normalize_question_key(value)
    if text in {"", "nan", "none", "nat", "<na>"}:
        return False
    if text in {"non", "no", "0", "0- non", "0 - non"}:
        return False
    if text.startswith("non") or text.startswith("no"):
        return False
    return True


def is_english_other_test_response(value):
    """Eligibility for 10_autre: only respondents who selected the 'Oui, autre' test option."""
    if pd.isna(value):
        return False
    text = normalize_question_key(value)
    if text in {"", "nan", "none", "nat", "<na>"}:
        return False
    if text.startswith("non") or text.startswith("no") or text in {"0", "0- non", "0 - non"}:
        return False
    return "autre" in text or "other" in text


def get_parent_eligibility_mask(question_col, parent_values):
    """Apply the correct parent-question eligibility rule for conditional questions."""
    q_norm = normalize_question_key(question_col)

    if q_norm.startswith(normalize_question_key("10_autre-")):
        return parent_values.map(is_english_other_test_response).fillna(False)

    if any(q_norm.startswith(normalize_question_key(prefix)) for prefix in [
        "10a_a-", "10a_b-", "10a_c-", "10a_d-",
        "10b-",
        "10c_a-", "10c_b-", "10c_c-", "10c_d-", "10c_e-"
    ]):
        return parent_values.map(is_english_test_response).fillna(False)

    return parent_values.map(is_yes_response).fillna(False)


def should_exclude_question_from_presentation(question_col):
    """Questions intentionally hidden from the descriptive presentation."""
    q_norm = normalize_question_key(question_col)
    hidden_prefixes = [
        "10a_e-",
        "18_autre-",
        "19_o-",
        "19_autre-",
        "20_autre-",
        "22a_autre-",
        "23_autre-",
        "32_autre-",
    ]
    return any(q_norm.startswith(normalize_question_key(prefix)) for prefix in hidden_prefixes)


def find_column_by_prefix(columns, prefixes):
    """Find a column using normalized prefixes."""
    normalized = {col: normalize_question_key(col) for col in columns}
    for prefix in prefixes:
        prefix_norm = normalize_question_key(prefix)
        for col, norm_col in normalized.items():
            if norm_col.startswith(prefix_norm):
                return col
    return None


def get_question_dependency(question_col, original_data=None):
    """Return the parent question for skip-pattern questions."""
    columns = original_data.columns if original_data is not None else df_original.columns
    q_norm = normalize_question_key(question_col)

    dependency_rules = [
        {
            "child_prefixes": ["4a_a-", "4a_b-", "4a_c-", "4a_d-", "4a_e-", "4a_f-", "4a_g-", "4a_h-", "4b_a-", "4b_b-", "4b_c-", "4b_d-", "4b_e-", "4b_f-"],
            "parent_prefixes": ["4- sollicite un soutien", "4- sollicité un soutien", "4- avez-vous sollicite un soutien", "4- avez-vous sollicité un soutien"],
        },
        {
            "child_prefixes": ["6a_a-", "6a_b-", "6a_c-"],
            "parent_prefixes": [
                "6- etudie a l'etranger",
                "6- étudié à l'étranger",
                "6- avez-vous effectue une periode d'etudes a l'etranger",
                "6- avez-vous effectué une période d’études à l'étranger",
                "6- avez-vous effectué une période d'études à l'étranger",
                "6- etudié à l'étranger",
                "6- etudie a l’étranger",
            ],
        },
        {
            "child_prefixes": ["10_autre-"],
            "parent_prefixes": [
                "10- avez-vous passe un test d'anglais normalise",
                "10- avez-vous passé un test d’anglais normalisé",
                "10- avez-vous passé un test d'anglais normalisé",
                "10- passe un test d'anglais",
            ],
        },
        {
            "child_prefixes": ["10a_a-", "10a_b-", "10a_c-", "10a_d-", "10b-", "10c_a-", "10c_b-", "10c_c-", "10c_d-", "10c_e-"],
            "parent_prefixes": [
                "10- avez-vous passe un test d'anglais normalise",
                "10- avez-vous passé un test d’anglais normalisé",
                "10- avez-vous passé un test d'anglais normalisé",
                "10- passe un test d'anglais",
            ],
        },
        {
            "child_prefixes": ["12_a-", "12_b-"],
            "parent_prefixes": [
                "12- avez-vous contacte le service de l’insertion professionnelle",
                "12- avez-vous contacté le Service de l’insertion professionnelle",
                "12- avez-vous contacté le service de l'insertion professionnelle",
                "12- avez-vous contacte le service de l'insertion professionnelle",
            ],
        },
        {
            "child_prefixes": ["9a-", "9b_a-", "9b_b-", "9b_c-", "9b_d-", "9b_e-", "9b_f-", "9b_g-", "9b_h-", "9c-", "9d_a-", "9d_b-", "9d_c-", "9d_d-", "9d_e-"],
            "parent_prefixes": ["9- avez-vous realise un stage", "9- avez-vous réalisé un stage"],
        },
        {
            # Employment follow-up questions are applicable only to respondents
            # who reported a paid activity in Q17. Respondents who answered Non
            # are excluded from the denominator.
            "child_prefixes": [
                "18-", "18_autre-",
                "19_a-", "19_b-", "19_c-", "19_d-", "19_e-", "19_f-", "19_g-", "19_h-", "19_i-", "19_j-", "19_k-", "19_l-", "19_m-", "19_n-", "19_o-", "19_autre-",
                "20_a-", "20_b-", "20_c-", "20_d-", "20_e-", "20_f-", "20_g-", "20_h-", "20_i-", "20_j-", "20_autre-",
                "21_a-", "21_b-", "21_c-"
            ],
            "parent_prefixes": [
                "17- exercer une activite remuneree",
                "17- exercer une activité rémunérée",
                "17- exercez-vous une activite remuneree",
                "17- exercez-vous une activité rémunérée",
                "17- avez-vous exerce une activite remuneree",
                "17- avez-vous exercé une activité rémunérée"
            ],
        },
        {
            # Departure follow-up questions are applicable only to respondents
            # who answered Oui to Q22: Prévoyez-vous de quitter le Liban ?
            "child_prefixes": [
                "22a_a-", "22a_b-", "22a_c-", "22a_d-", "22a_e-", "22a_f-", "22a_autre-",
                "23-", "23_autre-"
            ],
            "parent_prefixes": [
                "22- prevoyez-vous de quitter le liban",
                "22- prévoyez-vous de quitter le liban",
                "22-prevoyez-vous de quitter le liban",
                "22-prévoyez-vous de quitter le liban",
            ],
        },

        {
            # Disability follow-up questions are applicable only to respondents
            # who answered Oui to Q31: Étudiant en situation de handicap.
            # 32_autre is hidden from presentation, but the rule is kept for completeness.
            "child_prefixes": [
                "32_a-", "32_b-", "32_c-", "32_d-", "32_e-", "32_f-", "32_g-", "32_autre-",
                "33-", "33a-", "33b-", "34-"
            ],
            "parent_prefixes": [
                "31-etes-vous etudiant en situation de handicap",
                "31-êtes-vous étudiant en situation de handicap",
                "31- etes-vous etudiant en situation de handicap",
                "31- êtes-vous étudiant en situation de handicap",
            ],
        },
        {
            # Availability follow-up question is applicable only to respondents
            # who answered Oui to Q33: Besoin d’un service au sein de l’établissement.
            # 33a, 33b and Q34 are treated as linked to Q31 according to the requested dashboard logic.
            "child_prefixes": ["33c-"],
            "parent_prefixes": [
                "33- avez-vous eu besoin d’un service au sein de votre établissement",
                "33- avez-vous eu besoin d'un service au sein de votre etablissement",
                "33- avez-vous eu besoin d’un service au sein de votre etablissement",
                "33-avez-vous eu besoin d’un service au sein de votre établissement",
                "33-avez-vous eu besoin d'un service au sein de votre etablissement",
            ],
        },
        {
            "child_prefixes": ["24a-"],
            "parent_prefixes": ["24- beneficier d'une aide", "24- bénéficier d'une aide"],
        },
        {
            "child_prefixes": ["25a-"],
            "parent_prefixes": ["25- beneficier d'une bourse", "25- bénéficier d'une bourse"],
        },
    
    ]

    for rule in dependency_rules:
        if any(q_norm.startswith(normalize_question_key(prefix)) for prefix in rule["child_prefixes"]):
            return find_column_by_prefix(columns, rule["parent_prefixes"])
    return None


def get_question_non_available_years(question_col):
    """Return years where a question did not exist in the original survey.

    This is different from a missing answer. For example, 9d_a to 9d_e did not exist
    in the 2022-2023 Exit Survey, so 2022-2023 respondents must be excluded from
    the denominator even if the merged Excel accidentally contains copied values.
    """
    q_norm = normalize_question_key(question_col)

    if any(q_norm.startswith(normalize_question_key(prefix)) for prefix in [
        "9d_a-", "9d_b-", "9d_c-", "9d_d-", "9d_e-"
    ]):
        return {"2022-2023", "2022/2023", "2022–2023", "2022_2023"}

    if q_norm.startswith(normalize_question_key("31-")):
        return {"2022-2023", "2022/2023", "2022–2023", "2022_2023"}

    if any(q_norm.startswith(normalize_question_key(prefix)) for prefix in [
        "44_a-", "44_b-", "44_c-", "44_d-", "44_e-", "44_f-", "44_g-"
    ]):
        return {"2022-2023", "2022/2023", "2022–2023", "2022_2023",
                "2023-2024", "2023/2024", "2023–2024", "2023_2024"}

    return set()


def is_question_available_for_year(question_col, year_value):
    unavailable_years = get_question_non_available_years(question_col)
    if not unavailable_years:
        return True

    y = str(year_value).strip()
    y_norm = y.replace("–", "-").replace("/", "-").replace("_", "-")
    unavailable_norm = {str(v).replace("–", "-").replace("/", "-").replace("_", "-") for v in unavailable_years}
    return y_norm not in unavailable_norm


def get_question_available_index(original_data, coded_filter_data, question_col):
    """Return rows where the selected question existed in that survey year."""
    if len(coded_filter_data) == 0:
        return pd.Index([])
    if "Year" not in coded_filter_data.columns:
        return coded_filter_data.index

    available_mask = coded_filter_data["Year"].map(lambda y: is_question_available_for_year(question_col, y)).fillna(True)
    return available_mask[available_mask].index


def get_applicable_response_series(original_data, coded_filter_data, question_col):
    """Return responses using the correct denominator for conditional questions.

    The denominator excludes:
    1. respondents for whom the question was not asked because of skip logic, and
    2. respondents from years where the question did not exist in the original survey.
    """
    if question_col not in original_data.columns or len(coded_filter_data) == 0:
        empty = pd.Series(dtype=object)
        return empty, pd.Index([]), 0, None

    base_index = coded_filter_data.index
    available_index = get_question_available_index(original_data, coded_filter_data, question_col)

    parent_col = get_question_dependency(question_col, original_data)

    if parent_col and parent_col in original_data.columns:
        parent_values = original_data.loc[available_index, parent_col].map(clean_response_value)
        eligible_mask = get_parent_eligibility_mask(question_col, parent_values)
        eligible_index = eligible_mask[eligible_mask].index
    else:
        eligible_index = available_index

    non_applicable_n = int(len(base_index) - len(eligible_index))
    responses = original_data.loc[eligible_index, question_col].map(clean_response_value)
    return responses, eligible_index, non_applicable_n, parent_col

def build_year_summary(data, q43):
    rows = []
    for year, g in data.groupby("Year"):
        row = {"Année": year, "N": len(g)}
        for col in SCORE_COLUMNS:
            if col in g.columns:
                row[SCORE_LABELS[col]] = pct_from_mean(g[col].mean())
        row["Taux de recommandation"] = calculate_recommendation_rate(g, q43)
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("Année")
    return out


def build_component_long(data):
    rows = []
    for col in SCORE_COLUMNS:
        if col in data.columns:
            for year, g in data.groupby("Year"):
                rows.append({
                    "Année": year,
                    "Dimension": SCORE_LABELS[col],
                    "Pourcentage": pct_from_mean(g[col].mean()),
                    "N valide": g[col].notna().sum()
                })
    return pd.DataFrame(rows)


def compute_previous_delta(year_summary, selected_year, column):
    if selected_year == "Tous" or column not in year_summary.columns:
        return None
    years = year_summary["Année"].tolist()
    if selected_year not in years:
        return None
    idx = years.index(selected_year)
    if idx == 0:
        return None
    current = year_summary.loc[year_summary["Année"] == selected_year, column].iloc[0]
    previous = year_summary.loc[year_summary["Année"] == years[idx - 1], column].iloc[0]
    if pd.isna(current) or pd.isna(previous):
        return None
    return current - previous


def anova_or_kruskal(data, value_col):
    temp = data[["Year", value_col]].dropna()
    groups = [g[value_col].values for _, g in temp.groupby("Year") if len(g) > 1]
    if len(groups) < 2 or stats is None:
        return np.nan, "Non calculable"
    try:
        f_stat, p_value = stats.f_oneway(*groups)
        return p_value, "ANOVA"
    except Exception:
        try:
            h_stat, p_value = stats.kruskal(*groups)
            return p_value, "Kruskal-Wallis"
        except Exception:
            return np.nan, "Non calculable"


def chi_square_recommendation(data, q43):
    if q43 not in data.columns or stats is None:
        return np.nan
    temp = data[["Year", q43]].copy()
    temp[q43] = temp[q43].astype(str).str.strip()
    temp = temp[temp[q43].isin(["Oui", "Non"])]
    if temp["Year"].nunique() < 2 or temp[q43].nunique() < 2:
        return np.nan
    table = pd.crosstab(temp["Year"], temp[q43])
    try:
        chi2, p, dof, expected = stats.chi2_contingency(table)
        return p
    except Exception:
        return np.nan


def p_interpretation(p):
    if pd.isna(p):
        return "Non calculable"
    if p < 0.001:
        return "Différence hautement significative"
    if p < 0.01:
        return "Différence très significative"
    if p < 0.05:
        return "Différence significative"
    return "Différence non significative"


def question_short_label(question):
    q = str(question)
    if "-" in q:
        return q.split("-", 1)[0].strip()
    return q[:35]


def score_question_label(question):
    q = str(question)
    if "-" in q:
        return q.split("-", 1)[1].strip()
    return q


def wrap_label(label, width=46):
    label = str(label).strip()
    return "<br>".join(textwrap.wrap(label, width=width)) if label else label


def question_display_label(question, width=70):
    # Display the real question wording instead of technical item codes such as 1_a or 1_b.
    return wrap_label(score_question_label(question), width=width)


def plain_question_label(question):
    return score_question_label(question)


def section_question_summary(data, items):
    rows = []
    for item in items:
        if item in data.columns:
            series = data[item]
            rows.append({
                "Question": item,
                "Libellé question": plain_question_label(item),
                "Libellé affiché": question_display_label(item, width=58),
                "Résultat (%)": pct_from_mean(series.mean()),
                "Moyenne /4": series.mean(),
                "N valide": series.notna().sum(),
                "Taux de données manquantes (%)": series.isna().mean() * 100
            })
    return pd.DataFrame(rows).sort_values("Résultat (%)", ascending=False)


def section_trend(data, items):
    rows = []
    for item in items:
        if item in data.columns:
            for year, g in data.groupby("Year"):
                rows.append({
                    "Année": year,
                    "Question": question_display_label(item, width=42),
                    "Question complète": plain_question_label(item),
                    "Résultat (%)": pct_from_mean(g[item].mean())
                })
    return pd.DataFrame(rows)


def response_distribution(original_data, coded_data, items):
    rows = []
    for item in items:
        if item in original_data.columns and item in coded_data.columns:
            temp = pd.DataFrame({
                "Question": question_display_label(item, width=62),
                "Question complète": plain_question_label(item),
                "Réponse": original_data[item].astype(str).str.strip().replace({"nan": np.nan}),
                "Year": coded_data["Year"]
            })
            temp = temp.dropna(subset=["Réponse"])
            for (year, q, q_full, resp), g in temp.groupby(["Year", "Question", "Question complète", "Réponse"]):
                rows.append({
                    "Année": year,
                    "Question": q,
                    "Question complète": q_full,
                    "Réponse": resp,
                    "N": len(g)
                })
    dist = pd.DataFrame(rows)
    if dist.empty:
        return dist
    dist["Pourcentage"] = dist.groupby(["Année", "Question"])["N"].transform(lambda x: x / x.sum() * 100)
    return dist


def correlation_with_section_mean(data, items):
    valid_items = [i for i in items if i in data.columns]
    if len(valid_items) < 2:
        return pd.DataFrame(), pd.DataFrame()

    temp = data[valid_items].copy()
    temp["Moyenne de la section"] = temp[valid_items].mean(axis=1, skipna=True)
    corr = temp.corr(numeric_only=True)

    ranking = (
        corr["Moyenne de la section"]
        .drop(labels=["Moyenne de la section"], errors="ignore")
        .reset_index()
    )
    ranking.columns = ["Question", "Corrélation avec la moyenne"]
    ranking["Question affichée"] = ranking["Question"].apply(lambda x: question_display_label(x, width=58))
    ranking = ranking.sort_values("Corrélation avec la moyenne", ascending=False)

    return corr, ranking


# =====================================================
# Load data
# =====================================================

with st.spinner("Chargement du tableau de bord..."):
    excel_file_path, excel_file_mtime, excel_file_size = find_excel_file()
    df_original, df_coded, components, q42, q43, q26, q27 = prepare_data(
        excel_file_path,
        excel_file_mtime,
        excel_file_size
    )

# =====================================================
# Bilingual interface and landing page
# =====================================================

TEXTS = {
    "Français": {
        "title": "Tableau de bord - Exit Survey USJ 2022-2025",
        "subtitle": "Analyse historique, indicateurs clés, comparaisons et leviers d’amélioration",
        "landing_badge": "Plateforme institutionnelle d’analyse décisionnelle",
        "landing_title": "Transformez les réponses de l’Exit Survey en décisions stratégiques",
        "landing_subtitle": "Une plateforme interactive pour comprendre l’expérience des diplômés, suivre les tendances historiques, identifier les priorités d’amélioration et appuyer les décisions institutionnelles avec des données fiables.",
        "enter_dashboard": "Entrer dans le tableau de bord",
        "review_intro": "Revoir l’introduction",
        "landing_card_1_title": "Vision globale",
        "landing_card_1_text": "Suivez les résultats clés de satisfaction, de recommandation, d’expérience académique, de services et d’infrastructures.",
        "landing_card_2_title": "Comparaison historique",
        "landing_card_2_text": "Comparez les résultats de 2022-2023, 2023-2024 et 2024-2025 sans mélanger les années.",
        "landing_card_3_title": "Analyse statistique",
        "landing_card_3_text": "Repérez les différences significatives selon le genre, la faculté, le campus et le niveau.",
        "landing_card_4_title": "Décision et amélioration",
        "landing_card_4_text": "Identifiez les forces, les signaux faibles et les leviers prioritaires pour améliorer l’expérience étudiante.",
        "tutorial_title": "Comment utiliser la plateforme ?",
        "tutorial_1": "Choisissez les filtres d’analyse pour cibler une population spécifique.",
        "tutorial_2": "Consultez les résultats descriptifs pour lire les réponses brutes question par question.",
        "tutorial_3": "Utilisez la comparaison historique pour suivre l’évolution des réponses sur les trois années.",
        "tutorial_4": "Explorez les statistiques inférentielles pour identifier les différences significatives entre groupes.",
        "years": "Années analysées",
        "respondents": "Répondants",
        "questions": "Questions et variables",
        "filters_title": "Filtres d’analyse",
        "control_title": "Pilotage du tableau de bord",
        "control_subtitle": "Ajustez les filtres pour actualiser automatiquement l’ensemble des indicateurs, comparaisons, analyses descriptives, statistiques inférentielles et rapports synthétiques.",
        "active_file": "Fichier actif",
        "size": "Taille",
        "last_update": "Dernière modification",
        "reset_filters": "↺ Réinitialiser les filtres",
        "refresh_data": "⟳ Actualiser les données Excel",
        "year": "Année",
        "gender": "Genre",
        "faculty": "Faculté",
        "campus": "Campus",
        "program": "Cursus",
        "level": "Niveau",
        "population": "Population actuellement analysée",
        "no_specific_filter": "Aucun filtre spécifique appliqué",
        "nav_title": "Navigation analytique",
        "footer": "Université Saint-Joseph de Beyrouth - Exit Survey 2022-2025",
    },
    "English": {
        "title": "USJ Exit Survey Dashboard 2022-2025",
        "subtitle": "Historical analysis, key indicators, comparisons and improvement drivers",
        "landing_badge": "Institutional decision-support analytics platform",
        "landing_title": "Turn Exit Survey responses into strategic decisions",
        "landing_subtitle": "An interactive platform to understand graduate experience, track historical trends, identify improvement priorities and support institutional decisions with reliable evidence.",
        "enter_dashboard": "Enter Dashboard",
        "review_intro": "Back to introduction",
        "landing_card_1_title": "Executive overview",
        "landing_card_1_text": "Monitor key satisfaction, recommendation, academic experience, services and infrastructure indicators.",
        "landing_card_2_title": "Historical comparison",
        "landing_card_2_text": "Compare 2022-2023, 2023-2024 and 2024-2025 results without combining survey years.",
        "landing_card_3_title": "Statistical analysis",
        "landing_card_3_text": "Identify significant differences by gender, faculty, campus and level.",
        "landing_card_4_title": "Decision and improvement",
        "landing_card_4_text": "Detect strengths, weak signals and priority improvement drivers for the student experience.",
        "tutorial_title": "How to use the platform",
        "tutorial_1": "Choose analysis filters to focus on a specific population.",
        "tutorial_2": "Use descriptive results to read raw responses question by question.",
        "tutorial_3": "Use historical comparison to track response evolution across the three years.",
        "tutorial_4": "Explore inferential statistics to identify significant differences between groups.",
        "years": "Years analyzed",
        "respondents": "Respondents",
        "questions": "Questions and variables",
        "filters_title": "Analysis filters",
        "control_title": "Dashboard control panel",
        "control_subtitle": "Adjust filters to automatically update indicators, comparisons, descriptive analyses, inferential statistics and synthetic reports.",
        "active_file": "Active file",
        "size": "Size",
        "last_update": "Last modification",
        "reset_filters": "↺ Reset filters",
        "refresh_data": "⟳ Refresh Excel data",
        "year": "Year",
        "gender": "Gender",
        "faculty": "Faculty",
        "campus": "Campus",
        "program": "Program",
        "level": "Level",
        "population": "Current analyzed population",
        "no_specific_filter": "No specific filter applied",
        "nav_title": "Analytical navigation",
        "footer": "Saint Joseph University of Beirut - Exit Survey 2022-2025",
    }
}

PAGE_TRANSLATIONS = {
    "Français": {
        "Résultats descriptifs de toutes les questions": "Résultats descriptifs de toutes les questions",
        "Comparaison historique": "Comparaison historique",
        "Statistiques inférentielles": "Statistiques inférentielles",
        "Vue générale des indicateurs": "Vue générale des indicateurs",
        "Facteurs clés d’amélioration": "Facteurs clés d’amélioration",
        "Méthodologie des composantes": "Méthodologie des composantes",
        "Rapport synthétique imprimable": "Rapport synthétique imprimable",
    },
    "English": {
        "Résultats descriptifs de toutes les questions": "Descriptive results for all questions",
        "Comparaison historique": "Historical comparison",
        "Statistiques inférentielles": "Inferential statistics",
        "Vue générale des indicateurs": "Overview indicators",
        "Facteurs clés d’amélioration": "Key improvement drivers",
        "Méthodologie des composantes": "Component methodology",
        "Rapport synthétique imprimable": "Printable synthetic report",
    }
}

LANG = st.selectbox("Langue / Language", ["Français", "English"], index=0, key="interface_language")
TXT = TEXTS[LANG]

def tr(key):
    return TXT.get(key, key)


# =====================================================
# Factbook bilingual helpers
# =====================================================
# The Factbook data itself stays faithful to the Excel source, but the interface
# labels, titles, captions, chart titles, axis titles, buttons and table headers
# must follow the selected interface language.

FB_TRANSLATIONS_EXACT = {
    "← Portail": "← Portal",
    "← Retour au portail": "← Back to portal",
    "← Sections Factbook": "← Factbook sections",
    "← Factbook sections": "← Factbook sections",
    "Connectée": "Connected",
    "À connecter": "To connect",
    "Bientôt disponible": "Coming soon",
    "1 ligne": "1 row",
    "lignes": "rows",
    "Aucune donnée disponible pour": "No data available for",
    "Ouvrir la Section 1": "Open Section 1",
    "Ouvrir la Section 2": "Open Section 2",
    "Ouvrir la Section 3": "Open Section 3",
    "Ouvrir la Section 4": "Open Section 4",
    "Ouvrir la Section 5": "Open Section 5",
    "Ouvrir la Section 6": "Open Section 6",
    "Synthèse": "Summary",
    "Par institution": "By institution",
    "Par campus": "By campus",
    "Par niveau académique": "By academic level",
    "Par programme": "By program",
    "Données": "Data",
    "Année": "Year",
    "Cohorte": "Cohort",
    "Programme": "Program",
    "Programmes": "Programs",
    "Institution": "Institution",
    "Campus": "Campus",
    "Acronyme": "Acronym",
    "Champ disciplinaire": "Disciplinary field",
    "Niveau académique": "Academic level",
    "Crédits": "Credits",
    "Indicateur": "Indicator",
    "Effectifs": "Headcount",
    "Effectif": "Headcount",
    "Taux": "Rate",
    "Valeur": "Value",
    "Total USJ": "USJ total",
    "Total étudiants": "Total students",
    "Total diplômés USJ": "Total USJ graduates",
    "Variation": "Change",
    "Formations diplômantes": "Degree-granting programs",
    "DU et Certificats": "University diplomas and certificates",
    "Autres programmes": "Other programs",
    "1er cycle": "Undergraduate",
    "Master": "Master",
    "PhD": "PhD",
    "Genre": "Gender",
    "Filles": "Female students",
    "Garçons": "Male students",
    "Part filles": "Share of female students",
    "Part garçons": "Share of male students",
    "Part étrangers": "Share of foreign students",
    "Nationalité": "Nationality",
    "Libanais": "Lebanese",
    "Double nationalité": "Dual nationality",
    "Étrangers": "Foreign students",
    "Communauté": "Community",
    "Communautés religieuses": "Religious communities",
    "Candidats": "Applicants",
    "Candidats admis": "Admitted applicants",
    "Candidats inscrits": "Enrolled applicants",
    "% admis / candidats": "% admitted / applicants",
    "% inscrits / admis": "% enrolled / admitted",
    "Diplomation à temps (100%)": "On-time graduation rate (100%)",
    "Diplomation à 150%": "Graduation rate at 150%",
    "Taux à temps (100%)": "On-time rate (100%)",
    "Taux à 150%": "Rate at 150%",
    "Taux de rétention": "Retention rate",
    "Rétention programme": "Program retention",
    "Rétention Programme": "Program retention",
    "Rétention USJ": "USJ retention",
    "Taille totale de cohorte": "Total cohort size",
    "Cohortes < 20": "Cohorts < 20",
    "Programmes ≥ 90%": "Programs ≥ 90%",
    "Nombre de programmes": "Number of programs",
    "Nombre de questions": "Number of questions",
    "Tableau de synthèse": "Summary table",
    "Tableau campus filtré": "Filtered campus table",
}

FB_TRANSLATIONS_PHRASE = {
    "Université Saint-Joseph de Beyrouth · Unité Assurance qualité": "Saint Joseph University of Beirut · Quality Assurance Unit",
    "FACTBOOK INSTITUTIONNEL 2024-2025": "INSTITUTIONAL FACTBOOK 2024-2025",
    "Transformez le Factbook USJ en tableau de bord stratégique": "Turn the USJ Factbook into a strategic dashboard",
    "Une lecture dynamique des données institutionnelles pour suivre les effectifs, les diplômés, la rétention, la diplomation, les profils démographiques et l’admission commune.": "A dynamic view of institutional data to monitor enrolment, graduates, retention, graduation rates, demographic profiles and common admission.",
    "Cette interface permet de passer d’un document statique à une exploration claire, filtrable et visuelle des indicateurs clés du Factbook.": "This interface turns a static document into a clear, filterable and visual exploration of the Factbook’s key indicators.",
    "Année du Factbook": "Factbook year",
    "Sections institutionnelles": "Institutional sections",
    "Sections connectées actuellement": "Currently connected sections",
    "Pourquoi le Factbook est stratégique ?": "Why is the Factbook strategic?",
    "Le Factbook consolide les données essentielles de l’Université. En version dynamique, il facilite la lecture des tendances, la comparaison entre années, campus, niveaux et programmes, et la préparation des décisions institutionnelles fondées sur des indicateurs vérifiables.": "The Factbook consolidates the University’s essential data. In dynamic form, it makes it easier to read trends, compare years, campuses, levels and programs, and prepare institutional decisions based on verifiable indicators.",
    "Ce qu’il permet de décider": "What it helps decide",
    "Il aide à identifier les progressions, les baisses, les concentrations d’effectifs, les évolutions des diplômés et les indicateurs nécessitant un suivi. Les résultats deviennent directement exploitables pour les réunions, les rapports qualité et le pilotage académique.": "It helps identify increases, decreases, concentration areas, changes in graduate outputs and indicators requiring follow-up. Results become directly usable for meetings, quality reports and academic steering.",
    "Valeur ajoutée pour l’USJ": "Added value for USJ",
    "Ce que contient le Factbook": "What the Factbook contains",
    "Les six sections du Factbook sont intégrées progressivement. Chaque section sera accessible séparément afin de garder une lecture claire, proche de la structure du fichier Excel source.": "The six Factbook sections are integrated progressively. Each section is accessible separately to keep a clear reading close to the source Excel structure.",
    "Accéder aux sections": "Access sections",
    "Pilotage institutionnel": "Institutional steering",
    "Transformer les tableaux du Factbook en indicateurs lisibles pour la gouvernance, l’assurance qualité et les responsables académiques.": "Transform Factbook tables into readable indicators for governance, quality assurance and academic leaders.",
    "Lecture par section": "Section-based reading",
    "Organiser les résultats selon la structure officielle du Factbook afin de garder une lecture fidèle au document source.": "Organize results according to the official Factbook structure to preserve a reading faithful to the source document.",
    "Comparaison temporelle": "Time comparison",
    "Visualiser les évolutions annuelles et détecter les tendances, stabilités et ruptures importantes.": "Visualize annual changes and detect important trends, stability patterns and breaks.",
    "Analyse par programme": "Program-level analysis",
    "Explorer les résultats par institution, campus, niveau académique, programme et catégorie de formation.": "Explore results by institution, campus, academic level, program and training category.",
    "Aide à la décision": "Decision support",
    "Identifier rapidement les zones de croissance, de baisse ou de concentration des effectifs pour orienter les décisions.": "Quickly identify areas of growth, decline or concentration in enrolment to guide decisions.",
    "Communication qualité": "Quality communication",
    "Préparer des résultats clairs et homogènes pour les réunions, rapports, comités qualité et discussions institutionnelles.": "Prepare clear and consistent results for meetings, reports, quality committees and institutional discussions.",
    "Effectifs étudiants": "Student enrolment",
    "Effectifs diplômés": "Graduates",
    "Taux de rétention": "Retention rate",
    "Taux de diplomation": "Graduation rate",
    "Profil démographique": "Demographic profile",
    "Admission commune": "Common admission",
    "Effectifs étudiants, ETP, campus, niveaux académiques, programmes, nouveaux étudiants, langues d’enseignement, DU et certificats.": "Student enrolment, FTE, campuses, academic levels, programs, new students, languages of instruction, university diplomas and certificates.",
    "Diplômés par programme, par niveau académique et évolution des diplômés selon les catégories du Factbook.": "Graduates by program, academic level and graduate trends by Factbook category.",
    "Suivi des cohortes, maintien des étudiants dans les programmes et évolution du taux de rétention.": "Cohort monitoring, student continuation in programs and retention-rate trends.",
    "Diplomation à temps, diplomation à 150% de la durée du programme et indicateurs d’achèvement.": "On-time graduation, graduation at 150% of program duration and completion indicators.",
    "Genre, communautés religieuses, nationalités, institutions, campus et niveaux académiques.": "Gender, religious communities, nationalities, institutions, campuses and academic levels.",
    "Statistiques globales, candidats admis, candidats inscrits, institutions, programmes, langues d’enseignement et campus.": "Global statistics, admitted applicants, enrolled applicants, institutions, programs, languages of instruction and campuses.",
    "Section 1 - Effectifs étudiants": "Section 1 - Student enrolment",
    "Section 2 - Effectifs diplômés": "Section 2 - Graduates",
    "Section 3 - Taux de rétention": "Section 3 - Retention rate",
    "Section 4 - Taux de diplomation": "Section 4 - Graduation rate",
    "Section 5 - Profil démographique": "Section 5 - Demographic profile",
    "Section 6 - Admission commune": "Section 6 - Common admission",
    "Synthèse des effectifs étudiants": "Summary of student enrolment",
    "Synthèse des effectifs diplômés": "Summary of graduates",
    "Synthèse du taux de rétention": "Retention-rate summary",
    "Synthèse du taux de diplomation": "Graduation-rate summary",
    "Synthèse du profil démographique": "Demographic profile summary",
    "Synthèse de l’admission commune": "Common admission summary",
    "Évolution des effectifs semestre 1 par campus": "Semester 1 enrolment trend by campus",
    "Évolution globale du taux de rétention": "Overall retention-rate trend",
    "Évolution comparative du taux de diplomation": "Comparative graduation-rate trend",
    "Évolution globale des candidats, admis et inscrits": "Overall trend for applicants, admitted and enrolled applicants",
    "Évolution des taux d’admission et de conversion": "Admission and conversion-rate trend",
    "Répartition genre": "Gender distribution",
    "Répartition par nationalité": "Distribution by nationality",
    "Répartition des communautés religieuses": "Distribution by religious community",
    "Principales communautés religieuses": "Religious communities",
    "Top institutions selon les candidats inscrits": "Top institutions by enrolled applicants",
    "Top programmes selon les candidats inscrits": "Top programs by enrolled applicants",
    "Top programmes selon le taux de diplomation": "Top programs by graduation rate",
    "Top programmes selon": "Top programs by",
    "Top institutions selon": "Top institutions by",
    "Tableau -": "Table -",
    "Les lignes Total sont mises en évidence pour faciliter la lecture.": "Total rows are highlighted to facilitate reading.",
    "Les taux de rétention sont affichés en pourcentage.": "Retention rates are displayed as percentages.",
    "Les taux de diplomation sont affichés en pourcentage avec deux décimales.": "Graduation rates are displayed as percentages with two decimals.",
    "Les taux de rétention sont affichés en pourcentage avec deux décimales.": "Retention rates are displayed as percentages with two decimals.",
    "Les colonnes Cohorte indiquent le nombre d'étudiants de la cohorte; les colonnes Taux sont affichées en pourcentage.": "Cohort columns indicate the number of students in the cohort; rate columns are displayed as percentages.",
    "Nombre de programmes": "Number of programs",
    "Nombre d’institutions": "Number of institutions",
    "Effectifs annuels": "Annual headcount",
    "Effectifs annuel": "Annual headcount",
    "Effectifs semestre 1": "Semester 1 headcount",
    "ETP annuel": "Annual FTE",
    "ETP semestre 1": "Semester 1 FTE",
    "% Var annuel": "% annual change",
    "% Var S1": "% S1 change",
    "% Var": "% change",
    "Taille de cohorte": "Cohort size",
    "Cohorte S1": "S1 cohort",
    "Rechercher un programme": "Search program",
    "Recherche programme": "Search program",
    "Tous": "All",
}

# Longer phrases must be replaced first to avoid partial collisions.
FB_TRANSLATIONS_PHRASE_ORDERED = sorted(FB_TRANSLATIONS_PHRASE.items(), key=lambda kv: len(kv[0]), reverse=True)


def fbt(value):
    """Translate Factbook/interface strings when English is selected."""
    if LANG != "English" or value is None:
        return value
    text = str(value)
    if text in FB_TRANSLATIONS_EXACT:
        return FB_TRANSLATIONS_EXACT[text]
    if text in FB_TRANSLATIONS_PHRASE:
        return FB_TRANSLATIONS_PHRASE[text]
    translated = text
    for fr, en in FB_TRANSLATIONS_PHRASE_ORDERED:
        translated = translated.replace(fr, en)
    return translated


def fb_translate_figure(fig):
    """Translate Plotly figure titles and axis/colorbar labels without changing the data."""
    if LANG != "English" or fig is None:
        return fig
    try:
        if fig.layout.title and fig.layout.title.text:
            fig.update_layout(title=dict(text=fbt(fig.layout.title.text)))
    except Exception:
        pass

    for axis_name in ["xaxis", "yaxis", "xaxis2", "yaxis2", "xaxis3", "yaxis3"]:
        try:
            axis = fig.layout[axis_name]
            if axis and axis.title and axis.title.text:
                axis.title.text = fbt(axis.title.text)
        except Exception:
            pass

    try:
        if fig.layout.legend and fig.layout.legend.title and fig.layout.legend.title.text:
            fig.layout.legend.title.text = fbt(fig.layout.legend.title.text)
    except Exception:
        pass

    for trace in getattr(fig, "data", []):
        try:
            if getattr(trace, "name", None):
                trace.name = fbt(trace.name)
        except Exception:
            pass
        try:
            marker = getattr(trace, "marker", None)
            colorbar = getattr(marker, "colorbar", None) if marker is not None else None
            if colorbar is not None and colorbar.title and colorbar.title.text:
                colorbar.title.text = fbt(colorbar.title.text)
        except Exception:
            pass
    return fig

# Translate common Streamlit UI labels after the language selector is set.
_ORIGINAL_ST_BUTTON = st.button
_ORIGINAL_ST_TABS = st.tabs
_ORIGINAL_ST_SELECTBOX = st.selectbox
_ORIGINAL_ST_RADIO = st.radio
_ORIGINAL_ST_MARKDOWN = st.markdown
_ORIGINAL_ST_HTML = st.html
_ORIGINAL_ST_INFO = st.info
_ORIGINAL_ST_ERROR = st.error
_ORIGINAL_ST_WARNING = st.warning
_ORIGINAL_ST_SUCCESS = st.success
_ORIGINAL_ST_CAPTION = st.caption
_ORIGINAL_ST_PLOTLY_CHART = st.plotly_chart


def _fb_button(label, *args, **kwargs):
    return _ORIGINAL_ST_BUTTON(fbt(label), *args, **kwargs)


def _fb_tabs(tabs, *args, **kwargs):
    try:
        tabs = [fbt(tab) if isinstance(tab, str) else tab for tab in tabs]
    except Exception:
        pass
    return _ORIGINAL_ST_TABS(tabs, *args, **kwargs)


def _fb_selectbox(label, options, *args, **kwargs):
    return _ORIGINAL_ST_SELECTBOX(fbt(label), options, *args, **kwargs)


def _fb_radio(label, options, *args, **kwargs):
    return _ORIGINAL_ST_RADIO(fbt(label), options, *args, **kwargs)


def _fb_markdown(body, *args, **kwargs):
    return _ORIGINAL_ST_MARKDOWN(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_html(body, *args, **kwargs):
    return _ORIGINAL_ST_HTML(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_info(body, *args, **kwargs):
    return _ORIGINAL_ST_INFO(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_error(body, *args, **kwargs):
    return _ORIGINAL_ST_ERROR(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_warning(body, *args, **kwargs):
    return _ORIGINAL_ST_WARNING(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_success(body, *args, **kwargs):
    return _ORIGINAL_ST_SUCCESS(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_caption(body, *args, **kwargs):
    return _ORIGINAL_ST_CAPTION(fbt(body) if isinstance(body, str) else body, *args, **kwargs)


def _fb_plotly_chart(fig, *args, **kwargs):
    return _ORIGINAL_ST_PLOTLY_CHART(fb_translate_figure(fig), *args, **kwargs)

st.button = _fb_button
st.tabs = _fb_tabs
st.selectbox = _fb_selectbox
st.radio = _fb_radio
st.markdown = _fb_markdown
st.html = _fb_html
st.info = _fb_info
st.error = _fb_error
st.warning = _fb_warning
st.success = _fb_success
st.caption = _fb_caption
st.plotly_chart = _fb_plotly_chart


def page_label(page_name):
    return PAGE_TRANSLATIONS.get(LANG, {}).get(page_name, page_name)


# =====================================================
# Course Unit Evaluation module helpers
# =====================================================

COURSE_UNIT_EVALUATION_FILES = {
    "Semestre 1": [
        "EvalEns_2024-2025_Sem1.xlsx",
        "EvalEns 2024-2025 Sem1.xlsx",
        "Evaluation_UE_2024_2025_Sem1.xlsx",
        "course_unit_evaluation_sem1.xlsx",
    ],
    "Semestre 2": [
        "EvalEns_2024-2025_Sem2.xlsx",
        "EvalEns 2024-2025 Sem2.xlsx",
        "Evaluation_UE_2024_2025_Sem2.xlsx",
        "course_unit_evaluation_sem2.xlsx",
    ],
}


def cue_t(fr_text, en_text):
    """Small bilingual helper dedicated to the Course Unit Evaluation module."""
    text = fr_text if LANG == "Français" else en_text
    return str(text).replace("—", "-").replace("–", "-")


def _cue_threshold_header():
    """Academic label for the 75% agreement threshold used in UE results."""
    return cue_t("Atteinte du seuil d’accord (75%)", "Agreement threshold reached (75%)")


def _cue_threshold_explanation():
    return cue_t(
        "Le seuil d’accord correspond au total de « Tout à fait d’accord » + « Plutôt d’accord ». Il est considéré comme atteint lorsque le taux d’accord est supérieur ou égal à 75%; en dessous de 75%, le seuil n’est pas atteint.",
        "The agreement threshold corresponds to the total of ‘Strongly agree’ + ‘Agree’. It is considered reached when the agreement rate is greater than or equal to 75%; below 75%, the threshold is not reached.",
    )


def _cue_threshold_status_label(value):
    raw = str(value).strip().lower()
    if raw in {"yes", "oui", "y", "true", "1"}:
        return cue_t("Seuil atteint", "Threshold reached")
    if raw in {"no", "non", "n", "false", "0"}:
        return cue_t("Seuil non atteint", "Threshold not reached")
    return str(value)


def _cue_ue_threshold_kpi_explanation(target_count, total_ue, target_rate):
    """Academic explanation of the UE threshold KPI displayed in Résultats par UE."""
    return cue_t(
        f"Cet indicateur présente le nombre d’UE affichées dont le taux d’accord atteint au moins 75%. Le taux d’accord est calculé comme la somme de « Tout à fait d’accord » et « Plutôt d’accord ». Dans la sélection actuelle, {fb_format_number(target_count)} UE sur {fb_format_number(total_ue)} atteignent ce seuil, soit {_cue_format_pct(target_rate, digits=2)} des UE affichées.",
        f"This indicator shows the number of displayed course units whose agreement rate reaches at least 75%. The agreement rate is calculated as the sum of ‘Strongly agree’ and ‘Agree’. In the current selection, {fb_format_number(target_count)} out of {fb_format_number(total_ue)} course units reach this threshold, representing {_cue_format_pct(target_rate, digits=2)} of displayed course units.",
    )


def find_course_unit_evaluation_file(semester_label):
    """Find the Excel file for the selected semester only; semesters are intentionally not combined."""
    candidates = COURSE_UNIT_EVALUATION_FILES.get(semester_label, [])
    for file_name in candidates:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    # Fallback for GitHub deployments when the filename is normalized.
    wanted = "sem1" if "1" in semester_label else "sem2"
    for file_name in os.listdir("."):
        lower = file_name.lower().replace(" ", "").replace("-", "_")
        if lower.endswith((".xlsx", ".xls")) and ("evalens" in lower or "evaluation" in lower) and wanted in lower:
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size
    return None, None, None


def _cue_clean_text(value):
    if _fb_is_blank(value):
        return np.nan
    return str(value).replace("\u00a0", " ").strip()


def _cue_normalize_rate(value):
    """Return a rate as a proportion between 0 and 1 whenever possible."""
    if _fb_is_blank(value):
        return np.nan
    raw = str(value).replace("\u00a0", " ").strip().replace("%", "").replace(" ", "").replace(",", ".")
    numeric = pd.to_numeric(raw, errors="coerce")
    if pd.isna(numeric):
        return np.nan
    numeric = float(numeric)
    return numeric / 100 if abs(numeric) > 1.5 else numeric


def _cue_format_pct(value, digits=2):
    value = _cue_normalize_rate(value)
    if pd.isna(value):
        return "NA"
    return f"{value * 100:.{digits}f}%"


def _cue_parse_raw_results(file_path, semester_label):
    raw = pd.read_excel(file_path, sheet_name="Resultats Bruts", header=None)
    df = raw.iloc[2:, :24].copy()
    df.columns = [
        "Faculté",
        "Institution",
        "Question",
        "Effectif Ne s'applique pas",
        "Effectif Pas de réponses",
        "Effectif Tout à fait en désaccord",
        "Effectif Plutôt en désaccord",
        "Effectif Plutôt d'accord",
        "Effectif Tout à fait d'accord",
        "Effectif Grand Total",
        "Pourcentage Ne s'applique pas",
        "Pourcentage Pas de réponses",
        "Pourcentage Tout à fait en désaccord",
        "Pourcentage Plutôt en désaccord",
        "Pourcentage Plutôt d'accord",
        "Pourcentage Tout à fait d'accord",
        "Pourcentage Grand Total",
        "Accord Effectif",
        "Accord % total",
        "Taux d'accord",
        "Désaccord Effectif",
        "Désaccord % total",
        "Taux de désaccord",
        "Total réponses valides",
    ]
    df = _fb_clean_dataframe(df)
    df = df.dropna(subset=["Institution", "Question"], how="any").copy()
    for col in df.columns:
        if col not in {"Faculté", "Institution", "Question"}:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["Semestre"] = semester_label
    return df


def _cue_parse_ue_results(file_path, semester_label):
    raw = pd.read_excel(file_path, sheet_name="Résultats par UE", header=None)
    df = raw.iloc[2:, :9].copy()
    df.columns = [
        "Institution",
        "Code matière",
        "Matière",
        "Total réponses reçues",
        "Total réponses possibles UE évaluées",
        "Taux de réponses UE évaluées",
        "Taux d'accord",
        "Taux de désaccord",
        "Target atteint",
    ]
    df = _fb_clean_dataframe(df)
    df = df.dropna(subset=["Institution"], how="any").copy()
    df["Institution"] = df["Institution"].map(_cue_clean_text)
    df["Institution courte"] = df["Institution"].astype(str).str.replace(r"\s*\(.*?\)", "", regex=True).str.strip()
    df["Nombre étudiants institution"] = pd.to_numeric(
        df["Institution"].astype(str).str.extract(r"\((\d+)\s*étudiants?\)", expand=False),
        errors="coerce",
    )
    df["Type de ligne"] = np.where(df["Code matière"].isna() & df["Matière"].isna(), "Total institution", "UE")
    for col in ["Total réponses reçues", "Total réponses possibles UE évaluées", "Taux de réponses UE évaluées", "Taux d'accord", "Taux de désaccord"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["Semestre"] = semester_label
    return df


def _cue_parse_response_rates(file_path, semester_label):
    raw = pd.read_excel(file_path, sheet_name="Taux de Réponses Institutions", header=None)
    headers = [str(value).strip() if not _fb_is_blank(value) else f"Colonne {i + 1}" for i, value in enumerate(raw.iloc[0, :9].tolist())]
    df = raw.iloc[1:, :9].copy()
    df.columns = headers
    df = _fb_clean_dataframe(df)
    first_col = headers[0]
    df = df.dropna(subset=[first_col], how="any").copy()
    df = df.rename(columns={first_col: "Institution"})
    df["Institution"] = df["Institution"].map(_cue_clean_text)
    for col in df.columns:
        if col != "Institution":
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Keep only the real response-rate block. The Excel sheet may contain a small
    # extra student-count block after the USJ total; those rows have no response
    # metrics and must not be counted as responses or participating institutions.
    response_metric_cols = [
        col for col in [
            "Total Réponses recues",
            "Total réponses possibles pour les UE évaluées",
            "Taux de réponses pour les UE évaluées",
            "Total réponses possibles pour toutes les UE",
            "Taux de réponses pour toutes les UE",
        ] if col in df.columns
    ]
    if response_metric_cols:
        df = df[~df[response_metric_cols].isna().all(axis=1)].copy()

    df["Type de ligne"] = np.where(
        df["Institution"].astype(str).str.contains("USJ", case=False, na=False),
        "Total USJ",
        "Institution",
    )
    df["Semestre"] = semester_label
    return df


@st.cache_data(show_spinner=False)
def load_course_unit_evaluation(file_path, file_mtime, file_size, semester_label):
    """Legacy combined loader kept for compatibility. Prefer the lazy loaders below."""
    return {
        "raw": _cue_parse_raw_results(file_path, semester_label),
        "ue": _cue_parse_ue_results(file_path, semester_label),
        "response_rates": _cue_parse_response_rates(file_path, semester_label),
    }


@st.cache_data(show_spinner=False)
def load_course_unit_evaluation_raw(file_path, file_mtime, file_size, semester_label):
    """Lazy loader: Resultats Bruts only."""
    return _cue_parse_raw_results(file_path, semester_label)


@st.cache_data(show_spinner=False)
def load_course_unit_evaluation_ue(file_path, file_mtime, file_size, semester_label):
    """Lazy loader: Résultats par UE only."""
    return _cue_parse_ue_results(file_path, semester_label)


@st.cache_data(show_spinner=False)
def load_course_unit_evaluation_response_rates(file_path, file_mtime, file_size, semester_label):
    """Lazy loader: Taux de Réponses Institutions only."""
    return _cue_parse_response_rates(file_path, semester_label)


def _cue_table(df, title, note=None, max_height=560, percent_cols=None, hide_columns=None, column_widths=None):
    if df is None or df.empty:
        st.info(cue_t("Aucune donnée disponible.", "No data available."))
        return
    table = df.copy()
    # These columns are internal metadata used for filtering/calculation only.
    # They should never appear in the visible Course Unit Evaluation tables.
    internal_hidden_columns = {"Type de ligne", "Semestre", "Row type", "Semester"}
    hide_columns = set(hide_columns or []).union(internal_hidden_columns)
    rename_en = {
        "Faculté": "Faculty",
        "Institution": "Institution",
        "Institution courte": "Institution",
        "Question": "Question",
        "Semestre": "Semester",
        "Matière": "Course unit",
        "Code matière": "Course code",
        "Total réponses reçues": "Responses received",
        "Total réponses possibles UE évaluées": "Possible responses for evaluated CUs",
        "Taux de réponses UE évaluées": "Response rate for evaluated CUs",
        "Taux d'accord": "Agreement rate",
        "Taux de désaccord": "Disagreement rate",
        "Target atteint": _cue_threshold_header(),
        "Type de ligne": "Row type",
        "Nombre étudiants institution": "Institution student count",
        "Nombre d'étudiants inscrits": "Enrolled students",
        "Total Réponses recues": "Responses received",
        "Total réponses possibles pour les UE évaluées": "Possible responses for evaluated CUs",
        "Taux de réponses pour les UE évaluées": "Response rate for evaluated CUs",
        "Nombre des UE non évaluées": "Non-evaluated CUs",
        "Total réponses possibles UE non évaluées ": "Possible responses for non-evaluated CUs",
        "Total réponses possibles pour toutes les UE": "Possible responses for all CUs",
        "Taux de réponses pour toutes les UE": "Response rate for all CUs",
        "Taux de réponse évaluées": "Evaluated CUs response rate",
        "Taux de réponse toutes UE": "All CUs response rate",
    }
    if LANG == "English":
        table = table.rename(columns={col: rename_en.get(col, col) for col in table.columns})
        if percent_cols:
            percent_cols = {rename_en.get(col, col) for col in percent_cols}
        if column_widths:
            column_widths = {rename_en.get(col, col): width for col, width in column_widths.items()}
    else:
        rename_fr = {"Target atteint": _cue_threshold_header()}
        table = table.rename(columns={col: rename_fr.get(col, col) for col in table.columns})
        if percent_cols:
            percent_cols = {rename_fr.get(col, col) for col in percent_cols}
        if column_widths:
            column_widths = {rename_fr.get(col, col): width for col, width in column_widths.items()}
    render_factbook_table(table, title, note=note, max_height=max_height, percent_2_dec_cols=percent_cols, hide_columns=hide_columns, column_widths=column_widths)


def _cue_metric_summary(raw_df, ue_df, response_df):
    response_data = response_df.copy()
    if "Type de ligne" in response_data.columns:
        total_rows = response_data[response_data["Type de ligne"].eq("Total USJ")].copy()
        institution_rows = response_data[response_data["Type de ligne"].eq("Institution")].copy()
    else:
        total_rows = response_data[response_data.get("Institution", pd.Series(dtype=str)).astype(str).str.contains("USJ", case=False, na=False)].copy()
        institution_rows = response_data[~response_data.index.isin(total_rows.index)].copy()

    if not total_rows.empty:
        total_row = total_rows.iloc[0]
        response_total = pd.to_numeric(total_row.get("Total Réponses recues"), errors="coerce")
        possible_evaluated = pd.to_numeric(total_row.get("Total réponses possibles pour les UE évaluées"), errors="coerce")
        stored_response_rate = pd.to_numeric(total_row.get("Taux de réponses pour les UE évaluées"), errors="coerce")
        response_rate = stored_response_rate if pd.notna(stored_response_rate) else (response_total / possible_evaluated if possible_evaluated else np.nan)
        not_evaluated = pd.to_numeric(total_row.get("Nombre des UE non évaluées"), errors="coerce")
    else:
        response_total = pd.to_numeric(institution_rows.get("Total Réponses recues", pd.Series(dtype=float)), errors="coerce").sum()
        possible_evaluated = pd.to_numeric(institution_rows.get("Total réponses possibles pour les UE évaluées", pd.Series(dtype=float)), errors="coerce").sum()
        response_rate = response_total / possible_evaluated if possible_evaluated else np.nan
        not_evaluated = pd.to_numeric(institution_rows.get("Nombre des UE non évaluées", pd.Series(dtype=float)), errors="coerce").sum()

    accord_total = pd.to_numeric(raw_df.get("Accord Effectif", pd.Series(dtype=float)), errors="coerce").sum()
    valid_total = pd.to_numeric(raw_df.get("Total réponses valides", pd.Series(dtype=float)), errors="coerce").sum()
    agreement_rate = accord_total / valid_total if valid_total else np.nan

    courses_df = ue_df[ue_df["Type de ligne"].eq("UE")].copy() if "Type de ligne" in ue_df.columns else ue_df.copy()
    institutions_count = institution_rows["Institution"].dropna().astype(str).nunique() if "Institution" in institution_rows.columns else np.nan
    courses_count = len(courses_df)
    return response_total, response_rate, agreement_rate, courses_count, institutions_count, not_evaluated


def _cue_make_question_summary(raw_df):
    if raw_df.empty:
        return pd.DataFrame()
    grouped = raw_df.groupby("Question", dropna=False).agg(
        **{
            "Accord Effectif": ("Accord Effectif", "sum"),
            "Désaccord Effectif": ("Désaccord Effectif", "sum"),
            "Total réponses valides": ("Total réponses valides", "sum"),
        }
    ).reset_index()
    grouped["Taux d'accord"] = grouped["Accord Effectif"] / grouped["Total réponses valides"].replace({0: np.nan})
    grouped["Taux de désaccord"] = grouped["Désaccord Effectif"] / grouped["Total réponses valides"].replace({0: np.nan})
    grouped = grouped.sort_values("Taux d'accord", ascending=False)
    return grouped

def _cue_make_institution_valid_response_counts(raw_df):
    """Compute valid answers by institution from Resultats Bruts.

    This is the correct denominator for the low-response warning in the
    agreement-by-institution chart because it excludes both:
    - Ne s'applique pas
    - Pas de réponses
    """
    if raw_df is None or raw_df.empty:
        return pd.DataFrame(columns=["Institution courte", "Réponses valides institution"])
    required = {"Institution", "Total réponses valides"}
    if not required.issubset(set(raw_df.columns)):
        return pd.DataFrame(columns=["Institution courte", "Réponses valides institution"])

    counts = raw_df.copy()
    counts["Institution courte"] = counts["Institution"].map(_cue_clean_text)
    counts["Total réponses valides"] = pd.to_numeric(counts["Total réponses valides"], errors="coerce")
    counts = (
        counts.groupby("Institution courte", dropna=False)["Total réponses valides"]
        .sum(min_count=1)
        .reset_index()
        .rename(columns={"Total réponses valides": "Réponses valides institution"})
    )
    return counts



def _cue_percent_bar(
    data,
    label_col,
    value_col,
    title,
    orientation="h",
    top_n=None,
    color_col=None,
    height=None,
    highlight_label_col=None,
    highlight_label_threshold=None,
    highlight_label_note=True,
    highlight_note_text=None,
):
    plot_data = data.copy()
    plot_data[value_col] = plot_data[value_col].map(_cue_normalize_rate)
    plot_data = plot_data.dropna(subset=[label_col, value_col]).copy()
    if top_n:
        plot_data = plot_data.sort_values(value_col, ascending=False).head(top_n)
    if plot_data.empty:
        st.info(cue_t("Aucune donnée disponible pour ce graphique.", "No data available for this chart."))
        return
    plot_data["Label %"] = plot_data[value_col].map(lambda v: _cue_format_pct(v, digits=2))

    highlight_values = None
    if highlight_label_col and highlight_label_col in plot_data.columns and highlight_label_threshold is not None:
        highlight_values = pd.to_numeric(plot_data[highlight_label_col], errors="coerce") < float(highlight_label_threshold)
        plot_data["__label_highlight__"] = highlight_values.fillna(False).to_numpy()
    else:
        plot_data["__label_highlight__"] = False

    if orientation == "h":
        plot_data = plot_data.sort_values(value_col, ascending=True)
        fig = px.bar(
            plot_data,
            x=value_col,
            y=label_col,
            orientation="h",
            color=color_col if color_col in plot_data.columns else None,
            text="Label %",
            color_discrete_sequence=PLOTLY_SEQ,
            title=title,
        )
        y_values = plot_data[label_col].astype(str).tolist()
        y_tick_text = [
            f"<b><span style='color:{USJ_RED}'>{html_escape(label)}</span></b>" if is_low else html_escape(label)
            for label, is_low in zip(y_values, plot_data["__label_highlight__"].tolist())
        ]
        fig.update_yaxes(
            categoryorder="array",
            categoryarray=y_values,
            tickmode="array",
            tickvals=y_values,
            ticktext=y_tick_text,
            automargin=True,
        )
        fig.update_xaxes(tickformat=".0%", range=[0, min(1.08, max(0.05, plot_data[value_col].max() * 1.14))], automargin=True)
        fig.update_layout(height=height or max(430, 33 * len(plot_data) + 160), margin=dict(l=330, r=120, t=95, b=95))
    else:
        plot_data = plot_data.sort_values(value_col, ascending=False)
        fig = px.bar(
            plot_data,
            x=label_col,
            y=value_col,
            color=color_col if color_col in plot_data.columns else None,
            text="Label %",
            color_discrete_sequence=PLOTLY_SEQ,
            title=title,
        )
        if plot_data["__label_highlight__"].any():
            x_values = plot_data[label_col].astype(str).tolist()
            x_tick_text = [
                f"<b><span style='color:{USJ_RED}'>{html_escape(label)}</span></b>" if is_low else html_escape(label)
                for label, is_low in zip(x_values, plot_data["__label_highlight__"].tolist())
            ]
            fig.update_xaxes(tickmode="array", tickvals=x_values, ticktext=x_tick_text, automargin=True)
        else:
            fig.update_xaxes(automargin=True)
        fig.update_yaxes(tickformat=".0%", range=[0, min(1.08, max(0.05, plot_data[value_col].max() * 1.16))], automargin=True)
        fig.update_layout(height=height or 560, margin=dict(l=90, r=90, t=95, b=140))

    fig.update_traces(texttemplate="%{text}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        showlegend=bool(color_col and color_col in plot_data.columns),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="left", x=0),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(fig, use_container_width=True)
    if highlight_label_note and plot_data["__label_highlight__"].any():
        note_text = highlight_note_text or cue_t(
            "Labels en rouge : moins de 30 réponses valides (hors Ne s'applique pas et Pas de réponses).",
            "Red labels: fewer than 30 valid answers, excluding Not applicable and No answer.",
        )
        st.markdown(
            f"<div style='font-family:Candara, Arial, sans-serif; color:{USJ_RED}; font-size:13px; font-weight:700; margin-top:-12px; margin-bottom:10px;'>"
            f"{html_escape(note_text)}"
            "</div>",
            unsafe_allow_html=True,
        )


def _cue_question_institution_agreement_chart(data, question_title, semester_readable):
    """Show a selected question by institution with bars and the overall agreement line.

    Bars = Tout à fait d'accord + Plutôt d'accord / valid responses by institution.
    Orange line = overall agreement for the selected question, weighted by valid answers.
    """
    if data is None or data.empty:
        st.info(cue_t("Aucune donnée disponible pour ce graphique.", "No data available for this chart."))
        return

    required_cols = {"Institution", "Accord Effectif", "Total réponses valides"}
    if not required_cols.issubset(set(data.columns)):
        st.info(cue_t("Les colonnes nécessaires ne sont pas disponibles pour ce graphique.", "Required columns are not available for this chart."))
        return

    plot_data = data.copy()
    plot_data["Institution"] = plot_data["Institution"].map(_cue_clean_text)
    plot_data["Accord Effectif"] = pd.to_numeric(plot_data["Accord Effectif"], errors="coerce")
    plot_data["Total réponses valides"] = pd.to_numeric(plot_data["Total réponses valides"], errors="coerce")

    grouped = (
        plot_data.groupby("Institution", dropna=False)
        .agg(
            **{
                "Accord Effectif": ("Accord Effectif", "sum"),
                "Total réponses valides": ("Total réponses valides", "sum"),
            }
        )
        .reset_index()
    )
    grouped = grouped[grouped["Total réponses valides"].fillna(0) > 0].copy()
    if grouped.empty:
        st.info(cue_t("Aucune réponse valide disponible pour cette question.", "No valid answers available for this question."))
        return

    grouped["Taux d'accord"] = grouped["Accord Effectif"] / grouped["Total réponses valides"].replace({0: np.nan})
    grouped = grouped.dropna(subset=["Taux d'accord"]).copy()

    # Keep the orange reference line as the official overall rate for the selected question.
    # For the blue institutional bars, exclude institutions with fewer than 30 valid answers.
    grouped_all = grouped.copy()
    overall_agreement = grouped_all["Accord Effectif"].sum() / grouped_all["Total réponses valides"].sum() if grouped_all["Total réponses valides"].sum() else np.nan
    overall_label = _cue_format_pct(overall_agreement, digits=2)

    min_valid_answers = 30
    valid_counts = pd.to_numeric(grouped_all["Total réponses valides"], errors="coerce")
    excluded_low_n = grouped_all[valid_counts < min_valid_answers].copy()
    grouped = grouped_all[valid_counts >= min_valid_answers].copy()
    grouped = grouped.sort_values("Taux d'accord", ascending=False).copy()
    if grouped.empty:
        st.info(cue_t("Aucune institution avec au moins 30 réponses valides pour cette question.", "No institution has at least 30 valid answers for this question."))
        return
    grouped["Label %"] = grouped["Taux d'accord"].map(lambda v: _cue_format_pct(v, digits=2))

    title_text = cue_t(
        f"Taux d’accord par institution - {semester_readable}",
        f"Agreement rate by institution - {semester_readable}",
    )

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=grouped["Institution"].astype(str),
            y=grouped["Taux d'accord"],
            marker=dict(color=USJ_BLUE),
            name=cue_t("Tout à fait d'accord + Plutôt d'accord", "Strongly agree + Rather agree"),
            hovertemplate=(
                "<b>%{x}</b><br>"
                + cue_t("Taux d'accord", "Agreement rate")
                + ": %{customdata[1]}<br>"
                + cue_t("Réponses valides", "Valid answers")
                + ": %{customdata[0]:,.0f}<extra></extra>"
            ),
            customdata=np.column_stack([grouped["Total réponses valides"].to_numpy(), grouped["Label %"].to_numpy()]),
        )
    )

    if pd.notna(overall_agreement):
        fig.add_trace(
            go.Scatter(
                x=grouped["Institution"].astype(str),
                y=[overall_agreement] * len(grouped),
                mode="lines",
                line=dict(color=USJ_ORANGE, width=4),
                name=cue_t("Taux d’accord global", "Overall agreement rate"),
                hovertemplate=cue_t("Taux d’accord global", "Overall agreement rate") + f": {overall_label}<extra></extra>",
            )
        )
        fig.add_annotation(
            x=grouped["Institution"].astype(str).iloc[-1],
            y=overall_agreement,
            text=f"<b>{overall_label}</b>",
            showarrow=False,
            xshift=38,
            yshift=10,
            font=dict(family="Candara, Arial", size=13, color=USJ_ORANGE),
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor="rgba(201,133,43,0.65)",
            borderwidth=1,
            borderpad=3,
        )

    # Draw percentage labels as annotations above the bars, with a white background.
    # This keeps the values readable when the orange overall line crosses near a label.
    for _, row in grouped.iterrows():
        fig.add_annotation(
            x=str(row["Institution"]),
            y=row["Taux d'accord"],
            text=f"<b>{row['Label %']}</b>",
            showarrow=False,
            yshift=16,
            font=dict(family="Candara, Arial", size=12, color=USJ_TEXT),
            bgcolor="rgba(255,255,255,0.96)",
            bordercolor="rgba(255,255,255,0.96)",
            borderwidth=1,
            borderpad=1,
        )

    fig.update_layout(
        title=dict(text=title_text, font=dict(family="Candara, Arial", size=20, color=USJ_BLUE)),
        height=max(560, 18 * len(grouped) + 430),
        margin=dict(l=80, r=130, t=110, b=170),
        font=dict(family="Candara, Arial", size=13, color=USJ_TEXT),
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_yaxes(
        title=cue_t("Taux d'accord", "Agreement rate"),
        tickformat=".0%",
        range=[0, min(1.08, max(0.05, grouped["Taux d'accord"].max() * 1.14, overall_agreement * 1.12 if pd.notna(overall_agreement) else 0.05))],
        gridcolor="#E2E8F0",
        automargin=True,
    )
    fig.update_xaxes(
        title=cue_t("Institution", "Institution"),
        tickangle=-45,
        automargin=True,
    )
    fig.update_traces(cliponaxis=False)

    st.plotly_chart(fig, use_container_width=True)
    st.markdown(
        f"<div style='font-family:Candara, Arial, sans-serif; color:#667085; font-size:13px; margin-top:-8px; margin-bottom:10px;'>"
        f"{html_escape(cue_t('Barres bleues : Tout à fait d\'accord + Plutôt d\'accord par institution. Les institutions avec moins de 30 réponses valides sont exclues. Ligne orange : taux d\'accord global pour la question sélectionnée.', 'Blue bars: Strongly agree + Rather agree by institution. Institutions with fewer than 30 valid answers are excluded. Orange line: overall agreement rate for the selected question.'))}"
        "</div>",
        unsafe_allow_html=True,
    )
    if 'excluded_low_n' in locals() and not excluded_low_n.empty:
        excluded_labels = ', '.join(excluded_low_n['Institution'].dropna().astype(str).tolist())
        st.markdown(
            f"<div style='font-family:Candara, Arial, sans-serif; color:{USJ_RED}; font-size:13px; font-weight:700; margin-top:-4px; margin-bottom:10px;'>"
            f"{html_escape(cue_t('Institutions exclues car elles ont moins de 30 réponses valides : ', 'Institutions excluded because they have fewer than 30 valid answers: '))}{html_escape(excluded_labels)}"
            "</div>",
            unsafe_allow_html=True,
        )


def _cue_count_bar(data, label_col, value_col, title, top_n=20, height=None):
    plot_data = data.copy()
    plot_data[value_col] = pd.to_numeric(plot_data[value_col], errors="coerce")
    plot_data = plot_data.dropna(subset=[label_col, value_col]).sort_values(value_col, ascending=False).head(top_n)
    if plot_data.empty:
        st.info(cue_t("Aucune donnée disponible pour ce graphique.", "No data available for this chart."))
        return
    plot_data = plot_data.sort_values(value_col, ascending=True)
    plot_data["Label"] = plot_data[value_col].map(lambda v: fb_format_number(v))
    fig = px.bar(
        plot_data,
        x=value_col,
        y=label_col,
        orientation="h",
        text="Label",
        color_discrete_sequence=[USJ_BLUE],
        title=title,
    )
    fig.update_yaxes(categoryorder="array", categoryarray=plot_data[label_col].tolist(), automargin=True)
    fig.update_traces(texttemplate="%{text}", textposition="outside", cliponaxis=False)
    fb_add_value_padding(fig, plot_data, value_col, orientation="h", extra_ratio=0.20)
    fig.update_layout(
        height=height or max(430, 32 * len(plot_data) + 150),
        margin=dict(l=330, r=120, t=95, b=80),
        showlegend=False,
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(fig, use_container_width=True)


def _cue_prepare_ue_table_view(ue_df, institution="Tous", target="Tous", search=""):
    """Return the UE table with each institutional total row placed before its UE rows.

    The Excel sheet already contains institutional total rows. This helper keeps
    those totals visible and highlighted instead of displaying only the UE lines.
    Filters are applied to the UE rows, then the corresponding institutional total
    row is reinserted above the visible UE rows for that institution.
    """
    if ue_df is None or ue_df.empty:
        return pd.DataFrame()

    data = ue_df.copy().reset_index(drop=True)
    data["__original_order__"] = np.arange(len(data))
    data["Institution courte"] = data["Institution courte"].map(_cue_clean_text)
    data["__is_total__"] = data["Type de ligne"].astype(str).eq("Total institution")

    totals = data[data["__is_total__"]].copy()
    courses = data[~data["__is_total__"]].copy()

    if institution != "Tous":
        courses = courses[courses["Institution courte"].astype(str) == institution].copy()
        totals = totals[totals["Institution courte"].astype(str) == institution].copy()

    if target != "Tous" and "Target atteint" in courses.columns:
        courses = courses[courses["Target atteint"].astype(str) == target].copy()

    if search:
        search_mask = (
            courses["Matière"].astype(str).str.contains(search, case=False, na=False)
            | courses["Code matière"].astype(str).str.contains(search, case=False, na=False)
            | courses["Institution courte"].astype(str).str.contains(search, case=False, na=False)
        )
        courses = courses[search_mask].copy()

    if courses.empty:
        return pd.DataFrame()

    visible_institutions = courses["Institution courte"].dropna().astype(str).unique().tolist()
    totals = totals[totals["Institution courte"].astype(str).isin(visible_institutions)].copy()

    group_order = (
        data.drop_duplicates("Institution courte")[["Institution courte", "__original_order__"]]
        .set_index("Institution courte")["__original_order__"]
        .to_dict()
    )
    totals["__row_rank__"] = 0
    courses["__row_rank__"] = 1
    display = pd.concat([totals, courses], ignore_index=True)
    display["__group_order__"] = display["Institution courte"].map(group_order).fillna(display["__original_order__"])
    display = display.sort_values(["__group_order__", "__row_rank__", "__original_order__"]).copy()

    display["Institution"] = np.where(display["__is_total__"], display["Institution"], display["Institution courte"])
    for col in ["Code matière", "Matière", "Target atteint"]:
        if col in display.columns:
            display.loc[display["__is_total__"], col] = ""

    columns = [
        "Institution",
        "Code matière",
        "Matière",
        "Total réponses reçues",
        "Total réponses possibles UE évaluées",
        "Taux de réponses UE évaluées",
        "Taux d'accord",
        "Taux de désaccord",
        "Target atteint",
        "__is_total__",
    ]
    return display[[col for col in columns if col in display.columns]].copy()


def _cue_render_ue_kpis(table_df):
    """Display compact cards for the currently filtered UE table."""
    if table_df is None or table_df.empty or "__is_total__" not in table_df.columns:
        return
    course_rows = table_df[~table_df["__is_total__"]].copy()
    total_rows = table_df[table_df["__is_total__"]].copy()
    if course_rows.empty:
        return

    responses = pd.to_numeric(course_rows.get("Total réponses reçues", pd.Series(dtype=float)), errors="coerce").sum()
    possible = pd.to_numeric(course_rows.get("Total réponses possibles UE évaluées", pd.Series(dtype=float)), errors="coerce").sum()
    response_rate = responses / possible if possible else np.nan
    target_series = course_rows.get("Target atteint", pd.Series(dtype=str)).astype(str).str.strip().str.lower()
    target_count = int(target_series.isin(["yes", "oui", "y"]).sum()) if len(target_series) else 0
    target_rate = target_count / len(course_rows) if len(course_rows) else np.nan

    cards = [
        (cue_t("Institutions affichées", "Displayed institutions"), fb_format_number(len(total_rows))),
        (cue_t("UE affichées", "Displayed course units"), fb_format_number(len(course_rows))),
        (cue_t("Réponses reçues", "Responses received"), fb_format_number(responses)),
        (cue_t("Taux de réponse", "Response rate"), _cue_format_pct(response_rate, digits=2)),
        (cue_t("UE ayant atteint le seuil d’accord (75%)", "CUs reaching the agreement threshold (75%)"), f"{target_count} ({_cue_format_pct(target_rate, digits=2)})"),
    ]
    cols = st.columns(len(cards))
    for col, (label, value) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div style="background:linear-gradient(135deg,#FFFFFF 0%,#F7F9FC 100%); border:1px solid #DDE5F0; border-radius:18px; padding:15px 16px; box-shadow:0 8px 20px rgba(0,27,117,0.07); min-height:92px; font-family:Candara, Arial, sans-serif;">
                    <div style="color:#667085; font-size:13px; font-weight:800; margin-bottom:8px;">{html_escape(label)}</div>
                    <div style="color:{USJ_BLUE}; font-size:24px; font-weight:900; line-height:1.05;">{html_escape(value)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    explanation = _cue_ue_threshold_kpi_explanation(target_count, len(course_rows), target_rate)
    st.markdown(
        f"""
        <div style="margin-top:10px; margin-bottom:8px; background:#FFF9E8; border:1px solid #E8D9A8; border-left:5px solid {USJ_GOLD}; border-radius:14px; padding:12px 16px; font-family:Candara, Arial, sans-serif; color:{USJ_TEXT}; font-size:14px; line-height:1.45;">
            <b style="color:{USJ_BLUE};">{html_escape(cue_t('Lecture de l’indicateur', 'How to read this indicator'))}</b><br>
            {html_escape(explanation)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _cue_render_ue_dynamic_table(table_df, title, note=None, max_height=760):
    """Render the Résultats par UE table with USJ styling and highlighted institutional totals."""
    if table_df is None or table_df.empty:
        st.info(cue_t("Aucune UE ne correspond aux filtres sélectionnés.", "No course unit matches the selected filters."))
        return

    table = table_df.copy()
    is_total = table.pop("__is_total__") if "__is_total__" in table.columns else pd.Series(False, index=table.index)

    # Keep the UE table focused on analytical fields only. Internal metadata
    # columns are used for filtering/grouping but should not be displayed.
    metadata_cols_to_hide = [
        "Type de ligne",
        "Semestre",
        "Row type",
        "Semester",
    ]
    table = table.drop(columns=[col for col in metadata_cols_to_hide if col in table.columns], errors="ignore")

    rename_en = {
        "Institution": "Institution",
        "Code matière": "Course code",
        "Matière": "Course unit",
        "Total réponses reçues": "Responses received",
        "Total réponses possibles UE évaluées": "Possible responses for evaluated CUs",
        "Taux de réponses UE évaluées": "Response rate for evaluated CUs",
        "Taux d'accord": "Agreement rate",
        "Taux de désaccord": "Disagreement rate",
        "Target atteint": _cue_threshold_header(),
    }
    if LANG == "English":
        table = table.rename(columns={col: rename_en.get(col, col) for col in table.columns})
    else:
        rename_fr = {"Target atteint": _cue_threshold_header()}
        table = table.rename(columns={col: rename_fr.get(col, col) for col in table.columns})

    percent_cols_fr = {"Taux de réponses UE évaluées", "Taux d'accord", "Taux de désaccord"}
    percent_cols = {rename_en.get(col, col) for col in percent_cols_fr} if LANG == "English" else percent_cols_fr

    numeric_cols = set(percent_cols).union({
        rename_en.get("Total réponses reçues", "Total réponses reçues") if LANG == "English" else "Total réponses reçues",
        rename_en.get("Total réponses possibles UE évaluées", "Total réponses possibles UE évaluées") if LANG == "English" else "Total réponses possibles UE évaluées",
    })

    def display_cell(value, col):
        if _fb_is_blank(value):
            return ""
        if col in percent_cols:
            return _cue_format_pct(value, digits=2)
        if col in numeric_cols:
            try:
                return fb_format_number(pd.to_numeric(value, errors="coerce"), digits=0)
            except Exception:
                return str(value)
        return str(value)

    header_html = "".join(
        f"<th class='{'num-col' if col in numeric_cols else 'text-col'}'>{html_escape(str(col))}</th>"
        for col in table.columns
    )

    body_rows = []
    target_col = _cue_threshold_header()
    for i, row in table.iterrows():
        row_class = "institution-total-row" if bool(is_total.loc[i]) else "ue-row"
        cells = []
        for col in table.columns:
            cls = "num-cell" if col in numeric_cols else "text-cell"
            if col == target_col and not _fb_is_blank(row[col]):
                raw_status = str(row[col]).strip().lower()
                badge_label = _cue_threshold_status_label(row[col])
                if raw_status in {"yes", "oui", "y", "true", "1"}:
                    value_html = f"<span class='target-badge target-yes'>{html_escape(badge_label)}</span>"
                elif raw_status in {"no", "non", "n", "false", "0"}:
                    value_html = f"<span class='target-badge target-no'>{html_escape(badge_label)}</span>"
                else:
                    value_html = html_escape(badge_label)
            else:
                value = display_cell(row[col], col)
                value_html = html_escape(value)
            cells.append(f"<td class='{cls}'>{value_html}</td>")
        body_rows.append(f"<tr class='{row_class}'>" + "".join(cells) + "</tr>")

    row_count = len(table)
    row_label = f"{row_count} {cue_t('lignes', 'rows')}"
    note_html = f"<div class='cue-ue-note'>{html_escape(note)}</div>" if note else ""
    scroll_height = min(max_height, max(360, 44 * min(row_count, 22) + 80))
    component_height = min(max_height + 170, scroll_height + 155)

    table_html = f"""
    <html>
    <head>
    <style>
        body {{ margin:0; background:white; font-family:Candara, Arial, sans-serif; color:{USJ_TEXT}; }}
        .cue-ue-card {{
            background:#FFFFFF;
            border:1px solid #DDE5F0;
            border-radius:22px;
            overflow:hidden;
            box-shadow:0 10px 26px rgba(0,27,117,0.08);
        }}
        .cue-ue-titlebar {{
            display:flex;
            justify-content:space-between;
            align-items:flex-end;
            gap:12px;
            padding:17px 20px 13px 20px;
            background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFF 62%,#EEF2FF 100%);
            border-bottom:1px solid #E4EAF4;
        }}
        .cue-ue-title {{ color:{USJ_BLUE}; font-size:22px; font-weight:900; line-height:1.15; }}
        .cue-ue-note {{ color:#667085; font-size:13px; margin-top:6px; line-height:1.35; }}
        .cue-ue-pill {{
            background:{USJ_LIGHT_BLUE}; color:{USJ_BLUE}; border:1px solid #D8E2F0;
            border-radius:999px; padding:7px 12px; font-size:13px; font-weight:900; white-space:nowrap;
        }}
        .cue-ue-scroll {{ max-height:{scroll_height}px; overflow-y:auto; overflow-x:hidden; background:white; }}
        table {{ width:100%; min-width:100%; table-layout:fixed; border-collapse:separate; border-spacing:0; font-size:13px; }}
        thead th {{
            position:sticky; top:0; z-index:5; background:{USJ_BLUE}; color:white;
            padding:10px 8px; border-right:1px solid rgba(255,255,255,0.18); border-bottom:1px solid {USJ_BLUE};
            font-weight:900; text-align:center; vertical-align:middle; line-height:1.2; white-space:normal; overflow-wrap:anywhere;
        }}
        tbody td {{
            padding:8px 8px; border-bottom:1px solid #E6ECF3; border-right:1px solid #EEF2F8;
            vertical-align:middle; line-height:1.25; background:white; overflow-wrap:anywhere; word-break:normal;
        }}
        tbody tr.ue-row:nth-child(even) td {{ background:#FBFCFE; }}
        tbody tr.ue-row:hover td {{ background:#F3F6FF; }}
        .institution-total-row td {{
            background:linear-gradient(90deg,#FFF36A 0%,#FFF9AE 100%) !important;
            color:{USJ_BLUE}; font-weight:900; border-top:2px solid {USJ_BLUE}; border-bottom:2px solid #D9CA2E;
        }}
        .institution-total-row td:first-child {{ font-size:14px; }}
        .text-cell {{ text-align:left; }}
        .num-cell {{ text-align:center; font-weight:800; white-space:nowrap; }}
        th:nth-child(1), td:nth-child(1) {{ width:11%; font-weight:900; color:{USJ_BLUE}; }}
        th:nth-child(2), td:nth-child(2) {{ width:9%; }}
        th:nth-child(3), td:nth-child(3) {{ width:31%; }}
        th:nth-child(4), td:nth-child(4) {{ width:8%; }}
        th:nth-child(5), td:nth-child(5) {{ width:10%; }}
        th:nth-child(6), td:nth-child(6) {{ width:10%; }}
        th:nth-child(7), td:nth-child(7) {{ width:8%; }}
        th:nth-child(8), td:nth-child(8) {{ width:8%; }}
        th:nth-child(9), td:nth-child(9) {{ width:5%; }}
        .target-badge {{
            display:inline-block; min-width:44px; padding:4px 8px; border-radius:999px;
            font-weight:900; font-size:12px; line-height:1; text-align:center;
        }}
        .target-yes {{ background:#E9F7EF; color:{USJ_GREEN}; border:1px solid #B8E2C1; }}
        .target-no {{ background:#FCE8EC; color:{USJ_RED}; border:1px solid #F2B5C1; }}
    </style>
    </head>
    <body>
        <div class='cue-ue-card'>
            <div class='cue-ue-titlebar'>
                <div>
                    <div class='cue-ue-title'>{html_escape(title)}</div>
                    {note_html}
                </div>
                <div class='cue-ue-pill'>{html_escape(row_label)}</div>
            </div>
            <div class='cue-ue-scroll'>
                <table>
                    <thead><tr>{header_html}</tr></thead>
                    <tbody>{''.join(body_rows)}</tbody>
                </table>
            </div>
        </div>
    </body>
    </html>
    """
    st_components.html(table_html, height=component_height, scrolling=False)


def _cue_logo_html(width=280):
    for logo_path in ["LogoUAQ.png", "USJ LOGO 150.png", "usj_logo.png"]:
        if os.path.exists(logo_path):
            try:
                with open(logo_path, "rb") as f:
                    encoded_logo = base64.b64encode(f.read()).decode("utf-8")
                return f"<img src='data:image/png;base64,{encoded_logo}' style='max-width:{width}px;width:100%;height:auto;display:block;margin-left:auto;' />"
            except Exception:
                pass
    return ""



def render_course_unit_evaluation_landing_page():
    """Introductory page for Course Unit Evaluation, aligned with the Exit Survey style."""
    logo_html = _cue_logo_html(width=320)

    if LANG == "Français":
        hero_kicker = "ÉVALUATION DES UE 2024-2025"
        hero_title = "Transformer l’évaluation des UE en leviers d’amélioration pédagogique"
        hero_subtitle = (
            "Une lecture institutionnelle claire des évaluations des unités d’enseignement, séparée par semestre, "
            "pour soutenir la qualité pédagogique, le suivi des UE et l’amélioration continue."
        )
        strategic_line = "Les résultats du Semestre 1 et du Semestre 2 restent analysés séparément afin de respecter le rythme réel de l’évaluation."
        stat_1_value, stat_1_label = "2024-2025", "Année académique"
        stat_2_value, stat_2_label = "2", "Semestres analysés séparément"
        stat_3_value, stat_3_label = "4", "Espaces analytiques"
        problem_title = "Pourquoi cette plateforme est stratégique ?"
        problem_text = (
            "L’évaluation des UE produit des informations essentielles sur la clarté des plans d’apprentissage, "
            "l’accompagnement, l’ambiance de classe, les modalités d’évaluation, les supports de cours et les méthodes pédagogiques. "
            "En version tableau de bord, ces informations deviennent plus lisibles, comparables et directement exploitables par les responsables académiques."
        )
        decision_title = "Ce qu’elle permet de décider"
        decision_text = (
            "La plateforme aide à identifier les UE et les institutions qui atteignent le seuil d’accord, à repérer les points nécessitant un suivi, "
            "à analyser les résultats par question et à suivre les taux de réponses. Elle permet ainsi de transformer les évaluations en actions concrètes d’amélioration."
        )
        value_title = "Valeur ajoutée pour l’USJ"
        value_items = [
            ("Pilotage pédagogique", "Mettre en évidence les forces et les priorités d’amélioration des UE à partir d’indicateurs lisibles."),
            ("Lecture par semestre", "Analyser séparément le Semestre 1 et le Semestre 2 sans combiner des campagnes d’évaluation différentes."),
            ("Analyse par question", "Comparer les dimensions pédagogiques évaluées et identifier les questions les plus sensibles."),
            ("Suivi par UE", "Afficher les résultats détaillés par UE, avec les totaux institutionnels et le seuil d’accord de 75%."),
            ("Taux de participation", "Suivre la participation aux évaluations pour mieux interpréter la robustesse des résultats."),
            ("Amélioration continue", "Fournir des résultats utilisables dans les réunions académiques, les comités qualité et les plans d’action."),
        ]
        modules_title = "Ce que l’utilisateur peut explorer"
        modules = [
            ("01", "Synthèse", "Consulter les KPI principaux du semestre : réponses reçues, taux de réponse, taux d’accord global, UE évaluées et institutions participantes."),
            ("02", "Résultats par question", "Visualiser le taux d’accord par question et comparer les institutions, avec exclusion des bases valides inférieures à 30."),
            ("03", "Résultats par UE", "Lire un tableau dynamique des UE, avec les totaux institutionnels et l’atteinte du seuil d’accord de 75%."),
            ("04", "Taux de réponses", "Suivre la participation par institution pour les UE évaluées et pour l’ensemble des UE."),
        ]
        audience_title = "À qui s’adresse cette lecture ?"
        audience_items = ["Vice-rectorats", "Doyens et directeurs", "Responsables d’UE", "Assurance qualité", "Responsables de programme", "Comités pédagogiques"]
        evidence_title = "Une lecture orientée décision"
        evidence_text = (
            "L’objectif n’est pas seulement de présenter des pourcentages. Il s’agit d’identifier les signaux pédagogiques importants, "
            "de contextualiser les résultats selon les bases de réponses valides et d’appuyer les décisions académiques sur des indicateurs transparents."
        )
        enter_label = "Entrer dans l’évaluation des UE"
        back_label = "← Retour au portail"
    else:
        hero_kicker = "COURSE UNIT EVALUATION 2024-2025"
        hero_title = "Turn course-unit evaluation into pedagogical improvement signals"
        hero_subtitle = (
            "A clear institutional reading of course-unit evaluations, separated by semester, "
            "to support teaching quality, course-unit monitoring and continuous improvement."
        )
        strategic_line = "Semester 1 and Semester 2 results remain analyzed separately to respect the real evaluation cycle."
        stat_1_value, stat_1_label = "2024-2025", "Academic year"
        stat_2_value, stat_2_label = "2", "Semesters analyzed separately"
        stat_3_value, stat_3_label = "4", "Analytical areas"
        problem_title = "Why this platform is strategic"
        problem_text = (
            "Course-unit evaluations produce essential information on learning plans, support, classroom climate, assessment methods, "
            "course materials and pedagogical approaches. In dashboard form, this information becomes more readable, comparable and directly usable by academic leaders."
        )
        decision_title = "What it helps decide"
        decision_text = (
            "The platform helps identify course units and institutions that reach the agreement threshold, detect points requiring follow-up, "
            "analyze results by question and monitor response rates. It turns evaluation results into concrete improvement actions."
        )
        value_title = "Added value for USJ"
        value_items = [
            ("Pedagogical steering", "Highlight strengths and improvement priorities in course units using readable indicators."),
            ("Semester-based reading", "Analyze Semester 1 and Semester 2 separately without combining different evaluation campaigns."),
            ("Question-level analysis", "Compare the pedagogical dimensions evaluated and identify the most sensitive questions."),
            ("Course-unit monitoring", "Display detailed results by course unit, with institutional totals and the 75% agreement threshold."),
            ("Participation monitoring", "Track participation in evaluations to better interpret the robustness of results."),
            ("Continuous improvement", "Provide usable results for academic meetings, quality committees and action plans."),
        ]
        modules_title = "What users can explore"
        modules = [
            ("01", "Summary", "Review the semester’s main KPIs: responses received, response rate, overall agreement, evaluated course units and participating institutions."),
            ("02", "Results by question", "Visualize agreement rates by question and compare institutions, excluding valid-response bases below 30."),
            ("03", "Results by course unit", "Read a dynamic course-unit table with institutional totals and the 75% agreement threshold."),
            ("04", "Response rates", "Monitor participation by institution for evaluated course units and for all course units."),
        ]
        audience_title = "Who this reading is for"
        audience_items = ["Vice-rectorates", "Deans and directors", "Course-unit leaders", "Quality assurance", "Program leaders", "Pedagogical committees"]
        evidence_title = "A decision-oriented reading"
        evidence_text = (
            "The objective is not only to display percentages. It is to identify important pedagogical signals, "
            "contextualize results according to valid-response bases and support academic decisions with transparent indicators."
        )
        enter_label = "Enter Course Unit Evaluation"
        back_label = "← Back to portal"

    value_cards_html = "".join(
        f"""
        <div class='cue-intro-value-card'>
            <div class='cue-intro-value-dot'></div>
            <div class='cue-intro-value-title'>{html_escape(title)}</div>
            <div class='cue-intro-value-text'>{html_escape(text)}</div>
        </div>
        """
        for title, text in value_items
    )
    modules_html = "".join(
        f"""
        <div class='cue-intro-module'>
            <div class='cue-intro-module-number'>{html_escape(number)}</div>
            <div>
                <div class='cue-intro-module-title'>{html_escape(title)}</div>
                <div class='cue-intro-module-text'>{html_escape(text)}</div>
            </div>
        </div>
        """
        for number, title, text in modules
    )
    audience_html = "".join(f"<span class='cue-intro-audience-chip'>{html_escape(item)}</span>" for item in audience_items)

    intro_html = f"""
    <style>
    .cue-intro-shell {{font-family:Candara, Arial, sans-serif; color:{USJ_TEXT};}}
    .cue-intro-logo-strip {{display:flex; justify-content:flex-end; margin:0 0 8px 0;}}
    .cue-intro-logo-strip img {{max-width:320px; height:auto;}}
    .cue-intro-hero {{
        position:relative; overflow:hidden;
        background:
            radial-gradient(circle at 91% 8%, rgba(199,34,67,0.45) 0%, transparent 30%),
            linear-gradient(135deg, {USJ_BLUE} 0%, #232B69 48%, #151B4F 100%);
        border-radius:34px; padding:48px 52px; color:white;
        box-shadow:0 22px 52px rgba(35,43,105,0.28); margin-top:8px; margin-bottom:26px;
    }}
    .cue-intro-hero:after {{content:""; position:absolute; right:-160px; top:-160px; width:420px; height:420px; border-radius:999px; border:1px solid rgba(255,255,255,0.13);}}
    .cue-intro-hero-content {{position:relative; z-index:1; max-width:1120px;}}
    .cue-intro-badge {{display:inline-block; background:rgba(255,255,255,0.14); border:1px solid rgba(255,255,255,0.28); color:white; padding:9px 16px; border-radius:999px; font-size:14px; font-weight:900; margin-bottom:18px;}}
    .cue-intro-kicker {{font-size:15px; font-weight:950; letter-spacing:0.11em; text-transform:uppercase; color:#E8D9C7; margin-bottom:10px;}}
    .cue-intro-title {{font-size:50px; line-height:1.10; font-weight:950; margin:0 0 18px 0; color:white; max-width:1060px;}}
    .cue-intro-subtitle {{font-size:20px; line-height:1.65; max-width:1100px; color:rgba(255,255,255,0.94); margin-bottom:12px;}}
    .cue-intro-strategic-line {{font-size:16px; line-height:1.55; color:#F3E7DA; font-weight:850; margin-bottom:26px; max-width:1050px;}}
    .cue-intro-stat-grid {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; max-width:900px;}}
    .cue-intro-stat {{background:rgba(255,255,255,0.13); border:1px solid rgba(255,255,255,0.23); border-radius:20px; padding:16px 18px; backdrop-filter:blur(8px);}}
    .cue-intro-stat-value {{font-size:28px; font-weight:950; color:white; line-height:1.25;}}
    .cue-intro-stat-label {{font-size:13px; color:rgba(255,255,255,0.84); margin-top:6px; font-weight:750;}}
    .cue-intro-section-grid {{display:grid; grid-template-columns:1fr 1fr; gap:20px; margin:22px 0;}}
    .cue-intro-info-panel {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:26px; padding:27px 30px; box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
    .cue-intro-info-panel.gold {{border-left:8px solid {USJ_GOLD};}}
    .cue-intro-info-panel.red {{border-left:8px solid {USJ_RED};}}
    .cue-intro-panel-title {{font-size:25px; font-weight:950; color:{USJ_BLUE}; margin-bottom:12px;}}
    .cue-intro-panel-text {{font-size:16px; line-height:1.78; color:{USJ_TEXT};}}
    .cue-intro-value-grid {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin:22px 0 24px 0;}}
    .cue-intro-value-card {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:22px; padding:22px; min-height:170px; box-shadow:0 8px 22px rgba(35,43,105,0.07);}}
    .cue-intro-value-dot {{width:34px; height:6px; border-radius:999px; background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD}); margin-bottom:16px;}}
    .cue-intro-value-title {{color:{USJ_BLUE}; font-size:20px; font-weight:950; margin-bottom:9px;}}
    .cue-intro-value-text {{color:#5F6B7A; font-size:15px; line-height:1.58;}}
    .cue-intro-module-panel {{background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFE 100%); border:1px solid #DDE5F0; border-left:8px solid {USJ_BLUE}; border-radius:26px; padding:27px 30px; box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
    .cue-intro-module-grid {{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; margin-top:16px;}}
    .cue-intro-module {{display:flex; gap:14px; background:#FFFFFF; border:1px solid #E4EAF4; border-radius:18px; padding:17px 18px;}}
    .cue-intro-module-number {{width:40px; height:40px; border-radius:12px; background:{USJ_BLUE}; color:white; font-weight:950; display:flex; align-items:center; justify-content:center; flex:0 0 40px;}}
    .cue-intro-module-title {{font-size:17px; font-weight:950; color:{USJ_BLUE}; margin-bottom:5px;}}
    .cue-intro-module-text {{font-size:14px; line-height:1.52; color:#5F6B7A;}}
    .cue-intro-audience-box {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:26px; padding:25px 28px; box-shadow:0 10px 28px rgba(35,43,105,0.08); margin:22px 0;}}
    .cue-intro-audience-chips {{display:flex; flex-wrap:wrap; gap:10px; margin-top:14px;}}
    .cue-intro-audience-chip {{display:inline-flex; align-items:center; border:1px solid #DDE5F0; background:#F7F8FC; border-radius:999px; padding:9px 13px; color:{USJ_BLUE}; font-weight:850; font-size:14px;}}
    @media (max-width: 900px) {{
        .cue-intro-section-grid, .cue-intro-value-grid, .cue-intro-module-grid {{grid-template-columns:1fr;}}
        .cue-intro-stat-grid {{grid-template-columns:1fr;}}
        .cue-intro-title {{font-size:36px;}}
    }}
    </style>
    <div class='cue-intro-shell'>
        <div class='cue-intro-logo-strip'>{logo_html}</div>
        <div class='cue-intro-hero'>
            <div class='cue-intro-hero-content'>
                <div class='cue-intro-badge'>{html_escape('Université Saint-Joseph de Beyrouth - Unité Assurance qualité' if LANG == 'Français' else 'Saint Joseph University of Beirut - Quality Assurance Unit')}</div>
                <div class='cue-intro-kicker'>{html_escape(hero_kicker)}</div>
                <div class='cue-intro-title'>{html_escape(hero_title)}</div>
                <div class='cue-intro-subtitle'>{html_escape(hero_subtitle)}</div>
                <div class='cue-intro-strategic-line'>{html_escape(strategic_line)}</div>
                <div class='cue-intro-stat-grid'>
                    <div class='cue-intro-stat'><div class='cue-intro-stat-value'>{html_escape(stat_1_value)}</div><div class='cue-intro-stat-label'>{html_escape(stat_1_label)}</div></div>
                    <div class='cue-intro-stat'><div class='cue-intro-stat-value'>{html_escape(stat_2_value)}</div><div class='cue-intro-stat-label'>{html_escape(stat_2_label)}</div></div>
                    <div class='cue-intro-stat'><div class='cue-intro-stat-value'>{html_escape(stat_3_value)}</div><div class='cue-intro-stat-label'>{html_escape(stat_3_label)}</div></div>
                </div>
            </div>
        </div>
        <div class='cue-intro-section-grid'>
            <div class='cue-intro-info-panel gold'>
                <div class='cue-intro-panel-title'>{html_escape(problem_title)}</div>
                <div class='cue-intro-panel-text'>{html_escape(problem_text)}</div>
            </div>
            <div class='cue-intro-info-panel red'>
                <div class='cue-intro-panel-title'>{html_escape(decision_title)}</div>
                <div class='cue-intro-panel-text'>{html_escape(decision_text)}</div>
            </div>
        </div>
        <div class='cue-intro-info-panel'>
            <div class='cue-intro-panel-title'>{html_escape(evidence_title)}</div>
            <div class='cue-intro-panel-text'>{html_escape(evidence_text)}</div>
        </div>
        <div class='cue-intro-panel-title' style='margin-top:26px;'>{html_escape(value_title)}</div>
        <div class='cue-intro-value-grid'>{value_cards_html}</div>
        <div class='cue-intro-module-panel'>
            <div class='cue-intro-panel-title'>{html_escape(modules_title)}</div>
            <div class='cue-intro-module-grid'>{modules_html}</div>
        </div>
        <div class='cue-intro-audience-box'>
            <div class='cue-intro-panel-title'>{html_escape(audience_title)}</div>
            <div class='cue-intro-audience-chips'>{audience_html}</div>
        </div>
    </div>
    """
    intro_html = re.sub(r"\n[ \t]+<", "\n<", intro_html)
    intro_html = re.sub(r"^[ \t]+<", "<", intro_html)
    st.markdown(intro_html, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    action_cols = st.columns([1.45, 1.25, 3.4])
    with action_cols[0]:
        if st.button(enter_label, use_container_width=True, type="primary", key="enter_cue_dashboard_from_intro"):
            st.session_state["dashboard_started"] = True
            st.rerun()
    with action_cols[1]:
        if st.button(back_label, use_container_width=True, key="back_to_portal_from_cue_intro"):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()

def render_course_unit_evaluation_module():
    """Course Unit Evaluation dashboard. Semester files are loaded and analyzed separately."""
    if "cue_selected_semester" not in st.session_state:
        st.session_state["cue_selected_semester"] = "Semestre 1"

    header_cols = st.columns([4.7, 1.3])
    with header_cols[0]:
        st.markdown(
            f"""
            <div style="font-family:Candara, Arial, sans-serif; color:{USJ_BLUE}; font-size:46px; font-weight:900; line-height:1.05; margin-bottom:8px;">
                {html_escape(cue_t("Évaluation des UE", "Course Unit Evaluation"))}
            </div>
            <div style="font-family:Candara, Arial, sans-serif; color:{USJ_RED}; font-size:15px; font-weight:900; text-transform:uppercase; letter-spacing:0.12em; margin-bottom:16px;">
                {html_escape(cue_t("Analyse par semestre : résultats non combinés", "Semester-based analysis: results are not combined"))}
            </div>
            """,
            unsafe_allow_html=True,
        )
        nav_cols = st.columns([1.1, 1.0, 3.0])
        with nav_cols[0]:
            if st.button(cue_t("← Présentation", "← Introduction"), key="back_to_cue_intro", use_container_width=True):
                st.session_state["dashboard_started"] = False
                st.rerun()
        with nav_cols[1]:
            if st.button(cue_t("← Portail", "← Portal"), key="back_to_portal_from_cue", use_container_width=True):
                st.session_state["selected_portal_app"] = None
                st.session_state["dashboard_started"] = False
                st.rerun()
    with header_cols[1]:
        st.markdown(_cue_logo_html(width=300), unsafe_allow_html=True)

    st.divider()

    semester_display = {
        "Semestre 1": cue_t("Semestre 1", "Semester 1"),
        "Semestre 2": cue_t("Semestre 2", "Semester 2"),
    }
    reverse_semester_display = {v: k for k, v in semester_display.items()}
    selected_display = st.selectbox(
        cue_t("Sélection du semestre", "Semester selection"),
        list(semester_display.values()),
        index=list(semester_display.keys()).index(st.session_state.get("cue_selected_semester", "Semestre 1")),
        key="cue_semester_selector",
    )
    semester_label = reverse_semester_display[selected_display]
    st.session_state["cue_selected_semester"] = semester_label

    file_path, file_mtime, file_size = find_course_unit_evaluation_file(semester_label)
    if file_path is None:
        st.error(cue_t(
            "Fichier Excel de l’évaluation des UE introuvable. Ajoutez les deux fichiers Excel dans le même dossier GitHub que l’application.",
            "Course Unit Evaluation Excel file not found. Add the two Excel files to the same GitHub folder as the application.",
        ))
        st.code("EvalEns_2024-2025_Sem1.xlsx\nEvalEns_2024-2025_Sem2.xlsx")
        st.stop()

    semester_readable = semester_display[semester_label]

    # Technical file metadata chips removed from the visible interface.

    cue_view_options = [
        cue_t("Synthèse", "Summary"),
        cue_t("Résultats par question", "Results by question"),
        cue_t("Résultats par UE", "Results by course unit"),
        cue_t("Taux de réponses", "Response rates"),
    ]
    cue_active_view = st.radio(
        cue_t("Section", "Section"),
        cue_view_options,
        horizontal=True,
        label_visibility="collapsed",
        key="cue_active_view",
    )
    st.markdown("<div style='margin-bottom:14px;'></div>", unsafe_allow_html=True)

    if cue_active_view == cue_view_options[0]:
        with st.spinner(cue_t("Chargement de la synthèse...", "Loading summary...")):
            raw_df = load_course_unit_evaluation_raw(file_path, file_mtime, file_size, semester_label)
            ue_df = load_course_unit_evaluation_ue(file_path, file_mtime, file_size, semester_label)
            response_df = load_course_unit_evaluation_response_rates(file_path, file_mtime, file_size, semester_label)
        response_total, response_rate, agreement_rate, courses_count, institutions_count, not_evaluated = _cue_metric_summary(raw_df, ue_df, response_df)
        section_header(
            cue_t("Synthèse de l’évaluation des UE", "Course Unit Evaluation summary"),
            cue_t("Lecture globale du semestre sélectionné. Les résultats du Semestre 1 et du Semestre 2 restent strictement séparés.",
                  "Overall reading of the selected semester. Semester 1 and Semester 2 results remain strictly separate."),
        )
        kpi_cols = st.columns(5)
        with kpi_cols[0]:
            insight_card(cue_t("Réponses reçues", "Responses received"), fb_format_number(response_total), semester_readable, color=USJ_BLUE)
        with kpi_cols[1]:
            insight_card(cue_t("Taux de réponse", "Response rate"), _cue_format_pct(response_rate), cue_t("UE évaluées", "Evaluated CUs"), color=USJ_GREEN)
        with kpi_cols[2]:
            insight_card(cue_t("Taux d’accord global", "Overall agreement rate"), _cue_format_pct(agreement_rate), cue_t("Réponses valides", "Valid responses"), color=USJ_BLUE_2)
        with kpi_cols[3]:
            insight_card(cue_t("UE évaluées", "Evaluated CUs"), fb_format_number(courses_count), semester_readable, color=USJ_RED)
        with kpi_cols[4]:
            insight_card(cue_t("Institutions", "Institutions"), fb_format_number(institutions_count), cue_t("Participantes", "Participating"), color=USJ_GOLD)

        question_summary = _cue_make_question_summary(raw_df)
        if not question_summary.empty:
            _cue_percent_bar(
                question_summary,
                "Question",
                "Taux d'accord",
                cue_t(f"Taux d’accord par question - {semester_readable}", f"Agreement rate by question - {semester_readable}"),
                orientation="h",
                top_n=None,
                height=620,
            )

        institution_totals = ue_df[ue_df["Type de ligne"].eq("Total institution")].copy()
        if not institution_totals.empty:
            valid_counts = _cue_make_institution_valid_response_counts(raw_df)
            if not valid_counts.empty and "Institution courte" in institution_totals.columns:
                institution_totals = institution_totals.merge(valid_counts, on="Institution courte", how="left")
            _cue_percent_bar(
                institution_totals,
                "Institution courte",
                "Taux d'accord",
                cue_t(f"Taux d’accord moyen par institution - {semester_readable}", f"Average agreement rate by institution - {semester_readable}"),
                orientation="h",
                top_n=25,
                height=760,
                highlight_label_col="Réponses valides institution",
                highlight_label_threshold=30,
            )

        summary_table = pd.DataFrame([
            {"Indicateur": cue_t("Réponses reçues", "Responses received"), "Valeur": fb_format_number(response_total)},
            {"Indicateur": cue_t("Taux de réponse pour les UE évaluées", "Response rate for evaluated CUs"), "Valeur": _cue_format_pct(response_rate, digits=2)},
            {"Indicateur": cue_t("Taux d’accord global", "Overall agreement rate"), "Valeur": _cue_format_pct(agreement_rate, digits=2)},
            {"Indicateur": cue_t("UE évaluées", "Evaluated CUs"), "Valeur": fb_format_number(courses_count)},
            {"Indicateur": cue_t("UE non évaluées", "Non-evaluated CUs"), "Valeur": fb_format_number(not_evaluated)},
            {"Indicateur": cue_t("Institutions participantes", "Participating institutions"), "Valeur": fb_format_number(institutions_count)},
        ])
        _cue_table(summary_table, cue_t("Tableau de synthèse", "Summary table"), max_height=360)

    elif cue_active_view == cue_view_options[1]:
        with st.spinner(cue_t("Chargement des résultats par question...", "Loading question results...")):
            raw_df = load_course_unit_evaluation_raw(file_path, file_mtime, file_size, semester_label)
        section_header(
            cue_t("Résultats par question", "Results by question"),
            cue_t("Analyse des réponses d’accord/désaccord par question, faculté et institution.",
                  "Analysis of agreement/disagreement responses by question, faculty and institution."),
        )
        filtered = raw_df.copy()
        filter_cols = st.columns(3)
        with filter_cols[0]:
            faculty = st.selectbox(cue_t("Faculté", "Faculty"), filter_options(filtered, "Faculté"), key="cue_question_faculty")
        if faculty != "Tous":
            filtered = filtered[filtered["Faculté"].astype(str) == faculty]
        with filter_cols[1]:
            institution = st.selectbox(cue_t("Institution", "Institution"), filter_options(filtered, "Institution"), key="cue_question_institution")
        if institution != "Tous":
            filtered = filtered[filtered["Institution"].astype(str) == institution]
        with filter_cols[2]:
            question = st.selectbox(cue_t("Question", "Question"), filter_options(filtered, "Question"), key="cue_question_question")

        available_questions = [q for q in filter_options(filtered, "Question") if q != "Tous"]
        chart_question = question if question != "Tous" else (available_questions[0] if available_questions else None)

        if chart_question:
            st.markdown(
                f"<h3 style='font-family:Candara, Arial, sans-serif; color:{USJ_BLUE}; margin-top:18px; margin-bottom:6px;'>"
                f"{html_escape(cue_t('Graphique par institution pour la question sélectionnée', 'Institution chart for the selected question'))}"
                "</h3>",
                unsafe_allow_html=True,
            )
            if question == "Tous":
                st.caption(cue_t(
                    "Aucune question spécifique n’est sélectionnée. Le graphique affiche automatiquement la première question disponible. Sélectionnez une question dans le filtre pour afficher une autre figure.",
                    "No specific question is selected. The chart automatically displays the first available question. Select a question in the filter to show another figure.",
                ))
            question_filtered_for_chart = filtered[filtered["Question"].astype(str) == chart_question].copy()
            _cue_question_institution_agreement_chart(question_filtered_for_chart, chart_question, semester_readable)

        if question != "Tous":
            question_filtered = filtered[filtered["Question"].astype(str) == question].copy()
            table_title = cue_t("Détail de la question sélectionnée", "Selected question details")
            _cue_table(
                question_filtered[["Faculté", "Institution", "Question", "Accord Effectif", "Taux d'accord", "Désaccord Effectif", "Taux de désaccord", "Total réponses valides"]],
                table_title,
                max_height=620,
                percent_cols={"Taux d'accord", "Taux de désaccord"},
                column_widths={
                    "Faculté": "11%",
                    "Institution": "20%",
                    "Question": "30%",
                    "Accord Effectif": "8%",
                    "Taux d'accord": "9%",
                    "Désaccord Effectif": "8%",
                    "Taux de désaccord": "9%",
                    "Total réponses valides": "5%",
                },
            )
        else:
            question_summary = _cue_make_question_summary(filtered)
            _cue_percent_bar(question_summary, "Question", "Taux d'accord", cue_t("Taux d’accord par question", "Agreement rate by question"), orientation="h", height=640)
            _cue_table(
                question_summary[["Question", "Accord Effectif", "Taux d'accord", "Désaccord Effectif", "Taux de désaccord", "Total réponses valides"]],
                cue_t("Synthèse par question", "Question summary"),
                max_height=520,
                percent_cols={"Taux d'accord", "Taux de désaccord"},
                column_widths={
                    "Question": "44%",
                    "Accord Effectif": "10%",
                    "Taux d'accord": "11%",
                    "Désaccord Effectif": "10%",
                    "Taux de désaccord": "11%",
                    "Total réponses valides": "14%",
                },
            )

    elif cue_active_view == cue_view_options[2]:
        with st.spinner(cue_t("Chargement des résultats par UE...", "Loading course-unit results...")):
            ue_df = load_course_unit_evaluation_ue(file_path, file_mtime, file_size, semester_label)
        section_header(
            cue_t("Résultats par UE", "Results by course unit"),
            cue_t("Tableau dynamique des UE évaluées. Chaque total institutionnel est affiché avant les UE de l’institution. Le seuil d’accord correspond à Tout à fait d’accord + Plutôt d’accord; il est atteint à partir de 75%.",
                  "Dynamic table of evaluated course units. Each institutional total is displayed before the institution's course units. The agreement threshold corresponds to Strongly agree + Agree; it is reached from 75%."),
        )
        courses_only = ue_df[ue_df["Type de ligne"].eq("UE")].copy()
        filter_cols = st.columns([1.15, 1.0, 1.85])
        with filter_cols[0]:
            institution = st.selectbox(cue_t("Institution", "Institution"), filter_options(courses_only, "Institution courte"), key="cue_ue_institution")
        with filter_cols[1]:
            target_display_to_raw = {cue_t("Tous", "All"): "Tous"}
            target_options = [cue_t("Tous", "All")]
            if "Target atteint" in courses_only.columns:
                for raw_status in sorted(courses_only["Target atteint"].dropna().astype(str).unique().tolist()):
                    display_status = _cue_threshold_status_label(raw_status)
                    if display_status not in target_display_to_raw:
                        target_display_to_raw[display_status] = raw_status
                        target_options.append(display_status)
            selected_target_display = st.selectbox(_cue_threshold_header(), target_options, key="cue_ue_target")
            target = target_display_to_raw.get(selected_target_display, "Tous")
        with filter_cols[2]:
            search = st.text_input(cue_t("Recherche UE ou code matière", "Search course unit or course code"), key="cue_ue_search")

        ue_table = _cue_prepare_ue_table_view(ue_df, institution=institution, target=target, search=search)
        _cue_render_ue_kpis(ue_table)
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        _cue_render_ue_dynamic_table(
            ue_table,
            cue_t("Tableau dynamique des résultats par UE", "Dynamic course-unit results table"),
            note=cue_t(
                "Les lignes jaunes représentent les totaux institutionnels. Les pourcentages sont affichés avec deux décimales. " + _cue_threshold_explanation(),
                "Yellow rows represent institutional totals. Percentages are displayed with two decimals. " + _cue_threshold_explanation(),
            ),
            max_height=760,
        )

    elif cue_active_view == cue_view_options[3]:
        with st.spinner(cue_t("Chargement des taux de réponses...", "Loading response rates...")):
            response_df = load_course_unit_evaluation_response_rates(file_path, file_mtime, file_size, semester_label)
        section_header(
            cue_t("Taux de réponses par institution", "Response rates by institution"),
            cue_t("Suivi de la participation aux évaluations des UE par institution.", "Monitoring participation in course-unit evaluations by institution."),
        )
        filtered = response_df.copy()
        institution = st.selectbox(cue_t("Institution", "Institution"), filter_options(filtered, "Institution"), key="cue_response_institution")
        if institution != "Tous":
            filtered = filtered[filtered["Institution"].astype(str) == institution]

        chart_filtered = filtered.copy()
        if institution == "Tous" and "Type de ligne" in chart_filtered.columns:
            chart_filtered = chart_filtered[chart_filtered["Type de ligne"].eq("Institution")].copy()

        col_eval = "Taux de réponses pour les UE évaluées"
        col_all = "Taux de réponses pour toutes les UE"
        if col_eval in chart_filtered.columns:
            _cue_percent_bar(
                chart_filtered,
                "Institution",
                col_eval,
                cue_t(f"Taux de réponses pour les UE évaluées - {semester_readable}", f"Response rate for evaluated CUs - {semester_readable}"),
                orientation="h",
                top_n=40,
            )
        if col_all in chart_filtered.columns:
            _cue_percent_bar(
                chart_filtered,
                "Institution",
                col_all,
                cue_t(f"Taux de réponses pour toutes les UE - {semester_readable}", f"Response rate for all CUs - {semester_readable}"),
                orientation="h",
                top_n=40,
                highlight_label_col=col_all,
                highlight_label_threshold=0.20,
                highlight_note_text=cue_t(
                    "Labels en rouge : taux de réponses pour toutes les UE inférieur à 20%.",
                    "Red labels: response rate for all CUs below 20%.",
                ),
            )

        _cue_table(
            filtered,
            cue_t("Tableau des taux de réponses par institution", "Institution response-rate table"),
            max_height=650,
            percent_cols={"Taux de réponses pour les UE évaluées", "Taux de réponses pour toutes les UE"},
        )

    st.markdown(
        f"""
        <div style='margin-top:26px;color:#667085;font-family:Candara, Arial, sans-serif;font-size:13px;text-align:right;'>
            {html_escape(cue_t('Université Saint-Joseph de Beyrouth - Évaluation des UE 2024-2025', 'Saint Joseph University of Beirut - Course Unit Evaluation 2024-2025'))}
        </div>
        """,
        unsafe_allow_html=True,
    )


SURVEY_PORTAL_ITEMS = [
    {
        "id": "new_students",
        "english": "New Students",
        "french": "Nouveaux étudiants",
        "description_en": "Admissions, onboarding and early student-experience analytics.",
        "description_fr": "Analyses de l’admission, de l’intégration et de l’expérience initiale des étudiants.",
        "icon": "🎓",
        "active": False,
    },
    {
        "id": "alumni",
        "english": "Alumni",
        "french": "Anciens",
        "description_en": "Graduate outcomes, alumni engagement and institutional community indicators.",
        "description_fr": "Résultats des diplômés, engagement des anciens et indicateurs de communauté institutionnelle.",
        "icon": "🤝",
        "active": False,
    },
    {
        "id": "exit_students",
        "english": "Exit Students",
        "french": "Étudiants sortants",
        "description_en": "Active historical dashboard for graduating students and end-of-program experience.",
        "description_fr": "Tableau de bord historique actif sur l’expérience des étudiants sortants et diplômés.",
        "icon": "📊",
        "active": True,
    },
    {
        "id": "graduates_one_year",
        "english": "One-Year Graduates",
        "french": "Diplômés un an",
        "description_en": "Graduate outcomes and professional pathways 12 to 15 months after graduation.",
        "description_fr": "Devenir des diplômés et parcours professionnels 12 à 15 mois après l’obtention du diplôme.",
        "icon": "🎓",
        "active": True,
    },
    {
        "id": "employers",
        "english": "Employers",
        "french": "Employeurs",
        "description_en": "Employer feedback, employability signals and labor-market alignment.",
        "description_fr": "Retours des employeurs, signaux d’employabilité et adéquation avec le marché du travail.",
        "icon": "🏢",
        "active": False,
    },
    {
        "id": "teaching_staff",
        "english": "Teaching Staff",
        "french": "Enseignants",
        "description_en": "Teaching staff survey analytics and academic environment indicators.",
        "description_fr": "Analyses des enquêtes enseignants et indicateurs de l’environnement académique.",
        "icon": "👩‍🏫",
        "active": False,
    },
    {
        "id": "psg",
        "english": "PSG",
        "french": "PSG",
        "description_en": "PSG indicators and institutional monitoring dashboard.",
        "description_fr": "Indicateurs PSG et tableau de bord de suivi institutionnel.",
        "icon": "📌",
        "active": False,
    },
    {
        "id": "factbook",
        "english": "Factbook",
        "french": "Factbook",
        "description_en": "Institutional facts, official indicators and annual reference data.",
        "description_fr": "Données institutionnelles, indicateurs officiels et données annuelles de référence.",
        "icon": "📘",
        "active": True,
    },
    {
        "id": "qs_ranking",
        "english": "QS Ranking",
        "french": "QS Ranking",
        "description_en": "QS ranking indicators, benchmarking and ranking-readiness monitoring.",
        "description_fr": "QS ranking indicators, benchmarking and ranking-readiness monitoring.",
        "icon": "🏅",
        "active": True,
    },
    {
        "id": "course_unit_evaluation",
        "english": "Course Unit Evaluation",
        "french": "Évaluation des UE",
        "description_en": "Course-unit evaluation analytics, teaching quality and continuous improvement signals.",
        "description_fr": "Analyses des évaluations des UE, qualité de l’enseignement et signaux d’amélioration continue.",
        "icon": "📝",
        "active": True,
    },
    {
        "id": "strategic_plan_2027",
        "english": "Strategic Plan 2027",
        "french": "Plan Stratégique 2027",
        "description_en": "Strategic-plan indicators, objectives, sources and yearly monitoring values.",
        "description_fr": "Indicateurs du plan stratégique, objectifs, sources et suivi annuel.",
        "icon": "🎯",
        "active": True,
    },
]


def render_survey_portal():
    """Render a separate, executive-level institutional portal.

    This page is independent from the Exit Survey introduction and from the
    analytical dashboard pages. It presents the institutional analytics suite
    as a polished entry point for senior university leadership.
    """
    if LANG == "Français":
        portal_kicker = "PLATEFORME DÉCISIONNELLE CCAD"
        portal_title = "Un portail unique pour transformer les données institutionnelles en décisions"
        portal_subtitle = (
            "Une page d’accueil conçue pour la gouvernance universitaire : Recteur, Vice-recteurs, "
            "Doyens, Directeurs et responsables institutionnels. Chaque espace analytique rassemble les "
            "résultats essentiels pour comprendre, comparer, prioriser et agir."
        )
        portal_statement = "Des enquêtes mieux exploitées. Des indicateurs plus lisibles. Des décisions plus rapides."
        ccad_label = "Préparé par le CCAD"
        ccad_title = "De la donnée institutionnelle à l’intelligence stratégique"
        ccad_text = (
            "Ce portail est préparé par le CCAD. Son rôle dépasse la production de tableaux, de graphiques ou de rapports : "
            "il transforme les données institutionnelles en intelligence stratégique au service de la gouvernance, de l’assurance qualité, "
            "de la planification académique, de l’efficacité institutionnelle, de l’accréditation, des classements, de l’engagement des parties prenantes "
            "et de l’amélioration continue. Il crée un pont entre les informations dispersées et des décisions fiables, cohérentes et actionnables."
        )
        ccad_tags = ["Gouvernance", "Assurance qualité", "Planification académique", "Accréditation", "Classements", "Amélioration continue"]
        modules_label = "Espaces analytiques institutionnels"
        modules_microcopy = "Sélectionnez un espace pour accéder aux analyses. Les prochains modules seront connectés progressivement dans la même expérience institutionnelle."
        button_open = "Ouvrir"
        button_disabled = "Consulter"
        name_key = "french"
        secondary_key = "english"
        value_cards = [
            ("Vision stratégique", "Centraliser les signaux clés pour piloter l’expérience étudiante, académique et institutionnelle."),
            ("Lecture exécutive", "Passer des réponses brutes à une lecture claire, comparable et directement exploitable par les décideurs."),
            ("Amélioration continue", "Identifier les forces, les priorités et les tendances qui orientent les plans d’action."),
        ]
        leadership_line = "Pensé pour le Rectorat, les Vice-rectorats, les Doyens, les Directions et les instances qualité."
    else:
        portal_kicker = "UAQ DECISION-SUPPORT PLATFORM"
        portal_title = "One institutional gateway to turn evidence into strategic decisions"
        portal_subtitle = (
            "A leadership-oriented home page for the Rector, Vice-Rectors, Deans, Directors and institutional "
            "decision-makers. Each analytics space brings together the essential evidence needed to understand, "
            "compare, prioritize and act."
        )
        portal_statement = "Better survey intelligence. Clearer indicators. Faster institutional decisions."
        ccad_label = "Prepared by CCAD"
        ccad_title = "From institutional data to strategic intelligence"
        ccad_text = (
            "This portal is prepared by CCAD. Its role extends beyond producing tables, figures or reports: "
            "it transforms institutional data into strategic intelligence that supports governance, quality assurance, academic planning, "
            "institutional effectiveness, accreditation, rankings, stakeholder engagement and continuous improvement. It bridges dispersed institutional "
            "information and coherent, reliable, actionable evidence for university decision-makers."
        )
        ccad_tags = ["Governance", "Quality assurance", "Academic planning", "Accreditation", "Rankings", "Continuous improvement"]
        modules_label = "Institutional analytics spaces"
        modules_microcopy = "Select a space to access its analyses. Upcoming modules will be connected progressively within the same institutional experience."
        button_open = "Open"
        button_disabled = "View"
        name_key = "english"
        secondary_key = "french"
        value_cards = [
            ("Strategic vision", "Centralize key signals to steer the student, academic and institutional experience."),
            ("Executive reading", "Move from raw responses to clear, comparable and decision-ready evidence."),
            ("Continuous improvement", "Identify strengths, priorities and trends that guide institutional action plans."),
        ]
        leadership_line = "Designed for the Rectorate, Vice-Rectorates, Deans, Directors and quality assurance bodies."

    def build_portal_logo_html(logo_path):
        """Return an embedded institutional logo, centered without any side text."""
        try:
            from io import BytesIO
            from PIL import Image

            image = Image.open(logo_path).convert("RGBA")
            white_background = Image.new("RGBA", image.size, (255, 255, 255, 255))
            image_rgb = Image.alpha_composite(white_background, image).convert("RGB")

            # Keep the logo visually clear by trimming only excessive white canvas.
            arr = np.asarray(image_rgb)
            non_white_mask = np.any(arr < 248, axis=2)
            if non_white_mask.any():
                ys, xs = np.where(non_white_mask)
                pad = 14
                box = (
                    max(int(xs.min()) - pad, 0),
                    max(int(ys.min()) - pad, 0),
                    min(int(xs.max()) + pad + 1, image_rgb.size[0]),
                    min(int(ys.max()) + pad + 1, image_rgb.size[1]),
                )
                image_rgb = image_rgb.crop(box)

            buffer = BytesIO()
            image_rgb.save(buffer, format="PNG", optimize=True)
            encoded_logo = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return f"<img src='data:image/png;base64,{encoded_logo}' class='portal-v4-logo' alt='USJ UAQ logo' />"
        except Exception:
            try:
                ext = os.path.splitext(logo_path)[1].lower().replace(".", "") or "png"
                mime = "jpeg" if ext in {"jpg", "jpeg"} else "png"
                with open(logo_path, "rb") as f:
                    encoded_logo = base64.b64encode(f.read()).decode("utf-8")
                return f"<img src='data:image/{mime};base64,{encoded_logo}' class='portal-v4-logo' alt='USJ UAQ logo' />"
            except Exception:
                return ""

    logo_candidates = ["LogoUAQ.png", "USJ LOGO 150.png", "usj_logo.png"]
    logo_html = ""
    for logo_path in logo_candidates:
        if os.path.exists(logo_path):
            logo_html = build_portal_logo_html(logo_path)
            if logo_html:
                break

    if not logo_html:
        logo_html = "<div class='portal-v4-logo-fallback'>USJ · UAQ</div>"

    value_cards_html = "".join(
        f"""
        <div class='portal-v4-value-card'>
            <div class='portal-v4-value-line'></div>
            <div class='portal-v4-value-title'>{html_escape(title)}</div>
            <div class='portal-v4-value-text'>{html_escape(text)}</div>
        </div>
        """
        for title, text in value_cards
    )

    ccad_tags_html = "".join(
        f"<span class='portal-v4-ccad-tag'>{html_escape(tag)}</span>"
        for tag in ccad_tags
    )

    st.markdown(
        f"""
        <style>
        .block-container {{
            padding-top: 0.8rem !important;
            padding-bottom: 2.2rem !important;
        }}
        .portal-v4-shell {{
            font-family: Candara, Arial, sans-serif;
            padding: 2px 0 28px 0;
        }}
        .portal-v4-logo-zone {{
            display:flex;
            justify-content:center;
            align-items:center;
            margin: 4px 0 22px 0;
        }}
        .portal-v4-logo-frame {{
            display:flex;
            justify-content:center;
            align-items:center;
            background:#FFFFFF;
            border:1px solid #E1E7F2;
            border-radius:30px;
            padding:20px 36px;
            min-height:122px;
            min-width:min(520px, 92vw);
            box-shadow:0 16px 42px rgba(35,43,105,0.10);
        }}
        .portal-v4-logo {{
            display:block;
            width:auto;
            max-width:min(430px, 80vw);
            max-height:105px;
            object-fit:contain;
        }}
        .portal-v4-logo-fallback {{
            color:{USJ_BLUE};
            font-weight:950;
            font-size:38px;
            letter-spacing:0.08em;
        }}
        .portal-v4-hero {{
            position:relative;
            overflow:hidden;
            border-radius:36px;
            padding:50px 58px 46px 58px;
            margin:8px 0 24px 0;
            color:white;
            background:
                radial-gradient(circle at 88% 6%, rgba(199,34,67,0.45), transparent 26%),
                radial-gradient(circle at 74% 82%, rgba(169,151,134,0.28), transparent 30%),
                linear-gradient(135deg, {USJ_BLUE} 0%, #262F74 44%, #12194D 100%);
            box-shadow:0 24px 60px rgba(35,43,105,0.30);
        }}
        .portal-v4-hero:before {{
            content:"";
            position:absolute;
            inset:0;
            background:linear-gradient(110deg, rgba(255,255,255,0.10), transparent 44%);
            pointer-events:none;
        }}
        .portal-v4-hero:after {{
            content:"";
            position:absolute;
            width:420px;
            height:420px;
            right:-118px;
            top:-136px;
            border-radius:999px;
            border:1px solid rgba(255,255,255,0.16);
            pointer-events:none;
        }}
        .portal-v4-kicker {{
            position:relative;
            z-index:1;
            display:inline-flex;
            align-items:center;
            gap:10px;
            border:1px solid rgba(255,255,255,0.26);
            background:rgba(255,255,255,0.12);
            color:#F2E6D9;
            border-radius:999px;
            padding:9px 16px;
            font-size:13px;
            font-weight:950;
            letter-spacing:0.10em;
            text-transform:uppercase;
            margin-bottom:22px;
        }}
        .portal-v4-title {{
            position:relative;
            z-index:1;
            color:white;
            max-width:1120px;
            font-size:50px;
            line-height:1.06;
            font-weight:950;
            letter-spacing:-0.045em;
            margin-bottom:18px;
        }}
        .portal-v4-subtitle {{
            position:relative;
            z-index:1;
            color:rgba(255,255,255,0.92);
            max-width:1180px;
            font-size:20px;
            line-height:1.58;
            font-weight:600;
            margin-bottom:22px;
        }}
        .portal-v4-statement {{
            position:relative;
            z-index:1;
            color:white;
            max-width:1080px;
            font-size:20px;
            line-height:1.45;
            font-weight:950;
            margin:4px 0 26px 0;
        }}
        .portal-v4-value-grid {{
            position:relative;
            z-index:1;
            display:grid;
            grid-template-columns:repeat(3, minmax(0, 1fr));
            gap:14px;
            max-width:1120px;
        }}
        .portal-v4-value-card {{
            background:rgba(255,255,255,0.13);
            border:1px solid rgba(255,255,255,0.23);
            border-radius:22px;
            padding:18px 20px 19px 20px;
            backdrop-filter:blur(10px);
        }}
        .portal-v4-value-line {{
            width:46px;
            height:5px;
            border-radius:999px;
            background:linear-gradient(90deg,#FFFFFF,{USJ_GOLD},{USJ_RED});
            margin-bottom:13px;
        }}
        .portal-v4-value-title {{
            color:white;
            font-size:18px;
            font-weight:950;
            margin-bottom:8px;
        }}
        .portal-v4-value-text {{
            color:rgba(255,255,255,0.82);
            font-size:14px;
            line-height:1.50;
            font-weight:650;
        }}
        .portal-v4-ccad-panel {{
            position:relative;
            overflow:hidden;
            background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFE 52%,#EEF2FF 100%);
            border:1px solid #DDE5F0;
            border-radius:30px;
            padding:30px 34px 28px 34px;
            margin:0 0 22px 0;
            box-shadow:0 18px 46px rgba(35,43,105,0.11);
        }}
        .portal-v4-ccad-panel:before {{
            content:"";
            position:absolute;
            left:0;
            top:0;
            bottom:0;
            width:8px;
            background:linear-gradient(180deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD});
        }}
        .portal-v4-ccad-panel:after {{
            content:"";
            position:absolute;
            right:-80px;
            top:-90px;
            width:250px;
            height:250px;
            border-radius:999px;
            background:rgba(35,43,105,0.055);
        }}
        .portal-v4-ccad-content {{
            position:relative;
            z-index:1;
            max-width:1280px;
        }}
        .portal-v4-ccad-label {{
            display:inline-flex;
            align-items:center;
            border:1px solid #D6DEEC;
            background:#FFFFFF;
            border-radius:999px;
            padding:8px 14px;
            color:{USJ_RED};
            font-size:12px;
            line-height:1;
            font-weight:950;
            letter-spacing:0.12em;
            text-transform:uppercase;
            margin-bottom:14px;
            box-shadow:0 8px 18px rgba(35,43,105,0.06);
        }}
        .portal-v4-ccad-title {{
            color:{USJ_BLUE};
            font-size:31px;
            line-height:1.15;
            font-weight:950;
            letter-spacing:-0.030em;
            margin-bottom:12px;
        }}
        .portal-v4-ccad-text {{
            color:#344054;
            font-size:17px;
            line-height:1.70;
            font-weight:650;
            max-width:1180px;
        }}
        .portal-v4-ccad-tags {{
            display:flex;
            flex-wrap:wrap;
            gap:10px;
            margin-top:18px;
        }}
        .portal-v4-ccad-tag {{
            display:inline-flex;
            align-items:center;
            background:#FFFFFF;
            border:1px solid #DDE5F0;
            color:{USJ_BLUE};
            border-radius:999px;
            padding:9px 13px;
            font-size:13px;
            font-weight:900;
            box-shadow:0 6px 16px rgba(35,43,105,0.055);
        }}
        .portal-v4-leadership {{
            background:linear-gradient(135deg,#FFFFFF 0%,#F7F9FD 100%);
            border:1px solid #DDE5F0;
            border-left:7px solid {USJ_RED};
            border-radius:24px;
            padding:18px 24px;
            color:{USJ_BLUE};
            font-size:18px;
            line-height:1.45;
            font-weight:900;
            box-shadow:0 12px 32px rgba(35,43,105,0.08);
            margin:18px 0 24px 0;
        }}
        .portal-v4-section-head {{
            display:flex;
            align-items:flex-end;
            justify-content:space-between;
            gap:20px;
            margin:22px 0 14px 0;
        }}
        .portal-v4-section-title {{
            color:{USJ_BLUE};
            font-size:28px;
            line-height:1.15;
            font-weight:950;
            letter-spacing:-0.025em;
        }}
        .portal-v4-section-text {{
            max-width:780px;
            color:#667085;
            font-size:15px;
            line-height:1.50;
            font-weight:650;
            text-align:right;
        }}
        .portal-v4-card {{
            min-height:156px;
            background:#FFFFFF;
            border:1px solid #DDE5F0;
            border-radius:28px;
            padding:24px 24px 20px 24px;
            margin:9px 0 10px 0;
            box-shadow:0 14px 34px rgba(35,43,105,0.08);
            transition:all 0.20s ease;
            position:relative;
            overflow:hidden;
        }}
        .portal-v4-card:before {{
            content:"";
            position:absolute;
            top:0;
            left:0;
            right:0;
            height:7px;
            background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD});
        }}
        .portal-v4-card:after {{
            content:"";
            position:absolute;
            right:-48px;
            bottom:-58px;
            width:150px;
            height:150px;
            border-radius:999px;
            background:rgba(35,43,105,0.045);
        }}
        .portal-v4-card:hover {{
            transform:translateY(-4px);
            border-color:#C6D2E6;
            box-shadow:0 20px 46px rgba(35,43,105,0.13);
        }}
        .portal-v4-card.enabled {{
            border-color:#BAC8E2;
            box-shadow:0 20px 48px rgba(35,43,105,0.15);
        }}
        .portal-v4-card-number {{
            position:relative;
            z-index:1;
            width:46px;
            height:46px;
            border-radius:16px;
            display:flex;
            align-items:center;
            justify-content:center;
            background:#F4F6FB;
            border:1px solid #E1E7F2;
            color:{USJ_BLUE};
            font-size:15px;
            font-weight:950;
            margin-bottom:24px;
        }}
        .portal-v4-card-name {{
            position:relative;
            z-index:1;
            color:{USJ_BLUE};
            font-size:27px;
            line-height:1.10;
            font-weight:950;
            letter-spacing:-0.025em;
            margin-bottom:8px;
        }}
        .portal-v4-card-secondary {{
            position:relative;
            z-index:1;
            color:{USJ_RED};
            font-size:12px;
            line-height:1.35;
            font-weight:950;
            text-transform:uppercase;
            letter-spacing:0.11em;
        }}
        div[data-testid="stButton"] > button {{
            min-height:48px !important;
            border-radius:16px !important;
            font-family:Candara, Arial, sans-serif !important;
            font-weight:900 !important;
            box-shadow:0 8px 20px rgba(35,43,105,0.08) !important;
        }}
        @media (max-width: 900px) {{
            .portal-v4-logo-frame {{min-width:0;width:100%;padding:18px 22px;}}
            .portal-v4-logo {{max-width:86vw;max-height:88px;}}
            .portal-v4-hero {{padding:36px 28px;}}
            .portal-v4-title {{font-size:35px;}}
            .portal-v4-subtitle, .portal-v4-statement {{font-size:17px;}}
            .portal-v4-value-grid {{grid-template-columns:1fr;}}
            .portal-v4-section-head {{align-items:flex-start;flex-direction:column;}}
            .portal-v4-section-text {{text-align:left;}}
        }}
        </style>
        <div class="portal-v4-shell">
            <div class="portal-v4-logo-zone">
                <div class="portal-v4-logo-frame">{logo_html}</div>
            </div>
            <div class="portal-v4-hero">
                <div class="portal-v4-kicker">{html_escape(portal_kicker)}</div>
                <div class="portal-v4-title">{html_escape(portal_title)}</div>
                <div class="portal-v4-subtitle">{html_escape(portal_subtitle)}</div>
                <div class="portal-v4-statement">{html_escape(portal_statement)}</div>
                <div class="portal-v4-value-grid">{value_cards_html}</div>
            </div>
            <div class="portal-v4-ccad-panel">
                <div class="portal-v4-ccad-content">
                    <div class="portal-v4-ccad-label">{html_escape(ccad_label)}</div>
                    <div class="portal-v4-ccad-title">{html_escape(ccad_title)}</div>
                    <div class="portal-v4-ccad-text">{html_escape(ccad_text)}</div>
                    <div class="portal-v4-ccad-tags">{ccad_tags_html}</div>
                </div>
            </div>
            <div class="portal-v4-leadership">{html_escape(leadership_line)}</div>
            <div class="portal-v4-section-head">
                <div class="portal-v4-section-title">{html_escape(modules_label)}</div>
                <div class="portal-v4-section-text">{html_escape(modules_microcopy)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    cards_per_row = 3
    for start in range(0, len(SURVEY_PORTAL_ITEMS), cards_per_row):
        row_items = SURVEY_PORTAL_ITEMS[start:start + cards_per_row]
        cols = st.columns(cards_per_row)
        for i, item in enumerate(row_items):
            is_enabled = bool(item.get("active"))
            card_class = "enabled" if is_enabled else "disabled"
            display_name = item[name_key]
            secondary_name = item[secondary_key]
            module_number = f"{start + i + 1:02d}"

            with cols[i]:
                st.markdown(
                    f"""
                    <div class="portal-v4-card {card_class}">
                        <div class="portal-v4-card-number">{html_escape(module_number)}</div>
                        <div class="portal-v4-card-name">{html_escape(display_name)}</div>
                        <div class="portal-v4-card-secondary">{html_escape(secondary_name)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if is_enabled:
                    if st.button(button_open, key=f"open_{item['id']}", use_container_width=True, type="primary"):
                        st.session_state["selected_portal_app"] = item["id"]
                        st.session_state["dashboard_started"] = False
                        st.rerun()
                else:
                    st.button(button_disabled, key=f"disabled_{item['id']}", use_container_width=True, disabled=True)

def render_landing_page():
    years_list = sorted(df_coded["Year"].dropna().astype(str).unique().tolist()) if "Year" in df_coded.columns else []
    years_label = " | ".join(years_list) if years_list else "2022-2025"
    total_respondents = f"{len(df_coded):,}".replace(",", " ")
    question_count = len([c for c in df_original.columns if is_probable_survey_question(c)]) if "is_probable_survey_question" in globals() else len(df_original.columns)

    # Use the UAQ/USJ institutional logo as a standalone visual element, not inside a box.
    logo_candidates = ["LogoUAQ.png", "USJ LOGO 150.png", "usj_logo.png"]
    logo_path = next((lp for lp in logo_candidates if os.path.exists(lp)), None)
    logo_html = ""
    if logo_path:
        try:
            with open(logo_path, "rb") as f:
                encoded_logo = base64.b64encode(f.read()).decode("utf-8")
            logo_html = f"""
            <div class='landing-logo-strip'>
                <img src='data:image/png;base64,{encoded_logo}' class='landing-logo-clean' />
            </div>
            """
        except Exception:
            logo_html = ""

    if LANG == "Français":
        hero_kicker = "EXIT SURVEY ANALYTICS 2022-2025"
        strategic_line = "Une solution décisionnelle qui transforme les réponses collectées en actions institutionnelles mesurables, comparables et directement exploitables."
        platform_scope = "Cette plateforme consolide les résultats de l’Exit Survey sur plusieurs années afin de donner une lecture claire de l’expérience des diplômés, des services universitaires, des infrastructures, de l’accompagnement, de l’insertion professionnelle et de la satisfaction globale."
        problem_title = "Pourquoi cette plateforme est stratégique ?"
        problem_text = "Les enquêtes de sortie contiennent des informations précieuses, mais elles deviennent difficiles à exploiter lorsqu’elles restent dispersées dans des fichiers Excel, des tableaux séparés ou des rapports statiques. La plateforme centralise ces données, structure les résultats, corrige les bases applicables des questions conditionnelles et permet une lecture rapide des signaux importants pour la gouvernance universitaire."
        decision_title = "Ce qu’elle permet de décider"
        decision_text = "Elle aide à identifier ce qui fonctionne, ce qui doit être amélioré et ce qui évolue dans le temps. Les responsables peuvent comparer les résultats par année, faculté, campus, niveau ou genre, repérer les différences significatives et transformer les constats en priorités d’action concrètes."
        value_title = "Valeur ajoutée pour l’USJ"
        value_items = [
            ("Lecture institutionnelle", "Une vue consolidée et lisible de l’expérience des diplômés, utile pour les directions, les facultés, les services et les instances qualité."),
            ("Comparaison historique", "Une comparaison claire des résultats 2022-2023, 2023-2024 et 2024-2025 sans mélanger les bases annuelles."),
            ("Résultats bruts maîtrisés", "Une présentation question par question avant le calcul des scores, afin de conserver la transparence analytique."),
            ("Questions conditionnelles", "Des dénominateurs corrigés pour éviter de considérer les répondants non concernés comme des données manquantes."),
            ("Statistiques inférentielles", "Des tests adaptés pour comparer les réponses selon le genre, la faculté, le campus et le niveau."),
            ("Pilotage de l’amélioration", "Des signaux clairs pour prioriser les actions, suivre les progrès et documenter les décisions institutionnelles."),
        ]
        modules_title = "Ce que l’utilisateur peut explorer"
        modules = [
            ("01", "Résultats descriptifs", "Visualiser toutes les questions d’une section, avec fréquences, pourcentages, bases applicables et indicateurs positifs pour les échelles."),
            ("02", "Comparaison historique", "Comparer les distributions des réponses entre les trois années, avec tableaux interactifs et lecture des tendances."),
            ("03", "Statistiques inférentielles", "Comparer les réponses entre groupes et repérer les différences statistiquement significatives sans alourdir la lecture principale."),
            ("04", "Indicateurs de synthèse", "Consulter les KPI principaux de satisfaction, recommandation, services, infrastructures et expérience académique."),
            ("05", "Facteurs clés", "Identifier les dimensions les plus liées à la satisfaction globale et à la recommandation."),
            ("06", "Rapport imprimable", "Préparer une synthèse utilisable pour les réunions, les comités qualité et les discussions institutionnelles."),
        ]
        audience_title = "À qui s’adresse la plateforme ?"
        audience_items = ["Direction et gouvernance", "Assurance qualité", "Facultés et instituts", "Services étudiants", "Responsables académiques", "Cellules d’amélioration continue"]
        tutorial_steps = [
            "Choisissez la langue de l’interface : Français ou English.",
            "Entrez dans le tableau de bord pour accéder aux filtres et aux modules analytiques.",
            "Commencez par les résultats descriptifs afin de comprendre les réponses brutes sans agrégation prématurée.",
            "Utilisez la comparaison historique pour observer les tendances, les stabilités et les ruptures entre les années.",
            "Consultez les statistiques inférentielles lorsque vous voulez vérifier si les différences entre groupes sont significatives.",
            "Terminez par les indicateurs et facteurs clés pour transformer l’analyse en priorités d’amélioration.",
        ]
        evidence_title = "Une plateforme pensée pour la décision"
        evidence_text = "L’objectif n’est pas seulement de visualiser des résultats. L’objectif est de soutenir une culture de décision fondée sur les données : comprendre, comparer, expliquer, prioriser et agir."
        enter_label = tr("enter_dashboard")
    else:
        hero_kicker = "EXIT SURVEY ANALYTICS 2022-2025"
        strategic_line = "A decision-support solution that transforms collected responses into measurable, comparable and directly actionable institutional decisions."
        platform_scope = "This platform consolidates Exit Survey results across multiple years to provide a clear reading of graduate experience, university services, infrastructure, support, employability and overall satisfaction."
        problem_title = "Why this platform is strategic"
        problem_text = "Exit surveys contain valuable institutional intelligence, but they become difficult to use when they remain scattered across Excel files, separate tables or static reports. The platform centralizes the data, structures the results, corrects applicable bases for conditional questions and makes key signals immediately readable for university governance."
        decision_title = "What it helps decide"
        decision_text = "It helps identify what works, what needs improvement and what changes over time. Decision-makers can compare results by year, faculty, campus, level or gender, detect significant differences and translate evidence into concrete action priorities."
        value_title = "Added value for USJ"
        value_items = [
            ("Institutional reading", "A consolidated and readable view of graduate experience for leadership, faculties, services and quality assurance bodies."),
            ("Historical comparison", "A clear comparison of 2022-2023, 2023-2024 and 2024-2025 results without mixing annual respondent bases."),
            ("Controlled raw results", "Question-by-question presentation before score calculation, preserving analytical transparency."),
            ("Conditional questions", "Correct denominators to avoid treating non-applicable respondents as missing data."),
            ("Inferential statistics", "Appropriate tests to compare responses by gender, faculty, campus and level."),
            ("Improvement steering", "Clear signals to prioritize actions, monitor progress and document institutional decisions."),
        ]
        modules_title = "What users can explore"
        modules = [
            ("01", "Descriptive results", "Explore all questions within a section, with frequencies, percentages, applicable bases and positive indicators for scale questions."),
            ("02", "Historical comparison", "Compare response distributions across the three years through interactive tables and trend-oriented reading."),
            ("03", "Inferential statistics", "Compare responses between groups and identify statistically significant differences without overloading the main page."),
            ("04", "Overview indicators", "Review core KPIs for satisfaction, recommendation, services, infrastructure and academic experience."),
            ("05", "Key drivers", "Identify the dimensions most strongly linked to overall satisfaction and recommendation."),
            ("06", "Printable report", "Prepare a synthetic output for meetings, quality committees and institutional discussions."),
        ]
        audience_title = "Who the platform is for"
        audience_items = ["Leadership and governance", "Quality assurance", "Faculties and institutes", "Student services", "Academic managers", "Continuous improvement teams"]
        tutorial_steps = [
            "Choose the interface language: Français or English.",
            "Enter the dashboard to access filters and analytical modules.",
            "Start with descriptive results to understand raw responses before aggregation.",
            "Use historical comparison to identify trends, stability and changes across years.",
            "Use inferential statistics when you need to verify whether differences between groups are significant.",
            "Finish with indicators and key drivers to translate analysis into improvement priorities.",
        ]
        evidence_title = "Designed for decision-making"
        evidence_text = "The goal is not only to visualize results. The goal is to support a data-informed decision culture: understand, compare, explain, prioritize and act."
        enter_label = tr("enter_dashboard")

    value_cards_html = "".join(
        f"""
        <div class='landing-value-card'>
            <div class='landing-value-dot'></div>
            <div class='landing-value-title'>{html_escape(title)}</div>
            <div class='landing-value-text'>{html_escape(text)}</div>
        </div>
        """
        for title, text in value_items
    )

    modules_html = "".join(
        f"""
        <div class='landing-module'>
            <div class='landing-module-number'>{num}</div>
            <div>
                <div class='landing-module-title'>{html_escape(title)}</div>
                <div class='landing-module-text'>{html_escape(text)}</div>
            </div>
        </div>
        """
        for num, title, text in modules
    )

    audience_html = "".join(
        f"<span class='landing-audience-chip'>{html_escape(item)}</span>"
        for item in audience_items
    )

    tutorial_html = "".join(
        f"<div class='tutorial-step'><span class='tutorial-step-number'>{i}</span><span>{html_escape(step)}</span></div>"
        for i, step in enumerate(tutorial_steps, start=1)
    )

    landing_html = textwrap.dedent(f"""
<style>
        .landing-shell {{font-family: Candara, Arial, sans-serif;}}
        .landing-logo-strip {{display:flex;justify-content:flex-end;align-items:center;margin:2px 2px 14px 0;}}
        .landing-logo-clean {{height:92px;max-width:360px;object-fit:contain;}}
        .landing-hero {{
            position: relative;
            overflow: hidden;
            background:
                radial-gradient(circle at 90% 8%, rgba(199,34,67,0.28), transparent 23%),
                radial-gradient(circle at 72% 82%, rgba(184,164,139,0.30), transparent 31%),
                linear-gradient(135deg, {USJ_BLUE} 0%, #232B69 46%, #151B4F 100%);
            border-radius: 34px;
            padding: 48px 52px;
            color: white;
            box-shadow: 0 22px 52px rgba(35,43,105,0.28);
            margin-top: 8px;
            margin-bottom: 26px;
        }}
        .landing-hero:after {{content:"";position:absolute;right:-160px;top:-160px;width:420px;height:420px;border-radius:999px;border:1px solid rgba(255,255,255,0.13);}}
        .landing-hero-content {{position:relative;z-index:1;max-width:1120px;}}
        .landing-badge {{display:inline-block;background:rgba(255,255,255,0.14);border:1px solid rgba(255,255,255,0.28);color:white;padding:9px 16px;border-radius:999px;font-size:14px;font-weight:900;margin-bottom:18px;}}
        .landing-kicker {{font-size:15px;font-weight:950;letter-spacing:0.11em;text-transform:uppercase;color:#E8D9C7;margin-bottom:10px;}}
        .landing-title {{font-size:50px;line-height:1.10;font-weight:950;margin:0 0 18px 0;color:white;max-width:1050px;}}
        .landing-subtitle {{font-size:20px;line-height:1.65;max-width:1100px;color:rgba(255,255,255,0.94);margin-bottom:12px;}}
        .landing-strategic-line {{font-size:16px;line-height:1.55;color:#F3E7DA;font-weight:850;margin-bottom:26px;max-width:1050px;}}
        .landing-stat-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;max-width:900px;}}
        .landing-stat {{background:rgba(255,255,255,0.13);border:1px solid rgba(255,255,255,0.23);border-radius:20px;padding:16px 18px;backdrop-filter:blur(8px);}}
        .landing-stat-value {{font-size:28px;font-weight:950;color:white;line-height:1.25;}}
        .landing-stat-label {{font-size:13px;color:rgba(255,255,255,0.84);margin-top:6px;font-weight:750;}}
        .landing-section-grid {{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:22px 0;}}
        .landing-info-panel {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:26px;padding:27px 30px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .landing-info-panel.gold {{border-left:8px solid {USJ_GOLD};}}
        .landing-info-panel.red {{border-left:8px solid {USJ_RED};}}
        .landing-panel-title {{font-size:25px;font-weight:950;color:{USJ_BLUE};margin-bottom:12px;}}
        .landing-panel-text {{font-size:16px;line-height:1.78;color:{USJ_TEXT};}}
        .landing-value-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:22px 0 24px 0;}}
        .landing-value-card {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:22px;padding:22px;min-height:188px;box-shadow:0 8px 22px rgba(35,43,105,0.07);transition:all 0.18s ease;}}
        .landing-value-card:hover {{transform:translateY(-3px);box-shadow:0 14px 30px rgba(35,43,105,0.12);}}
        .landing-value-dot {{width:34px;height:6px;border-radius:999px;background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD});margin-bottom:16px;}}
        .landing-value-title {{color:{USJ_BLUE};font-size:20px;font-weight:950;margin-bottom:9px;}}
        .landing-value-text {{color:#5F6B7A;font-size:15px;line-height:1.58;}}
        .landing-module-panel {{background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFE 100%);border:1px solid #DDE5F0;border-left:8px solid {USJ_BLUE};border-radius:26px;padding:27px 30px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .landing-module-grid {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px;}}
        .landing-module {{display:flex;gap:14px;background:#FFFFFF;border:1px solid #E4EAF4;border-radius:18px;padding:17px 18px;}}
        .landing-module-number {{width:40px;height:40px;border-radius:12px;background:{USJ_BLUE};color:white;font-weight:950;display:flex;align-items:center;justify-content:center;flex:0 0 40px;}}
        .landing-module-title {{font-size:17px;font-weight:950;color:{USJ_BLUE};margin-bottom:5px;}}
        .landing-module-text {{font-size:14px;line-height:1.52;color:#5F6B7A;}}
        .landing-audience-box {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:26px;padding:25px 28px;box-shadow:0 10px 28px rgba(35,43,105,0.08);margin:22px 0;}}
        .landing-audience-chips {{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;}}
        .landing-audience-chip {{display:inline-flex;align-items:center;border:1px solid #DDE5F0;background:#F7F8FC;border-radius:999px;padding:9px 13px;color:{USJ_BLUE};font-weight:850;font-size:14px;}}
        .tutorial-box {{background:linear-gradient(135deg,#FFFFFF 0%,#F7F8FC 100%);border:1px solid #DDE5F0;border-left:8px solid {USJ_RED};border-radius:26px;padding:27px 30px;margin-top:22px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .tutorial-step {{display:flex;gap:12px;align-items:flex-start;margin:13px 0;color:{USJ_TEXT};font-size:16px;line-height:1.45;}}
        .tutorial-step-number {{background:{USJ_BLUE};color:white;width:30px;height:30px;border-radius:999px;display:inline-flex;align-items:center;justify-content:center;font-weight:950;flex:0 0 30px;}}
        @media (max-width: 900px) {{
            .landing-section-grid, .landing-value-grid, .landing-module-grid {{grid-template-columns:1fr;}}
            .landing-stat-grid {{grid-template-columns:1fr;}}
            .landing-title {{font-size:36px;}}
            .landing-logo-clean {{height:74px;}}
        }}
        </style>
        <div class='landing-shell'>
            {logo_html}
            <div class='landing-hero'>
                <div class='landing-hero-content'>
                    <div class='landing-badge'>{html_escape(tr('landing_badge'))}</div>
                    <div class='landing-kicker'>{html_escape(hero_kicker)}</div>
                    <div class='landing-title'>{html_escape(tr('landing_title'))}</div>
                    <div class='landing-subtitle'>{html_escape(tr('landing_subtitle'))}</div>
                    <div class='landing-strategic-line'>{html_escape(strategic_line)}</div>
                    <div class='landing-stat-grid'>
                        <div class='landing-stat'><div class='landing-stat-value'>{html_escape(years_label)}</div><div class='landing-stat-label'>{html_escape(tr('years'))}</div></div>
                        <div class='landing-stat'><div class='landing-stat-value'>{html_escape(total_respondents)}</div><div class='landing-stat-label'>{html_escape(tr('respondents'))}</div></div>
                        <div class='landing-stat'><div class='landing-stat-value'>{html_escape(str(question_count))}</div><div class='landing-stat-label'>{html_escape(tr('questions'))}</div></div>
                    </div>
                </div>
            </div>
            <div class='landing-section-grid'>
                <div class='landing-info-panel gold'>
                    <div class='landing-panel-title'>{html_escape(problem_title)}</div>
                    <div class='landing-panel-text'>{html_escape(problem_text)}</div>
                </div>
                <div class='landing-info-panel red'>
                    <div class='landing-panel-title'>{html_escape(decision_title)}</div>
                    <div class='landing-panel-text'>{html_escape(decision_text)}</div>
                </div>
            </div>
            <div class='landing-info-panel'>
                <div class='landing-panel-title'>{html_escape(evidence_title)}</div>
                <div class='landing-panel-text'>{html_escape(platform_scope)}<br><br>{html_escape(evidence_text)}</div>
            </div>
            <div class='landing-panel-title' style='margin-top:26px;'>{html_escape(value_title)}</div>
            <div class='landing-value-grid'>{value_cards_html}</div>
            <div class='landing-module-panel'>
                <div class='landing-panel-title'>{html_escape(modules_title)}</div>
                <div class='landing-module-grid'>{modules_html}</div>
            </div>
            <div class='landing-audience-box'>
                <div class='landing-panel-title'>{html_escape(audience_title)}</div>
                <div class='landing-panel-text'>{html_escape('La plateforme est conçue pour différents profils institutionnels qui ont besoin de lire rapidement les données, approfondir les résultats ou préparer des décisions documentées.' if LANG == 'Français' else 'The platform is designed for different institutional users who need to read data quickly, explore results in depth or prepare evidence-based decisions.')}</div>
                <div class='landing-audience-chips'>{audience_html}</div>
            </div>
            <div class='tutorial-box'>
                <div class='landing-panel-title'>{html_escape(tr('tutorial_title'))}</div>
                {tutorial_html}
            </div>
        </div>
""").strip()
    # IMPORTANT: remove leading spaces before HTML tags. Otherwise Streamlit Markdown
    # can interpret the block as preformatted code and display raw <div> markup.
    landing_html = re.sub(r"\n[ \t]+<", "\n<", landing_html)
    landing_html = re.sub(r"^[ \t]+<", "<", landing_html)
    st.markdown(landing_html, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    action_cols = st.columns([1.2, 1.25, 3.8])
    with action_cols[0]:
        if st.button(enter_label, use_container_width=True, type="primary"):
            st.session_state["dashboard_started"] = True
            st.rerun()
    with action_cols[1]:
        back_label = "← Retour au portail" if LANG == "Français" else "← Back to portal"
        if st.button(back_label, use_container_width=True, key="back_to_portal_from_exit_intro"):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()



def render_factbook_section1_module():
    """Render the connected Factbook module for Section 1."""
    factbook_file_path, factbook_file_mtime, factbook_file_size = find_factbook_section1_file()

    if factbook_file_path is None:
        st.error(
            "Fichier Excel de la Section 1 du Factbook introuvable. Ajoutez le fichier Excel dans le même dossier que l’application."
            if LANG == "Français"
            else "Factbook Section 1 Excel file not found. Add the Excel file to the same folder as the application."
        )
        st.code("FB24-25 1. Effectifs étudiants HS 27-1-2026.xlsx")
        st.stop()

    with st.spinner("Chargement du Factbook - Section 1..." if LANG == "Français" else "Loading Factbook - Section 1..."):
        fb = load_factbook_section1(factbook_file_path, factbook_file_mtime, factbook_file_size)

    formations = fb["formations_diplomantes"].copy()
    du_cert = fb["du_certificats"].copy()
    campus_df = fb["campus"].copy()
    niveau_df = fb["niveau"].copy()
    programmes_df = fb["programmes"].copy()
    du_programmes_df = fb["du_certificats_programmes"].copy()

    last_update_label = pd.to_datetime(factbook_file_mtime, unit="s").strftime("%Y-%m-%d %H:%M:%S")
    file_size_mb = factbook_file_size / (1024 * 1024)

    # Factbook header aligned with the Exit Survey header: title on the left, institutional logo on the right.
    header_left, header_right = st.columns([4.5, 1.5])

    with header_left:
        st.markdown(
            f"""
            <h1 style="color:{USJ_BLUE}; margin-bottom:18px; font-family:Candara, Arial, sans-serif;">
                Factbook USJ 2024-2025
            </h1>
            """,
            unsafe_allow_html=True
        )
        header_button_cols = st.columns([1.1, 3.5])
        with header_button_cols[0]:
            back_label = "← Sections Factbook" if LANG == "Français" else "← Factbook sections"
            if st.button(back_label, key="back_to_factbook_cover_from_section1", use_container_width=True):
                st.session_state["selected_factbook_section"] = None
                st.rerun()

    with header_right:
        if os.path.exists("LogoUAQ.png"):
            st.image("LogoUAQ.png", width=360)
        elif os.path.exists("USJ LOGO 150.png"):
            st.image("USJ LOGO 150.png", width=360)
        elif os.path.exists("usj_logo.png"):
            st.image("usj_logo.png", width=230)

    st.markdown(
        f"""
        <h2 style="
            color:{USJ_BLUE};
            margin-top:18px;
            margin-bottom:8px;
            font-family:Candara, Arial, sans-serif;
            font-size:42px;
            font-weight:900;
            line-height:1.15;
        ">
            Section 1 - Effectifs étudiants
        </h2>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    def _get_total_row(df, label, label_cols=("Institution", "Programme", "Champ disciplinaire")):
        for col in label_cols:
            if col in df.columns:
                mask = df[col].astype(str).str.contains(label, case=False, na=False, regex=False)
                if mask.any():
                    return df.loc[mask].iloc[-1]
        return None

    def _sum_col(df, col):
        return pd.to_numeric(df[col], errors="coerce").sum() if col in df.columns else np.nan

    def _fb_make_unique_axis_labels(df, label_col, context_cols=None, output_col=None):
        """Create internal unique axis values while showing only Institution - Acronyme labels.

        Plotly merges bars that have exactly the same categorical y-axis value. Some
        Factbook rows repeat the same institution/acronym in different blocks. To keep
        the bars separated without adding category text to the visible label, this
        function uses an internal unique key and a clean tick label.
        """
        output_col = output_col or f"{label_col} graphique"
        display_col = f"{output_col} affiché"
        chart_df = df.copy().reset_index(drop=True)

        if label_col not in chart_df.columns:
            chart_df[display_col] = chart_df.index.astype(str)
            chart_df[output_col] = chart_df.index.map(lambda i: f"{i:03d} - {chart_df.loc[i, display_col]}")
            return chart_df, output_col, display_col

        def _clean_label_part(value):
            if pd.isna(value):
                return ""
            value = str(value).replace(" ", " ").strip()
            if value.lower() in {"", "nan", "none", "nat", "<na>"}:
                return ""
            return value

        labels = []
        for _, row in chart_df.iterrows():
            institution = _clean_label_part(row.get(label_col))
            acronyme = _clean_label_part(row.get("Acronyme"))
            if institution and acronyme:
                labels.append(f"{institution} - {acronyme}")
            elif institution:
                labels.append(institution)
            elif acronyme:
                labels.append(acronyme)
            else:
                labels.append("")

        chart_df[display_col] = labels
        chart_df[output_col] = [f"{i:03d} - {label}" for i, label in enumerate(labels)]
        return chart_df, output_col, display_col

    def _pct_change_from_values(previous_value, current_value):
        previous_value = pd.to_numeric(previous_value, errors="coerce")
        current_value = pd.to_numeric(current_value, errors="coerce")
        if pd.isna(previous_value) or pd.isna(current_value) or previous_value == 0:
            return np.nan
        return (current_value - previous_value) / previous_value

    def _row_pct(row, pct_col, previous_col, current_col):
        value = row.get(pct_col) if row is not None else np.nan
        if pd.notna(value):
            return value
        return _pct_change_from_values(row.get(previous_col), row.get(current_col)) if row is not None else np.nan

    total_formations = _get_total_row(formations, "Total formations diplômantes")
    total_du_cert = _get_total_row(du_cert, "Total DU et Certificats")
    total_autres = _get_total_row(du_cert, "Total Autres entités/Inscriptions")
    total_usj = _get_total_row(du_cert, "Total USJ")

    if total_formations is None:
        total_formations_values = {
            "Effectifs annuel 2023-2024": _sum_col(formations, "Effectifs annuel 2023-2024"),
            "Effectifs annuel 2024-2025": _sum_col(formations, "Effectifs annuel 2024-2025"),
            "Effectifs semestre 1 2023-2024": _sum_col(formations, "Effectifs semestre 1 2023-2024"),
            "Effectifs semestre 1 2024-2025": _sum_col(formations, "Effectifs semestre 1 2024-2025"),
            "ETP annuel 2023-2024": _sum_col(formations, "ETP annuel 2023-2024"),
            "ETP annuel 2024-2025": _sum_col(formations, "ETP annuel 2024-2025"),
            "ETP semestre 1 2023-2024": _sum_col(formations, "ETP semestre 1 2023-2024"),
            "ETP semestre 1 2024-2025": _sum_col(formations, "ETP semestre 1 2024-2025"),
        }
        total_formations_values["Effectifs annuel % Var"] = _pct_change_from_values(
            total_formations_values["Effectifs annuel 2023-2024"],
            total_formations_values["Effectifs annuel 2024-2025"],
        )
        total_formations_values["Effectifs semestre 1 % Var"] = _pct_change_from_values(
            total_formations_values["Effectifs semestre 1 2023-2024"],
            total_formations_values["Effectifs semestre 1 2024-2025"],
        )
        total_formations_values["ETP annuel % Var"] = _pct_change_from_values(
            total_formations_values["ETP annuel 2023-2024"],
            total_formations_values["ETP annuel 2024-2025"],
        )
        total_formations_values["ETP semestre 1 % Var"] = _pct_change_from_values(
            total_formations_values["ETP semestre 1 2023-2024"],
            total_formations_values["ETP semestre 1 2024-2025"],
        )
        total_formations = pd.Series(total_formations_values)

    tab_synthese, tab_institutions, tab_campus, tab_niveau, tab_programmes = st.tabs([
        "Synthèse",
        "Par institution",
        "Par campus",
        "Par niveau académique",
        "Par programme"
    ])

    with tab_synthese:
        section_header(
            "Synthèse des effectifs étudiants"
        )

        kpi_cols = st.columns(5)
        with kpi_cols[0]:
            insight_card(
                "Formations diplômantes",
                fb_format_number(total_formations.get("Effectifs annuel 2024-2025")),
                "Effectifs annuels 2024-2025",
                color=USJ_BLUE
            )
        with kpi_cols[1]:
            insight_card(
                "DU et Certificats",
                fb_format_number(total_du_cert.get("Effectifs annuel 2024-2025") if total_du_cert is not None else np.nan),
                "Effectifs annuels 2024-2025",
                color=USJ_RED
            )
        with kpi_cols[2]:
            insight_card(
                "Total USJ",
                fb_format_number(total_usj.get("Effectifs annuel 2024-2025") if total_usj is not None else np.nan),
                "Toutes inscriptions incluses",
                color=USJ_BLUE_2
            )
        with kpi_cols[3]:
            insight_card(
                "ETP annuel",
                fb_format_number(total_usj.get("ETP annuel 2024-2025") if total_usj is not None else total_formations.get("ETP annuel 2024-2025"), digits=0),
                "Équivalent temps plein 2024-2025",
                color=USJ_GREEN
            )
        with kpi_cols[4]:
            insight_card(
                "Variation Total USJ",
                fb_format_pct(total_usj.get("Effectifs annuel % Var") if total_usj is not None else np.nan),
                "2023-2024 vs 2024-2025",
                color=USJ_ORANGE
            )

        summary_rows = []
        summary_sources = [
            ("Formations diplômantes", total_formations),
            ("DU et Certificats", total_du_cert),
            ("Autres entités/Inscriptions", total_autres),
            ("Total USJ", total_usj),
        ]
        for label, row in summary_sources:
            if row is None:
                continue
            summary_rows.append({
                "Catégorie": label,
                "Effectifs annuel 2023-2024": row.get("Effectifs annuel 2023-2024"),
                "Effectifs annuel 2024-2025": row.get("Effectifs annuel 2024-2025"),
                "% Var annuel": _row_pct(row, "Effectifs annuel % Var", "Effectifs annuel 2023-2024", "Effectifs annuel 2024-2025"),
                "Effectifs S1 2023-2024": row.get("Effectifs semestre 1 2023-2024"),
                "Effectifs S1 2024-2025": row.get("Effectifs semestre 1 2024-2025"),
                "% Var S1": _row_pct(row, "Effectifs semestre 1 % Var", "Effectifs semestre 1 2023-2024", "Effectifs semestre 1 2024-2025"),
                "ETP annuel 2024-2025": row.get("ETP annuel 2024-2025"),
                "ETP S1 2024-2025": row.get("ETP semestre 1 2024-2025"),
            })
        summary_df = pd.DataFrame(summary_rows)

        if not summary_df.empty:
            chart_df = summary_df.melt(
                id_vars="Catégorie",
                value_vars=["Effectifs annuel 2023-2024", "Effectifs annuel 2024-2025"],
                var_name="Année",
                value_name="Effectifs"
            )
            chart_df["Année"] = chart_df["Année"].str.extract(r"(2023-2024|2024-2025)")
            fig = px.bar(
                chart_df,
                x="Catégorie",
                y="Effectifs",
                color="Année",
                barmode="group",
                text="Effectifs",
                title="Comparaison des effectifs annuels par catégorie",
                color_discrete_sequence=PLOTLY_SEQ,
            )
            chart_df["Effectifs_label"] = chart_df["Effectifs"].map(fb_text_number)
            fig.update_traces(texttemplate="%{text}", textposition="outside", cliponaxis=False)
            fig.update_layout(yaxis_title="Effectifs", xaxis_title="", bargap=0.18)
            theme_layout(fig, height=500)
            fb_polish_vertical_bar(fig, chart_df, "Effectifs", bottom_margin=105)
            fb_move_legend_below(fig, bottom_margin=125)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            display_summary = summary_df.copy()
            for col in [c for c in display_summary.columns if "% Var" in c]:
                display_summary[col] = display_summary[col].map(fb_format_pct)
            for col in [c for c in display_summary.columns if c != "Catégorie" and "% Var" not in c]:
                display_summary[col] = display_summary[col].map(lambda x: fb_format_number(x, digits=0))
            render_factbook_table(
                display_summary,
                "Tableau de synthèse",
                note="Présentation consolidée selon le style institutionnel utilisé dans les pages Exit Survey.",
                max_height=360
            )

        summary_box(
            """
            <b>Lecture :</b> cette page n’utilise que la Section 1 du Factbook. Les autres sections du document ne sont pas chargées dans ce module.
            Les tableaux restent filtrables et téléchargeables afin de faciliter les contrôles avant publication ou présentation institutionnelle.
            """,
            color=USJ_BLUE,
            background="#F7F9FC"
        )

    with tab_institutions:
        section_header(
            "Effectifs par institution"
        )

        def _render_institution_dataset(inst_df, dataset_title, dataset_short, key_prefix):
            st.markdown(
                f"""
                <div style="
                    color:{USJ_BLUE};
                    font-family:Candara, Arial, sans-serif;
                    font-size:20px;
                    font-weight:900;
                    line-height:1.25;
                    margin:6px 0 16px 0;
                ">
                    {html_escape(dataset_title)}
                </div>
                """,
                unsafe_allow_html=True
            )

            f1, f2, f3 = st.columns(3)
            with f1:
                champ = st.selectbox(
                    "Champ disciplinaire",
                    filter_options(inst_df, "Champ disciplinaire"),
                    key=f"{key_prefix}_champ"
                )

            filtered_inst = inst_df.copy()
            if champ != "Tous":
                filtered_inst = filtered_inst[filtered_inst["Champ disciplinaire"].astype(str) == champ]

            with f2:
                acronyme = st.selectbox(
                    "Acronyme",
                    filter_options(filtered_inst, "Acronyme"),
                    key=f"{key_prefix}_acronyme"
                )
            if acronyme != "Tous":
                filtered_inst = filtered_inst[filtered_inst["Acronyme"].astype(str) == acronyme]

            with f3:
                metric = st.selectbox(
                    "Indicateur",
                    [
                        "Effectifs annuel 2024-2025",
                        "Effectifs semestre 1 2024-2025",
                        "ETP annuel 2024-2025",
                        "ETP semestre 1 2024-2025",
                    ],
                    key=f"{key_prefix}_metric"
                )

            chart_inst = filtered_inst.dropna(subset=[metric]).copy() if metric in filtered_inst.columns else pd.DataFrame()
            if not chart_inst.empty:
                chart_inst = chart_inst[~chart_inst["Institution"].astype(str).str.startswith("Total", na=False)]
                chart_inst = chart_inst.sort_values(metric, ascending=False).head(25)

                if key_prefix == "fb_inst_du_cert" and "Champ disciplinaire" in chart_inst.columns:
                    chart_inst["Catégorie graphique"] = np.where(
                        chart_inst["Champ disciplinaire"].astype(str).str.contains("Autres entités", case=False, na=False),
                        "Autres entités / formations",
                        "DU et Certificats"
                    )
                else:
                    chart_inst["Catégorie graphique"] = "Formations diplômantes"

                chart_inst, institution_axis_col, institution_display_col = _fb_make_unique_axis_labels(
                    chart_inst,
                    "Institution",
                    context_cols=["Acronyme"]
                )

                fig = px.bar(
                    chart_inst,
                    x=metric,
                    y=institution_axis_col,
                    orientation="h",
                    color="Champ disciplinaire" if "Champ disciplinaire" in chart_inst.columns else None,
                    text=metric,
                    title=f"Top institutions selon {metric} - {dataset_short}",
                    color_discrete_sequence=PLOTLY_SEQ,
                )
                chart_inst["Valeur affichée"] = chart_inst[metric].map(fb_text_number)
                y_values = chart_inst[institution_axis_col].tolist()
                y_labels = chart_inst[institution_display_col].tolist()
                fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
                fig.update_yaxes(
                    tickmode="array",
                    tickvals=y_values,
                    ticktext=y_labels,
                    categoryorder="array",
                    categoryarray=y_values[::-1],
                )
                fig.update_layout(xaxis_title=metric, yaxis_title="")
                theme_layout(fig, height=max(560, 32 * len(chart_inst) + 170))
                fb_polish_horizontal_bar(fig, chart_inst, metric, left_margin=360, right_margin=130, bottom_margin=150, showlegend=True)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Aucune donnée disponible pour les filtres sélectionnés.")

            render_factbook_table(
                filtered_inst,
                dataset_title,
                note="Les lignes Total sont mises en évidence pour faciliter la lecture.",
                max_height=560
            )
            st.download_button(
                f"Télécharger les données filtrées - {dataset_short} (CSV)",
                data=filtered_inst.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"factbook_section1_{key_prefix}_filtre.csv",
                mime="text/csv",
                use_container_width=True,
                key=f"{key_prefix}_download"
            )

        inst_tab_11, inst_tab_12 = st.tabs([
            "1.1 Formations diplômantes",
            "1.2 DU et Certificats"
        ])

        with inst_tab_11:
            _render_institution_dataset(
                formations.copy(),
                FACTBOOK_SECTION1_TITLES["1.1"],
                "Formations diplômantes",
                "fb_inst_formations"
            )

        with inst_tab_12:
            _render_institution_dataset(
                du_cert.copy(),
                FACTBOOK_SECTION1_TITLES["1.2"],
                "DU et Certificats",
                "fb_inst_du_cert"
            )

    with tab_campus:
        section_header(
            FACTBOOK_SECTION1_TITLES["1.3"],
            "Évolution des effectifs étudiants du semestre 1 entre 2019-2020 et 2024-2025."
        )

        campus_options = filter_options(campus_df, "Campus")
        selected_campus = st.selectbox("Campus", campus_options, key="fb_campus_filter")
        filtered_campus = campus_df.copy()
        if selected_campus != "Tous":
            filtered_campus = filtered_campus[filtered_campus["Campus"].astype(str) == selected_campus]

        campus_totals = filtered_campus[filtered_campus["Institution"].astype(str).str.startswith("Total", na=False)].copy()
        if campus_totals.empty:
            campus_totals = filtered_campus.copy()

        campus_long = campus_totals.melt(
            id_vars=[col for col in ["Campus", "Acronyme", "Institution"] if col in campus_totals.columns],
            value_vars=[year_col for year_col in FACTBOOK_YEARS if year_col in campus_totals.columns],
            var_name="Année",
            value_name="Effectifs"
        ).dropna(subset=["Effectifs"])

        if not campus_long.empty:
            campus_matrix = campus_long.copy()
            campus_matrix["Effectifs"] = pd.to_numeric(campus_matrix["Effectifs"], errors="coerce")
            campus_pivot = campus_matrix.pivot_table(
                index="Institution",
                columns="Année",
                values="Effectifs",
                aggfunc="sum"
            )
            campus_pivot = campus_pivot[[year_col for year_col in FACTBOOK_YEARS if year_col in campus_pivot.columns]]
            latest_year = "2024-2025" if "2024-2025" in campus_pivot.columns else campus_pivot.columns[-1]
            campus_pivot = campus_pivot.sort_values(latest_year, ascending=False)
            campus_text = _fb_apply_cell_function(campus_pivot, lambda value: "" if pd.isna(value) else fb_format_number(value, digits=0))

            campus_heatmap = go.Figure(
                data=go.Heatmap(
                    z=campus_pivot.values,
                    x=campus_pivot.columns.tolist(),
                    y=campus_pivot.index.tolist(),
                    colorscale=[
                        [0.00, "#DCE6FF"],
                        [0.20, "#B9C7F3"],
                        [0.45, "#7F90D0"],
                        [0.70, "#48569B"],
                        [1.00, USJ_BLUE],
                    ],
                    xgap=1,
                    ygap=1,
                    text=campus_text.values,
                    texttemplate="",
                    hovertemplate="<b>%{y}</b><br>Année: %{x}<br>Effectifs: %{z:,.0f}<extra></extra>",
                    colorbar=dict(
                        title=dict(text="Effectifs", font=dict(family="Candara, Arial", color=USJ_BLUE, size=15)),
                        tickfont=dict(family="Candara, Arial", color=USJ_TEXT, size=13),
                        outlinecolor="#D8E2F0",
                        outlinewidth=1,
                    ),
                )
            )

            fb_add_heatmap_value_annotations(
                campus_heatmap,
                campus_pivot,
                value_font_size=15,
                delta_font_size=12,
                dark_threshold=0.55,
            )

            campus_heatmap.update_layout(
                title=dict(
                    text="Évolution des effectifs semestre 1 par campus",
                    x=0.01,
                    font=dict(size=22, color=USJ_BLUE, family="Candara, Arial"),
                ),
                height=max(520, 64 * len(campus_pivot.index) + 165),
                template="plotly_white",
                font=dict(family="Candara, Arial", size=15, color=USJ_TEXT),
                xaxis_title="Année",
                yaxis_title="",
                margin=dict(l=245, r=90, t=90, b=70),
                paper_bgcolor="white",
                plot_bgcolor="#F7F9FC",
            )
            campus_heatmap.update_xaxes(
                side="bottom",
                tickfont=dict(size=13, color=USJ_TEXT, family="Candara, Arial"),
                automargin=True,
                showgrid=False,
                zeroline=False,
            )
            campus_heatmap.update_yaxes(
                tickfont=dict(size=13, color=USJ_TEXT, family="Candara, Arial"),
                automargin=True,
                showgrid=False,
                zeroline=False,
            )
            st.plotly_chart(campus_heatmap, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Aucune donnée disponible pour les filtres sélectionnés.")

        render_factbook_table(
            filtered_campus,
            "Tableau campus filtré",
            note="Évolution des effectifs du semestre 1 par campus et institution.",
            max_height=560
        )
        st.download_button(
            "Télécharger les données campus filtrées (CSV)",
            data=filtered_campus.to_csv(index=False).encode("utf-8-sig"),
            file_name="factbook_section1_campus_filtres.csv",
            mime="text/csv",
            use_container_width=True,
            key="fb_download_campus"
        )

    st.markdown(
        f"""
        <div style="
            margin-top:35px;
            padding:15px;
            background-color:{USJ_BLUE};
            color:white;
            border-radius:14px;
            text-align:center;
            font-size:14px;
            box-shadow:0 4px 14px rgba(0,0,0,0.08);
            font-family:Candara, Arial, sans-serif;
        ">
            Université Saint-Joseph de Beyrouth - Factbook 2024-2025 - Section 1
        </div>
        """,
        unsafe_allow_html=True
    )




# =====================================================
# Factbook Section 5 helpers
# =====================================================

FACTBOOK_SECTION5_FILE_CANDIDATES = [
    "FB24-25 5. Profil démographique HS 27-1-2026.xlsx",
    "FB24-25 5. Profil demographique HS 27-1-2026.xlsx",
    "Factbook_Profil_Demographique_2024_2025.xlsx",
    "Factbook_Section5_Profil_Demographique.xlsx",
    "factbook_section5.xlsx",
]

FACTBOOK_SECTION5_TITLES = {
    "5": "5. Profil démographique : Formations diplômantes",
    "5.1": "5.1. Répartition genre",
    "5.1.1": "5.1.1. Répartition genre par institution",
    "5.1.2": "5.1.2. Répartition genre par campus",
    "5.1.3": "5.1.3. Répartition genre par niveau académique",
    "5.2": "5.2. Répartition des communautés religieuses",
    "5.2.1": "5.2.1. Répartition des communautés religieuses par institution",
    "5.2.2": "5.2.2. Répartition des communautés religieuses par campus",
    "5.2.3": "5.2.3. Répartition des communautés religieuses par niveau académique",
    "5.3": "5.3. Nationalité par institution",
}

FACTBOOK_PROFILE_YEARS = ["2023-2024", "2024-2025"]
FACTBOOK_RELIGION_COLUMNS = [
    "Maronite", "Grec Catho", "Armén Catho", "Latin", "Autre Catho",
    "Grec Ortho", "Armén Ortho", "Autre Ortho", "Protes Évang", "Autre Chrét",
    "Sunnite", "Chiite", "Druze", "Alaouite", "Autre Musul", "Autre", "N. indiqué"
]


def find_factbook_section5_file():
    """Find the Section 5 Factbook Excel file without touching the other Factbook files."""
    for file_name in FACTBOOK_SECTION5_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    for file_name in os.listdir("."):
        lower = file_name.lower()
        normalized = lower.replace("é", "e").replace("è", "e").replace("ê", "e")
        if lower.endswith((".xlsx", ".xls")) and ("profil" in normalized or "demograph" in normalized or "demographique" in normalized):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    return None, None, None


def _fb_pct_to_number(value):
    """Return a percentage value on a 0-100 scale for profile charts."""
    numeric = pd.to_numeric(value, errors="coerce")
    if pd.isna(numeric):
        return np.nan
    numeric = float(numeric)
    return numeric * 100 if abs(numeric) <= 1.5 else numeric


def _fb_parse_profile_gender_sheet(file_path, sheet_name, entity_col="Institution", header_hint="Champ disciplinaire"):
    """Parse Section 5 gender tables with two yearly groups."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    header_row = None
    for i in range(len(raw)):
        row_values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        if header_hint in row_values or entity_col in row_values:
            if any(str(v).strip() in FACTBOOK_PROFILE_YEARS for v in raw.iloc[i].tolist() if not _fb_is_blank(v)) or entity_col in row_values:
                header_row = i
                break

    if header_row is None:
        return pd.DataFrame()

    sub_row = header_row + 1
    columns = []
    current_year = None
    metadata_labels = {"Champ disciplinaire", "Acronyme", "Institution", "Niveau académique"}

    for j in range(raw.shape[1]):
        top = raw.iat[header_row, j]
        sub = raw.iat[sub_row, j] if sub_row < len(raw) else np.nan

        if not _fb_is_blank(top):
            top_label = str(top).strip()
            if top_label in FACTBOOK_PROFILE_YEARS or any(year in top_label for year in FACTBOOK_PROFILE_YEARS):
                current_year = next((year for year in FACTBOOK_PROFILE_YEARS if year in top_label), top_label)

        sub_label = None if _fb_is_blank(sub) else str(sub).strip().lower()
        top_label = None if _fb_is_blank(top) else str(top).strip()

        if top_label in metadata_labels:
            columns.append(top_label)
        elif current_year and sub_label in {"n garçon", "n fille", "% garçon"}:
            if sub_label == "n garçon":
                columns.append(f"Garçons {current_year}")
            elif sub_label == "n fille":
                columns.append(f"Filles {current_year}")
            else:
                columns.append(f"% garçons {current_year}")
        elif j == 1 and entity_col == "Niveau académique":
            columns.append("Niveau académique")
        else:
            columns.append(f"Colonne {j + 1}")

    df = raw.iloc[sub_row + 1:].copy()
    df.columns = columns[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])

    for year in FACTBOOK_PROFILE_YEARS:
        for col in [f"Garçons {year}", f"Filles {year}", f"% garçons {year}"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        pct_col = f"% garçons {year}"
        if pct_col in df.columns:
            df[f"% filles {year}"] = 1 - df[pct_col]
        if f"Garçons {year}" in df.columns and f"Filles {year}" in df.columns:
            df[f"Total {year}"] = df[f"Garçons {year}"] + df[f"Filles {year}"]

    return df


def _fb_parse_profile_gender_campus_sheet(file_path, sheet_name):
    """Parse repeated campus blocks for the gender-by-campus sheet."""
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)
    rows = []
    i = 0

    while i < len(raw):
        first = raw.iat[i, 0] if raw.shape[1] > 0 else np.nan
        if not _fb_is_blank(first) and str(first).strip().startswith("Campus"):
            campus = str(first).strip()
            if i + 2 >= len(raw):
                break
            header_row = i + 1
            sub_row = i + 2
            i = i + 3

            while i < len(raw):
                first_cell = raw.iat[i, 0] if raw.shape[1] > 0 else np.nan
                second_cell = raw.iat[i, 1] if raw.shape[1] > 1 else np.nan
                if not _fb_is_blank(first_cell) and str(first_cell).strip().startswith("Campus"):
                    break
                if all(_fb_is_blank(value) for value in raw.iloc[i].tolist()):
                    i += 1
                    break
                if str(first_cell).strip() == "Acronyme":
                    i += 1
                    continue

                row = {
                    "Campus": campus,
                    "Acronyme": raw.iat[i, 0] if raw.shape[1] > 0 else np.nan,
                    "Institution": second_cell,
                    "Garçons 2023-2024": raw.iat[i, 2] if raw.shape[1] > 2 else np.nan,
                    "Filles 2023-2024": raw.iat[i, 3] if raw.shape[1] > 3 else np.nan,
                    "% garçons 2023-2024": raw.iat[i, 4] if raw.shape[1] > 4 else np.nan,
                    "Garçons 2024-2025": raw.iat[i, 5] if raw.shape[1] > 5 else np.nan,
                    "Filles 2024-2025": raw.iat[i, 6] if raw.shape[1] > 6 else np.nan,
                    "% garçons 2024-2025": raw.iat[i, 7] if raw.shape[1] > 7 else np.nan,
                }
                if not all(_fb_is_blank(value) for value in row.values()):
                    rows.append(row)
                i += 1
            continue
        i += 1

    df = pd.DataFrame(rows)
    df = _fb_clean_dataframe(df)
    for year in FACTBOOK_PROFILE_YEARS:
        for col in [f"Garçons {year}", f"Filles {year}", f"% garçons {year}"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        if f"% garçons {year}" in df.columns:
            df[f"% filles {year}"] = 1 - df[f"% garçons {year}"]
        if f"Garçons {year}" in df.columns and f"Filles {year}" in df.columns:
            df[f"Total {year}"] = df[f"Garçons {year}"] + df[f"Filles {year}"]
    return df


def _fb_parse_religion_simple_sheet(file_path, sheet_name, entity_col="Institution"):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    header_row = None
    for i in range(len(raw)):
        values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        if entity_col in values and "Total" in values:
            header_row = i
            break

    if header_row is None:
        return pd.DataFrame()

    headers = [str(v).strip() if not _fb_is_blank(v) else f"Colonne {j + 1}" for j, v in enumerate(raw.iloc[header_row].tolist())]
    df = raw.iloc[header_row + 1:].copy()
    df.columns = headers[:len(df.columns)]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])

    for col in df.columns:
        if col not in {"Champ disciplinaire", "Acronyme", "Institution", "Niveau académique"}:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _fb_parse_religion_campus_sheet(file_path, sheet_name):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)
    rows = []
    i = 0

    while i < len(raw):
        first = raw.iat[i, 0] if raw.shape[1] > 0 else np.nan
        if not _fb_is_blank(first) and str(first).strip().startswith("Campus"):
            campus = str(first).strip()
            header_row = i + 1
            if header_row >= len(raw):
                break
            headers = [str(v).strip() if not _fb_is_blank(v) else f"Colonne {j + 1}" for j, v in enumerate(raw.iloc[header_row].tolist())]
            i = header_row + 1
            while i < len(raw):
                first_cell = raw.iat[i, 0] if raw.shape[1] > 0 else np.nan
                if not _fb_is_blank(first_cell) and str(first_cell).strip().startswith("Campus"):
                    break
                if all(_fb_is_blank(value) for value in raw.iloc[i].tolist()):
                    i += 1
                    break
                if str(first_cell).strip() == "Acronyme":
                    i += 1
                    continue
                values = raw.iloc[i].tolist()[:len(headers)]
                row = {headers[j]: values[j] for j in range(len(headers))}
                row["Campus"] = campus
                rows.append(row)
                i += 1
            continue
        i += 1

    df = pd.DataFrame(rows)
    df = _fb_clean_dataframe(df)
    for col in df.columns:
        if col not in {"Campus", "Acronyme", "Institution"}:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _fb_parse_nationality_sheet(file_path, sheet_name):
    raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)
    header_row = None
    for i in range(len(raw)):
        values = [str(v).strip() for v in raw.iloc[i].tolist() if not _fb_is_blank(v)]
        if "Champ disciplinaire" in values and "Acronyme" in values and "Institution" in values:
            header_row = i
            break
    if header_row is None:
        return pd.DataFrame()

    sub_row = header_row + 1
    df = raw.iloc[sub_row + 1:, :11].copy()
    df.columns = [
        "Champ disciplinaire", "Acronyme", "Institution",
        "Libanais 2023-2024", "Double nationalité 2023-2024", "Étrangers 2023-2024", "% étrangers 2023-2024",
        "Libanais 2024-2025", "Double nationalité 2024-2025", "Étrangers 2024-2025", "% étrangers 2024-2025",
    ]
    df = _fb_clean_dataframe(df)
    df = _fb_fix_total_rows(df)
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])
    for col in df.columns:
        if col not in {"Champ disciplinaire", "Acronyme", "Institution"}:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_factbook_section5(file_path, file_mtime, file_size):
    """Load only Section 5 of the Factbook from the provided Excel workbook."""
    gender_institution = _fb_parse_profile_gender_sheet(file_path, "5. 5.1. 5.1.1. Genre par Inst", entity_col="Institution")
    gender_campus = _fb_parse_profile_gender_campus_sheet(file_path, "5.1.2 Genre campus")
    gender_level = _fb_parse_profile_gender_sheet(file_path, "5.1.3 Niveau", entity_col="Niveau académique", header_hint="Niveau académique")
    religion_institution = _fb_parse_religion_simple_sheet(file_path, "5.2.1. Religion par Inst", entity_col="Institution")
    religion_campus = _fb_parse_religion_campus_sheet(file_path, "5.2.2 Religion camp")
    religion_level = _fb_parse_religion_simple_sheet(file_path, "5.2.3 Niveau", entity_col="Niveau académique")
    nationality_institution = _fb_parse_nationality_sheet(file_path, "5.3. Nationalité par Inst")

    return {
        "gender_institution": gender_institution,
        "gender_campus": gender_campus,
        "gender_level": gender_level,
        "religion_institution": religion_institution,
        "religion_campus": religion_campus,
        "religion_level": religion_level,
        "nationality_institution": nationality_institution,
    }


def _fb_not_total_profile_rows(df, entity_col):
    if df is None or df.empty or entity_col not in df.columns:
        return pd.DataFrame()
    text = df[entity_col].astype(str).str.strip().str.lower()
    return df[~text.isin(["total", "total formations diplômantes", "pourcentage", "rappel 2023-2024", "nan", "none"]) & ~text.str.startswith("total", na=False)].copy()


def _fb_profile_total_row(df, entity_col):
    if df is None or df.empty or entity_col not in df.columns:
        return None
    text = df[entity_col].astype(str).str.strip().str.lower()
    preferred = df[text.str.contains("total formations diplômantes", na=False)]
    if not preferred.empty:
        return preferred.iloc[-1]
    total = df[text.eq("total") | text.str.startswith("total", na=False)]
    if not total.empty:
        return total.iloc[0]
    return None


def _fb_gender_summary_from_row(row, year="2024-2025"):
    if row is None:
        return pd.DataFrame()
    male = pd.to_numeric(row.get(f"Garçons {year}"), errors="coerce")
    female = pd.to_numeric(row.get(f"Filles {year}"), errors="coerce")
    return pd.DataFrame([
        {"Genre": "♂ Garçons", "Effectif": male, "Symbole": "♂"},
        {"Genre": "♀ Filles", "Effectif": female, "Symbole": "♀"},
    ]).dropna(subset=["Effectif"])


def _fb_gender_symbol_card(symbol, title, value, pct, color):
    st.markdown(
        f"""
        <div style="
            background:linear-gradient(135deg,#FFFFFF 0%,#F7F9FC 100%);
            border:1px solid #DDE5F0;
            border-radius:22px;
            padding:22px 22px 18px 22px;
            min-height:150px;
            box-shadow:0 8px 22px rgba(0,27,117,0.08);
            font-family:Candara, Arial, sans-serif;
        ">
            <div style="display:flex;align-items:center;gap:14px;">
                <div style="
                    width:58px;height:58px;border-radius:50%;
                    background:{color};color:white;display:flex;align-items:center;justify-content:center;
                    font-size:34px;font-weight:900;box-shadow:0 6px 16px rgba(0,0,0,0.12);
                ">{symbol}</div>
                <div>
                    <div style="font-size:15px;font-weight:900;color:{USJ_TEXT};">{html_escape(title)}</div>
                    <div style="font-size:34px;font-weight:900;color:{color};margin-top:4px;">{fb_format_number(value)}</div>
                </div>
            </div>
            <div style="margin-top:12px;font-size:15px;color:#667085;font-weight:800;">{pct:.2f}% du total</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _fb_gender_long(data, entity_col, year="2024-2025"):
    base = _fb_not_total_profile_rows(data, entity_col)
    rows = []
    for _, row in base.iterrows():
        label = row.get(entity_col)
        if _fb_is_blank(label):
            continue
        for gender_label, col in [("♂ Garçons", f"Garçons {year}"), ("♀ Filles", f"Filles {year}")]:
            value = pd.to_numeric(row.get(col), errors="coerce")
            if pd.notna(value):
                rows.append({entity_col: label, "Genre": gender_label, "Effectif": value})
    return pd.DataFrame(rows)


def _fb_religion_total_distribution(df, entity_col):
    row = _fb_profile_total_row(df, entity_col)
    if row is None:
        return pd.DataFrame()
    records = []
    for col in FACTBOOK_RELIGION_COLUMNS:
        if col in df.columns:
            value = pd.to_numeric(row.get(col), errors="coerce")
            if pd.notna(value) and value > 0:
                records.append({"Communauté": col, "Effectif": value})
    return pd.DataFrame(records).sort_values("Effectif", ascending=False)


def _fb_nationality_total_distribution(df, year="2024-2025"):
    row = _fb_profile_total_row(df, "Institution")
    if row is None:
        return pd.DataFrame()
    records = []
    mapping = [
        ("Libanais", f"Libanais {year}"),
        ("Double nationalité", f"Double nationalité {year}"),
        ("Étrangers", f"Étrangers {year}"),
    ]
    for label, col in mapping:
        if col in df.columns:
            value = pd.to_numeric(row.get(col), errors="coerce")
            if pd.notna(value):
                records.append({"Nationalité": label, "Effectif": value})
    return pd.DataFrame(records)


def _fb_chart_title(title):
    """Render a clean Factbook chart title outside Plotly to prevent overlap with labels."""
    st.markdown(
        f"""
        <div style="
            color:{USJ_BLUE};
            font-family:Candara, Arial, sans-serif;
            font-size:22px;
            font-weight:900;
            margin:4px 0 8px 0;
            line-height:1.25;
        ">
            {html_escape(title)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _fb_polish_donut(fig, total_value=None, center_label="Total", height=500, legend_y=-0.12):
    """Make demographic donut charts readable: labels outside, strong borders, and clear center total."""
    fig.update_traces(
        textposition="outside",
        texttemplate="<b>%{label}</b><br>%{value:,.0f}<br>%{percent:.1%}",
        textfont=dict(family="Candara, Arial", size=15, color=USJ_TEXT),
        marker=dict(line=dict(color="white", width=2.2)),
        hovertemplate="<b>%{label}</b><br>Effectif: %{value:,.0f}<br>Part: %{percent:.2%}<extra></extra>",
        sort=False,
        pull=0.015,
    )
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        margin=dict(l=90, r=110, t=20, b=90),
        showlegend=True,
        legend=dict(
            orientation="h",
            y=legend_y,
            x=0.5,
            xanchor="center",
            font=dict(family="Candara, Arial", size=13, color=USJ_TEXT),
        ),
        uniformtext_minsize=13,
        uniformtext_mode="show",
        paper_bgcolor="white",
        plot_bgcolor="white",
    )
    if total_value is not None and pd.notna(total_value):
        fig.add_annotation(
            text=f"<b>{center_label}</b><br>{fb_format_number(total_value)}",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            align="center",
            font=dict(family="Candara, Arial", size=16, color=USJ_BLUE),
        )
    return fig


def _fb_render_gender_icon_comparison(total_row):
    gender_df = _fb_gender_summary_from_row(total_row, "2024-2025")
    if gender_df.empty:
        return
    total = gender_df["Effectif"].sum()
    male = gender_df.loc[gender_df["Genre"].str.contains("Garçons"), "Effectif"].sum()
    female = gender_df.loc[gender_df["Genre"].str.contains("Filles"), "Effectif"].sum()
    c1, c2 = st.columns(2)
    with c1:
        _fb_gender_symbol_card("♂", "Garçons", male, male / total * 100 if total else np.nan, USJ_BLUE)
    with c2:
        _fb_gender_symbol_card("♀", "Filles", female, female / total * 100 if total else np.nan, USJ_RED)

    _fb_chart_title("Répartition genre 2024-2025")
    fig = px.pie(
        gender_df,
        names="Genre",
        values="Effectif",
        hole=0.60,
        color="Genre",
        color_discrete_map={"♂ Garçons": USJ_BLUE, "♀ Filles": USJ_RED},
    )
    _fb_polish_donut(fig, total_value=total, center_label="Total", height=500, legend_y=-0.10)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _fb_profile_bar_polish(fig, height=540):
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        title=dict(font=dict(size=22, color=USJ_BLUE), x=0.01),
        margin=dict(l=65, r=95, t=85, b=80),
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="white", font_size=13, font_family="Candara, Arial"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#D9E1EC", automargin=True)
    fig.update_yaxes(gridcolor="#E6ECF3", linecolor="#D9E1EC", automargin=True)
    return fig


def _fb_profile_percentage_table(df, percent_cols):
    percent_cols = set(percent_cols or [])
    if df is not None and not df.empty:
        percent_cols.update([col for col in df.columns if _fb_is_percent_column(col)])
    return render_factbook_table(
        df,
        "Tableau filtré",
        note="Les pourcentages sont affichés avec deux décimales.",
        max_height=620,
        percent_2_dec_cols=percent_cols,
    )


def render_factbook_section5_module():
    """Render the connected Factbook module for Section 5: demographic profile."""
    factbook_file_path, factbook_file_mtime, factbook_file_size = find_factbook_section5_file()

    if factbook_file_path is None:
        st.error("Fichier Excel de la Section 5 du Factbook introuvable. Ajoutez le fichier Excel dans le même dossier que l’application.")
        st.code("FB24-25 5. Profil démographique HS 27-1-2026.xlsx")
        st.stop()

    with st.spinner("Chargement du Factbook - Section 5..."):
        fb = load_factbook_section5(factbook_file_path, factbook_file_mtime, factbook_file_size)

    gender_institution_df = fb["gender_institution"].copy()
    gender_campus_df = fb["gender_campus"].copy()
    gender_level_df = fb["gender_level"].copy()
    religion_institution_df = fb["religion_institution"].copy()
    religion_campus_df = fb["religion_campus"].copy()
    religion_level_df = fb["religion_level"].copy()
    nationality_df = fb["nationality_institution"].copy()

    header_left, header_right = st.columns([4.5, 1.5])
    with header_left:
        st.markdown(
            f"""
            <h1 style="color:{USJ_BLUE}; margin-bottom:18px; font-family:Candara, Arial, sans-serif;">
                Factbook USJ 2024-2025
            </h1>
            """,
            unsafe_allow_html=True,
        )
        header_button_cols = st.columns([1.1, 3.5])
        with header_button_cols[0]:
            if st.button("← Sections Factbook", key="back_to_factbook_cover_from_section5", use_container_width=True):
                st.session_state["selected_factbook_section"] = None
                st.rerun()
    with header_right:
        st.markdown(_factbook_logo_html(width=350), unsafe_allow_html=True)

    st.markdown(
        f"""
        <h2 style="
            color:{USJ_BLUE};
            margin-top:18px;
            margin-bottom:8px;
            font-family:Candara, Arial, sans-serif;
            font-size:42px;
            font-weight:900;
            line-height:1.15;
        ">
            Section 5 - Profil démographique
        </h2>
        """,
        unsafe_allow_html=True,
    )

    tabs = st.tabs([
        "Synthèse",
        "5.1 Genre",
        "5.2 Communautés religieuses",
        "5.3 Nationalité",
    ])

    with tabs[0]:
        section_header("Synthèse du profil démographique", "Vue institutionnelle des répartitions par genre, communauté religieuse et nationalité.")
        total_row = _fb_profile_total_row(gender_institution_df, "Institution")
        total_2025 = np.nan
        male_2025 = np.nan
        female_2025 = np.nan
        if total_row is not None:
            male_2025 = pd.to_numeric(total_row.get("Garçons 2024-2025"), errors="coerce")
            female_2025 = pd.to_numeric(total_row.get("Filles 2024-2025"), errors="coerce")
            total_2025 = male_2025 + female_2025

        nat_total = _fb_profile_total_row(nationality_df, "Institution")
        foreign_pct = _fb_pct_to_number(nat_total.get("% étrangers 2024-2025")) if nat_total is not None else np.nan
        religion_dist = _fb_religion_total_distribution(religion_institution_df, "Institution")
        top_religion = religion_dist.iloc[0]["Communauté"] if not religion_dist.empty else "NA"

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            insight_card("Total étudiants", fb_format_number(total_2025), "Formations diplômantes 2024-2025", color=USJ_BLUE)
        with k2:
            insight_card("Part filles", f"{(female_2025 / total_2025 * 100):.2f}%" if pd.notna(total_2025) and total_2025 else "NA", "♀ 2024-2025", color=USJ_RED)
        with k3:
            insight_card("Part garçons", f"{(male_2025 / total_2025 * 100):.2f}%" if pd.notna(total_2025) and total_2025 else "NA", "♂ 2024-2025", color=USJ_BLUE_2)
        with k4:
            insight_card("Part étrangers", "NA" if pd.isna(foreign_pct) else f"{foreign_pct:.2f}%", "Nationalité 2024-2025", color=USJ_GOLD)

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        _fb_render_gender_icon_comparison(total_row)

        c1, c2 = st.columns(2)
        with c1:
            if not religion_dist.empty:
                rel = religion_dist.copy()
                religion_height = max(520, 34 * len(rel) + 160)
                fig_rel = px.bar(
                    rel.sort_values("Effectif", ascending=True),
                    x="Effectif",
                    y="Communauté",
                    orientation="h",
                    text="Effectif",
                    title="Toutes les communautés religieuses - 2024-2025",
                    color_discrete_sequence=[USJ_BLUE],
                )
                fig_rel.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=13, color=USJ_TEXT))
                _fb_profile_bar_polish(fig_rel, height=religion_height)
                fig_rel.update_layout(showlegend=False, margin=dict(l=165, r=95, t=85, b=55))
                st.plotly_chart(fig_rel, use_container_width=True, config={"displayModeBar": False})
        with c2:
            nat_dist = _fb_nationality_total_distribution(nationality_df, "2024-2025")
            if not nat_dist.empty:
                _fb_chart_title("Répartition par nationalité - 2024-2025")
                nat_chart = nat_dist.copy()
                nat_total = pd.to_numeric(nat_chart["Effectif"], errors="coerce").sum()
                nat_chart["Part"] = np.where(nat_total > 0, pd.to_numeric(nat_chart["Effectif"], errors="coerce") / nat_total * 100, np.nan)
                nat_chart["Libellé"] = nat_chart.apply(
                    lambda row: f"{fb_format_number(row['Effectif'])} ({row['Part']:.1f}%)" if pd.notna(row.get("Part")) else fb_format_number(row.get("Effectif")),
                    axis=1,
                )
                fig_nat = px.bar(
                    nat_chart.sort_values("Effectif", ascending=True),
                    x="Effectif",
                    y="Nationalité",
                    orientation="h",
                    text="Libellé",
                    color="Nationalité",
                    color_discrete_map={"Libanais": USJ_BLUE, "Double nationalité": USJ_RED, "Étrangers": USJ_GOLD},
                    title=None,
                )
                fig_nat.update_traces(textposition="outside", cliponaxis=False, textfont=dict(size=15, color=USJ_TEXT), hovertemplate="<b>%{y}</b><br>Effectif: %{x:,.0f}<extra></extra>")
                _fb_profile_bar_polish(fig_nat, height=430)
                fig_nat.update_layout(showlegend=False, margin=dict(l=150, r=140, t=30, b=65), xaxis_title="Effectif", yaxis_title="")
                st.plotly_chart(fig_nat, use_container_width=True, config={"displayModeBar": False})

    with tabs[1]:
        section_header(FACTBOOK_SECTION5_TITLES["5.1"], "Comparaison dynamique des étudiants par genre. Les symboles distinguent les étudiantes et les étudiants.")
        sub_tabs = st.tabs(["Par institution", "Par campus", "Par niveau académique"])

        with sub_tabs[0]:
            filtered = gender_institution_df.copy()
            f1, f2, f3 = st.columns([1.4, 1.2, 1])
            with f1:
                champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key="fb_s5_gender_inst_champ")
            if champ != "Tous":
                filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
            with f2:
                acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key="fb_s5_gender_inst_acr")
            if acronyme != "Tous":
                filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]
            with f3:
                year = st.selectbox("Année", FACTBOOK_PROFILE_YEARS[::-1], key="fb_s5_gender_inst_year")

            rows = _fb_not_total_profile_rows(filtered, "Institution")
            if not rows.empty:
                rows["Total"] = pd.to_numeric(rows.get(f"Total {year}"), errors="coerce")
                top = rows.dropna(subset=["Total"]).sort_values("Total", ascending=False).head(15)
                long_df = _fb_gender_long(top, "Institution", year)
                if not long_df.empty:
                    fig = px.bar(
                        long_df,
                        x="Effectif",
                        y="Institution",
                        color="Genre",
                        orientation="h",
                        text="Effectif",
                        barmode="stack",
                        title=f"Top institutions par genre - {year}",
                        color_discrete_map={"♂ Garçons": USJ_BLUE, "♀ Filles": USJ_RED},
                    )
                    fig.update_traces(texttemplate="%{text:,.0f}", textposition="inside", insidetextanchor="middle", textfont=dict(size=13, color="white", family="Candara, Arial"))
                    _fb_profile_bar_polish(fig, height=max(520, 34 * len(top) + 180))
                    fig.update_layout(margin=dict(l=320, r=90, t=90, b=70))
                    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            _fb_profile_percentage_table(filtered, [f"% garçons {year}", f"% filles {year}"])

        with sub_tabs[1]:
            year = st.selectbox("Année", FACTBOOK_PROFILE_YEARS[::-1], key="fb_s5_gender_campus_year")
            campus_totals = gender_campus_df[gender_campus_df["Institution"].astype(str).str.strip().eq("Total")].copy()
            if not campus_totals.empty:
                long_campus = _fb_gender_long(campus_totals, "Campus", year)
                fig = px.bar(
                    long_campus,
                    x="Campus",
                    y="Effectif",
                    color="Genre",
                    text="Effectif",
                    barmode="group",
                    title=f"Répartition genre par campus - {year}",
                    color_discrete_map={"♂ Garçons": USJ_BLUE, "♀ Filles": USJ_RED},
                )
                fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=13, color=USJ_TEXT))
                _fb_profile_bar_polish(fig, height=520)
                fig.update_layout(xaxis_tickangle=-20, margin=dict(l=60, r=90, t=90, b=115))
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            _fb_profile_percentage_table(gender_campus_df, [f"% garçons {year}", f"% filles {year}"])

        with sub_tabs[2]:
            year = st.selectbox("Année", FACTBOOK_PROFILE_YEARS[::-1], key="fb_s5_gender_level_year")
            level_rows = _fb_not_total_profile_rows(gender_level_df, "Niveau académique")
            long_level = _fb_gender_long(level_rows, "Niveau académique", year)
            if not long_level.empty:
                fig = px.bar(
                    long_level,
                    x="Niveau académique",
                    y="Effectif",
                    color="Genre",
                    text="Effectif",
                    barmode="stack",
                    title=f"Répartition genre par niveau académique - {year}",
                    color_discrete_map={"♂ Garçons": USJ_BLUE, "♀ Filles": USJ_RED},
                )
                fig.update_traces(texttemplate="%{text:,.0f}", textposition="inside", textfont=dict(size=13, color="white", family="Candara, Arial"))
                _fb_profile_bar_polish(fig, height=560)
                fig.update_layout(xaxis_tickangle=-25, margin=dict(l=60, r=90, t=90, b=145))
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            _fb_profile_percentage_table(gender_level_df, [f"% garçons {year}", f"% filles {year}"])

    with tabs[2]:
        section_header(FACTBOOK_SECTION5_TITLES["5.2"], "Lecture des communautés religieuses par institution, campus et niveau académique.")

        # The religion sheets in the current Factbook contain the 2024-2025 distribution.
        # A year selector is still displayed for consistency with the other Section 5 tabs
        # and to make the selected reference year explicit to users.
        rel_tabs = st.tabs(["Par institution", "Par campus", "Par niveau académique"])

        with rel_tabs[0]:
            filtered = religion_institution_df.copy()
            f1, f2 = st.columns(2)
            with f1:
                champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key="fb_s5_rel_inst_champ")
            if champ != "Tous":
                filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
            with f2:
                acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key="fb_s5_rel_inst_acr")
            if acronyme != "Tous":
                filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]

            rel_dist = _fb_religion_total_distribution(filtered, "Institution")
            if not rel_dist.empty:
                fig = px.bar(
                    rel_dist.sort_values("Effectif", ascending=True),
                    x="Effectif",
                    y="Communauté",
                    orientation="h",
                    text="Effectif",
                    title="Distribution des communautés religieuses - institutions filtrées",
                    color_discrete_sequence=[USJ_BLUE],
                )
                fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=13, color=USJ_TEXT))
                _fb_profile_bar_polish(fig, height=max(520, 34 * len(rel_dist) + 170))
                fig.update_layout(showlegend=False, margin=dict(l=170, r=95, t=90, b=70))
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            render_factbook_table(filtered, FACTBOOK_SECTION5_TITLES["5.2.1"], max_height=620)

        with rel_tabs[1]:
            filtered = religion_campus_df.copy()
            campus = st.selectbox("Campus", filter_options(filtered, "Campus"), key="fb_s5_rel_campus")
            if campus != "Tous":
                filtered = filtered[filtered["Campus"].astype(str) == campus]
            rel_dist = _fb_religion_total_distribution(filtered, "Institution")
            if not rel_dist.empty:
                fig = px.bar(
                    rel_dist.sort_values("Effectif", ascending=True),
                    x="Effectif",
                    y="Communauté",
                    orientation="h",
                    text="Effectif",
                    title="Distribution des communautés religieuses - campus filtré",
                    color_discrete_sequence=[USJ_BLUE_2],
                )
                fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=13, color=USJ_TEXT))
                _fb_profile_bar_polish(fig, height=max(520, 34 * len(rel_dist) + 170))
                fig.update_layout(showlegend=False, margin=dict(l=170, r=95, t=90, b=70))
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            render_factbook_table(filtered, FACTBOOK_SECTION5_TITLES["5.2.2"], max_height=620)

        with rel_tabs[2]:
            level_rows = _fb_not_total_profile_rows(religion_level_df, "Niveau académique")
            matrix_cols = [col for col in FACTBOOK_RELIGION_COLUMNS if col in level_rows.columns]
            if matrix_cols:
                heatmap_data = level_rows.set_index("Niveau académique")[matrix_cols].apply(pd.to_numeric, errors="coerce")
                heatmap_data = heatmap_data.loc[:, heatmap_data.sum(axis=0, skipna=True) > 0]
                fig_heat = go.Figure(data=go.Heatmap(
                    z=heatmap_data.values,
                    x=heatmap_data.columns.tolist(),
                    y=heatmap_data.index.tolist(),
                    colorscale=[[0.0, "#DCE6FF"], [0.35, "#A8B8EA"], [0.70, "#4D5EA9"], [1.0, USJ_BLUE]],
                    xgap=1,
                    ygap=1,
                    text=heatmap_data.apply(lambda col: col.map(lambda v: "" if pd.isna(v) else fb_format_number(v))).values,
                    texttemplate="%{text}",
                    hovertemplate="<b>%{y}</b><br>Communauté: %{x}<br>Effectif: %{z:,.0f}<extra></extra>",
                    colorbar=dict(title="Effectifs"),
                ))
                fig_heat.update_layout(
                    title=dict(text="Communautés religieuses par niveau académique", x=0.01, font=dict(size=22, color=USJ_BLUE, family="Candara, Arial")),
                    height=560,
                    template="plotly_white",
                    font=dict(family="Candara, Arial", size=13, color=USJ_TEXT),
                    margin=dict(l=270, r=90, t=90, b=115),
                )
                fig_heat.update_xaxes(tickangle=-35, automargin=True)
                fig_heat.update_yaxes(automargin=True)
                st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})
            render_factbook_table(religion_level_df, FACTBOOK_SECTION5_TITLES["5.2.3"], max_height=620)

    with tabs[3]:
        section_header(FACTBOOK_SECTION5_TITLES["5.3"], "Lecture de la nationalité déclarée par institution et évolution de la part des étudiants étrangers.")
        filtered = nationality_df.copy()
        f1, f2, f3 = st.columns([1.4, 1.2, 1])
        with f1:
            champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key="fb_s5_nat_champ")
        if champ != "Tous":
            filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
        with f2:
            acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key="fb_s5_nat_acr")
        if acronyme != "Tous":
            filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]
        with f3:
            year = st.selectbox("Année", FACTBOOK_PROFILE_YEARS[::-1], key="fb_s5_nat_year")

        nat_dist = _fb_nationality_total_distribution(filtered, year)
        if not nat_dist.empty:
            fig = px.bar(
                nat_dist,
                x="Nationalité",
                y="Effectif",
                text="Effectif",
                title=f"Répartition par nationalité - {year}",
                color="Nationalité",
                color_discrete_sequence=[USJ_BLUE, USJ_RED, USJ_GOLD],
            )
            fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=14, color=USJ_TEXT))
            _fb_profile_bar_polish(fig, height=450)
            fig.update_layout(showlegend=False, margin=dict(l=60, r=90, t=90, b=70))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        rows = _fb_not_total_profile_rows(filtered, "Institution")
        pct_col = f"% étrangers {year}"
        if pct_col in rows.columns:
            rows["% étrangers"] = rows[pct_col].map(_fb_pct_to_number)
            top_foreign = rows.dropna(subset=["% étrangers"]).sort_values(["% étrangers", f"Étrangers {year}"], ascending=[False, False]).head(20)
            if not top_foreign.empty:
                fig_top = px.bar(
                    top_foreign.sort_values("% étrangers", ascending=True),
                    x="% étrangers",
                    y="Institution",
                    orientation="h",
                    text="% étrangers",
                    title=f"Top institutions selon la part d’étudiants étrangers - {year}",
                    color_discrete_sequence=[USJ_BLUE],
                )
                fig_top.update_traces(text=[f"{v:.2f}%" for v in top_foreign.sort_values("% étrangers", ascending=True)["% étrangers"]], texttemplate="%{text}", textposition="outside", cliponaxis=False, textfont=dict(size=13, color=USJ_TEXT))
                fig_top.update_layout(xaxis=dict(ticksuffix="%", range=[0, max(5, top_foreign["% étrangers"].max() * 1.18)]), yaxis_title="", xaxis_title="% étrangers")
                _fb_profile_bar_polish(fig_top, height=max(560, 32 * len(top_foreign) + 190))
                fig_top.update_layout(showlegend=False, margin=dict(l=350, r=95, t=90, b=70))
                st.plotly_chart(fig_top, use_container_width=True, config={"displayModeBar": False})

        percent_cols = [col for col in nationality_df.columns if str(col).startswith("% étrangers")]
        render_factbook_table(
            filtered,
            FACTBOOK_SECTION5_TITLES["5.3"],
            note="LB = libanais; LB+Et = double nationalité; Et = étranger.",
            max_height=620,
            percent_2_dec_cols=percent_cols,
        )

    st.markdown(
        f"""
        <div style="
            margin-top:35px;
            padding:15px;
            background-color:{USJ_BLUE};
            color:white;
            border-radius:14px;
            text-align:center;
            font-size:14px;
            box-shadow:0 4px 14px rgba(0,0,0,0.08);
            font-family:Candara, Arial, sans-serif;
        ">
            Université Saint-Joseph de Beyrouth - Factbook 2024-2025 - Section 5
        </div>
        """,
        unsafe_allow_html=True,
    )


def _factbook_logo_html(width=320):
    """Return a local logo as inline HTML, matching the Exit Survey header style."""
    candidates = ["LogoUAQ.png", "USJ LOGO 150.png", "usj_logo.png"]
    for logo_path in candidates:
        if os.path.exists(logo_path):
            try:
                with open(logo_path, "rb") as fh:
                    encoded_logo = base64.b64encode(fh.read()).decode("utf-8")
                return f"<img src='data:image/png;base64,{encoded_logo}' style='max-width:{width}px;width:100%;height:auto;' alt='USJ UAQ logo' />"
            except Exception:
                pass
    return f"<div style='font-family:Candara, Arial, sans-serif;color:{USJ_BLUE};font-weight:900;font-size:30px;'>USJ · UAQ</div>"



# =====================================================
# Factbook Section 6 helpers
# =====================================================

FACTBOOK_SECTION6_FILE_CANDIDATES = [
    "FB24-25 6. Admission commune HS 27-1-2026 No Figure.xlsx",
    "FB24-25 6. Admission commune HS 27-1-2026.xlsx",
    "Factbook_Admission_Commune_2024_2025.xlsx",
    "Factbook_Section6_Admission_Commune.xlsx",
]

FACTBOOK_SECTION6_YEARS = [str(year) for year in range(2011, 2026)]

FACTBOOK_SECTION6_TITLES = {
    "6": "6. Admission commune : 1er cycle d'une formation",
    "6.1": "6.1. Statistiques globales USJ",
    "6.2": "6.2. Statistiques par institution : Candidats inscrits",
    "6.3": "6.3. Statistiques par programme / Langue d'enseignement / Campus : Candidats inscrits",
}


def find_factbook_section6_file():
    """Find the Section 6 Factbook Excel file without touching the other Factbook files."""
    for file_name in FACTBOOK_SECTION6_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    for file_name in os.listdir("."):
        lower = file_name.lower()
        if lower.endswith((".xlsx", ".xls")) and "admission" in lower and "commune" in lower:
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    return None, None, None


def _fb_year_label(value):
    if _fb_is_blank(value):
        return None
    try:
        return str(int(float(value)))
    except Exception:
        return str(value).strip()


def _fb_parse_section6_global(file_path):
    raw = pd.read_excel(file_path, sheet_name="6.1. Statistiques USJ", header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    years = [_fb_year_label(v) for v in raw.iloc[2, 1:16].tolist()]
    years = [year for year in years if year]
    columns = ["Indicateur"] + years + ["% Var n:n-1"]

    df = raw.iloc[4:9, 0:len(columns)].copy()
    df.columns = columns
    df = _fb_clean_dataframe(df)
    for col in years + ["% Var n:n-1"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _fb_parse_section6_by_institution(file_path):
    raw = pd.read_excel(file_path, sheet_name="6.2. Statistiques par Inst", header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    years = [_fb_year_label(v) for v in raw.iloc[1, 3:18].tolist()]
    years = [year for year in years if year]
    columns = ["Champ disciplinaire", "Acronyme", "Institution"] + years

    df = raw.iloc[4:, 0:len(columns)].copy()
    df.columns = columns
    df = _fb_clean_dataframe(df)
    if "Institution" in df.columns:
        df = df[~df["Institution"].astype(str).str.startswith("*", na=False)].copy()
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])
    for col in years:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _fb_parse_section6_by_programme(file_path):
    raw = pd.read_excel(file_path, sheet_name="6.3. Statistiques par programme", header=None)
    raw = _fb_apply_cell_function(raw, _fb_clean_cell)

    years = [_fb_year_label(v) for v in raw.iloc[1, 4:19].tolist()]
    years = [year for year in years if year]
    columns = ["Champ disciplinaire", "Acronyme", "Programme", "Crédits"] + years

    df = raw.iloc[4:, 0:len(columns)].copy()
    df.columns = columns
    df = _fb_clean_dataframe(df)
    if "Programme" in df.columns:
        df = df[~df["Programme"].astype(str).str.startswith("*", na=False)].copy()
    df = _fb_fill_metadata(df, ["Champ disciplinaire"])
    if "Crédits" in df.columns:
        df["Crédits"] = pd.to_numeric(df["Crédits"], errors="coerce")
    for col in years:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_factbook_section6(file_path, file_mtime, file_size):
    """Load only Section 6 of the Factbook from the provided Excel workbook."""
    return {
        "global": _fb_parse_section6_global(file_path),
        "institution": _fb_parse_section6_by_institution(file_path),
        "programme": _fb_parse_section6_by_programme(file_path),
    }


def _fb_section6_row_value(global_df, indicator, year):
    if global_df is None or global_df.empty or "Indicateur" not in global_df.columns or year not in global_df.columns:
        return np.nan
    mask = global_df["Indicateur"].astype(str).str.strip().eq(indicator)
    if not mask.any():
        return np.nan
    return pd.to_numeric(global_df.loc[mask, year].iloc[0], errors="coerce")


def _fb_section6_global_table(global_df):
    """Return a display-ready Section 6 global table without pandas dtype assignment issues."""
    if global_df is None or global_df.empty:
        return pd.DataFrame()

    table = global_df.copy().astype(object)
    years = [year for year in FACTBOOK_SECTION6_YEARS if year in table.columns]
    if "Indicateur" in table.columns:
        rate_mask = table["Indicateur"].astype(str).str.startswith("%", na=False)
    else:
        rate_mask = pd.Series(False, index=table.index)

    for col in years + ["% Var n:n-1"]:
        if col not in table.columns:
            continue

        formatted_values = []
        for idx, value in table[col].items():
            numeric_value = pd.to_numeric(value, errors="coerce")
            if pd.isna(numeric_value):
                formatted_values.append("")
            elif bool(rate_mask.loc[idx]) or col == "% Var n:n-1":
                pct_value = float(numeric_value) * 100 if abs(float(numeric_value)) <= 1.5 else float(numeric_value)
                formatted_values.append(f"{pct_value:.2f}%")
            else:
                formatted_values.append(fb_format_number(numeric_value, digits=0))

        table.loc[:, col] = pd.Series(formatted_values, index=table.index, dtype=object)

    return table


def _fb_section6_is_total(label):
    return str(label).strip().upper().replace("\u00a0", " ") == "TOTAL"


def _fb_section6_non_total_rows(df, label_col):
    if df is None or df.empty or label_col not in df.columns:
        return pd.DataFrame()
    return df[~df[label_col].astype(str).map(_fb_section6_is_total)].copy()


def _fb_section6_label(row, name_col):
    acronym = row.get("Acronyme", np.nan)
    name = row.get(name_col, "")
    if _fb_is_blank(acronym):
        return str(name)
    return f"{name} - {acronym}"


def _fb_section6_admission_heatmap(matrix, title, value_title="Effectif"):
    """Clear Section 6 heatmap for long admission time series.

    Section 6 has 15 cohorts (2011-2025). The previous annotation-based
    heatmap became unreadable because the year labels were interpreted as a
    numeric axis and the annotations collapsed. This version forces a
    categorical x-axis and uses Plotly native cell text, which is stable in
    Streamlit.
    """
    if matrix is None or matrix.empty:
        return

    matrix = matrix.apply(pd.to_numeric, errors="coerce").dropna(how="all")
    if matrix.empty:
        return

    text_matrix = matrix.map(lambda value: "" if pd.isna(value) else fb_format_number(value, digits=0))

    fig = go.Figure(
        data=go.Heatmap(
            z=matrix.to_numpy(dtype=float),
            x=[str(col) for col in matrix.columns.tolist()],
            y=[str(idx) for idx in matrix.index.tolist()],
            text=text_matrix.to_numpy(),
            texttemplate="%{text}",
            textfont=dict(family="Candara, Arial", size=12, color=USJ_BLUE),
            colorscale=[
                [0.00, "#E7EDFF"],
                [0.25, "#D3DCF9"],
                [0.55, "#B5C2EF"],
                [0.78, "#8EA0DE"],
                [1.00, "#6F80C1"],
            ],
            colorbar=dict(title=value_title),
            hovertemplate="%{y}<br>%{x}: %{z:,.0f}<extra></extra>",
            xgap=1,
            ygap=1,
        )
    )
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=20, color=USJ_BLUE, family="Candara, Arial")),
        template="plotly_white",
        height=max(390, 58 * len(matrix.index) + 150),
        margin=dict(l=230, r=80, t=100, b=50),
        font=dict(family="Candara, Arial", color=USJ_TEXT),
        paper_bgcolor="white",
        plot_bgcolor="white",
    )
    fig.update_xaxes(type="category", side="top", title=None, automargin=True, tickangle=0)
    fig.update_yaxes(type="category", title=None, automargin=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _fb_section6_rate_heatmap(rate_df, title):
    """Clear Section 6 rate heatmap for admission/conversion percentages."""
    if rate_df is None or rate_df.empty:
        return

    matrix = rate_df.apply(pd.to_numeric, errors="coerce").dropna(how="all")
    if matrix.empty:
        return

    z = matrix.map(lambda value: np.nan if pd.isna(value) else (float(value) * 100 if abs(float(value)) <= 1.5 else float(value)))
    text_matrix = z.map(lambda value: "" if pd.isna(value) else f"{float(value):.2f}%")

    fig = go.Figure(
        data=go.Heatmap(
            z=z.to_numpy(dtype=float),
            x=[str(col) for col in z.columns.tolist()],
            y=[str(idx) for idx in z.index.tolist()],
            text=text_matrix.to_numpy(),
            texttemplate="%{text}",
            textfont=dict(family="Candara, Arial", size=12, color=USJ_BLUE),
            colorscale=[
                [0.00, "#E7EDFF"],
                [0.25, "#D3DCF9"],
                [0.55, "#B5C2EF"],
                [0.78, "#8EA0DE"],
                [1.00, "#6F80C1"],
            ],
            colorbar=dict(title="Taux"),
            hovertemplate="%{y}<br>%{x}: %{z:.2f}%<extra></extra>",
            xgap=1,
            ygap=1,
        )
    )
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=20, color=USJ_BLUE, family="Candara, Arial")),
        template="plotly_white",
        height=max(360, 70 * len(matrix.index) + 150),
        margin=dict(l=190, r=80, t=100, b=50),
        font=dict(family="Candara, Arial", color=USJ_TEXT),
        paper_bgcolor="white",
        plot_bgcolor="white",
    )
    fig.update_xaxes(type="category", side="top", title=None, automargin=True, tickangle=0)
    fig.update_yaxes(type="category", title=None, automargin=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _fb_section6_top_bar(df, label_col, value_col, title, top_n=25):
    if df is None or df.empty or value_col not in df.columns or label_col not in df.columns:
        return
    chart_df = df.copy()
    chart_df = chart_df.dropna(subset=[value_col]).copy()
    if chart_df.empty:
        return
    chart_df[value_col] = pd.to_numeric(chart_df[value_col], errors="coerce")
    chart_df = chart_df.dropna(subset=[value_col])
    if chart_df.empty:
        return
    chart_df["Libellé"] = chart_df.apply(lambda row: _fb_section6_label(row, label_col), axis=1)
    # Keep the Top N highest values, then order the horizontal axis so the highest item appears first/top.
    chart_df = chart_df.sort_values([value_col, "Libellé"], ascending=[False, True]).head(top_n).copy()
    y_order = chart_df.sort_values([value_col, "Libellé"], ascending=[True, False])["Libellé"].tolist()
    fig = px.bar(
        chart_df,
        x=value_col,
        y="Libellé",
        orientation="h",
        text=value_col,
        color="Champ disciplinaire" if "Champ disciplinaire" in chart_df.columns else None,
        color_discrete_sequence=PLOTLY_SEQ,
        title=title,
        hover_data={"Champ disciplinaire": True, "Acronyme": True, value_col: ":,.0f"} if "Champ disciplinaire" in chart_df.columns else None,
    )
    fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=14, color=USJ_TEXT))
    theme_layout(fig, height=max(520, 28 * len(chart_df) + 190), showlegend=True)
    fb_polish_horizontal_bar(fig, chart_df, value_col, left_margin=420, right_margin=130, bottom_margin=120, showlegend=True)
    fig.update_xaxes(title="Candidats inscrits")
    fig.update_yaxes(
        title=None,
        automargin=True,
        categoryorder="array",
        categoryarray=y_order,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _fb_section6_single_line_chart(global_df, indicator, years, title, color):
    """Clear full-width line chart for one Section 6 global indicator."""
    if global_df is None or global_df.empty or not years:
        return

    chart_df = pd.DataFrame({
        "Année": [str(year) for year in years],
        "Valeur": [_fb_section6_row_value(global_df, indicator, year) for year in years],
    })
    chart_df["Valeur"] = pd.to_numeric(chart_df["Valeur"], errors="coerce")
    chart_df = chart_df.dropna(subset=["Valeur"]).copy()
    if chart_df.empty:
        return

    max_value = chart_df["Valeur"].max()
    y_top = max_value * 1.16 if pd.notna(max_value) and max_value > 0 else 1

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=chart_df["Année"],
            y=chart_df["Valeur"],
            mode="lines+markers+text",
            line=dict(color=color, width=4, shape="spline"),
            marker=dict(size=10, color=color, line=dict(color="white", width=2)),
            text=[fb_format_number(value, digits=0) for value in chart_df["Valeur"]],
            textposition="top center",
            textfont=dict(size=14, color=USJ_TEXT, family="Candara, Arial"),
            hovertemplate=f"<b>{title}</b><br>Année: %{{x}}<br>Effectif: %{{y:,.0f}}<extra></extra>",
            showlegend=False,
        )
    )
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=22, color=USJ_BLUE, family="Candara, Arial")),
        template="plotly_white",
        height=430,
        margin=dict(l=65, r=45, t=80, b=70),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
        hovermode="x unified",
    )
    fig.update_xaxes(
        title="Année",
        type="category",
        tickangle=0,
        automargin=True,
        showgrid=False,
        linecolor="#D9E1EC",
    )
    fig.update_yaxes(
        title="Effectif",
        range=[0, y_top],
        automargin=True,
        gridcolor="rgba(46,57,122,0.12)",
        linecolor="#D9E1EC",
        zeroline=False,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_factbook_section6_module():
    """Render the connected Factbook module for Section 6: admission commune."""
    factbook_file_path, factbook_file_mtime, factbook_file_size = find_factbook_section6_file()

    if factbook_file_path is None:
        st.error("Fichier Excel de la Section 6 du Factbook introuvable. Ajoutez le fichier Excel dans le même dossier que l’application.")
        return

    with st.spinner("Chargement du Factbook - Section 6..."):
        fb = load_factbook_section6(factbook_file_path, factbook_file_mtime, factbook_file_size)

    global_df = fb.get("global", pd.DataFrame())
    institution_df = fb.get("institution", pd.DataFrame())
    programme_df = fb.get("programme", pd.DataFrame())
    year_options = [year for year in FACTBOOK_SECTION6_YEARS if year in global_df.columns]
    latest_year = year_options[-1] if year_options else "2025"

    header_cols = st.columns([4.7, 1.3])
    with header_cols[0]:
        st.markdown(
            f"""
            <div style="font-family:Candara, Arial, sans-serif; color:{USJ_BLUE}; font-size:46px; font-weight:900; line-height:1.05; margin-bottom:10px;">
                Factbook USJ 2024-2025
            </div>
            """,
            unsafe_allow_html=True,
        )
    with header_cols[1]:
        st.markdown(_factbook_logo_html(width=280), unsafe_allow_html=True)

    if st.button("← Sections Factbook", key="back_to_factbook_cover_from_section6", use_container_width=True):
        st.session_state["selected_factbook_section"] = None
        st.rerun()

    st.markdown(
        f"""
        <div style="font-family:Candara, Arial, sans-serif;color:{USJ_BLUE};font-weight:900;font-size:38px;line-height:1.15;margin:22px 0 18px 0;">
            Section 6 - Admission commune
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_synthese, tab_institution, tab_programme = st.tabs([
        "Synthèse",
        "6.2 Par institution",
        "6.3 Par programme",
    ])

    with tab_synthese:
        section_header(FACTBOOK_SECTION6_TITLES["6.1"], "Vue dynamique des candidatures, admissions et inscriptions au 1er cycle.")
        candidates = _fb_section6_row_value(global_df, "Candidats", latest_year)
        admitted = _fb_section6_row_value(global_df, "Candidats Admis", latest_year)
        enrolled = _fb_section6_row_value(global_df, "Candidats Inscrits", latest_year)
        admission_rate = _fb_section6_row_value(global_df, "% Admis / Candidats", latest_year)
        enrollment_rate = _fb_section6_row_value(global_df, "% Inscrits / Admis", latest_year)

        kpi_cols = st.columns(5)
        with kpi_cols[0]:
            insight_card("Candidats", fb_format_number(candidates), f"Cohorte {latest_year}", color=USJ_BLUE)
        with kpi_cols[1]:
            insight_card("Candidats admis", fb_format_number(admitted), f"Cohorte {latest_year}", color=USJ_BLUE_2)
        with kpi_cols[2]:
            insight_card("Candidats inscrits", fb_format_number(enrolled), f"Cohorte {latest_year}", color=USJ_RED)
        with kpi_cols[3]:
            insight_card("% admis / candidats", fb_format_pct(admission_rate), f"Cohorte {latest_year}", color=USJ_GREEN)
        with kpi_cols[4]:
            insight_card("% inscrits / admis", fb_format_pct(enrollment_rate), f"Cohorte {latest_year}", color=USJ_GOLD)

        if not global_df.empty:
            st.markdown(
                f"""
                <div style="font-family:Candara, Arial, sans-serif;color:{USJ_BLUE};font-weight:900;font-size:28px;line-height:1.2;margin:16px 0 8px 0;">Évolution globale des candidats, admis et inscrits</div>
                """,
                unsafe_allow_html=True,
            )
            _fb_section6_single_line_chart(global_df, "Candidats", year_options, "Candidats", USJ_BLUE)
            _fb_section6_single_line_chart(global_df, "Candidats Admis", year_options, "Candidats admis", USJ_BLUE_2)
            _fb_section6_single_line_chart(global_df, "Candidats Inscrits", year_options, "Candidats inscrits", USJ_RED)

            rate_rows = global_df[global_df["Indicateur"].astype(str).str.startswith("%", na=False)].copy()
            rate_matrix = rate_rows.set_index("Indicateur")[[year for year in year_options if year in rate_rows.columns]]
            _fb_section6_rate_heatmap(rate_matrix, "Évolution des taux d’admission et de conversion")

        render_factbook_table(
            _fb_section6_global_table(global_df),
            FACTBOOK_SECTION6_TITLES["6.1"],
            note="Les taux sont affichés en pourcentage. La cohorte 2025-2026 est indiquée sans l’admission au semestre 2.",
            max_height=420,
        )

    with tab_institution:
        section_header(FACTBOOK_SECTION6_TITLES["6.2"], "Lecture des candidats inscrits par institution et champ disciplinaire.")
        filtered = _fb_section6_non_total_rows(institution_df, "Institution")
        filter_cols = st.columns(3)
        with filter_cols[0]:
            champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key="fb6_inst_champ")
        with filter_cols[1]:
            acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key="fb6_inst_acronyme")
        with filter_cols[2]:
            year_selected = st.selectbox("Année", year_options, index=len(year_options) - 1 if year_options else 0, key="fb6_inst_year")

        if champ != "Tous":
            filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
        if acronyme != "Tous":
            filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]

        _fb_section6_top_bar(
            filtered,
            "Institution",
            year_selected,
            f"Top institutions selon les candidats inscrits - {year_selected}",
            top_n=25,
        )

        heatmap_source = filtered.dropna(subset=[year_selected]).copy() if year_selected in filtered.columns else filtered.copy()
        if not heatmap_source.empty:
            heatmap_source[year_selected] = pd.to_numeric(heatmap_source[year_selected], errors="coerce")
            heatmap_source["Libellé"] = heatmap_source.apply(lambda row: _fb_section6_label(row, "Institution"), axis=1)
            heatmap_source = heatmap_source.sort_values(year_selected, ascending=False).head(20)
            matrix = heatmap_source.set_index("Libellé")[[year for year in year_options if year in heatmap_source.columns]]
            _fb_section6_admission_heatmap(matrix, "Évolution des candidats inscrits - Top institutions", value_title="Inscrits")

        render_factbook_table(filtered, FACTBOOK_SECTION6_TITLES["6.2"], max_height=620)

    with tab_programme:
        section_header(FACTBOOK_SECTION6_TITLES["6.3"], "Lecture par programme, langue d’enseignement et campus.")
        filtered = _fb_section6_non_total_rows(programme_df, "Programme")
        filter_cols = st.columns(4)
        with filter_cols[0]:
            champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key="fb6_prog_champ")
        with filter_cols[1]:
            acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key="fb6_prog_acronyme")
        with filter_cols[2]:
            year_selected = st.selectbox("Année", year_options, index=len(year_options) - 1 if year_options else 0, key="fb6_prog_year")
        with filter_cols[3]:
            search_text = st.text_input("Recherche programme", key="fb6_prog_search")

        if champ != "Tous":
            filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
        if acronyme != "Tous":
            filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]
        if search_text:
            filtered = filtered[filtered["Programme"].astype(str).str.contains(search_text, case=False, na=False)]

        _fb_section6_top_bar(
            filtered,
            "Programme",
            year_selected,
            f"Top programmes selon les candidats inscrits - {year_selected}",
            top_n=30,
        )

        heatmap_source = filtered.dropna(subset=[year_selected]).copy() if year_selected in filtered.columns else filtered.copy()
        if not heatmap_source.empty:
            heatmap_source[year_selected] = pd.to_numeric(heatmap_source[year_selected], errors="coerce")
            heatmap_source["Libellé"] = heatmap_source.apply(lambda row: _fb_section6_label(row, "Programme"), axis=1)
            heatmap_source = heatmap_source.sort_values(year_selected, ascending=False).head(25)
            matrix = heatmap_source.set_index("Libellé")[[year for year in year_options if year in heatmap_source.columns]]
            _fb_section6_admission_heatmap(matrix, "Évolution des candidats inscrits - Top programmes", value_title="Inscrits")

        render_factbook_table(filtered, FACTBOOK_SECTION6_TITLES["6.3"], max_height=650)

    st.markdown(
        f"""
        <div style='margin-top:26px;color:#667085;font-family:Candara, Arial, sans-serif;font-size:13px;text-align:right;'>
            Université Saint-Joseph de Beyrouth - Factbook 2024-2025 - Section 6
        </div>
        """,
        unsafe_allow_html=True,
    )

def render_factbook_cover():
    """Render a professional Factbook landing page with section-level navigation."""
    section1_path, _, _ = find_factbook_section1_file()
    section2_path, _, _ = find_factbook_section2_file()
    section3_path, _, _ = find_factbook_section3_file()
    section4_path, _, _ = find_factbook_section4_file()
    section5_path, _, _ = find_factbook_section5_file()
    section6_path, _, _ = find_factbook_section6_file()

    active_sections = int(section1_path is not None) + int(section2_path is not None) + int(section3_path is not None) + int(section4_path is not None) + int(section5_path is not None) + int(section6_path is not None)

    sections = [
        {
            "id": "section1",
            "number": "01",
            "label": "Section 1",
            "title": "Effectifs étudiants",
            "text": "Effectifs étudiants, ETP, campus, niveaux académiques, programmes, nouveaux étudiants, langues d’enseignement, DU et certificats.",
            "enabled": section1_path is not None,
            "button": "Ouvrir la Section 1",
        },
        {
            "id": "section2",
            "number": "02",
            "label": "Section 2",
            "title": "Effectifs diplômés",
            "text": "Diplômés par programme, par niveau académique et évolution des diplômés selon les catégories du Factbook.",
            "enabled": section2_path is not None,
            "button": "Ouvrir la Section 2",
        },
        {
            "id": "section3",
            "number": "03",
            "label": "Section 3",
            "title": "Taux de rétention",
            "text": "Suivi des cohortes, maintien des étudiants dans les programmes et évolution du taux de rétention.",
            "enabled": section3_path is not None,
            "button": "Ouvrir la Section 3" if section3_path is not None else "Bientôt disponible",
        },
        {
            "id": "section4",
            "number": "04",
            "label": "Section 4",
            "title": "Taux de diplomation",
            "text": "Diplomation à temps, diplomation à 150% de la durée du programme et indicateurs d’achèvement.",
            "enabled": section4_path is not None,
            "button": "Ouvrir la Section 4" if section4_path is not None else "Bientôt disponible",
        },
        {
            "id": "section5",
            "number": "05",
            "label": "Section 5",
            "title": "Profil démographique",
            "text": "Genre, communautés religieuses, nationalités, institutions, campus et niveaux académiques.",
            "enabled": section5_path is not None,
            "button": "Ouvrir la Section 5" if section5_path is not None else "Bientôt disponible",
        },
        {
            "id": "section6",
            "number": "06",
            "label": "Section 6",
            "title": "Admission commune",
            "text": "Statistiques globales, candidats admis, candidats inscrits, institutions, programmes, langues d’enseignement et campus.",
            "enabled": section6_path is not None,
            "button": "Ouvrir la Section 6" if section6_path is not None else "Bientôt disponible",
        },
    ]

    logo_html = _factbook_logo_html(width=360)

    value_items = [
        ("Pilotage institutionnel", "Transformer les tableaux du Factbook en indicateurs lisibles pour la gouvernance, l’assurance qualité et les responsables académiques."),
        ("Lecture par section", "Organiser les résultats selon la structure officielle du Factbook afin de garder une lecture fidèle au document source."),
        ("Comparaison temporelle", "Visualiser les évolutions annuelles et détecter les tendances, stabilités et ruptures importantes."),
        ("Analyse par programme", "Explorer les résultats par institution, campus, niveau académique, programme et catégorie de formation."),
        ("Aide à la décision", "Identifier rapidement les zones de croissance, de baisse ou de concentration des effectifs pour orienter les décisions."),
        ("Communication qualité", "Préparer des résultats clairs et homogènes pour les réunions, rapports, comités qualité et discussions institutionnelles."),
    ]

    value_cards_html = "".join(
        textwrap.dedent(
            f"""
            <div class='fb-landing-value-card'>
                <div class='fb-landing-value-dot'></div>
                <div class='fb-landing-value-title'>{html_escape(title)}</div>
                <div class='fb-landing-value-text'>{html_escape(text)}</div>
            </div>
            """
        ).strip()
        for title, text in value_items
    )

    content_modules_html = "".join(
        textwrap.dedent(
            f"""
            <div class='fb-landing-module'>
                <div class='fb-landing-module-number'>{html_escape(item['number'])}</div>
                <div>
                    <div class='fb-landing-module-title'>{html_escape(item['label'] + ' - ' + item['title'])}</div>
                    <div class='fb-landing-module-text'>{html_escape(item['text'])}</div>
                </div>
            </div>
            """
        ).strip()
        for item in sections
    )

    landing_html = textwrap.dedent(f"""
    <style>
        .fb-landing-shell {{font-family:Candara, Arial, sans-serif;}}
        .fb-landing-logo-strip {{display:flex;justify-content:flex-end;align-items:center;margin:2px 2px 14px 0;}}
        .fb-landing-logo-strip img {{height:auto;max-height:98px;object-fit:contain;}}
        .fb-landing-hero {{
            position:relative;
            overflow:hidden;
            background:
                radial-gradient(circle at 90% 8%, rgba(199,34,67,0.30), transparent 23%),
                radial-gradient(circle at 73% 82%, rgba(184,164,139,0.32), transparent 31%),
                linear-gradient(135deg, {USJ_BLUE} 0%, #232B69 47%, #151B4F 100%);
            border-radius:34px;
            padding:48px 52px;
            color:white;
            box-shadow:0 22px 52px rgba(35,43,105,0.28);
            margin-top:8px;
            margin-bottom:26px;
        }}
        .fb-landing-hero:after {{content:"";position:absolute;right:-160px;top:-160px;width:420px;height:420px;border-radius:999px;border:1px solid rgba(255,255,255,0.14);}}
        .fb-landing-hero-content {{position:relative;z-index:1;max-width:1160px;}}
        .fb-landing-badge {{display:inline-block;background:rgba(255,255,255,0.14);border:1px solid rgba(255,255,255,0.28);color:white;padding:9px 16px;border-radius:999px;font-size:14px;font-weight:900;margin-bottom:18px;}}
        .fb-landing-kicker {{font-size:15px;font-weight:950;letter-spacing:0.11em;text-transform:uppercase;color:#E8D9C7;margin-bottom:10px;}}
        .fb-landing-title {{font-size:50px;line-height:1.10;font-weight:950;margin:0 0 18px 0;color:white;max-width:1120px;}}
        .fb-landing-subtitle {{font-size:20px;line-height:1.65;max-width:1150px;color:rgba(255,255,255,0.94);margin-bottom:12px;}}
        .fb-landing-strategic-line {{font-size:16px;line-height:1.55;color:#F3E7DA;font-weight:850;margin-bottom:26px;max-width:1080px;}}
        .fb-landing-stat-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;max-width:900px;}}
        .fb-landing-stat {{background:rgba(255,255,255,0.13);border:1px solid rgba(255,255,255,0.23);border-radius:20px;padding:16px 18px;backdrop-filter:blur(8px);}}
        .fb-landing-stat-value {{font-size:28px;font-weight:950;color:white;line-height:1.25;}}
        .fb-landing-stat-label {{font-size:13px;color:rgba(255,255,255,0.84);margin-top:6px;font-weight:750;}}
        .fb-landing-section-grid {{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:22px 0;}}
        .fb-landing-info-panel {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:26px;padding:27px 30px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .fb-landing-info-panel.gold {{border-left:8px solid {USJ_GOLD};}}
        .fb-landing-info-panel.red {{border-left:8px solid {USJ_RED};}}
        .fb-landing-panel-title {{font-size:25px;font-weight:950;color:{USJ_BLUE};margin-bottom:12px;}}
        .fb-landing-panel-text {{font-size:16px;line-height:1.78;color:{USJ_TEXT};}}
        .fb-landing-heading {{color:{USJ_BLUE};font-size:28px;font-weight:950;margin:26px 0 12px 0;}}
        .fb-landing-value-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:18px 0 24px 0;}}
        .fb-landing-value-card {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:22px;padding:22px;min-height:170px;box-shadow:0 8px 22px rgba(35,43,105,0.07);transition:all 0.18s ease;}}
        .fb-landing-value-card:hover {{transform:translateY(-3px);box-shadow:0 14px 30px rgba(35,43,105,0.12);}}
        .fb-landing-value-dot {{width:34px;height:6px;border-radius:999px;background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD});margin-bottom:16px;}}
        .fb-landing-value-title {{color:{USJ_BLUE};font-size:20px;font-weight:950;margin-bottom:9px;}}
        .fb-landing-value-text {{color:#5F6B7A;font-size:15px;line-height:1.58;}}
        .fb-landing-module-panel {{background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFE 100%);border:1px solid #DDE5F0;border-left:8px solid {USJ_BLUE};border-radius:26px;padding:27px 30px;box-shadow:0 10px 28px rgba(35,43,105,0.08);margin:22px 0;}}
        .fb-landing-module-grid {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px;}}
        .fb-landing-module {{display:flex;gap:14px;background:#FFFFFF;border:1px solid #E4EAF4;border-radius:18px;padding:17px 18px;}}
        .fb-landing-module-number {{width:40px;height:40px;border-radius:12px;background:{USJ_BLUE};color:white;font-weight:950;display:flex;align-items:center;justify-content:center;flex:0 0 40px;}}
        .fb-landing-module-title {{font-size:17px;font-weight:950;color:{USJ_BLUE};margin-bottom:5px;}}
        .fb-landing-module-text {{font-size:14px;line-height:1.52;color:#5F6B7A;}}
        .fb-section-card {{
            background:linear-gradient(135deg,#FFFFFF 0%,#F7FAFF 100%);
            border:1px solid #DDE7F6;
            border-radius:22px;
            padding:22px 22px 18px 22px;
            min-height:215px;
            box-shadow:0 10px 28px rgba(0,27,117,0.08);
            font-family:Candara, Arial, sans-serif;
            margin-bottom:12px;
            position:relative;
            overflow:hidden;
        }}
        .fb-section-card:before {{content:"";position:absolute;top:0;left:0;width:8px;height:100%;background:{USJ_BLUE};}}
        .fb-section-card.disabled {{opacity:0.62;}}
        .fb-section-number {{color:{USJ_RED};font-size:15px;font-weight:950;letter-spacing:0.04em;text-transform:uppercase;margin-bottom:8px;}}
        .fb-section-title {{color:{USJ_BLUE};font-size:23px;font-weight:950;line-height:1.18;margin-bottom:8px;}}
        .fb-section-text {{color:#4E5A6E;font-size:14px;line-height:1.45;}}
        .fb-section-status {{display:inline-flex;margin-top:12px;background:{USJ_LIGHT_BLUE};color:{USJ_BLUE};border:1px solid #D8E2F0;border-radius:999px;padding:7px 12px;font-size:12px;font-weight:950;}}
        @media (max-width:900px) {{
            .fb-landing-section-grid, .fb-landing-value-grid, .fb-landing-module-grid, .fb-landing-stat-grid {{grid-template-columns:1fr;}}
            .fb-landing-title {{font-size:36px;}}
        }}
    </style>
    <div class='fb-landing-shell'>
        <div class='fb-landing-logo-strip'>{logo_html}</div>
        <div class='fb-landing-hero'>
            <div class='fb-landing-hero-content'>
                <div class='fb-landing-badge'>Université Saint-Joseph de Beyrouth · Unité Assurance qualité</div>
                <div class='fb-landing-kicker'>FACTBOOK INSTITUTIONNEL 2024-2025</div>
                <div class='fb-landing-title'>Transformez le Factbook USJ en tableau de bord stratégique</div>
                <div class='fb-landing-subtitle'>Une lecture dynamique des données institutionnelles pour suivre les effectifs, les diplômés, la rétention, la diplomation, les profils démographiques et l’admission commune.</div>
                <div class='fb-landing-strategic-line'>Cette interface permet de passer d’un document statique à une exploration claire, filtrable et visuelle des indicateurs clés du Factbook.</div>
                <div class='fb-landing-stat-grid'>
                    <div class='fb-landing-stat'><div class='fb-landing-stat-value'>2024-2025</div><div class='fb-landing-stat-label'>Année du Factbook</div></div>
                    <div class='fb-landing-stat'><div class='fb-landing-stat-value'>6</div><div class='fb-landing-stat-label'>Sections institutionnelles</div></div>
                    <div class='fb-landing-stat'><div class='fb-landing-stat-value'>{active_sections}</div><div class='fb-landing-stat-label'>Sections connectées actuellement</div></div>
                </div>
            </div>
        </div>
        <div class='fb-landing-section-grid'>
            <div class='fb-landing-info-panel gold'>
                <div class='fb-landing-panel-title'>Pourquoi le Factbook est stratégique ?</div>
                <div class='fb-landing-panel-text'>Le Factbook consolide les données essentielles de l’Université. En version dynamique, il facilite la lecture des tendances, la comparaison entre années, campus, niveaux et programmes, et la préparation des décisions institutionnelles fondées sur des indicateurs vérifiables.</div>
            </div>
            <div class='fb-landing-info-panel red'>
                <div class='fb-landing-panel-title'>Ce qu’il permet de décider</div>
                <div class='fb-landing-panel-text'>Il aide à identifier les progressions, les baisses, les concentrations d’effectifs, les évolutions des diplômés et les indicateurs nécessitant un suivi. Les résultats deviennent directement exploitables pour les réunions, les rapports qualité et le pilotage académique.</div>
            </div>
        </div>
        <div class='fb-landing-heading'>Valeur ajoutée pour l’USJ</div>
        <div class='fb-landing-value-grid'>{value_cards_html}</div>
        <div class='fb-landing-module-panel'>
            <div class='fb-landing-panel-title'>Ce que contient le Factbook</div>
            <div class='fb-landing-panel-text'>Les six sections du Factbook sont intégrées progressivement. Chaque section sera accessible séparément afin de garder une lecture claire, proche de la structure du fichier Excel source.</div>
            <div class='fb-landing-module-grid'>{content_modules_html}</div>
        </div>
    </div>
    """).strip()
    st.html(landing_html)

    # Navigation cards with real Streamlit buttons.
    for start in range(0, len(sections), 3):
        cols = st.columns(3)
        for col, item in zip(cols, sections[start:start + 3]):
            with col:
                disabled_class = " disabled" if not item["enabled"] else ""
                status = "Connectée" if item["enabled"] else "À connecter"
                st.markdown(
                    textwrap.dedent(
                        f"""
                        <div class="fb-section-card{disabled_class}">
                            <div class="fb-section-number">{html_escape(item['label'])}</div>
                            <div class="fb-section-title">{html_escape(item['title'])}</div>
                            <div class="fb-section-text">{html_escape(item['text'])}</div>
                            <div class="fb-section-status">{html_escape(status)}</div>
                        </div>
                        """
                    ).strip(),
                    unsafe_allow_html=True,
                )
                if st.button(item["button"], key=f"open_factbook_{item['id']}", use_container_width=True, disabled=not item["enabled"]):
                    st.session_state["selected_factbook_section"] = item["id"]
                    st.rerun()

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
    portal_cols = st.columns([1.2, 4.8])
    with portal_cols[0]:
        if st.button("← Portail", key="back_to_main_portal_from_factbook_cover", use_container_width=True):
            st.session_state["selected_portal_app"] = None
            st.session_state["selected_factbook_section"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()

def render_factbook_section2_module():
    """Render the connected Factbook module for Section 2."""
    factbook_file_path, factbook_file_mtime, factbook_file_size = find_factbook_section2_file()

    if factbook_file_path is None:
        st.error("Fichier Excel de la Section 2 du Factbook introuvable. Ajoutez le fichier Excel dans le même dossier que l’application.")
        st.code("FB24-25 2. Effectifs diplômés HS 27-1-2026.xlsx")
        st.stop()

    with st.spinner("Chargement du Factbook - Section 2..."):
        fb = load_factbook_section2(factbook_file_path, factbook_file_mtime, factbook_file_size)

    programmes_df = fb["programmes"].copy()
    niveau_df = fb["niveau"].copy()

    header_left, header_right = st.columns([4.5, 1.5])
    with header_left:
        st.markdown(
            f"""
            <h1 style="color:{USJ_BLUE}; margin-bottom:18px; font-family:Candara, Arial, sans-serif;">
                Factbook USJ 2024-2025
            </h1>
            """,
            unsafe_allow_html=True
        )
        header_button_cols = st.columns([1.1, 3.5])
        with header_button_cols[0]:
            if st.button("← Sections Factbook", key="back_to_factbook_cover_from_section2", use_container_width=True):
                st.session_state["selected_factbook_section"] = None
                st.rerun()
    with header_right:
        st.markdown(_factbook_logo_html(width=350), unsafe_allow_html=True)

    st.markdown(
        f"""
        <h2 style="
            color:{USJ_BLUE};
            margin-top:18px;
            margin-bottom:8px;
            font-family:Candara, Arial, sans-serif;
            font-size:42px;
            font-weight:900;
            line-height:1.15;
        ">
            Section 2 - Effectifs diplômés
        </h2>
        """,
        unsafe_allow_html=True
    )
    st.divider()

    total_row = None
    if "Niveau académique" in niveau_df.columns:
        mask = niveau_df["Niveau académique"].astype(str).str.contains("Total diplômés USJ", case=False, na=False, regex=False)
        if mask.any():
            total_row = niveau_df.loc[mask].iloc[-1]

    def _section_total(section_title):
        section_df = programmes_df[programmes_df["Sous-section"].astype(str) == section_title].copy()
        if "Programme" in section_df.columns:
            total_mask = section_df["Programme"].astype(str).str.startswith("Total", na=False)
            if total_mask.any():
                return section_df.loc[total_mask].iloc[-1]
        return None

    tab_synthese, tab_programmes = st.tabs([
        "Synthèse",
        "Par programme",
    ])

    with tab_synthese:
        section_header("Synthèse des effectifs diplômés")
        kpi_cols = st.columns(5)
        with kpi_cols[0]:
            insight_card("Total diplômés USJ", fb_format_number(total_row.get("2024-2025") if total_row is not None else np.nan), "Année 2024-2025", color=USJ_BLUE)
        with kpi_cols[1]:
            insight_card("Variation", fb_format_pct(total_row.get("% Var") if total_row is not None else np.nan), "2023-2024 vs 2024-2025", color=USJ_GREEN if total_row is not None and pd.to_numeric(total_row.get("% Var"), errors="coerce") >= 0 else USJ_RED)
        with kpi_cols[2]:
            row = _section_total(FACTBOOK_SECTION2_TITLES["2.1"])
            insight_card("1er cycle", fb_format_number(row.get("2024-2025") if row is not None else np.nan), "Diplômés 2024-2025", color=USJ_BLUE_2)
        with kpi_cols[3]:
            row = _section_total(FACTBOOK_SECTION2_TITLES["2.2"])
            insight_card("Master", fb_format_number(row.get("2024-2025") if row is not None else np.nan), "Diplômés 2024-2025", color=USJ_RED)
        with kpi_cols[4]:
            row = _section_total(FACTBOOK_SECTION2_TITLES["2.3"])
            insight_card("PhD", fb_format_number(row.get("2024-2025") if row is not None else np.nan), "Diplômés 2024-2025", color=USJ_GOLD)

        if not niveau_df.empty:
            level_no_total = niveau_df.copy()
            if "Niveau académique" in level_no_total.columns:
                level_no_total = level_no_total[~level_no_total["Niveau académique"].astype(str).str.startswith("Total", na=False)]
            latest = level_no_total.dropna(subset=["2024-2025"]).sort_values("2024-2025", ascending=False)
            if not latest.empty:
                fig = px.bar(
                    latest.sort_values("2024-2025", ascending=True),
                    x="2024-2025",
                    y="Niveau académique",
                    orientation="h",
                    text="2024-2025",
                    title="Diplômés 2024-2025 par niveau académique",
                    color_discrete_sequence=[USJ_BLUE],
                )
                fig.update_traces(
                    texttemplate="%{text:,.0f}",
                    textposition="outside",
                    cliponaxis=False,
                    textfont=dict(size=16, color=USJ_TEXT, family="Candara, Arial"),
                    hovertemplate="<b>%{y}</b><br>Diplômés 2024-2025: %{x:,.0f}<extra></extra>",
                )
                fig.update_layout(xaxis_title="Diplômés", yaxis_title="")
                theme_layout(fig, height=440, showlegend=False)
                fb_polish_horizontal_bar(fig, latest, "2024-2025", left_margin=280, right_margin=120, bottom_margin=55, showlegend=False)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            level_compare_long = level_no_total.melt(
                id_vars=["Niveau académique"],
                value_vars=[year_col for year_col in FACTBOOK_YEARS if year_col in level_no_total.columns],
                var_name="Année",
                value_name="Diplômés"
            ).dropna(subset=["Diplômés"])

            if not level_compare_long.empty:
                heatmap_source = level_no_total.copy()
                if "Niveau académique" in heatmap_source.columns:
                    heatmap_source = heatmap_source[~heatmap_source["Niveau académique"].astype(str).str.startswith("Total", na=False)]
                    heatmap_source = heatmap_source.set_index("Niveau académique")

                heatmap_years = [year_col for year_col in FACTBOOK_YEARS if year_col in heatmap_source.columns]
                heatmap_values = heatmap_source[heatmap_years].apply(pd.to_numeric, errors="coerce")
                heatmap_values = heatmap_values.dropna(how="all")

                if not heatmap_values.empty:
                    heatmap_text = _fb_apply_cell_function(heatmap_values, lambda value: "" if pd.isna(value) else fb_format_number(value, digits=0))
                    heatmap_fig = go.Figure(
                        data=go.Heatmap(
                            z=heatmap_values.values,
                            x=heatmap_values.columns.tolist(),
                            y=heatmap_values.index.tolist(),
                            colorscale=[
                                [0.00, "#DCE6FF"],
                                [0.20, "#B9C7F3"],
                                [0.45, "#7F90D0"],
                                [0.70, "#48569B"],
                                [1.00, USJ_BLUE],
                            ],
                            xgap=1,
                            ygap=1,
                            text=heatmap_text.values,
                            texttemplate="",
                            hovertemplate="<b>%{y}</b><br>Année: %{x}<br>Diplômés: %{z:,.0f}<extra></extra>",
                            colorbar=dict(
                                title=dict(text="Diplômés", font=dict(family="Candara, Arial", color=USJ_BLUE, size=15)),
                                tickfont=dict(family="Candara, Arial", color=USJ_TEXT, size=13),
                                outlinecolor="#D8E2F0",
                                outlinewidth=1,
                            ),
                        )
                    )

                    fb_add_heatmap_value_annotations(
                        heatmap_fig,
                        heatmap_values,
                        value_font_size=15,
                        delta_font_size=12,
                        dark_threshold=0.55,
                    )

                    heatmap_fig.update_layout(
                        title=dict(
                            text="Comparaison annuelle des diplômés par niveau académique",
                            x=0.01,
                            font=dict(size=22, color=USJ_BLUE, family="Candara, Arial"),
                        ),
                        height=max(520, 64 * len(heatmap_values.index) + 165),
                        template="plotly_white",
                        font=dict(family="Candara, Arial", size=15, color=USJ_TEXT),
                        xaxis_title="Année",
                        yaxis_title="",
                        margin=dict(l=300, r=90, t=90, b=70),
                        paper_bgcolor="white",
                        plot_bgcolor="#F7F9FC",
                    )
                    heatmap_fig.update_xaxes(
                        side="bottom",
                        tickfont=dict(size=13, color=USJ_TEXT, family="Candara, Arial"),
                        automargin=True,
                        showgrid=False,
                        zeroline=False,
                    )
                    heatmap_fig.update_yaxes(
                        tickfont=dict(size=13, color=USJ_TEXT, family="Candara, Arial"),
                        automargin=True,
                        showgrid=False,
                        zeroline=False,
                    )
                    st.plotly_chart(heatmap_fig, use_container_width=True, config={"displayModeBar": False})

        render_factbook_table(
            niveau_df,
            FACTBOOK_SECTION2_TITLES["2.5"],
            note="Vue synthétique des diplômés par niveau académique.",
            max_height=430
        )

    with tab_programmes:
        section_header(
            "Effectifs diplômés par programme",
            "Chaque sous-section du Factbook est présentée séparément, comme dans l’Excel source."
        )
        program_section_sources = [
            ("2.1", FACTBOOK_SECTION2_TITLES["2.1"], programmes_df[programmes_df["Sous-section"].astype(str) == FACTBOOK_SECTION2_TITLES["2.1"]].copy()),
            ("2.2", FACTBOOK_SECTION2_TITLES["2.2"], programmes_df[programmes_df["Sous-section"].astype(str) == FACTBOOK_SECTION2_TITLES["2.2"]].copy()),
            ("2.3", FACTBOOK_SECTION2_TITLES["2.3"], programmes_df[programmes_df["Sous-section"].astype(str) == FACTBOOK_SECTION2_TITLES["2.3"]].copy()),
            ("2.4", FACTBOOK_SECTION2_TITLES["2.4"], programmes_df[programmes_df["Sous-section"].astype(str) == FACTBOOK_SECTION2_TITLES["2.4"]].copy()),
        ]
        program_tabs = st.tabs(["2.1 1er cycle", "2.2 Master", "2.3 PhD", "2.4 Autres"])

        for (section_key, section_title, section_df), section_tab in zip(program_section_sources, program_tabs):
            with section_tab:
                section_header(section_title)
                filtered_programs = section_df.copy()
                if "Programme" not in filtered_programs.columns:
                    filtered_programs["Programme"] = np.nan

                key_suffix = section_key.replace(".", "_")
                pf1, pf2, pf3 = st.columns([1.4, 1.4, 2.2])
                with pf1:
                    champ_programme = st.selectbox(
                        "Champ disciplinaire",
                        filter_options(filtered_programs, "Champ disciplinaire"),
                        key=f"fb_s2_prog_champ_{key_suffix}"
                    )
                if champ_programme != "Tous":
                    filtered_programs = filtered_programs[filtered_programs["Champ disciplinaire"].astype(str) == champ_programme]

                with pf2:
                    acronyme_programme = st.selectbox(
                        "Acronyme",
                        filter_options(filtered_programs, "Acronyme"),
                        key=f"fb_s2_prog_acronyme_{key_suffix}"
                    )
                if acronyme_programme != "Tous":
                    filtered_programs = filtered_programs[filtered_programs["Acronyme"].astype(str) == acronyme_programme]

                with pf3:
                    search_program = st.text_input(
                        "Recherche programme",
                        value="",
                        key=f"fb_s2_prog_search_{key_suffix}"
                    )
                if search_program.strip():
                    filtered_programs = filtered_programs[
                        filtered_programs["Programme"].astype(str).str.contains(search_program.strip(), case=False, na=False)
                    ]

                program_graph_col = "Programme graphique"
                filtered_programs[program_graph_col] = filtered_programs["Programme"].astype(str)

                if "2024-2025" in filtered_programs.columns and program_graph_col in filtered_programs.columns:
                    top_programs = filtered_programs.dropna(subset=["2024-2025"]).copy()
                    top_programs = top_programs[~top_programs["Programme"].astype(str).str.startswith("Total", na=False)]
                    top_programs = (
                        top_programs
                        .groupby(program_graph_col, as_index=False)["2024-2025"]
                        .sum()
                        .sort_values("2024-2025", ascending=False)
                        .head(25)
                    )
                    if not top_programs.empty:
                        fig = px.bar(
                            top_programs,
                            x="2024-2025",
                            y=program_graph_col,
                            orientation="h",
                            text="2024-2025",
                            title="Top programmes selon les diplômés 2024-2025",
                            color_discrete_sequence=[USJ_BLUE],
                        )
                        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False, textfont=dict(size=15, color=USJ_TEXT))
                        fig.update_layout(
                            xaxis_title="Diplômés 2024-2025",
                            yaxis_title="",
                            yaxis={"categoryorder": "total ascending"},
                        )
                        theme_layout(fig, height=max(620, 34 * len(top_programs) + 210), showlegend=False)
                        fb_polish_horizontal_bar(
                            fig,
                            top_programs,
                            "2024-2025",
                            left_margin=430,
                            right_margin=170,
                            bottom_margin=90,
                            showlegend=False,
                        )
                        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
                    else:
                        st.info("Aucun programme disponible pour les filtres sélectionnés.")

                render_factbook_table(
                    filtered_programs,
                    f"Tableau - {section_title}",
                    note="Table filtrée de la sous-section sélectionnée.",
                    max_height=620,
                    hide_columns=["Programme graphique", "Sous-section"]
                )
                st.download_button(
                    "Télécharger cette sous-section (CSV)",
                    data=filtered_programs.drop(columns=["Programme graphique"], errors="ignore").to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"factbook_section_{key_suffix}_diplomes.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key=f"fb_s2_download_programs_{key_suffix}"
                )

    # The previous separate "Par niveau académique" tab was removed to avoid duplication.
    # Its chart/table content is already presented in the Synthèse page.

    st.markdown(
        f"""
        <div style="
            margin-top:35px;
            padding:15px;
            background-color:{USJ_BLUE};
            color:white;
            border-radius:14px;
            text-align:center;
            font-size:14px;
            box-shadow:0 4px 14px rgba(0,0,0,0.08);
            font-family:Candara, Arial, sans-serif;
        ">
            Université Saint-Joseph de Beyrouth - Factbook 2024-2025 - Section 2
        </div>
        """,
        unsafe_allow_html=True
    )




def render_factbook_section3_module():
    """Render the connected Factbook module for Section 3: retention rates."""
    factbook_file_path, factbook_file_mtime, factbook_file_size = find_factbook_section3_file()

    if factbook_file_path is None:
        st.error("Fichier Excel de la Section 3 du Factbook introuvable. Ajoutez le fichier Excel dans le même dossier que l’application.")
        st.code("FB24-25 3. Retention HS 27-1-2026.xlsx")
        st.stop()

    with st.spinner("Chargement du Factbook - Section 3..."):
        fb = load_factbook_section3(factbook_file_path, factbook_file_mtime, factbook_file_size)

    cohort_df = fb["cohort"].copy()
    evolution_programme_df = fb["evolution_programme"].copy()
    evolution_usj_df = fb["evolution_usj"].copy()

    header_left, header_right = st.columns([4.5, 1.5])
    with header_left:
        st.markdown(
            f"""
            <h1 style="color:{USJ_BLUE}; margin-bottom:18px; font-family:Candara, Arial, sans-serif;">
                Factbook USJ 2024-2025
            </h1>
            """,
            unsafe_allow_html=True
        )
        header_button_cols = st.columns([1.1, 3.5])
        with header_button_cols[0]:
            if st.button("← Sections Factbook", key="back_to_factbook_cover_from_section3", use_container_width=True):
                st.session_state["selected_factbook_section"] = None
                st.rerun()
    with header_right:
        st.markdown(_factbook_logo_html(width=350), unsafe_allow_html=True)

    st.markdown(
        f"""
        <h2 style="
            color:{USJ_BLUE};
            margin-top:18px;
            margin-bottom:8px;
            font-family:Candara, Arial, sans-serif;
            font-size:42px;
            font-weight:900;
            line-height:1.15;
        ">
            Section 3 - Taux de rétention
        </h2>
        """,
        unsafe_allow_html=True
    )
    st.divider()

    total_cohort = None
    if "Programme" in cohort_df.columns:
        total_mask = cohort_df["Programme"].astype(str).str.contains("Rétention globale", case=False, na=False, regex=False)
        if total_mask.any():
            total_cohort = cohort_df.loc[total_mask].iloc[-1]

    def _global_row(data, label):
        if data is None or data.empty or "Programme" not in data.columns:
            return None
        mask = data["Programme"].astype(str).str.contains(label, case=False, na=False, regex=False)
        if mask.any():
            return data.loc[mask].iloc[-1]
        return None

    global_programme = _global_row(evolution_programme_df, "Rétention globale programme")
    global_usj = _global_row(evolution_usj_df, "Rétention globale USJ")

    tab_synthese, tab_cohorte, tab_prog, tab_usj = st.tabs([
        "Synthèse",
        "3.1 Cohorte 2024-2025",
        "3.2 Rétention programme",
        "3.3 Rétention USJ",
    ])

    with tab_synthese:
        section_header("Synthèse du taux de rétention")
        kpi_cols = st.columns(5)
        with kpi_cols[0]:
            insight_card(
                "Cohorte S1 2024-2025",
                fb_format_number(total_cohort.get("2024-2025") if total_cohort is not None else np.nan),
                "Étudiants de départ",
                color=USJ_BLUE,
            )
        with kpi_cols[1]:
            insight_card(
                "Rétention programme",
                fb_format_rate(total_cohort.get("Rétention Programme") if total_cohort is not None else np.nan),
                "Même programme en 2025-2026",
                color=USJ_GREEN,
            )
        with kpi_cols[2]:
            insight_card(
                "Rétention USJ",
                fb_format_rate(total_cohort.get("Rétention USJ") if total_cohort is not None else np.nan),
                "Inscrit à l’USJ en 2025-2026",
                color=USJ_BLUE_2,
            )
        with kpi_cols[3]:
            insight_card(
                "Retenus programme",
                fb_format_number(total_cohort.get("2025-2026 Prog.") if total_cohort is not None else np.nan),
                "Effectifs 2025-2026",
                color=USJ_RED,
            )
        with kpi_cols[4]:
            insight_card(
                "Retenus USJ",
                fb_format_number(total_cohort.get("2025-2026 USJ") if total_cohort is not None else np.nan),
                "Effectifs 2025-2026",
                color=USJ_GOLD,
            )

        summary_rates = []
        if total_cohort is not None:
            summary_rates = [
                {"Indicateur": "Rétention programme", "Taux": pd.to_numeric(total_cohort.get("Rétention Programme"), errors="coerce")},
                {"Indicateur": "Rétention USJ", "Taux": pd.to_numeric(total_cohort.get("Rétention USJ"), errors="coerce")},
            ]
        summary_rates_df = pd.DataFrame(summary_rates)
        if not summary_rates_df.empty:
            summary_rates_df["Taux_pct"] = summary_rates_df["Taux"].map(lambda value: np.nan if pd.isna(value) else float(value) * 100)
            fig = px.bar(
                summary_rates_df,
                x="Taux_pct",
                y="Indicateur",
                orientation="h",
                text="Taux_pct",
                title="Taux de rétention global - cohorte S1 2024-2025",
                color="Indicateur",
                color_discrete_sequence=[USJ_GREEN, USJ_BLUE_2],
            )
            fig.update_traces(
                texttemplate="%{text:.2f}%",
                textposition="outside",
                cliponaxis=False,
                textfont=dict(size=17, color=USJ_TEXT, family="Candara, Arial"),
                hovertemplate="<b>%{y}</b><br>Taux: %{x:.1f}%<extra></extra>",
            )
            fig.update_layout(xaxis_title="Taux de rétention", yaxis_title="", xaxis=dict(range=[0, 105], ticksuffix="%"))
            theme_layout(fig, height=360, showlegend=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        global_rows = []
        for label, row in [("Rétention programme", global_programme), ("Rétention USJ", global_usj)]:
            if row is not None:
                item = {"Indicateur": label}
                for year in FACTBOOK_YEARS:
                    if year in row.index:
                        item[year] = pd.to_numeric(row.get(year), errors="coerce")
                global_rows.append(item)
        global_heatmap = pd.DataFrame(global_rows)
        if not global_heatmap.empty:
            global_heatmap = global_heatmap.set_index("Indicateur")
            heatmap_years = [year for year in FACTBOOK_YEARS if year in global_heatmap.columns]
            global_heatmap = global_heatmap[heatmap_years].apply(pd.to_numeric, errors="coerce")
            heatmap_z = global_heatmap.apply(lambda col: col.map(lambda v: np.nan if pd.isna(v) else float(v) * 100 if abs(float(v)) <= 1.5 else float(v)))
            fig_heat = go.Figure(
                data=go.Heatmap(
                    z=heatmap_z.values,
                    x=heatmap_z.columns.tolist(),
                    y=heatmap_z.index.tolist(),
                    colorscale=[
                        [0.00, "#DCE6FF"],
                        [0.20, "#B9C7F3"],
                        [0.45, "#7F90D0"],
                        [0.70, "#48569B"],
                        [1.00, USJ_BLUE],
                    ],
                    xgap=1,
                    ygap=1,
                    texttemplate="",
                    hovertemplate="<b>%{y}</b><br>Cohorte: %{x}<br>Taux: %{z:.1f}%<extra></extra>",
                    colorbar=dict(
                        title=dict(text="Taux", font=dict(family="Candara, Arial", color=USJ_BLUE, size=15)),
                        tickfont=dict(family="Candara, Arial", color=USJ_TEXT, size=13),
                        ticksuffix="%",
                        outlinecolor="#D8E2F0",
                        outlinewidth=1,
                    ),
                )
            )
            fb_add_rate_heatmap_annotations(fig_heat, global_heatmap, value_font_size=16, delta_font_size=12, dark_threshold=0.58)
            fig_heat.update_layout(
                title=dict(text="Évolution globale du taux de rétention", x=0.01, font=dict(size=22, color=USJ_BLUE, family="Candara, Arial")),
                height=340,
                template="plotly_white",
                font=dict(family="Candara, Arial", size=15, color=USJ_TEXT),
                xaxis_title="",
                yaxis_title="",
                margin=dict(l=220, r=90, t=120, b=45),
                paper_bgcolor="white",
                plot_bgcolor="#F7F9FC",
            )
            fig_heat.update_xaxes(
                side="top",
                tickfont=dict(size=14, color=USJ_BLUE, family="Candara, Arial"),
                automargin=True,
                showgrid=False,
                zeroline=False,
            )
            fig_heat.update_yaxes(tickfont=dict(size=13, color=USJ_TEXT, family="Candara, Arial"), automargin=True, showgrid=False, zeroline=False)
            st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})

    with tab_cohorte:
        section_header(FACTBOOK_SECTION3_TITLES["3.1"], "Taux de rétention de la cohorte du semestre 1 2024-2025.")
        filtered = cohort_df.copy()
        if "Programme" not in filtered.columns:
            filtered["Programme"] = np.nan

        f1, f2, f3, f4 = st.columns([1.4, 1.2, 1.4, 2.0])
        with f1:
            champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key="fb_s3_31_champ")
        if champ != "Tous":
            filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
        with f2:
            acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key="fb_s3_31_acronyme")
        if acronyme != "Tous":
            filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]
        with f3:
            indicator = st.selectbox("Indicateur", ["Rétention Programme", "Rétention USJ"], key="fb_s3_31_indicator")
        with f4:
            search = st.text_input("Recherche programme", value="", key="fb_s3_31_search")
        if search.strip():
            filtered = filtered[filtered["Programme"].astype(str).str.contains(search.strip(), case=False, na=False)]

        chart_data = filtered.copy()
        chart_data = chart_data[~chart_data["Programme"].astype(str).str.contains("Rétention globale", case=False, na=False, regex=False)]
        if indicator in chart_data.columns:
            chart_data["Taux"] = pd.to_numeric(chart_data[indicator], errors="coerce") * 100
            cohort_col = "2024-2025"
            if cohort_col in chart_data.columns:
                chart_data["Cohorte S1 2024-2025"] = pd.to_numeric(chart_data[cohort_col], errors="coerce")
            else:
                chart_data["Cohorte S1 2024-2025"] = np.nan

            chart_data = chart_data.dropna(subset=["Taux"]).copy()
            # Sort primarily by retention rate, then by cohort size. Cohort size is used for ordering and hover only,
            # not as an additional bar, to avoid giving the same visual weight to very small cohorts.
            chart_data = chart_data.sort_values(
                ["Taux", "Cohorte S1 2024-2025"],
                ascending=[False, False]
            ).head(25)
            if not chart_data.empty:
                plot_data = chart_data.sort_values(["Taux", "Cohorte S1 2024-2025"], ascending=[True, True]).copy()
                plot_data["Cohorte faible"] = pd.to_numeric(plot_data["Cohorte S1 2024-2025"], errors="coerce") < 20
                plot_data["Hover cohort"] = plot_data["Cohorte S1 2024-2025"].map(
                    lambda value: "NA" if pd.isna(value) else fb_format_number(value)
                )

                fig = px.bar(
                    plot_data,
                    x="Taux",
                    y="Programme",
                    orientation="h",
                    text="Taux",
                    title=f"Top programmes selon {indicator}",
                    color_discrete_sequence=[USJ_BLUE],
                    custom_data=["Hover cohort", "Cohorte faible"],
                )
                fig.update_traces(
                    texttemplate="%{text:.2f}%",
                    textposition="outside",
                    cliponaxis=False,
                    textfont=dict(size=15, color=USJ_TEXT, family="Candara, Arial"),
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        "Taux: %{x:.2f}%<br>"
                        "Cohorte S1 2024-2025: %{customdata[0]} étudiants"
                        "<extra></extra>"
                    ),
                )

                # Highlight only programme names with a small cohort (<20 students).
                tick_vals = plot_data["Programme"].astype(str).tolist()
                tick_text = []
                for _, row in plot_data.iterrows():
                    programme_label = html_escape(row.get("Programme", ""))
                    if bool(row.get("Cohorte faible", False)):
                        tick_text.append(f"<span style='color:{USJ_RED}; font-weight:900;'>{programme_label}</span>")
                    else:
                        tick_text.append(f"<span style='color:{USJ_TEXT};'>{programme_label}</span>")

                fig.update_layout(
                    xaxis_title="Taux de rétention",
                    yaxis_title="",
                    xaxis=dict(range=[0, 108], ticksuffix="%"),
                    yaxis=dict(tickmode="array", tickvals=tick_vals, ticktext=tick_text),
                    annotations=[
                        dict(
                            xref="paper", yref="paper", x=0, y=1.07,
                            text="Tri : taux décroissant, puis taille de cohorte. Programmes en rouge : cohorte < 20 étudiants.",
                            showarrow=False,
                            align="left",
                            font=dict(family="Candara, Arial", size=13, color="#667085"),
                        )
                    ],
                )
                theme_layout(fig, height=max(560, 34 * len(plot_data) + 190), showlegend=False)
                fb_polish_horizontal_bar(fig, plot_data, "Taux", left_margin=500, right_margin=190, bottom_margin=70, showlegend=False)

                # fb_polish_horizontal_bar is shared with count charts and rounds labels to integers.
                # For retention charts, restore percentage labels with two decimals after polishing.
                retention_label_text = [
                    "" if pd.isna(value) else f"{float(value):.2f}%"
                    for value in plot_data["Taux"].tolist()
                ]
                fig.update_traces(
                    text=retention_label_text,
                    texttemplate="%{text}",
                    textposition="outside",
                    textfont=dict(size=15, color=USJ_TEXT, family="Candara, Arial"),
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        "Taux: %{x:.2f}%<br>"
                        "Cohorte S1 2024-2025: %{customdata[0]} étudiants"
                        "<extra></extra>"
                    ),
                    cliponaxis=False,
                )
                fig.update_layout(
                    xaxis=dict(range=[0, 112], ticksuffix="%"),
                    yaxis=dict(tickmode="array", tickvals=tick_vals, ticktext=tick_text),
                    margin=dict(l=500, r=190, t=125, b=70),
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Aucun programme disponible pour les filtres sélectionnés.")

        render_factbook_table(
            filtered,
            f"Tableau - {FACTBOOK_SECTION3_TITLES['3.1']}",
            note="Les taux de rétention sont affichés en pourcentage.",
            max_height=620,
        )

    def _render_retention_evolution_tab(data, title, key_prefix):
        section_header(title, "Évolution par cohorte du semestre 1. Les taux sont affichés en pourcentage.")
        filtered = data.copy()
        if "Programme" not in filtered.columns:
            filtered["Programme"] = np.nan

        f1, f2, f3 = st.columns([1.4, 1.2, 2.2])
        with f1:
            champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key=f"{key_prefix}_champ")
        if champ != "Tous":
            filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
        with f2:
            acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key=f"{key_prefix}_acronyme")
        if acronyme != "Tous":
            filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]
        with f3:
            search = st.text_input("Recherche programme", value="", key=f"{key_prefix}_search")
        if search.strip():
            filtered = filtered[filtered["Programme"].astype(str).str.contains(search.strip(), case=False, na=False)]

        heatmap_source = filtered.copy()
        heatmap_source = heatmap_source[~heatmap_source["Programme"].astype(str).str.contains("Rétention globale", case=False, na=False, regex=False)]
        heatmap_years = [year for year in FACTBOOK_YEARS if year in heatmap_source.columns]
        if heatmap_years and not heatmap_source.empty:
            heatmap_source["Programme graphique"] = heatmap_source["Programme"].astype(str)
            latest_year = heatmap_years[-1]
            heatmap_source[latest_year] = pd.to_numeric(heatmap_source[latest_year], errors="coerce")
            heatmap_source = heatmap_source.dropna(subset=[latest_year]).sort_values(latest_year, ascending=False).head(25)
            heatmap_values = heatmap_source.set_index("Programme graphique")[heatmap_years].apply(pd.to_numeric, errors="coerce")
            heatmap_values = heatmap_values.dropna(how="all")

            if not heatmap_values.empty:
                heatmap_z = heatmap_values.apply(lambda col: col.map(lambda v: np.nan if pd.isna(v) else float(v) * 100 if abs(float(v)) <= 1.5 else float(v)))
                fig_heat = go.Figure(
                    data=go.Heatmap(
                        z=heatmap_z.values,
                        x=heatmap_z.columns.tolist(),
                        y=heatmap_z.index.tolist(),
                        colorscale=[
                            [0.00, "#DCE6FF"],
                            [0.20, "#B9C7F3"],
                            [0.45, "#7F90D0"],
                            [0.70, "#48569B"],
                            [1.00, USJ_BLUE],
                        ],
                        xgap=1,
                        ygap=1,
                        texttemplate="",
                        hovertemplate="<b>%{y}</b><br>Cohorte: %{x}<br>Taux: %{z:.1f}%<extra></extra>",
                        colorbar=dict(
                            title=dict(text="Taux", font=dict(family="Candara, Arial", color=USJ_BLUE, size=15)),
                            tickfont=dict(family="Candara, Arial", color=USJ_TEXT, size=13),
                            ticksuffix="%",
                            outlinecolor="#D8E2F0",
                            outlinewidth=1,
                        ),
                    )
                )
                fb_add_rate_heatmap_annotations(fig_heat, heatmap_values, value_font_size=14, delta_font_size=11, dark_threshold=0.58)
                fig_heat.update_layout(
                    title=dict(text=f"{title} - Top programmes", x=0.01, font=dict(size=22, color=USJ_BLUE, family="Candara, Arial")),
                    height=max(620, 58 * len(heatmap_values.index) + 165),
                    template="plotly_white",
                    font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
                    xaxis_title="",
                    yaxis_title="",
                    margin=dict(l=430, r=95, t=125, b=45),
                    paper_bgcolor="white",
                    plot_bgcolor="#F7F9FC",
                )
                fig_heat.update_xaxes(
                side="top",
                tickfont=dict(size=14, color=USJ_BLUE, family="Candara, Arial"),
                automargin=True,
                showgrid=False,
                zeroline=False,
            )
                fig_heat.update_yaxes(tickfont=dict(size=12, color=USJ_TEXT, family="Candara, Arial"), automargin=True, showgrid=False, zeroline=False)
                st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Aucune donnée disponible pour les filtres sélectionnés.")

        render_factbook_table(
            filtered,
            f"Tableau - {title}",
            note="Les taux de rétention sont affichés en pourcentage avec deux décimales.",
            max_height=620,
            hide_columns=["Sous-section", "Programme graphique"],
            percent_2_dec_cols=[year for year in FACTBOOK_YEARS if year in filtered.columns],
        )

    with tab_prog:
        _render_retention_evolution_tab(evolution_programme_df, FACTBOOK_SECTION3_TITLES["3.2"], "fb_s3_32")

    with tab_usj:
        _render_retention_evolution_tab(evolution_usj_df, FACTBOOK_SECTION3_TITLES["3.3"], "fb_s3_33")

    st.markdown(
        f"""
        <div style="
            margin-top:35px;
            padding:15px;
            background-color:{USJ_BLUE};
            color:white;
            border-radius:14px;
            text-align:center;
            font-size:14px;
            box-shadow:0 4px 14px rgba(0,0,0,0.08);
            font-family:Candara, Arial, sans-serif;
        ">
            Université Saint-Joseph de Beyrouth - Factbook 2024-2025 - Section 3
        </div>
        """,
        unsafe_allow_html=True
    )



def render_factbook_section4_module():
    """Render the connected Factbook module for Section 4: diplomation rates."""
    factbook_file_path, factbook_file_mtime, factbook_file_size = find_factbook_section4_file()

    if factbook_file_path is None:
        st.error("Fichier Excel de la Section 4 du Factbook introuvable. Ajoutez le fichier Excel dans le même dossier que l’application.")
        st.code("FB24-25 4. Taux de diplomation HS 27-1-2026.xlsx")
        st.stop()

    with st.spinner("Chargement du Factbook - Section 4..."):
        fb = load_factbook_section4(factbook_file_path, factbook_file_mtime, factbook_file_size)

    diplomation_100_df = fb["diplomation_100"].copy()
    diplomation_150_df = fb["diplomation_150"].copy()

    header_left, header_right = st.columns([4.5, 1.5])
    with header_left:
        st.markdown(
            f"""
            <h1 style="color:{USJ_BLUE}; margin-bottom:18px; font-family:Candara, Arial, sans-serif;">
                Factbook USJ 2024-2025
            </h1>
            """,
            unsafe_allow_html=True,
        )
        header_button_cols = st.columns([1.1, 3.5])
        with header_button_cols[0]:
            if st.button("← Sections Factbook", key="back_to_factbook_cover_from_section4", use_container_width=True):
                st.session_state["selected_factbook_section"] = None
                st.rerun()
    with header_right:
        st.markdown(_factbook_logo_html(width=350), unsafe_allow_html=True)

    st.markdown(
        f"""
        <h2 style="
            color:{USJ_BLUE};
            margin-top:18px;
            margin-bottom:8px;
            font-family:Candara, Arial, sans-serif;
            font-size:42px;
            font-weight:900;
            line-height:1.15;
        ">
            Section 4 - Taux de diplomation
        </h2>
        """,
        unsafe_allow_html=True,
    )

    tabs = st.tabs([
        "Synthèse",
        "4.1 Diplomation à temps",
        "4.2 Diplomation à 150%",
    ])

    def _filtered_diplomation_data(data, key_prefix):
        filtered = data.copy()
        f1, f2, f3 = st.columns([1.4, 1.2, 2.2])
        with f1:
            champ = st.selectbox("Champ disciplinaire", filter_options(filtered, "Champ disciplinaire"), key=f"{key_prefix}_champ")
        if champ != "Tous":
            filtered = filtered[filtered["Champ disciplinaire"].astype(str) == champ]
        with f2:
            acronyme = st.selectbox("Acronyme", filter_options(filtered, "Acronyme"), key=f"{key_prefix}_acronyme")
        if acronyme != "Tous":
            filtered = filtered[filtered["Acronyme"].astype(str) == acronyme]
        with f3:
            search = st.text_input("Recherche programme", value="", key=f"{key_prefix}_search")
        if search.strip():
            filtered = filtered[filtered["Programme"].astype(str).str.contains(search.strip(), case=False, na=False)]
        return filtered

    def _is_diplomation_total_row(row_or_df):
        """Identify Section 4 total rows so programme-level KPIs are not over-counted."""
        if isinstance(row_or_df, pd.DataFrame):
            text = (
                row_or_df.get("Programme", pd.Series(index=row_or_df.index, dtype=object)).astype(str).str.lower().fillna("") + " " +
                row_or_df.get("Champ disciplinaire", pd.Series(index=row_or_df.index, dtype=object)).astype(str).str.lower().fillna("") + " " +
                row_or_df.get("Acronyme", pd.Series(index=row_or_df.index, dtype=object)).astype(str).str.lower().fillna("")
            )
            return text.str.contains("taux global", na=False) | row_or_df.get("Acronyme", pd.Series(index=row_or_df.index, dtype=object)).astype(str).str.upper().eq("USJ")

        text = " ".join(str(row_or_df.get(col, "")) for col in ["Programme", "Champ disciplinaire", "Acronyme"]).lower()
        return "taux global" in text or str(row_or_df.get("Acronyme", "")).upper() == "USJ"

    def _diplomation_program_rows(data):
        """Keep only real programme rows; exclude global rows used for official totals."""
        if data is None or data.empty:
            return pd.DataFrame()
        mask_total = _is_diplomation_total_row(data)
        return data.loc[~mask_total].copy()

    def _diplomation_global_row(data):
        """Return the official USJ global row when it exists in the Excel source."""
        if data is None or data.empty:
            return None
        total_mask = _is_diplomation_total_row(data)
        total_rows = data.loc[total_mask].copy()
        if total_rows.empty:
            return None
        usj_rows = total_rows[total_rows.get("Acronyme", pd.Series(index=total_rows.index, dtype=object)).astype(str).str.upper().eq("USJ")]
        if not usj_rows.empty:
            return usj_rows.iloc[-1]
        return total_rows.iloc[-1]

    def _diplomation_display_label(title):
        return "Taux à temps (100%)" if "100%" in str(title) or "temps" in str(title).lower() else "Taux à 150%"

    def _diplomation_kpis(data, title):
        years = _fb_diplomation_years(data)
        latest_year = years[-1] if years else None
        if latest_year is None or data.empty:
            return

        rate_col = f"Taux {latest_year}"
        n_col = f"Cohorte {latest_year}"
        program_rows = _diplomation_program_rows(data)
        temp = program_rows.copy()
        temp[rate_col] = pd.to_numeric(temp[rate_col], errors="coerce")
        temp[n_col] = pd.to_numeric(temp[n_col], errors="coerce") if n_col in temp.columns else np.nan
        valid = temp.dropna(subset=[rate_col])

        global_row = _diplomation_global_row(data)
        display_rate = np.nan
        total_cohort = np.nan
        if global_row is not None:
            display_rate = pd.to_numeric(global_row.get(rate_col), errors="coerce")
            display_rate = display_rate * 100 if pd.notna(display_rate) and abs(float(display_rate)) <= 1.5 else display_rate
            total_cohort = pd.to_numeric(global_row.get(n_col), errors="coerce")
        elif not valid.empty and valid[n_col].notna().sum() > 0 and valid[n_col].sum() > 0:
            rate_pct = valid[rate_col].map(lambda v: float(v) * 100 if abs(float(v)) <= 1.5 else float(v))
            display_rate = (rate_pct * valid[n_col]).sum() / valid[n_col].sum()
            total_cohort = valid[n_col].sum()

        top_programmes = valid[valid[rate_col].map(lambda v: (float(v) * 100 if abs(float(v)) <= 1.5 else float(v)) >= 90)].shape[0] if not valid.empty else 0
        low_cohort = valid[valid[n_col] < 20].shape[0] if n_col in valid.columns else 0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            insight_card(_diplomation_display_label(title), "NA" if pd.isna(display_rate) else f"{display_rate:.2f}%", latest_year, color=USJ_BLUE)
        with c2:
            insight_card("Programmes ≥ 90%", fb_format_number(top_programmes), "Nombre de programmes", color=USJ_GREEN)
        with c3:
            insight_card("Cohortes < 20", fb_format_number(low_cohort), "Cohortes inférieures à 20 étudiants", color=USJ_RED)
        with c4:
            insight_card("Taille totale de cohorte", fb_format_number(total_cohort), f"Total {latest_year}", color=USJ_GOLD)

    def _render_diplomation_heatmap(data, title, key_prefix):
        years = _fb_diplomation_years(data)
        if not years or data.empty:
            st.info("Aucune donnée disponible pour cette sous-section.")
            return

        latest_year = years[-1]
        latest_rate_col = f"Taux {latest_year}"
        latest_n_col = f"Cohorte {latest_year}"
        heatmap_source = _diplomation_program_rows(data)
        heatmap_source[latest_rate_col] = pd.to_numeric(heatmap_source[latest_rate_col], errors="coerce")
        if latest_n_col in heatmap_source.columns:
            heatmap_source[latest_n_col] = pd.to_numeric(heatmap_source[latest_n_col], errors="coerce")
        else:
            heatmap_source[latest_n_col] = np.nan

        heatmap_source = heatmap_source.dropna(subset=[latest_rate_col]).copy()
        heatmap_source["Taux tri"] = heatmap_source[latest_rate_col].map(lambda v: float(v) * 100 if abs(float(v)) <= 1.5 else float(v))
        heatmap_source = heatmap_source.sort_values(["Taux tri", latest_n_col], ascending=[False, False]).head(25)

        if heatmap_source.empty:
            st.info("Aucune donnée disponible pour les filtres sélectionnés.")
            return

        heatmap_values = pd.DataFrame(index=heatmap_source["Programme"].astype(str))
        for year in years:
            heatmap_values[year] = pd.to_numeric(heatmap_source[f"Taux {year}"], errors="coerce").values
        heatmap_values = heatmap_values.dropna(how="all")

        heatmap_z = heatmap_values.apply(lambda col: col.map(lambda v: np.nan if pd.isna(v) else float(v) * 100 if abs(float(v)) <= 1.5 else float(v)))
        fig_heat = go.Figure(
            data=go.Heatmap(
                z=heatmap_z.values,
                x=heatmap_z.columns.tolist(),
                y=heatmap_z.index.tolist(),
                colorscale=[
                    [0.00, "#DCE6FF"],
                    [0.20, "#B9C7F3"],
                    [0.45, "#7F90D0"],
                    [0.70, "#48569B"],
                    [1.00, USJ_BLUE],
                ],
                zmin=0,
                zmax=100,
                xgap=1,
                ygap=1,
                texttemplate="",
                hovertemplate="<b>%{y}</b><br>Cohorte: %{x}<br>Taux: %{z:.2f}%<extra></extra>",
                colorbar=dict(
                    title=dict(text="Taux", font=dict(family="Candara, Arial", color=USJ_BLUE, size=15)),
                    tickfont=dict(family="Candara, Arial", color=USJ_TEXT, size=13),
                    ticksuffix="%",
                    outlinecolor="#D8E2F0",
                    outlinewidth=1,
                ),
            )
        )
        _fb_add_diplomation_heatmap_annotations(fig_heat, heatmap_values, value_font_size=13, delta_font_size=10, dark_threshold=0.58)
        fig_heat.update_layout(
            title=dict(text=f"{title} - Top programmes", x=0.01, font=dict(size=22, color=USJ_BLUE, family="Candara, Arial")),
            height=max(620, 58 * len(heatmap_values.index) + 170),
            template="plotly_white",
            font=dict(family="Candara, Arial", size=14, color=USJ_TEXT),
            xaxis_title="",
            yaxis_title="",
            margin=dict(l=430, r=95, t=130, b=45),
            paper_bgcolor="white",
            plot_bgcolor="#F7F9FC",
        )
        fig_heat.update_xaxes(side="top", tickfont=dict(size=14, color=USJ_BLUE, family="Candara, Arial"), automargin=True, showgrid=False, zeroline=False)
        fig_heat.update_yaxes(tickfont=dict(size=12, color=USJ_TEXT, family="Candara, Arial"), automargin=True, showgrid=False, zeroline=False)
        st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})

    def _render_diplomation_latest_bar(data, title, key_prefix):
        years = _fb_diplomation_years(data)
        if not years or data.empty:
            return

        selected_year = st.selectbox("Cohorte affichée", years[::-1], key=f"{key_prefix}_year")
        rate_col = f"Taux {selected_year}"
        n_col = f"Cohorte {selected_year}"
        plot_data = _diplomation_program_rows(data)
        plot_data[rate_col] = pd.to_numeric(plot_data[rate_col], errors="coerce")
        plot_data[n_col] = pd.to_numeric(plot_data[n_col], errors="coerce") if n_col in plot_data.columns else np.nan
        plot_data["Taux"] = plot_data[rate_col].map(lambda v: np.nan if pd.isna(v) else float(v) * 100 if abs(float(v)) <= 1.5 else float(v))
        plot_data["Cohorte"] = plot_data[n_col]
        plot_data["Cohorte faible"] = plot_data["Cohorte"] < 20
        plot_data = plot_data.dropna(subset=["Taux"]).sort_values(["Taux", "Cohorte"], ascending=[False, False]).head(25)

        if plot_data.empty:
            return

        fig = px.bar(
            plot_data,
            x="Taux",
            y="Programme",
            orientation="h",
            text="Taux",
            custom_data=["Cohorte"],
            title=f"Top programmes selon le taux de diplomation - {selected_year}",
            color_discrete_sequence=[USJ_BLUE],
        )
        fig.update_layout(xaxis_title="Taux de diplomation", yaxis_title="", xaxis=dict(range=[0, 112], ticksuffix="%"))
        theme_layout(fig, height=max(560, 34 * len(plot_data) + 190), showlegend=False)
        fb_polish_horizontal_bar(fig, plot_data, "Taux", left_margin=500, right_margin=190, bottom_margin=70, showlegend=False)

        tick_vals = plot_data["Programme"].astype(str).tolist()
        tick_text = []
        for _, row in plot_data.iterrows():
            label = html_escape(row.get("Programme", ""))
            if bool(row.get("Cohorte faible", False)):
                tick_text.append(f"<span style='color:{USJ_RED}; font-weight:900;'>{label}</span>")
            else:
                tick_text.append(f"<span style='color:{USJ_TEXT};'>{label}</span>")

        fig.update_traces(
            text=["" if pd.isna(v) else f"{float(v):.2f}%" for v in plot_data["Taux"]],
            texttemplate="%{text}",
            textposition="outside",
            textfont=dict(size=15, color=USJ_TEXT, family="Candara, Arial"),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Taux: %{x:.2f}%<br>"
                "Cohorte: %{customdata[0]} étudiants"
                "<extra></extra>"
            ),
            cliponaxis=False,
        )
        fig.update_layout(
            yaxis=dict(
                tickmode="array",
                tickvals=tick_vals,
                ticktext=tick_text,
                categoryorder="array",
                categoryarray=tick_vals,
                autorange="reversed",
            ),
            margin=dict(l=500, r=190, t=100, b=70),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    def _render_diplomation_tab(data, title, key_prefix):
        section_header(title, "Les taux de diplomation sont affichés en pourcentage avec deux décimales.")
        filtered = _filtered_diplomation_data(data, key_prefix)
        _diplomation_kpis(filtered, title)
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        _render_diplomation_heatmap(filtered, title, key_prefix)
        _render_diplomation_latest_bar(filtered, title, key_prefix)
        percent_cols = [f"Taux {year}" for year in _fb_diplomation_years(filtered)]
        render_factbook_table(
            filtered,
            f"Tableau - {title}",
            note="Les colonnes Cohorte indiquent le nombre d'étudiants de la cohorte; les colonnes Taux sont affichées en pourcentage.",
            max_height=620,
            hide_columns=["Sous-section", "Taux tri", "Cohorte faible"],
            percent_2_dec_cols=percent_cols,
        )

    with tabs[0]:
        section_header("Synthèse du taux de diplomation", "Vue comparative entre la diplomation à temps et la diplomation à 150% de la durée du programme.")
        s1, s2 = st.columns(2)
        with s1:
            _diplomation_kpis(diplomation_100_df, FACTBOOK_SECTION4_TITLES["4.1"])
        with s2:
            _diplomation_kpis(diplomation_150_df, FACTBOOK_SECTION4_TITLES["4.2"])

        combined = []
        for label, df in [
            ("Diplomation à temps (100%)", diplomation_100_df),
            ("Diplomation à 150%", diplomation_150_df),
        ]:
            global_row = _diplomation_global_row(df)
            for year in _fb_diplomation_years(df):
                rate_col = f"Taux {year}"
                n_col = f"Cohorte {year}"
                value = np.nan
                cohort_value = np.nan
                if global_row is not None:
                    value = pd.to_numeric(global_row.get(rate_col), errors="coerce")
                    cohort_value = pd.to_numeric(global_row.get(n_col), errors="coerce")
                    value = value * 100 if pd.notna(value) and abs(float(value)) <= 1.5 else value
                if pd.notna(value):
                    combined.append({"Type": label, "Cohorte": year, "Taux global": value, "Taille de cohorte": cohort_value})

        combined_df = pd.DataFrame(combined)
        if not combined_df.empty:
            fig = px.line(
                combined_df,
                x="Cohorte",
                y="Taux global",
                color="Type",
                markers=True,
                text="Taux global",
                title="Évolution comparative du taux de diplomation",
                color_discrete_sequence=[USJ_BLUE, USJ_RED],
            )
            fig.update_traces(
                mode="lines+markers+text",
                line=dict(width=3),
                marker=dict(size=9),
                texttemplate="%{text:.2f}%",
                textposition="top center",
                textfont=dict(size=14, color=USJ_TEXT, family="Candara, Arial"),
                cliponaxis=False,
            )
            fig.update_layout(yaxis_title="Taux de diplomation", xaxis_title="Cohorte", yaxis=dict(ticksuffix="%", range=[0, 105]))
            theme_layout(fig, height=500)
            fig.update_layout(margin=dict(l=60, r=80, t=95, b=80))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with tabs[1]:
        _render_diplomation_tab(diplomation_100_df, FACTBOOK_SECTION4_TITLES["4.1"], "fb_s4_41")

    with tabs[2]:
        _render_diplomation_tab(diplomation_150_df, FACTBOOK_SECTION4_TITLES["4.2"], "fb_s4_42")

    st.markdown(
        f"""
        <div style="
            margin-top:35px;
            padding:15px;
            background-color:{USJ_BLUE};
            color:white;
            border-radius:14px;
            text-align:center;
            font-size:14px;
            box-shadow:0 4px 14px rgba(0,0,0,0.08);
            font-family:Candara, Arial, sans-serif;
        ">
            Université Saint-Joseph de Beyrouth - Factbook 2024-2025 - Section 4
        </div>
        """,
        unsafe_allow_html=True,
    )

def render_factbook_module():
    """Factbook entry point: cover page first, then selected section."""
    if "selected_factbook_section" not in st.session_state:
        st.session_state["selected_factbook_section"] = None

    if st.session_state["selected_factbook_section"] == "section1":
        render_factbook_section1_module()
        return
    if st.session_state["selected_factbook_section"] == "section2":
        render_factbook_section2_module()
        return
    if st.session_state["selected_factbook_section"] == "section3":
        render_factbook_section3_module()
        return
    if st.session_state["selected_factbook_section"] == "section4":
        render_factbook_section4_module()
        return
    if st.session_state["selected_factbook_section"] == "section5":
        render_factbook_section5_module()
        return
    if st.session_state["selected_factbook_section"] == "section6":
        render_factbook_section6_module()
        return

    render_factbook_cover()



# =====================================================
# QS Ranking module helpers
# =====================================================

QS_YEARS = [2023, 2024, 2025, 2026, 2027]
QS_UNIVERSITIES = ["AUB", "LAU", "USJ", "LU", "BAU", "USEK", "UoB", "NDU", "IUL"]
QS_YEAR_COLORS = {
    2023: "#1F4E79",
    2024: "#C84E4E",
    2025: "#70AD47",
    2026: "#8064A2",
    2027: "#00A6A6",
}

QS_INDICATORS = [
    ("Academic Reputation", "30%", "Réputation académique", "30%"),
    ("Employer Reputation", "15%", "Réputation employeur", "15%"),
    ("Faculty Student Ratio", "10%", "Ratio enseignants / étudiants", "10%"),
    ("Citations per Faculty", "20%", "Citations par enseignant", "20%"),
    ("International Faculty Ratio", "5%", "Ratio enseignants internationaux", "5%"),
    ("International Student Ratio", "5%", "Ratio étudiants internationaux", "5%"),
    ("International Research Network", "5%", "Réseau international de recherche", "5%"),
    ("Employment Outcomes", "5%", "Résultats d’employabilité", "5%"),
    ("Sustainability", "5%", "Durabilité", "5%"),
]

QS_WORLD_RANKING_DATA = [
    {"University": "AUB", "World 2022": "242", "World 2023": "252", "World 2024": "226", "World 2025": "250", "World 2026": "237", "World 2027": "223", "Lebanon 2022": 1, "Lebanon 2023": 1, "Lebanon 2024": 1, "Lebanon 2025": 1, "Lebanon 2026": 1, "Lebanon 2027": 1, "Change": "No change"},
    {"University": "LAU", "World 2022": "581-590", "World 2023": "601-650", "World 2024": "661-670", "World 2025": "701-710", "World 2026": "535", "World 2027": "477", "Lebanon 2022": 5, "Lebanon 2023": 5, "Lebanon 2024": 4, "Lebanon 2025": 4, "Lebanon 2026": 3, "Lebanon 2027": 2, "Change": "Improved (+1)"},
    {"University": "USJ", "World 2022": "531-540", "World 2023": "531-540", "World 2024": "631-640", "World 2025": "711-720", "World 2026": "618", "World 2027": "537", "Lebanon 2022": 3, "Lebanon 2023": 2, "Lebanon 2024": 3, "Lebanon 2025": 5, "Lebanon 2026": 4, "Lebanon 2027": 3, "Change": "Improved (+1)"},
    {"University": "LU", "World 2022": "701-750", "World 2023": "601-650", "World 2024": "577", "World 2025": "567", "World 2026": "515", "World 2027": "626", "Lebanon 2022": 6, "Lebanon 2023": 6, "Lebanon 2024": 2, "Lebanon 2025": 2, "Lebanon 2026": 2, "Lebanon 2027": 4, "Change": "Declined (-2)"},
    {"University": "BAU", "World 2022": "801-1000", "World 2023": "801-1000", "World 2024": "711-720", "World 2025": "641-650", "World 2026": "676", "World 2027": "670", "Lebanon 2022": 8, "Lebanon 2023": 8, "Lebanon 2024": 6, "Lebanon 2025": 3, "Lebanon 2026": 5, "Lebanon 2027": 5, "Change": "No change"},
    {"University": "USEK", "World 2022": "571-580", "World 2023": "571-580", "World 2024": "661-670", "World 2025": "771-780", "World 2026": "771-780", "World 2027": "761-770", "Lebanon 2022": 4, "Lebanon 2023": 4, "Lebanon 2024": 5, "Lebanon 2025": 6, "Lebanon 2026": 6, "Lebanon 2027": 6, "Change": "No change"},
    {"University": "UoB", "World 2022": "511-520", "World 2023": "531-540", "World 2024": "801-850", "World 2025": "-", "World 2026": "1001-1200", "World 2027": "1001-1200", "Lebanon 2022": 2, "Lebanon 2023": 3, "Lebanon 2024": 7, "Lebanon 2025": np.nan, "Lebanon 2026": 9, "Lebanon 2027": 7, "Change": "Improved (+2)"},
    {"University": "NDU", "World 2022": "701-750", "World 2023": "801-1000", "World 2024": "901-950", "World 2025": "-", "World 2026": "1001-1200", "World 2027": "1201-1400", "Lebanon 2022": 7, "Lebanon 2023": 7, "Lebanon 2024": 8, "Lebanon 2025": np.nan, "Lebanon 2026": 8, "Lebanon 2027": 9, "Change": "Declined (-1)"},
    {"University": "IUL", "World 2022": "-", "World 2023": "-", "World 2024": "-", "World 2025": "-", "World 2026": "1001-1200", "World 2027": "1201-1400", "Lebanon 2022": np.nan, "Lebanon 2023": np.nan, "Lebanon 2024": np.nan, "Lebanon 2025": np.nan, "Lebanon 2026": 7, "Lebanon 2027": 8, "Change": "Declined (-1)"},
]

QS_SCORE_DATA = {
    "Overall Ranking Scores": {
        "AUB": [38.4, 41.9, 40.6, 51.6, 53.7], "LAU": [19.6, 17.8, 18.0, 30.6, 33.4], "USJ": [22.9, 18.6, 17.6, 27.7, 30.6], "LU": [19.5, 20.5, 21.9, 31.5, 27.7], "BAU": [14.5, 16.6, 19.2, 26.1, 26.3], "USEK": [21.6, 17.6, 15.9, 24.6, 23.8], "UoB": [22.9, 14.4, np.nan, 16.2, 14.8], "NDU": [15.2, 12.2, np.nan, 15.4, 13.1], "IUL": [np.nan, np.nan, np.nan, 14.9, 12.7],
    },
    "Academic Reputation": {
        "AUB": [27.2, 27.6, 28.6, 41.5, 43.0], "LAU": [9.9, 10.5, 13.5, 20.2, 20.0], "USJ": [9.1, 9.6, 8.2, 13.4, 15.8], "LU": [19.5, 23.7, 29.0, 32.9, 27.3], "BAU": [9.8, 13.4, 17.7, 20.0, 16.1], "USEK": [5.2, 6.0, 6.7, 11.1, 10.0], "UoB": [4.5, 4.9, np.nan, 8.0, 8.1], "NDU": [4.5, 4.5, np.nan, 6.5, 6.6], "IUL": [np.nan, np.nan, np.nan, 10.6, 7.8],
    },
    "Employer Reputation": {
        "AUB": [40.7, 41.6, 29.5, 58.1, 62.5], "LAU": [21.7, 28.2, 20.3, 44.6, 46.4], "USJ": [27.1, 27.6, 16.4, 38.2, 38.8], "LU": [47.8, 49.8, 34.4, 55.3, 42.2], "BAU": [15.9, 18.8, 14.8, 22.2, 14.3], "USEK": [8.6, 12.0, 6.4, 20.7, 27.2], "UoB": [11.1, 13.0, np.nan, 21.2, 19.6], "NDU": [12.3, 13.8, np.nan, 19.8, 23.8], "IUL": [np.nan, np.nan, np.nan, 13.4, 7.5],
    },
    "Faculty Student Ratio": {
        "AUB": [62.1, 57.3, 48.5, 52.3, 48.0], "LAU": [32.7, 35.5, 29.1, 31.3, 25.1], "USJ": [52.3, 46.8, 50.7, 62.3, 66.0], "LU": [12.7, 11.6, 10.1, 16.0, 16.6], "BAU": [14.3, 16.5, 19.1, 28.8, 30.8], "USEK": [57.3, 60.6, 62.3, 70.4, 68.0], "UoB": [88.3, 83.8, np.nan, 49.8, 50.1], "NDU": [31.8, 24.9, np.nan, 25.1, 19.7], "IUL": [np.nan, np.nan, np.nan, 39.6, 37.1],
    },
    "Citations per Faculty": {
        "AUB": [20.0, 24.2, 28.9, 37.8, 45.7], "LAU": [3.5, 3.2, 3.7, 10.7, 19.7], "USJ": [2.8, 2.5, 2.4, 4.2, 3.6], "LU": [2.0, 2.1, 2.2, 3.4, 3.0], "BAU": [2.3, 2.7, 3.3, 7.6, 8.8], "USEK": [1.8, 2.0, 2.1, 3.8, 3.8], "UoB": [1.9, 2.0, np.nan, 3.6, 3.8], "NDU": [3.6, 2.6, np.nan, 3.8, 3.4], "IUL": [np.nan, np.nan, np.nan, 1.2, 1.2],
    },
    "International Faculty Ratio": {
        "AUB": [74.9, 67.8, 63.2, 71.4, 66.7], "LAU": [88.2, 78.9, 73.3, 80.6, 79.1], "USJ": [88.8, 90.8, 91.3, 94.3, 96.6], "LU": [44.9, 43.3, 43.8, 52.2, 51.9], "BAU": [70.1, 80.1, 88.5, 94.8, 96.0], "USEK": [98.7, 99.0, 98.9, 99.4, 98.8], "UoB": [15.8, 12.6, np.nan, 20.5, 14.5], "NDU": [77.0, 84.2, np.nan, 87.9, 72.2], "IUL": [np.nan, np.nan, np.nan, 36.7, 33.5],
    },
    "International Student Ratio": {
        "AUB": [61.8, 46.8, 37.0, 45.2, 44.5], "LAU": [37.1, 26.4, 19.6, 26.6, 23.3], "USJ": [19.2, 19.7, 25.8, 40.7, 41.0], "LU": [34.3, 31.9, 29.5, 47.2, 45.1], "BAU": [43.5, 51.3, 48.2, 61.1, 61.0], "USEK": [37.3, 38.3, 37.8, 52.2, 47.1], "UoB": [22.8, 21.8, np.nan, 26.9, 22.6], "NDU": [24.1, 21.9, np.nan, 27.1, 21.9], "IUL": [np.nan, np.nan, np.nan, 98.8, 98.8],
    },
    "International Research Network": {
        "AUB": [73.8, 35.6, 73.1, 68.7, 64.3], "LAU": [12.5, 1.0, 36.5, 78.3, 87.1], "USJ": [19.5, 1.0, 13.1, 30.2, 40.6], "LU": [49.4, 2.3, 43.7, 59.9, 57.3], "BAU": [17.0, 1.1, 28.0, 29.6, 30.7], "USEK": [7.1, 1.0, 6.5, 9.6, 11.2], "UoB": [16.3, 1.0, np.nan, 14.4, 21.7], "NDU": [8.2, 1.0, np.nan, 7.3, 6.4], "IUL": [np.nan, np.nan, np.nan, 2.2, 1.6],
    },
    "Employment Outcomes": {
        "AUB": [99.0, 88.5, 97.0, 98.7, 99.8], "LAU": [21.2, 10.4, 19.9, 29.2, 37.6], "USJ": [8.4, 13.0, 33.4, 40.8, 49.4], "LU": [12.2, 9.9, 29.9, 38.9, 32.3], "BAU": [42.6, 18.2, 38.2, 44.1, 73.3], "USEK": [9.0, 9.5, 5.7, 7.3, 12.0], "UoB": [11.2, 8.2, np.nan, 3.8, 7.2], "NDU": [11.7, 8.0, np.nan, 3.9, 7.9], "IUL": [np.nan, np.nan, np.nan, 3.9, 6.4],
    },
    "Sustainability": {
        "AUB": [np.nan, 93.2, 80.5, 77.7, 83.0], "LAU": [np.nan, 7.8, 19.5, 58.3, 73.3], "USJ": [np.nan, 9.7, 1.4, 35.0, 49.1], "LU": [np.nan, 2.1, 5.8, 45.2, 56.8], "BAU": [np.nan, 1.1, 1.0, 42.1, 53.8], "USEK": [np.nan, 2.6, 1.1, 38.0, 41.4], "UoB": [np.nan, 1.0, np.nan, 33.6, 40.3], "NDU": [np.nan, 1.0, np.nan, 17.5, 22.6], "IUL": [np.nan, np.nan, np.nan, np.nan, np.nan],
    },
}

QS_ACADEMIC_NOMINATIONS = {
    "Domestic": {
        "AUB": [28, 76, 136, 206, 324, 384, 381, 375, 265, 199],
        "LAU": [30, 63, 101, 131, 207, 256, 247, 316, 176, 143],
        "LU": [34, 69, 99, 129, 202, 222, 246, 330, 222, 134],
        "USJ": [31, 60, 95, 127, 192, 214, 218, 213, 156, 127],
        "USEK": [15, 21, 41, 60, 96, 123, 126, 124, 79, 68],
        "UoB": [21, 31, 48, 68, 105, 111, 115, 119, 86, 67],
        "BAU": [9, 19, 33, 46, 85, 172, 352, 422, 107, 67],
        "NDU": [0, 0, 40, 51, 92, 95, 99, 93, 80, 54],
        "IUL": [0, 2, 3, 24, 53, 55, 116, 166, 41, 18],
    },
    "International": {
        "AUB": [258, 398, 514, 609, 749, 816, 806, 818, 695, 641],
        "LAU": [33, 54, 74, 98, 133, 171, 192, 968, 187, 175],
        "LU": [13, 26, 45, 182, 573, 1256, 1435, 2348, 232, 128],
        "BAU": [9, 23, 51, 63, 190, 770, 988, 1748, 197, 103],
        "USJ": [25, 44, 56, 76, 123, 131, 128, 125, 114, 103],
        "USEK": [13, 18, 20, 24, 43, 57, 63, 100, 111, 65],
        "UoB": [3, 5, 7, 20, 26, 40, 45, 51, 45, 43],
        "NDU": [0, 0, 75, 77, 87, 79, 63, 58, 57, 38],
        "IUL": [6, 16, 22, 41, 211, 223, 367, 914, 138, 31],
    },
}

QS_EMPLOYER_NOMINATIONS = {
    "Domestic": {
        "AUB": [32, 54, 111, 202, 274, 330, 348, 322, 258, 257],
        "LAU": [20, 32, 72, 129, 177, 239, 260, 321, 201, 213],
        "USJ": [16, 29, 72, 158, 217, 257, 260, 234, 168, 177],
        "LU": [15, 30, 57, 106, 168, 214, 214, 298, 186, 158],
        "USEK": [14, 23, 38, 68, 95, 124, 127, 125, 114, 131],
        "NDU": [0, 0, 39, 90, 109, 150, 154, 137, 105, 124],
        "UoB": [5, 10, 21, 63, 88, 125, 139, 146, 96, 94],
        "IUL": [0, 1, 1, 2, 15, 18, 17, 81, 16, 4],
    },
    "International": {
        "AUB": [140, 152, 185, 260, 410, 631, 682, 816, 676, 658],
        "LAU": [25, 30, 30, 47, 81, 123, 143, 392, 151, 132],
        "USJ": [6, 15, 47, 54, 76, 97, 102, 96, 73, 57],
        "LU": [8, 13, 5, 36, 95, 115, 120, 325, 84, 47],
        "USEK": [0, 1, 16, 30, 46, 56, 65, 61, 44, 40],
        "NDU": [0, 0, 21, 18, 23, 29, 33, 35, 37, 36],
        "UoB": [12, 12, 0, 5, 15, 27, 33, 40, 40, 33],
        "IUL": [0, 0, 5, 35, 69, 81, 89, 250, 40, 18],
    },
}

QS_NOMINATION_YEARS = list(range(2018, 2028))

QS_ACADEMIC_SUBJECT_2027 = pd.DataFrame([
    {"Subject": "Arts & Humanities", "Domestic": 23, "International": 41},
    {"Subject": "Engineering & Technology", "Domestic": 35, "International": 20},
    {"Subject": "Life Sciences & Medicine", "Domestic": 28, "International": 14},
    {"Subject": "Natural Sciences", "Domestic": 11, "International": 8},
    {"Subject": "Social Sciences & Management", "Domestic": 38, "International": 27},
])

QS_EMPLOYER_SUBJECT_2027 = pd.DataFrame([
    {"Subject": "Arts & Humanities", "Domestic": 11, "International": 6},
    {"Subject": "Engineering & Technology", "Domestic": 58, "International": 15},
    {"Subject": "Life Sciences & Medicine", "Domestic": 24, "International": 5},
    {"Subject": "Natural Sciences", "Domestic": 23, "International": 7},
    {"Subject": "Social Sciences & Management", "Domestic": 61, "International": 24},
])


# Historical academic-reputation subject-area nominations restored for the QS Ranking module.
# These values are used to rebuild the domestic/international subject-area line dashboards.
QS_SUBJECT_AREAS = [
    "Arts & Humanities",
    "Engineering & Technology",
    "Life Sciences & Medicine",
    "Natural Sciences",
    "Social Sciences & Management",
]

QS_SUBJECT_COLORS = {
    "Arts & Humanities": "#D62728",
    "Engineering & Technology": "#005A9C",
    "Life Sciences & Medicine": "#1B8F3A",
    "Natural Sciences": "#7A55CC",
    "Social Sciences & Management": "#FF7F0E",
}

QS_ACADEMIC_SUBJECT_HISTORY = {
    "Domestic": {
        "Arts & Humanities": [4, 11, 19, 19, 32, 32, 29, 27, 23, 23],
        "Engineering & Technology": [15, 24, 36, 49, 71, 69, 72, 69, 52, 35],
        "Life Sciences & Medicine": [5, 14, 23, 35, 47, 56, 56, 55, 35, 28],
        "Natural Sciences": [3, 3, 7, 9, 20, 22, 26, 28, 17, 11],
        "Social Sciences & Management": [7, 15, 22, 28, 46, 59, 59, 58, 48, 38],
    },
    "International": {
        "Arts & Humanities": [9, 21, 23, 27, 38, 39, 36, 35, 33, 41],
        "Engineering & Technology": [5, 5, 12, 18, 28, 29, 32, 32, 26, 20],
        "Life Sciences & Medicine": [3, 3, 4, 8, 14, 15, 17, 20, 17, 14],
        "Natural Sciences": [2, 2, 4, 7, 15, 17, 16, 15, 12, 8],
        "Social Sciences & Management": [6, 13, 14, 19, 34, 38, 36, 34, 33, 27],
    },
}


QS_EMPLOYER_SUBJECT_HISTORY = {
    "Domestic": {
        "Arts & Humanities": [3, 6, 10, 22, 30, 34, 32, 26, 13, 11],
        "Engineering & Technology": [3, 5, 18, 42, 55, 68, 71, 70, 51, 58],
        "Life Sciences & Medicine": [3, 5, 13, 26, 36, 42, 42, 36, 24, 24],
        "Natural Sciences": [1, 2, 6, 13, 20, 23, 22, 19, 15, 23],
        "Social Sciences & Management": [6, 11, 25, 55, 76, 90, 93, 83, 65, 61],
    },
    "International": {
        "Arts & Humanities": [1, 2, 9, 10, 11, 14, 14, 11, 5, 6],
        "Engineering & Technology": [1, 3, 10, 11, 16, 19, 21, 24, 22, 15],
        "Life Sciences & Medicine": [1, 4, 7, 9, 13, 15, 13, 12, 8, 5],
        "Natural Sciences": [1, 1, 9, 10, 15, 18, 20, 15, 11, 7],
        "Social Sciences & Management": [2, 5, 12, 14, 21, 31, 34, 34, 27, 24],
    },
}

QS_FR_LABELS = {
    "Overall Ranking Scores": "Score global QS",
    "Academic Reputation": "Réputation académique",
    "Employer Reputation": "Réputation employeur",
    "Faculty Student Ratio": "Ratio enseignants / étudiants",
    "Citations per Faculty": "Citations par enseignant",
    "International Faculty Ratio": "Ratio enseignants internationaux",
    "International Student Ratio": "Ratio étudiants internationaux",
    "International Research Network": "Réseau international de recherche",
    "Employment Outcomes": "Résultats d’employabilité",
    "Sustainability": "Durabilité",
    "Domestic": "Domestique",
    "International": "International",
}


def _qs_t(text_en, text_fr=None):
    # QS Ranking is intentionally kept in English, regardless of the global dashboard language.
    return text_en


def _qs_metric_label(metric):
    # QS Ranking is intentionally kept in English, regardless of the global dashboard language.
    return metric


def _qs_scores_long(metric=None):
    rows = []
    metrics = [metric] if metric else list(QS_SCORE_DATA.keys())
    for metric_name in metrics:
        for university, values in QS_SCORE_DATA[metric_name].items():
            for year, score in zip(QS_YEARS, values):
                rows.append({"Indicator": metric_name, "Indicateur": _qs_metric_label(metric_name), "University": university, "Year": year, "Score": score})
    return pd.DataFrame(rows)


def _qs_nomination_long(source, nomination_type):
    data = QS_ACADEMIC_NOMINATIONS if source == "academic" else QS_EMPLOYER_NOMINATIONS
    rows = []
    for university, values in data[nomination_type].items():
        for year, value in zip(QS_NOMINATION_YEARS, values):
            rows.append({"University": university, "Year": year, "Nominations": value, "Type": nomination_type})
    return pd.DataFrame(rows)


def _qs_polish_fig(fig, height=560, title=None):
    fig.update_layout(
        height=height,
        title=dict(text=title or "", font=dict(family="Candara, Arial", size=22, color=USJ_BLUE)),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Candara, Arial", size=13, color=USJ_TEXT),
        margin=dict(l=70, r=80, t=90 if title else 50, b=90),
        legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="center", x=0.5, title=None),
    )
    fig.update_xaxes(showgrid=False, linecolor="#DDE5F0", tickfont=dict(color=USJ_TEXT))
    fig.update_yaxes(gridcolor="#E8EDF5", zeroline=False, linecolor="#DDE5F0", tickfont=dict(color=USJ_TEXT))
    return fig


def _qs_grouped_score_chart(metric):
    df = _qs_scores_long(metric).dropna(subset=["Score"]).copy()
    df["Year"] = df["Year"].astype(str)
    fig = px.bar(
        df,
        x="University",
        y="Score",
        color="Year",
        category_orders={"University": QS_UNIVERSITIES, "Year": [str(y) for y in QS_YEARS]},
        color_discrete_map={str(y): QS_YEAR_COLORS[y] for y in QS_YEARS},
        barmode="group",
        text=df["Score"].map(lambda v: f"{v:.1f}"),
    )
    # Make values clearer and make USJ visually stand out among peer universities.
    fig.update_traces(textposition="outside", textfont=dict(size=15, color=USJ_TEXT, family="Candara, Arial"), cliponaxis=False)
    for trace in fig.data:
        x_values = list(trace.x) if hasattr(trace, "x") else []
        trace.marker.line = dict(
            color=[USJ_RED if str(x) == "USJ" else "rgba(255,255,255,0)" for x in x_values],
            width=[3 if str(x) == "USJ" else 0 for x in x_values],
        )
    fig = _qs_polish_fig(fig, height=660, title=f"{_qs_metric_label(metric)} - 2023-2027")
    max_score = df["Score"].max()
    y_top = 108 if pd.notna(max_score) and max_score > 80 else (max_score * 1.33 if pd.notna(max_score) else 100)
    fig.update_yaxes(title=_qs_metric_label(metric), range=[0, y_top], tickfont=dict(size=13, color=USJ_TEXT))
    fig.update_xaxes(title="", tickfont=dict(size=15, color=USJ_TEXT))
    # A light red band behind USJ improves readability without hiding the bars.
    try:
        usj_index = QS_UNIVERSITIES.index("USJ")
        fig.add_vrect(
            x0=usj_index - 0.48,
            x1=usj_index + 0.48,
            fillcolor="rgba(199,34,67,0.08)",
            line_width=0,
            layer="below",
        )
        fig.add_annotation(
            x="USJ",
            y=y_top * 0.98,
            text="<b>USJ</b>",
            showarrow=False,
            font=dict(family="Candara, Arial", size=15, color=USJ_RED),
            bgcolor="rgba(255,255,255,0.86)",
            bordercolor="rgba(199,34,67,0.25)",
            borderwidth=1,
            borderpad=3,
        )
    except Exception:
        pass
    return fig


def _qs_usj_indicator_trend_chart(metric):
    df = _qs_scores_long(metric).dropna(subset=["Score"]).copy()
    df = df[df["University"] == "USJ"].copy()
    df["Score label"] = df["Score"].map(lambda v: f"{v:.1f}")
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["Year"],
            y=df["Score"],
            mode="lines+markers+text",
            text=df["Score label"],
            textposition="top center",
            textfont=dict(family="Candara, Arial", size=15, color=USJ_BLUE),
            line=dict(color=USJ_BLUE, width=4),
            marker=dict(size=11, color=USJ_RED, line=dict(color="white", width=2)),
            name="USJ",
            hovertemplate="<b>USJ</b><br>Year: %{x}<br>Score: %{y:.1f}<extra></extra>",
        )
    )
    fig = _qs_polish_fig(fig, height=470, title=f"USJ trend - {_qs_metric_label(metric)}")
    max_score = df["Score"].max()
    min_score = df["Score"].min()
    if pd.notna(max_score) and pd.notna(min_score):
        pad = max(5, (max_score - min_score) * 0.22)
        y_min = max(0, min_score - pad)
        y_max = min(105, max_score + pad * 1.6)
        fig.update_yaxes(range=[y_min, y_max])
    fig.update_yaxes(title="Score")
    fig.update_xaxes(title="Year", dtick=1)
    fig.update_layout(showlegend=False, margin=dict(l=70, r=90, t=90, b=80))
    return fig


def _qs_lebanon_rank_chart():
    table = pd.DataFrame(QS_WORLD_RANKING_DATA)
    rank_cols = [c for c in table.columns if c.startswith("Lebanon ")]
    rows = []
    for _, row in table.iterrows():
        for col in rank_cols:
            year = int(col.split()[-1])
            rows.append({"University": row["University"], "Year": year, "Rank": row[col]})
    df = pd.DataFrame(rows).dropna(subset=["Rank"])
    fig = px.line(
        df,
        x="Year",
        y="Rank",
        color="University",
        markers=True,
        category_orders={"University": QS_UNIVERSITIES},
        color_discrete_sequence=PLOTLY_SEQ,
    )
    fig.update_traces(line=dict(width=2.6), marker=dict(size=7), opacity=0.72)
    # USJ is intentionally shown as a dashed, thicker red line to avoid confusion with similar colors.
    for trace in fig.data:
        if trace.name == "USJ":
            trace.update(
                line=dict(width=5, dash="dash", color=USJ_RED),
                marker=dict(size=11, color=USJ_RED, symbol="diamond", line=dict(color="white", width=2)),
                opacity=1,
            )
        elif trace.name == "AUB":
            trace.update(line=dict(width=3, color=USJ_BLUE), marker=dict(size=8), opacity=0.95)
    fig = _qs_polish_fig(fig, height=540, title="Ranking in Lebanon")
    fig.update_yaxes(autorange="reversed", dtick=1, title="Rank", tickfont=dict(size=13, color=USJ_TEXT))
    fig.update_xaxes(dtick=1, title="Year", tickfont=dict(size=13, color=USJ_TEXT))
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="center", x=0.5, title=None))
    return fig


def _qs_nomination_line_chart(source="academic", nomination_type="Domestic"):
    df = _qs_nomination_long(source, nomination_type)
    fig = px.line(
        df,
        x="Year",
        y="Nominations",
        color="University",
        markers=True,
        category_orders={"University": QS_UNIVERSITIES},
        color_discrete_sequence=PLOTLY_SEQ,
    )
    fig.update_traces(line=dict(width=3), marker=dict(size=7), opacity=0.72)
    for trace in fig.data:
        if trace.name == "USJ":
            trace.update(
                line=dict(width=5, dash="dash", color=USJ_RED),
                marker=dict(size=11, color=USJ_RED, symbol="diamond", line=dict(color="white", width=2)),
                opacity=1,
            )
        elif trace.name == "AUB":
            trace.update(line=dict(width=3.4, color=USJ_BLUE), marker=dict(size=8), opacity=0.95)
    title_base = _qs_t("Academic reputation nominations", "Nominations de réputation académique") if source == "academic" else _qs_t("Employer reputation nominations", "Nominations de réputation employeur")
    type_label = _qs_t(nomination_type, QS_FR_LABELS.get(nomination_type, nomination_type))
    fig = _qs_polish_fig(fig, height=620, title=f"{title_base} - {type_label}")
    fig.update_yaxes(title=_qs_t("Number of nominations", "Nombre de nominations"))
    fig.update_xaxes(title="Année" if LANG == "Français" else "Year", dtick=1)
    return fig



def _qs_metric_comparison_line_chart(metric):
    """Line chart comparing Lebanese universities for the selected QS indicator.

    This restores the line-chart view used in the ranking section: all universities are
    visible, while USJ is highlighted with a dashed red line.
    """
    df = _qs_scores_long(metric).dropna(subset=["Score"]).copy()
    fig = px.line(
        df,
        x="Year",
        y="Score",
        color="University",
        markers=True,
        category_orders={"University": QS_UNIVERSITIES},
        color_discrete_sequence=PLOTLY_SEQ,
    )
    fig.update_traces(line=dict(width=2.8), marker=dict(size=7), opacity=0.72)
    for trace in fig.data:
        if trace.name == "USJ":
            trace.update(
                line=dict(width=5, dash="dash", color=USJ_RED),
                marker=dict(size=11, color=USJ_RED, symbol="diamond", line=dict(color="white", width=2)),
                opacity=1,
            )
        elif trace.name == "AUB":
            trace.update(line=dict(width=3.4, color=USJ_BLUE), marker=dict(size=8), opacity=0.95)
    fig = _qs_polish_fig(fig, height=560, title=f"Trend comparison - {_qs_metric_label(metric)}")
    fig.update_yaxes(title="Score", tickfont=dict(size=13, color=USJ_TEXT))
    fig.update_xaxes(title="Year", dtick=1, tickfont=dict(size=13, color=USJ_TEXT))
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="center", x=0.5, title=None))
    return fig


def _qs_subject_history_long(source="academic", nomination_type="Domestic"):
    """Return long-format subject-area nominations for Academic or Employer historical figures."""
    data_source = QS_ACADEMIC_SUBJECT_HISTORY if source == "academic" else QS_EMPLOYER_SUBJECT_HISTORY
    data = data_source.get(nomination_type, {})
    rows = []
    for subject in QS_SUBJECT_AREAS:
        values = data.get(subject, [])
        for year, value in zip(QS_NOMINATION_YEARS, values):
            rows.append({"Subject": subject, "Year": year, "Nominations": value, "Type": nomination_type})
    return pd.DataFrame(rows)



def _qs_add_non_overlapping_point_labels(fig, df, value_col="Nominations"):
    """Add point labels with dynamic staggering to reduce overlaps in subject-area line charts."""
    label_df = df.copy()
    label_df[value_col] = pd.to_numeric(label_df[value_col], errors="coerce")
    label_df = label_df.dropna(subset=[value_col])

    # Colors stay aligned with subject colors.
    subject_colors = QS_SUBJECT_COLORS

    for year, year_df in label_df.groupby("Year"):
        year_df = year_df.sort_values(value_col).reset_index(drop=True)

        # Build clusters of close values for the same year.
        clusters = []
        current_cluster = []
        last_value = None
        for _, row in year_df.iterrows():
            value = float(row[value_col])
            if last_value is None or abs(value - last_value) <= 4:
                current_cluster.append(row)
            else:
                clusters.append(current_cluster)
                current_cluster = [row]
            last_value = value
        if current_cluster:
            clusters.append(current_cluster)

        for cluster in clusters:
            cluster_size = len(cluster)

            if cluster_size == 1:
                row = cluster[0]
                value = float(row[value_col])
                # Put high values above and low values below when isolated.
                yshift = 16 if value >= year_df[value_col].median() else -16
                xshift = 0
                font_size = 11
            else:
                # Alternating offsets for close points. This avoids labels like 23/24 or 13/15 sitting on top of each other.
                offsets = [-22, 22, -34, 34, -46, 46, -58, 58]
                x_offsets = [-8, 8, -14, 14, -20, 20, -26, 26]
                for pos, row in enumerate(cluster):
                    value = float(row[value_col])
                    yshift = offsets[pos % len(offsets)]
                    xshift = x_offsets[pos % len(x_offsets)]
                    fig.add_annotation(
                        x=row["Year"],
                        y=value,
                        text=f"<b>{int(round(value))}</b>",
                        showarrow=False,
                        xshift=xshift,
                        yshift=yshift,
                        font=dict(
                            family="Candara, Arial",
                            size=10.5,
                            color=subject_colors.get(row["Subject"], USJ_TEXT),
                        ),
                        bgcolor="rgba(255,255,255,0.88)",
                        bordercolor="rgba(216,226,240,0.95)",
                        borderwidth=1,
                        borderpad=2,
                        opacity=0.96,
                    )
                continue

            fig.add_annotation(
                x=row["Year"],
                y=value,
                text=f"<b>{int(round(value))}</b>",
                showarrow=False,
                xshift=xshift,
                yshift=yshift,
                font=dict(
                    family="Candara, Arial",
                    size=font_size,
                    color=subject_colors.get(row["Subject"], USJ_TEXT),
                ),
                bgcolor="rgba(255,255,255,0.78)",
                bordercolor="rgba(216,226,240,0.85)",
                borderwidth=1,
                borderpad=2,
                opacity=0.94,
            )
    return fig


def _qs_subject_area_line_dashboard(source="academic", nomination_type="Domestic"):
    """Historical subject-area line chart used for both Academic and Employer Reputation."""
    df = _qs_subject_history_long(source, nomination_type)
    if df.empty:
        return _qs_subject_selected_bar_chart(source, nomination_type)

    source_label = "Academic Reputation" if source == "academic" else "Employer Reputation"
    title = f"{nomination_type} {source_label} Nominations by Subject Area (2018-2027)"

    fig = go.Figure()
    text_positions = {
        "Arts & Humanities": "bottom center",
        "Engineering & Technology": "top center",
        "Life Sciences & Medicine": "bottom center",
        "Natural Sciences": "top center",
        "Social Sciences & Management": "top center",
    }

    for subject in QS_SUBJECT_AREAS:
        subject_df = df[df["Subject"] == subject].copy()
        fig.add_trace(
            go.Scatter(
                x=subject_df["Year"],
                y=subject_df["Nominations"],
                mode="lines+markers",
                line=dict(color=QS_SUBJECT_COLORS[subject], width=3.2),
                marker=dict(size=8, color=QS_SUBJECT_COLORS[subject], line=dict(color="white", width=1.4)),
                name=subject,
                cliponaxis=False,
                hovertemplate=f"<b>{subject}</b><br>Year: %{{x}}<br>Nominations: %{{y}}<extra></extra>",
            )
        )

    fig.add_vrect(
        x0=2025.5,
        x1=2027.5,
        fillcolor="rgba(232,241,250,0.85)",
        line_width=0,
        layer="below",
    )

    fig = _qs_add_non_overlapping_point_labels(fig, df)

    fig = _qs_polish_fig(fig, height=610, title=title)
    max_value = pd.to_numeric(df["Nominations"], errors="coerce").max()
    y_top = max(10, max_value * 1.18) if pd.notna(max_value) else None
    if y_top:
        fig.update_yaxes(range=[0, y_top])

    fig.update_yaxes(title="Number of ranked subjects")
    fig.update_xaxes(title="Year", dtick=1)
    fig.update_layout(
        legend=dict(
            orientation="v",
            yanchor="top",
            y=0.98,
            xanchor="left",
            x=0.02,
            bgcolor="rgba(255,255,255,0.85)",
            bordercolor="#D9E4F5",
            borderwidth=1,
            font=dict(family="Candara, Arial", size=12, color=USJ_TEXT),
            title=None,
        ),
        margin=dict(l=75, r=40, t=95, b=75),
    )
    return fig


def _qs_subject_status_cards(source="academic", nomination_type="Domestic"):
    """Right-side status cards for the selected subject-area historical figure."""
    data_source = QS_ACADEMIC_SUBJECT_HISTORY if source == "academic" else QS_EMPLOYER_SUBJECT_HISTORY
    data = data_source.get(nomination_type, {})

    st.markdown(
        f"""
        <div style="font-family:Candara, Arial, sans-serif; margin-top:8px;">
            <div style="font-size:22px; font-weight:900; color:{USJ_BLUE}; margin-bottom:4px;">2027 Status</div>
            <div style="font-size:13px; color:#6B7280; margin-bottom:14px;">Value and variation from 2026</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for subject in QS_SUBJECT_AREAS:
        values = data.get(subject, [])
        if len(values) < 2:
            continue

        value_2026 = values[-2]
        value_2027 = values[-1]
        if value_2026 in [0, None] or pd.isna(value_2026):
            variation = np.nan
        else:
            variation = (value_2027 - value_2026) / value_2026 * 100

        color = QS_SUBJECT_COLORS.get(subject, USJ_BLUE)
        variation_text = "NA" if pd.isna(variation) else f"{variation:+.1f}%"
        variation_color = USJ_GREEN if pd.notna(variation) and variation >= 0 else USJ_RED

        st.markdown(
            f"""
            <div style="
                border:1px solid #D9E4F5;
                border-left:5px solid {color};
                background:#FFFFFF;
                border-radius:0px;
                padding:10px 12px;
                margin-bottom:12px;
                min-height:58px;
                box-shadow:0 3px 10px rgba(35,43,105,0.04);
                font-family:Candara, Arial, sans-serif;
            ">
                <div style="font-size:12px; font-weight:900; color:{USJ_TEXT}; margin-bottom:5px;">{html_escape(subject)}</div>
                <div style="display:flex; justify-content:space-between; gap:8px; align-items:center;">
                    <span style="font-size:12px; color:#536173;">2027 value: <b>{int(value_2027)}</b></span>
                    <span style="font-size:12px; font-weight:900; color:{variation_color};">{variation_text}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _qs_render_subject_area_trend(source="academic", nomination_type="Domestic"):
    """Render the subject-area chart and status cards in separate columns to avoid overlap."""
    left_col, right_col = st.columns([4.4, 1.05])
    with left_col:
        st.plotly_chart(_qs_subject_area_line_dashboard(source, nomination_type), use_container_width=True)
    with right_col:
        _qs_subject_status_cards(source, nomination_type)

    st.markdown(
        "<div style='font-family:Candara, Arial, sans-serif; color:#6B7280; font-size:12px; text-align:center; margin-top:-6px;'>Note: Final variation is calculated as (2027 value - 2026 value) / 2026 value.</div>",
        unsafe_allow_html=True,
    )


def _qs_subject_selected_bar_chart(source="academic", nomination_type="Domestic"):
    """Selected Domestic/International subject chart for the chosen reputation source."""
    df = QS_ACADEMIC_SUBJECT_2027.copy() if source == "academic" else QS_EMPLOYER_SUBJECT_2027.copy()
    if nomination_type not in df.columns:
        nomination_type = "Domestic"
    chart_df = df[["Subject", nomination_type]].rename(columns={nomination_type: "Nominations"}).copy()
    chart_df = chart_df.sort_values("Nominations", ascending=True)

    source_label = "Academic Reputation" if source == "academic" else "Employer Reputation"
    title = f"{nomination_type} {source_label} Nominations by Subject Area - 2027"

    fig = px.bar(
        chart_df,
        y="Subject",
        x="Nominations",
        orientation="h",
        text="Nominations",
        color="Subject",
        color_discrete_map=QS_SUBJECT_COLORS,
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker_line_color="white",
        marker_line_width=1.3,
        textfont=dict(family="Candara, Arial", size=13, color=USJ_TEXT),
        hovertemplate="<b>%{y}</b><br>Nominations: %{x}<extra></extra>",
    )
    fig = _qs_polish_fig(fig, height=470, title=title)
    fig.update_layout(showlegend=False, margin=dict(l=80, r=90, t=60, b=65))
    fig.update_xaxes(title="Number of nominations", gridcolor="#E8EDF5", rangemode="tozero")
    fig.update_yaxes(title="", tickfont=dict(size=12.5, color=USJ_TEXT))
    return fig


def _qs_subject_bar_chart(source="academic"):
    """Domestic-vs-international 2027 subject summary, kept as an optional summary chart."""
    df = QS_ACADEMIC_SUBJECT_2027.copy() if source == "academic" else QS_EMPLOYER_SUBJECT_2027.copy()
    long_df = df.melt(id_vars=["Subject"], value_vars=["Domestic", "International"], var_name="Type", value_name="Nominations")
    long_df["Type label"] = long_df["Type"].map(lambda x: _qs_t(x, QS_FR_LABELS.get(x, x)))
    fig = px.bar(
        long_df,
        y="Subject",
        x="Nominations",
        color="Type label",
        orientation="h",
        barmode="group",
        text="Nominations",
        color_discrete_sequence=[USJ_BLUE, USJ_RED],
    )
    fig.update_traces(textposition="outside", cliponaxis=False, textfont=dict(color=USJ_TEXT, size=13))
    source_label = "Academic Reputation" if source == "academic" else "Employer Reputation"
    fig = _qs_polish_fig(fig, height=500, title=f"{source_label}: Domestic vs International Nominations by Subject Area - 2027")
    fig.update_xaxes(title="Number of nominations")
    fig.update_yaxes(title="")
    return fig
def _qs_table_card(df, title, note=None, max_height=520):
    return render_factbook_table(df, title, note=note, max_height=max_height)


def _qs_module_css():
    st.markdown(
        f"""
        <style>
        .qs-shell {{font-family:Candara, Arial, sans-serif; color:{USJ_TEXT};}}
        .qs-hero {{position:relative; overflow:hidden; background:radial-gradient(circle at 91% 8%, rgba(199,34,67,0.45) 0%, transparent 30%), linear-gradient(135deg, {USJ_BLUE} 0%, #232B69 50%, #171C52 100%); border-radius:34px; padding:44px 50px; color:white; box-shadow:0 22px 52px rgba(35,43,105,0.28); margin:8px 0 26px 0;}}
        .qs-hero:after {{content:""; position:absolute; right:-160px; top:-160px; width:420px; height:420px; border-radius:999px; border:1px solid rgba(255,255,255,0.13);}}
        .qs-hero-content {{position:relative; z-index:1; max-width:1120px;}}
        .qs-badge {{display:inline-block; background:rgba(255,255,255,0.14); border:1px solid rgba(255,255,255,0.28); color:white; padding:9px 16px; border-radius:999px; font-size:14px; font-weight:900; margin-bottom:18px;}}
        .qs-kicker {{font-size:15px; font-weight:950; letter-spacing:0.11em; text-transform:uppercase; color:#E8D9C7; margin-bottom:10px;}}
        .qs-title {{font-size:50px; line-height:1.10; font-weight:950; margin:0 0 18px 0; color:white; max-width:1060px;}}
        .qs-subtitle {{font-size:20px; line-height:1.65; max-width:1100px; color:rgba(255,255,255,0.94); margin-bottom:12px;}}
        .qs-stat-grid {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; max-width:900px; margin-top:24px;}}
        .qs-stat {{background:rgba(255,255,255,0.13); border:1px solid rgba(255,255,255,0.23); border-radius:20px; padding:16px 18px; backdrop-filter:blur(8px);}}
        .qs-stat-value {{font-size:28px; font-weight:950; color:white; line-height:1.25;}}
        .qs-stat-label {{font-size:13px; color:rgba(255,255,255,0.84); margin-top:6px; font-weight:750;}}
        .qs-grid-2 {{display:grid; grid-template-columns:1fr 1fr; gap:20px; margin:22px 0;}}
        .qs-panel {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:26px; padding:25px 28px; box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .qs-panel.gold {{border-left:8px solid {USJ_GOLD};}}
        .qs-panel.red {{border-left:8px solid {USJ_RED};}}
        .qs-panel.blue {{border-left:8px solid {USJ_BLUE};}}
        .qs-panel-title {{font-size:24px; font-weight:950; color:{USJ_BLUE}; margin-bottom:10px;}}
        .qs-panel-text {{font-size:16px; line-height:1.72; color:{USJ_TEXT};}}
        .qs-value-grid {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin:20px 0 24px 0;}}
        .qs-value-card {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:22px; padding:21px; min-height:140px; box-shadow:0 8px 22px rgba(35,43,105,0.07);}}
        .qs-value-dot {{width:34px; height:6px; border-radius:999px; background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD}); margin-bottom:15px;}}
        .qs-value-title {{color:{USJ_BLUE}; font-size:19px; font-weight:950; margin-bottom:8px;}}
        .qs-value-text {{color:#5F6B7A; font-size:15px; line-height:1.55;}}
        .qs-note {{font-size:13px; line-height:1.55; color:#5F6B7A; background:#F8FAFE; border:1px solid #DDE5F0; border-radius:16px; padding:12px 14px; margin:10px 0 18px 0;}}
        .qs-kpi-card-fb {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:22px; padding:22px 22px 20px 22px; min-height:142px; box-shadow:0 10px 26px rgba(35,43,105,0.08); font-family:Candara, Arial, sans-serif;}}
        .qs-kpi-card-fb:hover {{transform:translateY(-1px); box-shadow:0 14px 30px rgba(35,43,105,0.11);}}
        .qs-kpi-accent {{width:34px; height:5px; border-radius:999px; margin-bottom:14px;}}
        .qs-kpi-label-fb {{font-size:15px; font-weight:900; color:{USJ_TEXT}; margin-bottom:14px; line-height:1.25;}}
        .qs-kpi-value-fb {{font-size:32px; line-height:1.05; font-weight:950; margin-bottom:14px; letter-spacing:0.2px;}}
        .qs-kpi-caption-fb {{font-size:13px; color:#5F6B7A; line-height:1.35; font-weight:650;}}

        .qs-kpi-grid {{display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:18px; margin:20px 0 28px 0;}}
        .qs-kpi-card {{background:#FFFFFF; border:1px solid #DDE5F0; border-radius:22px; padding:24px 22px; min-height:148px; box-shadow:0 10px 26px rgba(35,43,105,0.08);}}
        .qs-kpi-label {{font-size:17px; font-weight:950; color:#1B2A41; margin-bottom:20px;}}
        .qs-kpi-value {{font-size:34px; line-height:1.05; font-weight:950; margin-bottom:18px; letter-spacing:0.2px;}}
        .qs-kpi-caption {{font-size:15px; color:#5F6B7A; line-height:1.35; font-weight:650;}}
        @media (max-width:1200px) {{.qs-kpi-grid {{grid-template-columns:repeat(3,minmax(0,1fr));}}}}
        @media (max-width:900px) {{.qs-grid-2, .qs-value-grid, .qs-stat-grid, .qs-kpi-grid {{grid-template-columns:1fr;}} .qs-title {{font-size:36px;}}}}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_qs_ranking_landing_page():
    """Introductory page for the QS Ranking dashboard section. English-only section."""
    _qs_module_css()
    logo_html = _factbook_logo_html(width=320)

    hero_kicker = "QS WORLD UNIVERSITY RANKINGS 2022-2027"
    hero_title = "Turn QS ranking data into a strategic dashboard"
    hero_subtitle = "An institutional reading of USJ’s position in the QS World University Rankings, performance indicators, and academic and employer reputation nominations."
    stat_items = [("2022-2027", "Period analyzed"), ("9", "QS indicators"), ("5", "Dashboard views")]
    why_title = "Why monitor QS rankings?"
    why_text = "QS monitoring helps identify the reputation, research, internationalization, employability and sustainability levers that shape institutional positioning."
    decide_title = "What it supports"
    decide_text = "It supports priorities for data collection, indicator improvement, nomination mobilization and institutional communication."
    value_title = "Added value for USJ"
    value_items = [
        ("Institutional positioning", "Compare USJ’s evolution in the Lebanese and international context."),
        ("Indicator monitoring", "Identify indicators that improved, declined or need targeted institutional follow-up."),
        ("Reputation intelligence", "Track academic and employer nominations, domestic and international."),
        ("Benchmarking", "Compare Lebanese universities across ranking years and QS indicators."),
        ("Strategic reporting", "Prepare clear evidence for quality meetings, rankings follow-up and leadership reporting."),
        ("Action planning", "Translate ranking results into targeted institutional actions."),
    ]
    modules_title = "What this section contains"
    modules = [
        ("01", "Summary", "General view of USJ’s ranking position and key QS indicators."),
        ("02", "QS indicators", "Official weights and methodological reading of indicators."),
        ("03", "USJ results", "Native charts by indicator, university and year."),
        ("04", "Academic reputation", "Historical academic nominations and subject distribution."),
        ("05", "Employer reputation", "Historical employer nominations and subject distribution."),
    ]

    stat_html = "".join(f"<div class='qs-stat'><div class='qs-stat-value'>{html_escape(value)}</div><div class='qs-stat-label'>{html_escape(label)}</div></div>" for value, label in stat_items)
    values_html = "".join(f"<div class='qs-value-card'><div class='qs-value-dot'></div><div class='qs-value-title'>{html_escape(title)}</div><div class='qs-value-text'>{html_escape(text)}</div></div>" for title, text in value_items)
    modules_html = "".join(f"<div class='qs-value-card'><div class='qs-value-title'>{html_escape(number)}. {html_escape(title)}</div><div class='qs-value-text'>{html_escape(text)}</div></div>" for number, title, text in modules)

    st.markdown(
        f"""
        <div class='qs-shell'>
            <div style='display:flex; justify-content:flex-end; margin:0 0 8px 0;'>{logo_html}</div>
            <div class='qs-hero'>
                <div class='qs-hero-content'>
                    <div class='qs-badge'>Saint Joseph University of Beirut - Quality Assurance Unit</div>
                    <div class='qs-kicker'>{html_escape(hero_kicker)}</div>
                    <div class='qs-title'>{html_escape(hero_title)}</div>
                    <div class='qs-subtitle'>{html_escape(hero_subtitle)}</div>
                    <div class='qs-stat-grid'>{stat_html}</div>
                </div>
            </div>
            <div class='qs-grid-2'>
                <div class='qs-panel gold'><div class='qs-panel-title'>{html_escape(why_title)}</div><div class='qs-panel-text'>{html_escape(why_text)}</div></div>
                <div class='qs-panel red'><div class='qs-panel-title'>{html_escape(decide_title)}</div><div class='qs-panel-text'>{html_escape(decide_text)}</div></div>
            </div>
            <div class='qs-panel blue'>
                <div class='qs-panel-title'>{html_escape(value_title)}</div>
                <div class='qs-value-grid'>{values_html}</div>
            </div>
            <div class='qs-panel blue' style='margin-top:22px;'>
                <div class='qs-panel-title'>{html_escape(modules_title)}</div>
                <div class='qs-value-grid'>{modules_html}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    action_cols = st.columns([1.35, 1.10, 3.55])
    with action_cols[0]:
        if st.button("Enter QS Ranking", use_container_width=True, type="primary", key="enter_qs_dashboard_from_intro"):
            st.session_state["dashboard_started"] = True
            st.rerun()
    with action_cols[1]:
        if st.button("Back to portal", use_container_width=True, key="back_to_portal_from_qs_intro"):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()


def render_qs_ranking_module():
    """Interactive QS Ranking section with native Plotly figures, English-only."""
    _qs_module_css()

    st.markdown(
        f"""
        <div class='control-panel'>
            <div class='control-title'>QS Ranking</div>
            <div class='control-subtitle'>Native charts built from the QS World University Rankings 2022-2027 data.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    top_cols = st.columns([1.0, 1.0, 4.0])
    with top_cols[0]:
        if st.button("Presentation", key="qs_back_intro", use_container_width=True):
            st.session_state["dashboard_started"] = False
            st.rerun()
    with top_cols[1]:
        if st.button("Portal", key="qs_back_portal", use_container_width=True):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()

    nav_options = ["Summary", "QS indicators", "USJ results", "Academic reputation", "Employer reputation"]
    selected = st.radio(
        "QS navigation",
        nav_options,
        horizontal=True,
        label_visibility="collapsed",
        key="qs_internal_navigation",
    )

    if selected == "Summary":
        usj_2027 = QS_SCORE_DATA["Overall Ranking Scores"]["USJ"][-1]
        usj_world_2027 = "537"
        usj_lebanon_2027 = "3"
        usj_change = QS_WORLD_RANKING_DATA[2]["Change"]
        usj_ar_2027 = QS_SCORE_DATA["Academic Reputation"]["USJ"][-1]
        usj_er_2027 = QS_SCORE_DATA["Employer Reputation"]["USJ"][-1]

        kpi_items = [
            ("USJ QS score", f"{usj_2027:.1f}", "Overall ranking score 2027", USJ_BLUE),
            ("World rank", usj_world_2027, "QS WUR 2027", USJ_BLUE),
            ("Lebanon rank", usj_lebanon_2027, "National position 2027", USJ_RED),
            ("Change", usj_change, "Lebanon rank 2026-2027", USJ_ORANGE),
            ("Academic reputation", f"{usj_ar_2027:.1f}", "USJ score 2027", USJ_GREEN),
            ("Employer reputation", f"{usj_er_2027:.1f}", "USJ score 2027", USJ_GREEN),
        ]
        # Factbook-style KPI cards for QS Summary.
        # Rendered as HTML cards with unsafe_allow_html=True, not st.metric, to match the Factbook design.
        kpi_cols = st.columns(6)
        for col, (label, value, caption, color) in zip(kpi_cols, kpi_items):
            with col:
                st.markdown(
                    f"""
                    <div class="qs-kpi-card-fb">
                        <div class="qs-kpi-accent" style="background:linear-gradient(90deg,{color},{USJ_RED},{USJ_GOLD});"></div>
                        <div class="qs-kpi-label-fb">{html_escape(label)}</div>
                        <div class="qs-kpi-value-fb" style="color:{color};">{html_escape(value)}</div>
                        <div class="qs-kpi-caption-fb">{html_escape(caption)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.plotly_chart(_qs_lebanon_rank_chart(), use_container_width=True)
        rank_table = pd.DataFrame(QS_WORLD_RANKING_DATA)
        _qs_table_card(rank_table, "Lebanese universities ranking 2022-2027", max_height=520)

    elif selected == "QS indicators":
        indicator_rows = [(en, weight_en) for en, weight_en, _, _ in QS_INDICATORS]
        table = pd.DataFrame(indicator_rows, columns=["Indicator", "Weight"])
        title_table = "QS World University Rankings indicators and weights"
        _qs_table_card(table, title_table, max_height=285)
        weight_df = table.copy()
        weight_df["WeightValue"] = weight_df["Weight"].astype(str).str.replace("%", "", regex=False).astype(float)
        fig = px.bar(
            weight_df.sort_values("WeightValue"),
            x="WeightValue",
            y="Indicator",
            orientation="h",
            text="Weight",
            color="WeightValue",
            color_continuous_scale=PLOTLY_CONT,
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig = _qs_polish_fig(fig, height=520, title=title_table)
        fig.update_layout(margin=dict(l=70, r=80, t=55, b=75))
        fig.update_xaxes(title="Weight (%)")
        fig.update_yaxes(title="")
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

    elif selected == "USJ results":
        metric_options = list(QS_SCORE_DATA.keys())
        selected_label = st.selectbox("Indicator", metric_options, key="qs_score_metric_selector")
        st.plotly_chart(_qs_grouped_score_chart(selected_label), use_container_width=True)
        st.plotly_chart(_qs_metric_comparison_line_chart(selected_label), use_container_width=True)
        st.plotly_chart(_qs_usj_indicator_trend_chart(selected_label), use_container_width=True)
        score_table = _qs_scores_long(selected_label).pivot_table(index="University", columns="Year", values="Score", aggfunc="first").reset_index()
        score_table = score_table.set_index("University").reindex(QS_UNIVERSITIES).reset_index()
        _qs_table_card(score_table, f"{selected_label} - 2023-2027", max_height=520)

    elif selected == "Academic reputation":
        nomination_type = st.radio(
            "Nomination type",
            ["Domestic", "International"],
            horizontal=True,
            key="qs_academic_nomination_type",
        )
        st.plotly_chart(_qs_nomination_line_chart("academic", nomination_type), use_container_width=True)

        st.markdown(f"### {nomination_type} academic reputation nominations by subject area")
        _qs_render_subject_area_trend("academic", nomination_type)

        table = _qs_nomination_long("academic", nomination_type).pivot_table(index="University", columns="Year", values="Nominations", aggfunc="first").reset_index()
        _qs_table_card(table, f"Academic reputation nominations - {nomination_type}", max_height=520)

    elif selected == "Employer reputation":
        nomination_type = st.radio(
            "Nomination type",
            ["Domestic", "International"],
            horizontal=True,
            key="qs_employer_nomination_type",
        )
        st.plotly_chart(_qs_nomination_line_chart("employer", nomination_type), use_container_width=True)

        st.markdown(f"### {nomination_type} employer reputation nominations by subject area")
        _qs_render_subject_area_trend("employer", nomination_type)

        table = _qs_nomination_long("employer", nomination_type).pivot_table(index="University", columns="Year", values="Nominations", aggfunc="first").reset_index()
        _qs_table_card(table, f"Employer reputation nominations - {nomination_type}", max_height=520)

    gc.collect()



# =====================================================
# Strategic Plan 2027 module helpers
# =====================================================

STRATEGIC_PLAN_2027_FILE_CANDIDATES = [
    "PS2027.xlsx",
    "Plan_Strategique_2027.xlsx",
    "Plan Stratégique 2027.xlsx",
    "Plan Strategique 2027.xlsx",
]


def find_strategic_plan_2027_file():
    for file_name in STRATEGIC_PLAN_2027_FILE_CANDIDATES:
        if os.path.exists(file_name):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size

    for file_name in os.listdir("."):
        lower = file_name.lower().replace("é", "e").replace("è", "e").replace("ê", "e")
        if lower.endswith((".xlsx", ".xls")) and ("ps2027" in lower or "strateg" in lower):
            stat = os.stat(file_name)
            return file_name, stat.st_mtime, stat.st_size
    return None, None, None


@st.cache_data(show_spinner=False)
def load_strategic_plan_2027(file_path, file_mtime, file_size):
    df = pd.read_excel(file_path)
    df.columns = df.columns.astype(str).str.replace("\u00a0", " ").str.strip()

    # Column I in the source file is "Formule". It must not appear in the dashboard.
    formula_columns = [col for col in df.columns if str(col).strip().lower() == "formule"]
    if formula_columns:
        df = df.drop(columns=formula_columns)

    df = df.dropna(how="all").copy()
    for col in df.columns:
        if _ps_is_year_column(col) or str(col).strip() == "Nombre d'Objectifs":
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _ps_is_year_column(col):
    return bool(re.match(r"^\d{4}-\d{4}$", str(col).strip()))


def _ps_year_columns(df):
    return [col for col in df.columns if _ps_is_year_column(col)]


def _ps_clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).replace("\u00a0", " ").strip()


def _ps_format_indicator_value(value, unit=None):
    if pd.isna(value) or str(value).strip() == "":
        return ""
    try:
        numeric = float(value)
    except Exception:
        return str(value)

    unit_label = _ps_clean_text(unit).lower()
    if "ratio" in unit_label or "taux" in unit_label:
        pct = numeric * 100 if abs(numeric) <= 1.5 else numeric
        return f"{pct:.2f}%"
    if "montant" in unit_label or "$" in unit_label:
        return f"{numeric:,.0f} $".replace(",", " ")
    if "moyenne" in unit_label:
        return f"{numeric:.2f}"
    if abs(numeric - round(numeric)) < 0.000001:
        return f"{int(round(numeric)):,}".replace(",", " ")
    return f"{numeric:,.1f}".replace(",", " ")


def _ps_table_value(row, col):
    value = row.get(col, "")
    if _ps_is_year_column(col):
        return _ps_format_indicator_value(value, row.get("Unité", ""))
    if str(col).strip() == "Nombre d'Objectifs":
        return _ps_format_indicator_value(value, "Effectif")
    return _ps_clean_text(value)


def _ps_axis_short(value):
    """Deprecated display helper kept for backward compatibility."""
    return _ps_clean_text(value)


def _ps_axis_display(value):
    """Display the full strategic-axis label, not only A/B/C."""
    text = _ps_clean_text(value)
    return text if text else "Non renseigné"


def _ps_objective_columns(df):
    """Return the three objective columns used in PS2027: B, C and D when present."""
    preferred = ["Objectif", "Objectif Supp : A5 - C3 - F4", "Objectif Supp : C4"]
    return [col for col in preferred if col in getattr(df, "columns", [])]


def _ps_distinct_objective_count(df):
    values = []
    for col in _ps_objective_columns(df):
        values.extend([
            _ps_clean_text(v)
            for v in df[col].dropna().tolist()
            if _ps_clean_text(v)
        ])
    return len(set(values))


def _ps_section_header(title, subtitle=None):
    st.markdown(
        f"""
        <div style="margin:18px 0 10px 0; font-family:Candara, Arial, sans-serif;">
            <div style="color:{USJ_BLUE}; font-size:28px; font-weight:950; line-height:1.15;">{html_escape(title)}</div>
            {f'<div style="color:#667085; font-size:15px; margin-top:6px; font-weight:650;">{html_escape(subtitle)}</div>' if subtitle else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _ps_kpi_cards(cards):
    html = "".join(
        f"""
        <div class='ps-kpi-card'>
            <div class='ps-kpi-label'>{html_escape(label)}</div>
            <div class='ps-kpi-value' style='color:{color};'>{html_escape(value)}</div>
            <div class='ps-kpi-caption'>{html_escape(caption)}</div>
        </div>
        """
        for label, value, caption, color in cards
    )
    st.markdown(
        f"""
        <style>
        .ps-kpi-grid {{display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:18px; margin:18px 0 22px 0;}}
        .ps-kpi-card {{background:#FFFFFF; border:1px solid #DDE6F3; border-radius:24px; padding:22px 24px 20px 24px; box-shadow:0 12px 32px rgba(35,43,105,0.08); font-family:Candara, Arial, sans-serif; position:relative; overflow:hidden;}}
        .ps-kpi-card:before {{content:""; position:absolute; top:0; left:0; width:100%; height:5px; background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD});}}
        .ps-kpi-label {{font-size:15px; font-weight:900; color:{USJ_BLUE}; margin-bottom:14px;}}
        .ps-kpi-value {{font-size:34px; line-height:1; font-weight:950; margin-bottom:12px; letter-spacing:-0.03em;}}
        .ps-kpi-caption {{font-size:13px; color:#667085; font-weight:650; line-height:1.35;}}
        @media(max-width:1100px) {{.ps-kpi-grid {{grid-template-columns:repeat(2,minmax(0,1fr));}}}}
        @media(max-width:700px) {{.ps-kpi-grid {{grid-template-columns:1fr;}}}}
        </style>
        <div class='ps-kpi-grid'>{html}</div>
        """,
        unsafe_allow_html=True,
    )


def render_strategic_plan_table(df, title, max_height=560):
    if df is None or df.empty:
        st.info("Aucune donnée disponible.")
        return

    table = df.copy()
    # Keep source-only/helper columns out of the visible table.
    # "Nombre d'Objectifs" is still kept internally for calculations, but not displayed.
    table = table[[
        col for col in table.columns
        if str(col).strip().lower() != "formule"
        and str(col).strip() != "Nombre d'Objectifs"
        and str(col).strip() != "2025-2026"
    ]]
    year_cols = _ps_year_columns(table)
    numeric_cols = set(year_cols)

    header_html = "".join(
        f"<th class='{'num-col' if col in numeric_cols else 'text-col'}'>{html_escape(str(col))}</th>"
        for col in table.columns
    )

    def _ps_col_weight(col):
        label = str(col).strip()
        if label == "Axe Stratégique":
            return 9
        if label == "Objectif":
            return 17
        if label.startswith("Objectif Supp"):
            return 6
        if label == "Code - Indicateur":
            return 13
        if label == "Responsable de l'information":
            return 6
        if label == "Source de l'information":
            return 6
        if label == "Unité":
            return 4
        if _ps_is_year_column(label):
            return 4.5
        return 6

    col_weights = [_ps_col_weight(col) for col in table.columns]
    total_weight = sum(col_weights) if col_weights else 1
    colgroup_html = "".join(
        f"<col style='width:{(weight / total_weight * 100):.3f}%;'>"
        for weight in col_weights
    )

    rows_html = []
    for _, row in table.iterrows():
        axis = _ps_axis_display(row.get("Axe Stratégique", ""))
        cells = []
        for col in table.columns:
            value = _ps_table_value(row, col)
            cls = "num-cell" if col in numeric_cols else "text-cell"
            if col == "Axe Stratégique":
                value = axis
                cls += " axis-cell"
            if col == "Code - Indicateur":
                cls += " indicator-cell"
            cells.append(f"<td class='{cls}'>{html_escape(value)}</td>")
        rows_html.append("<tr>" + "".join(cells) + "</tr>")

    row_label = "1 ligne" if len(table) == 1 else f"{len(table)} lignes"
    st.markdown(
        f"""
        <style>
        .ps-table-card {{background:#FFFFFF; border:1px solid #DDE6F3; border-radius:24px; box-shadow:0 14px 36px rgba(35,43,105,0.08); overflow:hidden; margin:14px 0 24px 0; font-family:Candara, Arial, sans-serif;}}
        .ps-table-head {{display:flex; justify-content:space-between; align-items:center; gap:16px; padding:18px 22px; border-bottom:1px solid #E7EDF7; background:linear-gradient(135deg,#FFFFFF 0%,#F7FAFF 100%);}}
        .ps-table-title {{color:{USJ_BLUE}; font-size:22px; font-weight:950;}}
        .ps-row-badge {{background:#EEF3FF; border:1px solid #D7E2F4; border-radius:999px; padding:8px 13px; color:{USJ_BLUE}; font-size:13px; font-weight:900;}}
        .ps-table-wrap {{overflow-x:hidden; overflow-y:visible; width:100%; max-width:100%;}}
        table.ps-table {{width:100%; max-width:100%; border-collapse:separate; border-spacing:0; min-width:0; table-layout:fixed;}}
        table.ps-table th {{position:sticky; top:0; z-index:3; background:{USJ_BLUE}; color:#FFFFFF; text-align:left; padding:10px 8px; font-size:12px; font-weight:950; border-right:1px solid rgba(255,255,255,0.18); white-space:normal; overflow-wrap:anywhere; word-break:break-word;}}
        table.ps-table td {{padding:9px 8px; font-size:12px; color:{USJ_TEXT}; border-right:1px solid #E5ECF6; border-bottom:1px solid #E5ECF6; vertical-align:top; line-height:1.28; overflow-wrap:anywhere; word-break:break-word;}}
        table.ps-table tr:nth-child(even) td {{background:#F8FAFE;}}
        table.ps-table tr:hover td {{background:#FFF7F8;}}
        table.ps-table .num-cell {{text-align:center; white-space:normal; font-weight:800; overflow-wrap:normal; font-size:11px;}}
        table.ps-table .axis-cell {{font-weight:950; color:{USJ_BLUE}; white-space:normal;}}
        table.ps-table .indicator-cell {{font-weight:900; color:{USJ_BLUE}; white-space:normal;}}
        table.ps-table th:nth-child(2), table.ps-table td:nth-child(2) {{font-size:12px;}}
        table.ps-table th:nth-child(5), table.ps-table td:nth-child(5) {{font-size:12px;}}
        </style>
        <div class='ps-table-card'>
            <div class='ps-table-head'>
                <div class='ps-table-title'>{html_escape(title)}</div>
                <div class='ps-row-badge'>{html_escape(row_label)}</div>
            </div>
            <div class='ps-table-wrap'>
                <table class='ps-table'>
                    <colgroup>{colgroup_html}</colgroup>
                    <thead><tr>{header_html}</tr></thead>
                    <tbody>{''.join(rows_html)}</tbody>
                </table>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _ps_count_bar(df, column, title, top_n=None):
    if column not in df.columns or df.empty:
        return None
    data = df[column].fillna("Non renseigné").astype(str).str.strip()
    counts = data.value_counts().reset_index()
    counts.columns = [column, "Nombre d'indicateurs"]
    if top_n:
        counts = counts.head(top_n)
    counts[column] = counts[column].map(lambda v: _ps_axis_display(v) if column == "Axe Stratégique" else v)
    fig = px.bar(
        counts.sort_values("Nombre d'indicateurs", ascending=True),
        x="Nombre d'indicateurs",
        y=column,
        orientation="h",
        text="Nombre d'indicateurs",
        color_discrete_sequence=[USJ_BLUE],
        title=title,
    )
    fig.update_traces(textposition="outside", textfont=dict(size=14, family="Candara, Arial", color=USJ_TEXT), cliponaxis=False)
    fig.update_layout(
        height=max(380, 48 * len(counts) + 120),
        title=dict(font=dict(size=24, family="Candara, Arial", color=USJ_BLUE)),
        font=dict(family="Candara, Arial", color=USJ_TEXT),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=170, r=90, t=80, b=70),
        showlegend=False,
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E4EBF5", zeroline=False)
    fig.update_yaxes(automargin=True)
    return fig


def _ps_indicator_trend_chart(df, indicator_label):
    year_cols = _ps_year_columns(df)
    if not year_cols or not indicator_label:
        return None
    row = df[df["Code - Indicateur"].astype(str) == indicator_label]
    if row.empty:
        return None
    row = row.iloc[0]
    values = pd.DataFrame({
        "Year": year_cols,
        "Value": [pd.to_numeric(row.get(col), errors="coerce") for col in year_cols],
    }).dropna(subset=["Value"])
    if values.empty:
        return None

    unit = row.get("Unité", "")
    y_values = values["Value"].astype(float).copy()
    if "ratio" in _ps_clean_text(unit).lower() or "taux" in _ps_clean_text(unit).lower():
        y_values = y_values.map(lambda v: v * 100 if abs(v) <= 1.5 else v)
        y_title = "Value (%)"
        display_values = [f"{v:.2f}%" for v in y_values]
    else:
        y_title = _ps_clean_text(unit) or "Value"
        display_values = [_ps_format_indicator_value(v, unit) for v in values["Value"]]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=values["Year"],
        y=y_values,
        mode="lines+markers",
        line=dict(color=USJ_RED, width=4),
        marker=dict(size=12, color=USJ_RED, line=dict(color="white", width=2)),
        name=_ps_clean_text(row.get("Code - Indicateur", "Indicator")),
        hovertemplate="%{x}<br>%{y:.2f}<extra></extra>",
    ))

    finite_values = pd.Series(y_values).dropna().astype(float)
    if not finite_values.empty:
        y_min = float(finite_values.min())
        y_max = float(finite_values.max())
        y_range = y_max - y_min if y_max != y_min else max(abs(y_max), 1)
        fig.update_yaxes(range=[y_min - y_range * 0.22, y_max + y_range * 0.34])

    for i, (year, y_val, label) in enumerate(zip(values["Year"], y_values, display_values)):
        if pd.isna(y_val):
            continue
        fig.add_annotation(
            x=year,
            y=float(y_val),
            text=f"<b>{html_escape(label)}</b>",
            showarrow=False,
            yshift=24 if i % 2 == 0 else 30,
            font=dict(family="Candara, Arial", size=15, color=USJ_TEXT),
            bgcolor="rgba(255,255,255,0.94)",
            bordercolor="rgba(199,34,67,0.35)",
            borderwidth=1,
            borderpad=3,
        )

    fig.update_layout(
        title=_ps_clean_text(row.get("Code - Indicateur", "Indicator trend")),
        height=540,
        title_font=dict(size=23, family="Candara, Arial", color=USJ_BLUE),
        font=dict(family="Candara, Arial", color=USJ_TEXT),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=80, r=90, t=95, b=90),
        showlegend=False,
        xaxis_title="Academic year",
        yaxis_title=y_title,
    )
    fig.update_yaxes(showgrid=True, gridcolor="#E4EBF5", zeroline=False)
    fig.update_xaxes(tickfont=dict(size=12), automargin=True)
    return fig

def _ps_apply_filters(df):
    filtered = df.copy()
    c1, c2, c3, c4 = st.columns([1.25, 1.65, 1.05, 1.35])
    axis_options = sorted([v for v in filtered.get("Axe Stratégique", pd.Series(dtype=str)).dropna().astype(str).unique()])
    objective_cols = _ps_objective_columns(filtered)
    objective_values = []
    for col in objective_cols:
        objective_values.extend([
            _ps_clean_text(v)
            for v in filtered[col].dropna().tolist()
            if _ps_clean_text(v)
        ])
    objective_options = sorted(set(objective_values))
    resp_options = sorted([v for v in filtered.get("Responsable de l'information", pd.Series(dtype=str)).dropna().astype(str).unique()])

    with c1:
        axes = st.multiselect("Axe stratégique", axis_options, key="ps2027_axes_filter")
    with c2:
        objective_choice = st.selectbox("Objectif", ["Tous"] + objective_options, key="ps2027_objectif_filter")
    with c3:
        responsables = st.multiselect("Responsable", resp_options, key="ps2027_responsable_filter")
    with c4:
        search = st.text_input("Recherche", key="ps2027_search", placeholder="Code, indicateur, objectif...")

    if axes and "Axe Stratégique" in filtered.columns:
        filtered = filtered[filtered["Axe Stratégique"].astype(str).isin(axes)]
    if objective_choice and objective_choice != "Tous":
        objective_cols = _ps_objective_columns(filtered)
        obj_mask = pd.Series(False, index=filtered.index)
        for col in objective_cols:
            obj_mask = obj_mask | (filtered[col].map(_ps_clean_text) == objective_choice)
        filtered = filtered[obj_mask]
    if responsables and "Responsable de l'information" in filtered.columns:
        filtered = filtered[filtered["Responsable de l'information"].astype(str).isin(responsables)]
    if search:
        haystack_cols = [col for col in ["Axe Stratégique", "Code - Indicateur", "Responsable de l'information", "Source de l'information"] + _ps_objective_columns(filtered) if col in filtered.columns]
        mask = pd.Series(False, index=filtered.index)
        for col in haystack_cols:
            mask = mask | filtered[col].astype(str).str.contains(search, case=False, na=False)
        filtered = filtered[mask]
    return filtered

def render_strategic_plan_2027_landing_page():
    st.markdown(
        f"""
        <style>
        .ps-landing-hero {{position:relative; overflow:hidden; border-radius:34px; padding:50px 56px; margin:10px 0 24px 0; color:white; background:radial-gradient(circle at 88% 10%, rgba(199,34,67,0.42), transparent 28%), linear-gradient(135deg,{USJ_BLUE} 0%, #262F74 48%, #151A52 100%); box-shadow:0 24px 60px rgba(35,43,105,0.26); font-family:Candara, Arial, sans-serif;}}
        .ps-landing-kicker {{display:inline-flex; border:1px solid rgba(255,255,255,0.28); background:rgba(255,255,255,0.12); color:#F3E7DA; border-radius:999px; padding:9px 15px; font-size:13px; font-weight:950; letter-spacing:0.12em; text-transform:uppercase; margin-bottom:20px;}}
        .ps-landing-title {{font-size:48px; line-height:1.05; font-weight:950; letter-spacing:-0.04em; max-width:1040px; color:white; margin-bottom:16px;}}
        .ps-landing-text {{font-size:19px; line-height:1.6; color:rgba(255,255,255,0.92); font-weight:650; max-width:1120px;}}
        .ps-landing-grid {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin:22px 0; font-family:Candara, Arial, sans-serif;}}
        .ps-landing-card {{background:#FFFFFF; border:1px solid #DDE6F3; border-radius:24px; padding:22px 24px; box-shadow:0 12px 34px rgba(35,43,105,0.08);}}
        .ps-landing-card-title {{color:{USJ_BLUE}; font-size:20px; font-weight:950; margin-bottom:10px;}}
        .ps-landing-card-text {{color:#475467; font-size:15px; line-height:1.55; font-weight:650;}}
        </style>
        <div class='ps-landing-hero'>
            <div class='ps-landing-kicker'>Plan Stratégique 2027</div>
            <div class='ps-landing-title'>Piloter les indicateurs du Plan Stratégique 2027</div>
            <div class='ps-landing-text'>Cette section centralise les axes stratégiques, objectifs, indicateurs, responsables, sources et valeurs annuelles afin de suivre l’avancement du Plan Stratégique 2027 dans une logique de gouvernance et d’assurance qualité.</div>
        </div>
        <div class='ps-landing-grid'>
            <div class='ps-landing-card'><div class='ps-landing-card-title'>Lecture par axe</div><div class='ps-landing-card-text'>Identifier les indicateurs associés à chaque axe stratégique et à chaque objectif prioritaire.</div></div>
            <div class='ps-landing-card'><div class='ps-landing-card-title'>Suivi annuel</div><div class='ps-landing-card-text'>Comparer les valeurs disponibles par année académique et suivre les tendances.</div></div>
            <div class='ps-landing-card'><div class='ps-landing-card-title'>Traçabilité</div><div class='ps-landing-card-text'>Afficher les responsables et les sources d’information tout en excluant la colonne technique Formule.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("Entrer dans le Plan Stratégique 2027", use_container_width=True, type="primary", key="enter_ps2027"):
            st.session_state["dashboard_started"] = True
            st.rerun()
    with c2:
        if st.button("Retour au portail", use_container_width=True, key="back_ps2027_portal"):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()


def render_strategic_plan_2027_module():
    top_left, top_right = st.columns([1, 1])
    with top_left:
        if st.button("← Portail", key="ps2027_back_portal"):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()
    with top_right:
        if st.button("Présentation", key="ps2027_show_intro"):
            st.session_state["dashboard_started"] = False
            st.rerun()

    _ps_section_header(
        "Plan Stratégique 2027",
        "Suivi des axes stratégiques, objectifs, indicateurs, responsables, sources et valeurs annuelles.",
    )

    file_path, file_mtime, file_size = find_strategic_plan_2027_file()
    if not file_path:
        st.error("Fichier PS2027.xlsx introuvable. Veuillez l’ajouter dans le même dossier GitHub que l’application.")
        return

    df = load_strategic_plan_2027(file_path, file_mtime, file_size)
    if df.empty:
        st.warning("Le fichier PS2027.xlsx ne contient aucune donnée exploitable.")
        return

    year_cols = _ps_year_columns(df)
    filtered = _ps_apply_filters(df)

    total_indicators = len(filtered)
    total_axes = filtered["Axe Stratégique"].nunique() if "Axe Stratégique" in filtered.columns else 0
    total_objectives = _ps_distinct_objective_count(filtered)
    total_responsables = filtered["Responsable de l'information"].nunique() if "Responsable de l'information" in filtered.columns else 0
    year_span = f"{year_cols[0]} - {year_cols[-1]}" if year_cols else "NA"
    _ps_kpi_cards([
        ("Indicateurs", f"{total_indicators}", "Indicateurs affichés après filtres", USJ_BLUE),
        ("Axes stratégiques", f"{total_axes}", "Axes représentés", USJ_RED),
        ("Objectifs", f"{total_objectives}", "Objectifs distincts", USJ_GOLD),
        ("Responsables", f"{total_responsables}", "Unités responsables", USJ_GREEN),
        ("Période", year_span, "Années disponibles", USJ_ORANGE),
    ])

    section = st.radio(
        "Navigation Plan Stratégique 2027",
        ["Synthèse", "Indicateurs", "Évolution", "Sources"],
        horizontal=True,
        label_visibility="collapsed",
        key="ps2027_section_nav",
    )

    if section == "Synthèse":
        c1, c2 = st.columns([1, 1])
        with c1:
            fig = _ps_count_bar(filtered, "Axe Stratégique", "Nombre d’indicateurs par axe stratégique")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = _ps_count_bar(filtered, "Responsable de l'information", "Nombre d’indicateurs par responsable")
            if fig:
                st.plotly_chart(fig, use_container_width=True)

        if "Axe Stratégique" in filtered.columns:
            summary_rows = []
            for axis_value, group in filtered.groupby("Axe Stratégique", dropna=False):
                summary_rows.append({
                    "Axe Stratégique": _ps_axis_display(axis_value),
                    "Nombre d’indicateurs": len(group),
                    "Objectifs distincts": _ps_distinct_objective_count(group),
                    "Responsables distincts": group["Responsable de l'information"].nunique() if "Responsable de l'information" in group.columns else 0,
                })
            summary = pd.DataFrame(summary_rows)
            render_strategic_plan_table(summary, "Synthèse par axe stratégique", max_height=420)

    elif section == "Indicateurs":
        render_strategic_plan_table(filtered, "Tableau des indicateurs du Plan Stratégique 2027", max_height=650)

    elif section == "Évolution":
        indicator_options = filtered.get("Code - Indicateur", pd.Series(dtype=str)).dropna().astype(str).tolist()
        selected_indicator = st.selectbox("Indicateur", indicator_options, key="ps2027_indicator_select") if indicator_options else None
        if selected_indicator:
            fig = _ps_indicator_trend_chart(filtered, selected_indicator)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            detail = filtered[filtered["Code - Indicateur"].astype(str) == selected_indicator]
            cols_to_show = [col for col in ["Axe Stratégique"] + _ps_objective_columns(detail) + ["Code - Indicateur", "Responsable de l'information", "Source de l'information", "Unité"] + year_cols if col in detail.columns]
            render_strategic_plan_table(detail[cols_to_show], "Détail de l’indicateur sélectionné", max_height=360)
        else:
            st.info("Aucun indicateur disponible avec les filtres appliqués.")

    elif section == "Sources":
        c1, c2 = st.columns([1, 1])
        with c1:
            fig = _ps_count_bar(filtered, "Responsable de l'information", "Indicateurs par responsable", top_n=20)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = _ps_count_bar(filtered, "Source de l'information", "Indicateurs par source", top_n=20)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        source_cols = [col for col in ["Axe Stratégique", "Code - Indicateur", "Responsable de l'information", "Source de l'information", "Unité"] if col in filtered.columns]
        render_strategic_plan_table(filtered[source_cols], "Responsables et sources des indicateurs", max_height=560)

    gc.collect()



# =====================================================
# DIPLÔMÉS UN AN - descriptive dashboard (first version)
# =====================================================

GRADUATES_ONE_YEAR_FILENAME = "Diplômés un an.xlsx"

GRADUATES_ONE_YEAR_SECTIONS = [
    "Profil des répondants",
    "Situation actuelle",
    "I- Evaluation du parcours des études à l’USJ",
    "II- Emploi",
    "III- Satisfaction dans l’emploi et adéquation emploi-formation",
    "IV- Les diplômés à la recherche d’emploi (chômeurs) et les diplômés inactifs",
    "V- Perspectives et formations professionnelles",
    "VI- Service de l’insertion professionnelle de l’USJ",
    "VII- Appartenance à la communauté de l’USJ",
    "VIII- Mieux vous connaître",
]


def _graduates_normalize(value):
    import unicodedata
    text = "" if value is None else str(value)
    text = text.replace("\u00a0", " ").replace("’", "'")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip().lower()


def find_graduates_one_year_file():
    """Find Diplômés un an.xlsx beside the app, with accent-tolerant matching."""
    roots = [os.getcwd()]
    try:
        roots.append(os.path.dirname(os.path.abspath(__file__)))
    except Exception:
        pass
    seen = set()
    for root in roots:
        root = os.path.abspath(root)
        if root in seen or not os.path.isdir(root):
            continue
        seen.add(root)
        exact = os.path.join(root, GRADUATES_ONE_YEAR_FILENAME)
        if os.path.exists(exact):
            return exact
        for name in os.listdir(root):
            if not name.lower().endswith((".xlsx", ".xls")):
                continue
            norm = _graduates_normalize(name)
            if "diplome" in norm and "un an" in norm:
                return os.path.join(root, name)
    return None


@st.cache_data(show_spinner=False)
def load_graduates_one_year_workbook(file_path, file_mtime, file_size):
    """Load every non-empty worksheet while preserving workbook/column order."""
    sheets = pd.read_excel(file_path, sheet_name=None, engine="openpyxl")
    cleaned = {}
    for sheet_name, frame in sheets.items():
        if frame is None:
            continue
        frame = frame.copy()
        frame.columns = [str(c).strip() for c in frame.columns]
        frame = frame.dropna(axis=0, how="all").dropna(axis=1, how="all")
        if not frame.empty:
            cleaned[str(sheet_name)] = frame
    return cleaned


def graduates_extract_question_number(column_name):
    match = re.match(r"^\s*(\d+)", str(column_name).strip())
    return int(match.group(1)) if match else None


def graduates_question_section(column_name):
    """Map the actual Excel variables to the numbered Word-questionnaire structure."""
    q = graduates_extract_question_number(column_name)
    if q is None:
        return None
    if q == 1:
        return "Situation actuelle"
    if 2 <= q <= 6:
        return "I- Evaluation du parcours des études à l’USJ"
    if 7 <= q <= 20:
        return "II- Emploi"
    if 21 <= q <= 23:
        return "III- Satisfaction dans l’emploi et adéquation emploi-formation"
    if 24 <= q <= 29:
        return "IV- Les diplômés à la recherche d’emploi (chômeurs) et les diplômés inactifs"
    if 30 <= q <= 34:
        return "V- Perspectives et formations professionnelles"
    if 35 <= q <= 37:
        return "VI- Service de l’insertion professionnelle de l’USJ"
    if 38 <= q <= 47:
        return "VII- Appartenance à la communauté de l’USJ"
    if 48 <= q <= 57:
        return "VIII- Mieux vous connaître"
    if q >= 58:
        return "IX- Propositions et commentaires"
    return None

def graduates_is_administrative(column_name):
    text = _graduates_normalize(column_name)
    return any(k == text or text.startswith(k + " ") for k in [
        "matricule", "nom", "prenom", "email", "e-mail", "telephone", "timestamp",
        "date de soumission", "faculte", "institut", "fac_inst", "cursus", "niveau",
        "genre", "age", "annee", "year"
    ])


def graduates_clean_series(series):
    out = series.copy()
    out = out.map(lambda x: np.nan if pd.isna(x) or str(x).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(x).strip())
    return out


def graduates_display_label(column_name):
    text = str(column_name).replace("\u00a0", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def graduates_positive_summary(counts):
    positive = {
        "tres satisfait", "tres satisfaite", "tres satisfaisant", "tres satisfaisante",
        "satisfait", "satisfaite", "satisfaisant", "satisfaisante",
        "tout a fait", "plutot oui", "oui", "oui certainement", "oui probablement"
    }
    total = int(counts["N"].sum())
    mask = counts["Réponse"].map(_graduates_normalize).isin(positive)
    n = int(counts.loc[mask, "N"].sum())
    return (n / total * 100, n) if total else (None, 0)


def graduates_render_distribution(data, column_name, key_prefix):
    valid = graduates_clean_series(data[column_name]).dropna()
    total_n = len(data); valid_n = len(valid); missing_n = total_n-valid_n
    label = graduates_display_label(column_name)

    st.markdown(f"""
    <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:20px 0 14px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);font-family:Candara,Arial,sans-serif;'>
      <div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>QUESTION ANALYSÉE</div>
      <div style='font-size:20px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(label)}</div>
      <div style='font-size:13px;color:#667085;margin-top:8px;'>Base filtrée : {total_n:,} · N valide : {valid_n:,} · Données manquantes : {missing_n:,}</div>
    </div>""",unsafe_allow_html=True)
    if valid_n==0:
        st.info("Aucune réponse valide pour cette question."); return

    numeric=pd.to_numeric(valid.str.replace(",",".",regex=False),errors="coerce")
    if float(numeric.notna().mean())>=0.85 and valid.nunique()>12:
        c1,c2,c3,c4=st.columns(4)
        with c1: insight_card("N valide",valid_n,"Réponses analysées",USJ_BLUE)
        with c2: insight_card("Moyenne",f"{numeric.mean():.2f}","Valeur moyenne",USJ_GREEN)
        with c3: insight_card("Médiane",f"{numeric.median():.2f}","Valeur centrale",USJ_GOLD)
        with c4: insight_card("Manquantes",missing_n,"Non renseignées",USJ_RED if missing_n else USJ_GREEN)
        fig=px.histogram(numeric.dropna(),nbins=min(30,max(8,int(np.sqrt(valid_n)))),color_discrete_sequence=[USJ_BLUE],title="Distribution des réponses numériques")
        fig.update_layout(xaxis_title=label,yaxis_title="Effectif",showlegend=False,margin=dict(l=45,r=30,t=75,b=55))
        fig.update_xaxes(showgrid=False); fig.update_yaxes(showgrid=False)
        theme_layout(fig,height=390,showlegend=False)
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key=f"{key_prefix}_hist")
        return

    counts=valid.value_counts().reset_index(); counts.columns=["Réponse","N"]
    counts["Pourcentage"]=counts["N"]/valid_n*100
    if len(counts)>30:
        display=counts.head(30).copy(); display["Pourcentage"]=display["Pourcentage"].map(lambda x:f"{x:.2f}%")
        st.markdown(f"<h4 style='color:{USJ_BLUE};font-family:Candara,Arial;'>Réponses les plus fréquentes</h4>",unsafe_allow_html=True)
        st.dataframe(display,use_container_width=True,hide_index=True)
        return

    ordered=sort_likert_responses(counts,"Réponse") if "sort_likert_responses" in globals() else counts.sort_values("N",ascending=False)
    chart=ordered.iloc[::-1].copy()
    fig=px.bar(chart,x="Pourcentage",y="Réponse",orientation="h",text="Pourcentage",color="Pourcentage",color_continuous_scale=[[0,"#EAF2FF"],[0.5,"#7FA6D9"],[1,USJ_BLUE]],custom_data=["N"],title="Distribution des réponses")
    fig.update_traces(texttemplate="%{text:.2f}%",textposition="outside",cliponaxis=False,marker_line_color="white",marker_line_width=1,hovertemplate="<b>%{y}</b><br>%{x:.2f}%<br>n = %{customdata[0]}<extra></extra>")
    max_pct=float(chart["Pourcentage"].max())
    fig.update_layout(xaxis_title="Pourcentage des réponses valides",yaxis_title="",coloraxis_showscale=False,margin=dict(l=45,r=85,t=75,b=45))
    fig.update_xaxes(range=[0,min(100,max(10,max_pct*1.14))],ticksuffix="%",showgrid=False); fig.update_yaxes(showgrid=False,automargin=True)
    theme_layout(fig,height=max(390,40*len(chart)+115),showlegend=False)

    positive_pct,positive_n=graduates_positive_summary(counts)
    chart_col,table_col=st.columns([1.55,1])
    with chart_col:
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key=f"{key_prefix}_bar")
    with table_col:
        if positive_pct is not None and positive_n>0:
            st.markdown(f"""<div style='background:linear-gradient(135deg,#F7F9FC,#EEF4FF);border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:16px 18px;margin-bottom:14px;font-family:Candara,Arial;'><div style='font-size:13px;font-weight:900;color:#667085;'>INDICATEUR POSITIF</div><div style='font-size:30px;font-weight:900;color:{USJ_BLUE};margin-top:5px;'>{positive_pct:.2f}%</div><div style='font-size:13px;color:#667085;'>n = {positive_n:,} réponses positives</div></div>""",unsafe_allow_html=True)
        tab=ordered.copy(); tab["Pourcentage"]=tab["Pourcentage"].map(lambda x:f"{x:.2f}%")
        st.markdown(f"<h4 style='color:{USJ_BLUE};margin-top:0;font-family:Candara,Arial;'>Tableau des fréquences</h4>",unsafe_allow_html=True)
        st.dataframe(tab,use_container_width=True,hide_index=True)

def render_graduates_one_year_landing_page(grad_data):
    years_label = "Promotion 2024" if LANG == "Français" else "Class of 2024"
    total_respondents = f"{len(grad_data):,}".replace(",", " ")
    question_count = len([c for c in grad_data.columns if not graduates_is_administrative(c)])

    # Use the UAQ/USJ institutional logo as a standalone visual element, not inside a box.
    logo_candidates = ["LogoUAQ.png", "USJ LOGO 150.png", "usj_logo.png"]
    logo_path = next((lp for lp in logo_candidates if os.path.exists(lp)), None)
    logo_html = ""
    if logo_path:
        try:
            with open(logo_path, "rb") as f:
                encoded_logo = base64.b64encode(f.read()).decode("utf-8")
            logo_html = f"""
            <div class='landing-logo-strip'>
                <img src='data:image/png;base64,{encoded_logo}' class='landing-logo-clean' />
            </div>
            """
        except Exception:
            logo_html = ""

    if LANG == "Français":
        hero_kicker = "DIPLÔMÉS UN AN ANALYTICS 2024"
        strategic_line = "Une solution décisionnelle qui transforme les réponses collectées en actions institutionnelles mesurables, comparables et directement exploitables."
        platform_scope = "Cette plateforme consolide les résultats de l’enquête Diplômés un an sur plusieurs années afin de donner une lecture claire de l’expérience des diplômés, des services universitaires, des infrastructures, de l’accompagnement, de l’insertion professionnelle et de la satisfaction globale."
        problem_title = "Pourquoi cette plateforme est stratégique ?"
        problem_text = "Les enquêtes Diplômés un an contiennent des informations précieuses, mais elles deviennent difficiles à exploiter lorsqu’elles restent dispersées dans des fichiers Excel, des tableaux séparés ou des rapports statiques. La plateforme centralise ces données, structure les résultats, corrige les bases applicables des questions conditionnelles et permet une lecture rapide des signaux importants pour la gouvernance universitaire."
        decision_title = "Ce qu’elle permet de décider"
        decision_text = "Elle aide à identifier ce qui fonctionne, ce qui doit être amélioré et ce qui évolue dans le temps. Les responsables peuvent comparer les résultats par année, faculté, campus, niveau ou genre, repérer les différences significatives et transformer les constats en priorités d’action concrètes."
        value_title = "Valeur ajoutée pour l’USJ"
        value_items = [
            ("Lecture institutionnelle", "Une vue consolidée et lisible de l’expérience des diplômés, utile pour les directions, les facultés, les services et les instances qualité."),
            ("Insertion professionnelle", "Une lecture claire de l’emploi, de la recherche d’emploi et des situations d’inactivité de la promotion 2024."),
            ("Résultats bruts maîtrisés", "Une présentation question par question avant le calcul des scores, afin de conserver la transparence analytique."),
            ("Questions conditionnelles", "Des dénominateurs corrigés pour éviter de considérer les répondants non concernés comme des données manquantes."),
            ("Statistiques inférentielles", "Des tests adaptés pour comparer les réponses selon le genre, la faculté, le campus et le niveau."),
            ("Pilotage de l’amélioration", "Des signaux clairs pour prioriser les actions, suivre les progrès et documenter les décisions institutionnelles."),
        ]
        modules_title = "Ce que l’utilisateur peut explorer"
        modules = [
            ("01", "Résultats descriptifs", "Visualiser toutes les questions d’une section, avec fréquences, pourcentages, bases applicables et indicateurs positifs pour les échelles."),
            ("02", "Comparaison historique", "Comparer les distributions des réponses entre les trois années, avec tableaux interactifs et lecture des tendances."),
            ("03", "Statistiques inférentielles", "Comparer les réponses entre groupes et repérer les différences statistiquement significatives sans alourdir la lecture principale."),
            ("04", "Indicateurs de synthèse", "Consulter les KPI principaux de satisfaction, recommandation, services, infrastructures et expérience académique."),
            ("05", "Facteurs clés", "Identifier les dimensions les plus liées à la satisfaction globale et à la recommandation."),
            ("06", "Rapport imprimable", "Préparer une synthèse utilisable pour les réunions, les comités qualité et les discussions institutionnelles."),
        ]
        audience_title = "À qui s’adresse la plateforme ?"
        audience_items = ["Direction et gouvernance", "Assurance qualité", "Facultés et instituts", "Services étudiants", "Responsables académiques", "Cellules d’amélioration continue"]
        tutorial_steps = [
            "Choisissez la langue de l’interface : Français ou English.",
            "Entrez dans le tableau de bord pour accéder aux filtres et aux modules analytiques.",
            "Commencez par les résultats descriptifs afin de comprendre les réponses brutes sans agrégation prématurée.",
            "Utilisez la comparaison historique pour observer les tendances, les stabilités et les ruptures entre les années.",
            "Consultez les statistiques inférentielles lorsque vous voulez vérifier si les différences entre groupes sont significatives.",
            "Terminez par les indicateurs et facteurs clés pour transformer l’analyse en priorités d’amélioration.",
        ]
        evidence_title = "Une plateforme pensée pour la décision"
        evidence_text = "L’objectif n’est pas seulement de visualiser des résultats. L’objectif est de soutenir une culture de décision fondée sur les données : comprendre, comparer, expliquer, prioriser et agir."
        enter_label = tr("enter_dashboard")
    else:
        hero_kicker = "DIPLÔMÉS UN AN ANALYTICS 2024"
        strategic_line = "A decision-support solution that transforms collected responses into measurable, comparable and directly actionable institutional decisions."
        platform_scope = "This platform consolidates One-Year Graduates Survey results across multiple years to provide a clear reading of graduate experience, university services, infrastructure, support, employability and overall satisfaction."
        problem_title = "Why this platform is strategic"
        problem_text = "Exit surveys contain valuable institutional intelligence, but they become difficult to use when they remain scattered across Excel files, separate tables or static reports. The platform centralizes the data, structures the results, corrects applicable bases for conditional questions and makes key signals immediately readable for university governance."
        decision_title = "What it helps decide"
        decision_text = "It helps identify what works, what needs improvement and what changes over time. Decision-makers can compare results by year, faculty, campus, level or gender, detect significant differences and translate evidence into concrete action priorities."
        value_title = "Added value for USJ"
        value_items = [
            ("Institutional reading", "A consolidated and readable view of graduate experience for leadership, faculties, services and quality assurance bodies."),
            ("Historical comparison", "A clear comparison of the 2024 class, 12 to 15 months after graduation results without mixing annual respondent bases."),
            ("Controlled raw results", "Question-by-question presentation before score calculation, preserving analytical transparency."),
            ("Conditional questions", "Correct denominators to avoid treating non-applicable respondents as missing data."),
            ("Inferential statistics", "Appropriate tests to compare responses by gender, faculty, campus and level."),
            ("Improvement steering", "Clear signals to prioritize actions, monitor progress and document institutional decisions."),
        ]
        modules_title = "What users can explore"
        modules = [
            ("01", "Descriptive results", "Explore all questions within a section, with frequencies, percentages, applicable bases and positive indicators for scale questions."),
            ("02", "Historical comparison", "Compare response distributions across the three years through interactive tables and trend-oriented reading."),
            ("03", "Inferential statistics", "Compare responses between groups and identify statistically significant differences without overloading the main page."),
            ("04", "Overview indicators", "Review core KPIs for satisfaction, recommendation, services, infrastructure and academic experience."),
            ("05", "Key drivers", "Identify the dimensions most strongly linked to overall satisfaction and recommendation."),
            ("06", "Printable report", "Prepare a synthetic output for meetings, quality committees and institutional discussions."),
        ]
        audience_title = "Who the platform is for"
        audience_items = ["Leadership and governance", "Quality assurance", "Faculties and institutes", "Student services", "Academic managers", "Continuous improvement teams"]
        tutorial_steps = [
            "Choose the interface language: Français or English.",
            "Enter the dashboard to access filters and analytical modules.",
            "Start with descriptive results to understand raw responses before aggregation.",
            "Use historical comparison to identify trends, stability and changes across years.",
            "Use inferential statistics when you need to verify whether differences between groups are significant.",
            "Finish with indicators and key drivers to translate analysis into improvement priorities.",
        ]
        evidence_title = "Designed for decision-making"
        evidence_text = "The goal is not only to visualize results. The goal is to support a data-informed decision culture: understand, compare, explain, prioritize and act."
        enter_label = tr("enter_dashboard")

    value_cards_html = "".join(
        f"""
        <div class='landing-value-card'>
            <div class='landing-value-dot'></div>
            <div class='landing-value-title'>{html_escape(title)}</div>
            <div class='landing-value-text'>{html_escape(text)}</div>
        </div>
        """
        for title, text in value_items
    )

    modules_html = "".join(
        f"""
        <div class='landing-module'>
            <div class='landing-module-number'>{num}</div>
            <div>
                <div class='landing-module-title'>{html_escape(title)}</div>
                <div class='landing-module-text'>{html_escape(text)}</div>
            </div>
        </div>
        """
        for num, title, text in modules
    )

    audience_html = "".join(
        f"<span class='landing-audience-chip'>{html_escape(item)}</span>"
        for item in audience_items
    )

    tutorial_html = "".join(
        f"<div class='tutorial-step'><span class='tutorial-step-number'>{i}</span><span>{html_escape(step)}</span></div>"
        for i, step in enumerate(tutorial_steps, start=1)
    )

    landing_html = textwrap.dedent(f"""
<style>
        .landing-shell {{font-family: Candara, Arial, sans-serif;}}
        .landing-logo-strip {{display:flex;justify-content:flex-end;align-items:center;margin:2px 2px 14px 0;}}
        .landing-logo-clean {{height:92px;max-width:360px;object-fit:contain;}}
        .landing-hero {{
            position: relative;
            overflow: hidden;
            background:
                radial-gradient(circle at 90% 8%, rgba(199,34,67,0.28), transparent 23%),
                radial-gradient(circle at 72% 82%, rgba(184,164,139,0.30), transparent 31%),
                linear-gradient(135deg, {USJ_BLUE} 0%, #232B69 46%, #151B4F 100%);
            border-radius: 34px;
            padding: 48px 52px;
            color: white;
            box-shadow: 0 22px 52px rgba(35,43,105,0.28);
            margin-top: 8px;
            margin-bottom: 26px;
        }}
        .landing-hero:after {{content:"";position:absolute;right:-160px;top:-160px;width:420px;height:420px;border-radius:999px;border:1px solid rgba(255,255,255,0.13);}}
        .landing-hero-content {{position:relative;z-index:1;max-width:1120px;}}
        .landing-badge {{display:inline-block;background:rgba(255,255,255,0.14);border:1px solid rgba(255,255,255,0.28);color:white;padding:9px 16px;border-radius:999px;font-size:14px;font-weight:900;margin-bottom:18px;}}
        .landing-kicker {{font-size:15px;font-weight:950;letter-spacing:0.11em;text-transform:uppercase;color:#E8D9C7;margin-bottom:10px;}}
        .landing-title {{font-size:50px;line-height:1.10;font-weight:950;margin:0 0 18px 0;color:white;max-width:1050px;}}
        .landing-subtitle {{font-size:20px;line-height:1.65;max-width:1100px;color:rgba(255,255,255,0.94);margin-bottom:12px;}}
        .landing-strategic-line {{font-size:16px;line-height:1.55;color:#F3E7DA;font-weight:850;margin-bottom:26px;max-width:1050px;}}
        .landing-stat-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;max-width:900px;}}
        .landing-stat {{background:rgba(255,255,255,0.13);border:1px solid rgba(255,255,255,0.23);border-radius:20px;padding:16px 18px;backdrop-filter:blur(8px);}}
        .landing-stat-value {{font-size:28px;font-weight:950;color:white;line-height:1.25;}}
        .landing-stat-label {{font-size:13px;color:rgba(255,255,255,0.84);margin-top:6px;font-weight:750;}}
        .landing-section-grid {{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:22px 0;}}
        .landing-info-panel {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:26px;padding:27px 30px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .landing-info-panel.gold {{border-left:8px solid {USJ_GOLD};}}
        .landing-info-panel.red {{border-left:8px solid {USJ_RED};}}
        .landing-panel-title {{font-size:25px;font-weight:950;color:{USJ_BLUE};margin-bottom:12px;}}
        .landing-panel-text {{font-size:16px;line-height:1.78;color:{USJ_TEXT};}}
        .landing-value-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:22px 0 24px 0;}}
        .landing-value-card {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:22px;padding:22px;min-height:188px;box-shadow:0 8px 22px rgba(35,43,105,0.07);transition:all 0.18s ease;}}
        .landing-value-card:hover {{transform:translateY(-3px);box-shadow:0 14px 30px rgba(35,43,105,0.12);}}
        .landing-value-dot {{width:34px;height:6px;border-radius:999px;background:linear-gradient(90deg,{USJ_BLUE},{USJ_RED},{USJ_GOLD});margin-bottom:16px;}}
        .landing-value-title {{color:{USJ_BLUE};font-size:20px;font-weight:950;margin-bottom:9px;}}
        .landing-value-text {{color:#5F6B7A;font-size:15px;line-height:1.58;}}
        .landing-module-panel {{background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFE 100%);border:1px solid #DDE5F0;border-left:8px solid {USJ_BLUE};border-radius:26px;padding:27px 30px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .landing-module-grid {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px;}}
        .landing-module {{display:flex;gap:14px;background:#FFFFFF;border:1px solid #E4EAF4;border-radius:18px;padding:17px 18px;}}
        .landing-module-number {{width:40px;height:40px;border-radius:12px;background:{USJ_BLUE};color:white;font-weight:950;display:flex;align-items:center;justify-content:center;flex:0 0 40px;}}
        .landing-module-title {{font-size:17px;font-weight:950;color:{USJ_BLUE};margin-bottom:5px;}}
        .landing-module-text {{font-size:14px;line-height:1.52;color:#5F6B7A;}}
        .landing-audience-box {{background:#FFFFFF;border:1px solid #DDE5F0;border-radius:26px;padding:25px 28px;box-shadow:0 10px 28px rgba(35,43,105,0.08);margin:22px 0;}}
        .landing-audience-chips {{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;}}
        .landing-audience-chip {{display:inline-flex;align-items:center;border:1px solid #DDE5F0;background:#F7F8FC;border-radius:999px;padding:9px 13px;color:{USJ_BLUE};font-weight:850;font-size:14px;}}
        .tutorial-box {{background:linear-gradient(135deg,#FFFFFF 0%,#F7F8FC 100%);border:1px solid #DDE5F0;border-left:8px solid {USJ_RED};border-radius:26px;padding:27px 30px;margin-top:22px;box-shadow:0 10px 28px rgba(35,43,105,0.08);}}
        .tutorial-step {{display:flex;gap:12px;align-items:flex-start;margin:13px 0;color:{USJ_TEXT};font-size:16px;line-height:1.45;}}
        .tutorial-step-number {{background:{USJ_BLUE};color:white;width:30px;height:30px;border-radius:999px;display:inline-flex;align-items:center;justify-content:center;font-weight:950;flex:0 0 30px;}}
        @media (max-width: 900px) {{
            .landing-section-grid, .landing-value-grid, .landing-module-grid {{grid-template-columns:1fr;}}
            .landing-stat-grid {{grid-template-columns:1fr;}}
            .landing-title {{font-size:36px;}}
            .landing-logo-clean {{height:74px;}}
        }}
        </style>
        <div class='landing-shell'>
            {logo_html}
            <div class='landing-hero'>
                <div class='landing-hero-content'>
                    <div class='landing-badge'>{html_escape(tr('landing_badge'))}</div>
                    <div class='landing-kicker'>{html_escape(hero_kicker)}</div>
                    <div class='landing-title'>{html_escape(('Transformez les réponses des Diplômés un an en décisions stratégiques' if LANG == 'Français' else 'Turn One-Year Graduate feedback into strategic decisions'))}</div>
                    <div class='landing-subtitle'>{html_escape(('Une plateforme interactive pour comprendre le devenir des diplômés 12 à 15 mois après le diplôme, analyser leur insertion professionnelle et appuyer les décisions institutionnelles avec des données fiables.' if LANG == 'Français' else 'An interactive platform to understand graduate outcomes 12 to 15 months after graduation, analyze professional integration and support institutional decisions with reliable data.'))}</div>
                    <div class='landing-strategic-line'>{html_escape(strategic_line)}</div>
                    <div class='landing-stat-grid'>
                        <div class='landing-stat'><div class='landing-stat-value'>{html_escape(years_label)}</div><div class='landing-stat-label'>{html_escape(('Promotion analysée' if LANG == 'Français' else 'Class analyzed'))}</div></div>
                        <div class='landing-stat'><div class='landing-stat-value'>{html_escape(total_respondents)}</div><div class='landing-stat-label'>{html_escape(tr('respondents'))}</div></div>
                        <div class='landing-stat'><div class='landing-stat-value'>{html_escape(str(question_count))}</div><div class='landing-stat-label'>{html_escape(tr('questions'))}</div></div>
                    </div>
                </div>
            </div>
            <div class='landing-section-grid'>
                <div class='landing-info-panel gold'>
                    <div class='landing-panel-title'>{html_escape(problem_title)}</div>
                    <div class='landing-panel-text'>{html_escape(problem_text)}</div>
                </div>
                <div class='landing-info-panel red'>
                    <div class='landing-panel-title'>{html_escape(decision_title)}</div>
                    <div class='landing-panel-text'>{html_escape(decision_text)}</div>
                </div>
            </div>
            <div class='landing-info-panel'>
                <div class='landing-panel-title'>{html_escape(evidence_title)}</div>
                <div class='landing-panel-text'>{html_escape(platform_scope)}<br><br>{html_escape(evidence_text)}</div>
            </div>
            <div class='landing-panel-title' style='margin-top:26px;'>{html_escape(value_title)}</div>
            <div class='landing-value-grid'>{value_cards_html}</div>
            <div class='landing-module-panel'>
                <div class='landing-panel-title'>{html_escape(modules_title)}</div>
                <div class='landing-module-grid'>{modules_html}</div>
            </div>
            <div class='landing-audience-box'>
                <div class='landing-panel-title'>{html_escape(audience_title)}</div>
                <div class='landing-panel-text'>{html_escape('La plateforme est conçue pour différents profils institutionnels qui ont besoin de lire rapidement les données, approfondir les résultats ou préparer des décisions documentées.' if LANG == 'Français' else 'The platform is designed for different institutional users who need to read data quickly, explore results in depth or prepare evidence-based decisions.')}</div>
                <div class='landing-audience-chips'>{audience_html}</div>
            </div>
            <div class='tutorial-box'>
                <div class='landing-panel-title'>{html_escape(tr('tutorial_title'))}</div>
                {tutorial_html}
            </div>
        </div>
""").strip()
    # IMPORTANT: remove leading spaces before HTML tags. Otherwise Streamlit Markdown
    # can interpret the block as preformatted code and display raw <div> markup.
    landing_html = re.sub(r"\n[ \t]+<", "\n<", landing_html)
    landing_html = re.sub(r"^[ \t]+<", "<", landing_html)
    st.markdown(landing_html, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    action_cols = st.columns([1.2, 1.25, 3.8])
    with action_cols[0]:
        if st.button(enter_label, use_container_width=True, type="primary", key="graduates_enter_dashboard"):
            st.session_state["graduates_dashboard_started"] = True
            st.rerun()
    with action_cols[1]:
        back_label = "← Retour au portail" if LANG == "Français" else "← Back to portal"
        if st.button(back_label, use_container_width=True, key="back_to_portal_from_graduates_intro"):
            st.session_state["selected_portal_app"] = None
            st.session_state["graduates_dashboard_started"] = False
            st.rerun()

def graduates_prepare_data():
    file_path = find_graduates_one_year_file()
    if file_path is None:
        st.error("Le fichier « Diplômés un an.xlsx » est introuvable. Placez-le dans le même dossier que l’application Python.")
        st.stop()
    stat = os.stat(file_path)
    try:
        sheets = load_graduates_one_year_workbook(file_path, stat.st_mtime, stat.st_size)
    except Exception as exc:
        st.error(f"Impossible de lire « {os.path.basename(file_path)} » : {exc}")
        st.stop()
    if not sheets:
        st.warning("Le classeur ne contient aucune feuille exploitable.")
        st.stop()
    sheet_names = list(sheets.keys())
    selected_sheet = st.sidebar.selectbox("Feuille Excel", sheet_names, key="graduates_sheet_selector") if len(sheet_names) > 1 else sheet_names[0]
    data = sheets[selected_sheet].copy()
    return data, selected_sheet


def graduates_apply_sidebar_filters(data):
    st.sidebar.markdown("### Filtres")
    filtered = data.copy()
    candidates = []
    for col in data.columns:
        norm = _graduates_normalize(col)
        if any(k in norm for k in ["genre", "faculte", "institut", "campus", "niveau", "cursus", "promotion", "annee"]):
            values = graduates_clean_series(data[col]).dropna().astype(str).unique().tolist()
            if 1 < len(values) <= 80:
                candidates.append(col)
    for col in candidates[:6]:
        options = sorted(graduates_clean_series(data[col]).dropna().astype(str).unique().tolist())
        selected = st.sidebar.multiselect(col, options, key=f"grad_filter_{re.sub(r'[^A-Za-z0-9]+','_',col)}")
        if selected:
            filtered = filtered[graduates_clean_series(filtered[col]).astype(str).isin(selected)]
    return filtered


GRADUATES_PROFILE_ALIASES = {
    "Genre": ["Genre", "Sexe"],
    "Age": ["Age", "Âge"],
    "Faculté_Institut": ["Faculté_Institut", "Faculte_Institut", "Faculté / Institut", "Faculté", "Institut"],
    "Niveau du diplôme": ["Niveau du diplôme", "Niveau du diplome", "Niveau", "Niveau_Lib"],
}


def graduates_find_actual_column(data, aliases):
    normalized = {_graduates_normalize(c): c for c in data.columns}
    for alias in aliases:
        key = _graduates_normalize(alias)
        if key in normalized:
            return normalized[key]
    for alias in aliases:
        key = _graduates_normalize(alias)
        for norm, actual in normalized.items():
            if key and (norm.startswith(key) or key in norm):
                return actual
    return None


def graduates_profile_columns(data):
    found = {}
    for display, aliases in GRADUATES_PROFILE_ALIASES.items():
        actual = graduates_find_actual_column(data, aliases)
        if actual is not None:
            found[display] = actual
    return found


def graduates_filter_options(data, column):
    values = graduates_clean_series(data[column]).dropna().astype(str).unique().tolist()
    return ["Tous"] + sorted(values)


def graduates_main_filters(data):
    profile = graduates_profile_columns(data)
    st.markdown("### Filtres d’analyse")
    controls = st.columns(4)
    filtered = data.copy()
    specs = [
        ("Genre", "grad_main_genre"),
        ("Faculté_Institut", "grad_main_faculty"),
        ("Niveau du diplôme", "grad_main_level"),
    ]
    for idx, (display, key) in enumerate(specs):
        col = profile.get(display)
        with controls[idx]:
            if col:
                selected = st.selectbox(display, graduates_filter_options(filtered, col), key=key)
            else:
                selected = st.selectbox(display, ["Tous"], key=key, disabled=True)
        if col and selected != "Tous":
            filtered = filtered[graduates_clean_series(filtered[col]).astype(str) == selected]
    with controls[3]:
        st.selectbox("Promotion", ["2024"], key="grad_main_cohort", disabled=True)
    return filtered


def graduates_population_banner(data):
    """Visible Exit Survey-style population banner without flex-dependent HTML."""
    population_n = f"{len(data):,}".replace(",", " ")
    st.markdown(
        f"""
        <div class="graduates-population-banner">
            <table style="width:100%;border-collapse:collapse;border:0;margin:0;padding:0;">
                <tr>
                    <td style="border:0;background:transparent;padding:0;vertical-align:middle;">
                        <div class="graduates-pop-title">Population actuellement analysée</div>
                        <div class="graduates-pop-subtitle">Promotion : 2024</div>
                    </td>
                    <td style="border:0;background:transparent;padding:0;vertical-align:middle;text-align:right;width:180px;">
                        <div class="graduates-pop-value">{population_n}</div>
                    </td>
                </tr>
            </table>
        </div>
        """,
        unsafe_allow_html=True
    )

def graduates_render_profile(data):
    profile = graduates_profile_columns(data)
    if not profile:
        st.warning("Les variables du profil des répondants n’ont pas été détectées dans le fichier Excel.")
        return
    for display in ["Genre", "Age", "Faculté_Institut", "Niveau du diplôme"]:
        col = profile.get(display)
        if col:
            render_graduates_exit_style_single_result(display, col, data, len(data))


GRADUATES_EXCLUDED_RESULT_PREFIXES = [
    "8A-", "10Aa-", "10Aa_code4", "10Ab-", "11A_autres-", "12Aa_autres-", "12Ab_autres-",
    "8B-", "10Ba-", "10Ca_code", "10Bb-", "11B_autres-", "12Ba_autres-", "12Bb_autres-",
    "14A_x-", "14A_autres-", "18A_autres-", "19A_USD-", "19A_corrigé-", "19A-",
    "19ADEVISE_corrigé-", "19ADEVISE-", "19ADEVISE_autres-", "20A_autres-",
    "14B_autres-", "18B_autres-", "19C_USD-", "19C_corrigé-", "19B-", "19BDEVISE-", "19BDEVISE_autres-",
    "20B_autres-", "23-", "28_autres-", "29_autres-", "30OUI_autres-", "33_autres-",
    "46NON-", "46OUI_autres-", "48a-", "48b-", "52INSTIT-", "53NON-", "53b_autres-",
    "55OUI_autres-",
]


def graduates_should_exclude_result(column_name):
    normalized = _graduates_normalize(column_name)
    if any(normalized.startswith(_graduates_normalize(prefix)) for prefix in GRADUATES_EXCLUDED_RESULT_PREFIXES):
        return True
    q = graduates_extract_question_number(column_name)
    return q is not None and q >= 58


def graduates_question_code(column_name):
    """Return the leading questionnaire code, e.g. 10Aa, 14B, 30OUI."""
    text = str(column_name).strip()
    match = re.match(r"^(\d+)([A-Za-zÀ-ÿ]*)", text)
    if not match:
        return None, ""
    return int(match.group(1)), match.group(2)


def graduates_suffix_sort_key(suffix):
    """Natural alphabetical hierarchy for parent/subquestion suffixes."""
    clean = _graduates_normalize(suffix).replace(" ", "")
    # Empty parent question first, then A/Aa/Ab..., then B/Ba/Bb..., etc.
    if not clean:
        return (0, ())
    values = tuple((ord(ch) - 96) if "a" <= ch <= "z" else 99 for ch in clean)
    return (1, values)


def graduates_questionnaire_sort_key(column_name):
    number, suffix = graduates_question_code(column_name)
    if number is None:
        return (9999, (9, ()), _graduates_normalize(column_name))
    return (number, graduates_suffix_sort_key(suffix), _graduates_normalize(column_name))


def graduates_employment_block(column_name):
    """A = current/last job; B = first job. Never mix A and B by Excel position."""
    _, suffix = graduates_question_code(column_name)
    clean = _graduates_normalize(suffix)
    if clean.startswith("a"):
        return "A"
    if clean.startswith("b"):
        return "B"
    return "COMMON"


def graduates_sort_section_columns(columns, section):
    cols = [c for c in columns if not graduates_should_exclude_result(c)]
    if section == "II- Emploi":
        common = sorted([c for c in cols if graduates_employment_block(c) == "COMMON"], key=graduates_questionnaire_sort_key)
        current = sorted([c for c in cols if graduates_employment_block(c) == "A"], key=graduates_questionnaire_sort_key)
        first = sorted([c for c in cols if graduates_employment_block(c) == "B"], key=graduates_questionnaire_sort_key)
        return common + current + first
    return sorted(cols, key=graduates_questionnaire_sort_key)


def graduates_build_section_map(data):
    profile = graduates_profile_columns(data)
    profile_actual = set(profile.values())
    question_columns = [
        c for c in data.columns
        if c not in profile_actual
        and graduates_extract_question_number(c) is not None
        and not graduates_should_exclude_result(c)
    ]
    section_map = {section: [] for section in GRADUATES_ONE_YEAR_SECTIONS}
    section_map["Profil des répondants"] = list(profile.values())
    for col in question_columns:
        section = graduates_question_section(col)
        if section in section_map:
            section_map[section].append(col)
    for section in list(section_map):
        if section != "Profil des répondants":
            section_map[section] = graduates_sort_section_columns(section_map[section], section)
    ordered_questions = []
    for section in GRADUATES_ONE_YEAR_SECTIONS:
        if section != "Profil des répondants":
            ordered_questions.extend(section_map.get(section, []))
    return ordered_questions, section_map

def graduates_find_col(data, prefixes):
    return find_column_by_prefix(data.columns, prefixes)


def graduates_yes_pct(data, prefixes):
    col=graduates_find_col(data,prefixes)
    if col is None: return None,0,0
    valid=graduates_clean_series(data[col]).dropna(); n=len(valid)
    yes=int(valid.map(lambda x:_graduates_normalize(x).startswith("oui")).sum())
    return (yes/n*100 if n else None),yes,n


def render_graduates_exit_style_single_result(question_label, question_col, original_filtered, total_n):
    """Render one graduate question with the Exit Survey visual structure."""
    df_original = original_filtered
    coded_filter_data = None

    def _clean_value(value):
        if pd.isna(value):
            return np.nan
        text = str(value).strip()
        return np.nan if text.lower() in {"", "nan", "none", "nat", "<na>"} else text

    def _build_distribution(data, col):
        values = data[col].map(_clean_value).dropna()
        if values.empty:
            return pd.DataFrame(columns=["Réponse", "N", "Pourcentage"])
        result = values.value_counts().reset_index()
        result.columns = ["Réponse", "N"]
        result["Pourcentage"] = result["N"] / result["N"].sum() * 100
        return result

    def _normalize_label(value):
        import unicodedata
        text = str(value).strip().replace("\u00a0", " ").replace("’", "'")
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        return re.sub(r"\s+", " ", text.lower()).strip()

    def _sort_responses(frame):
        order = [
            "tres satisfaisante", "tres satisfaisant", "tres satisfait", "tres satisfaite",
            "tout a fait", "satisfaisante", "satisfaisant", "satisfait", "satisfaite",
            "plutot oui", "oui", "neutre", "moyennement satisfaisante",
            "plutot non", "non", "pas du tout", "insatisfaisante", "tres insatisfaisante"
        ]
        rank = {label: idx for idx, label in enumerate(order)}
        work = frame.copy()
        work["_rank"] = work["Réponse"].map(lambda x: rank.get(_normalize_label(x), 999))
        return work.sort_values(["_rank", "N"], ascending=[True, False]).drop(columns="_rank")

    def _positive_summary(frame):
        """Return a KPI only for genuine multi-level agreement/satisfaction scales."""
        if frame.empty:
            return None
        labels = {_normalize_label(x) for x in frame["Réponse"].astype(str).tolist()}

        agreement_positive = {"d'accord", "tout a fait d'accord", "tout a fait", "plutot oui"}
        agreement_negative = {"pas d'accord", "pas du tout d'accord", "plutot non", "pas du tout"}
        satisfaction_positive = {
            "satisfaisante", "satisfaisant", "satisfait", "satisfaite",
            "tres satisfaisante", "tres satisfaisant", "tres satisfait", "tres satisfaite"
        }
        satisfaction_negative = {
            "insatisfaisante", "insatisfaisant", "insatisfait", "insatisfaite",
            "tres insatisfaisante", "tres insatisfaisant", "tres insatisfait", "tres insatisfaite"
        }

        is_agreement_scale = bool(labels & agreement_positive) and bool(labels & agreement_negative) and len(labels) >= 3
        is_satisfaction_scale = bool(labels & satisfaction_positive) and bool(labels & satisfaction_negative) and len(labels) >= 3

        if is_agreement_scale:
            positive_labels = agreement_positive
            scale_type = "agreement"
        elif is_satisfaction_scale:
            positive_labels = satisfaction_positive
            scale_type = "satisfaction"
        else:
            # No KPI for Oui/Non, categorical, profile, numeric, open-text or other non-scale questions.
            return None

        mask = frame["Réponse"].map(_normalize_label).isin(positive_labels)
        positive_n = int(frame.loc[mask, "N"].sum())
        total = int(frame["N"].sum())
        if total == 0:
            return None
        return {"percentage": positive_n / total * 100, "n": positive_n, "total": total, "scale_type": scale_type}


    def _render_positive(summary):
        if not summary:
            return
        pct = summary["percentage"]
        pos_n = summary["n"]
        total_n = summary["total"]
        color = kpi_color_percentage(pct)
        if summary.get("scale_type") == "agreement":
            label = "Accord positif"
            subtitle = "D’accord + tout à fait d’accord"
        else:
            label = "Satisfaction positive"
            subtitle = "Satisfaisant + très satisfaisant"
        st.markdown(
            f"""
            <div style='
                background:linear-gradient(135deg, #FFFFFF 0%, #F7F9FC 100%);
                border:1px solid #DDE5F0;
                border-left:8px solid {color};
                border-radius:20px;
                padding:18px 20px;
                margin:0 0 14px 0;
                box-shadow:0 6px 18px rgba(0,0,0,0.06);
                font-family:Candara, Arial, sans-serif;
            '>
                <div style='font-size:14px;font-weight:900;color:{USJ_TEXT};margin-bottom:6px;'>{html_escape(label)}</div>
                <div style='display:flex;align-items:flex-end;gap:14px;flex-wrap:wrap;'>
                    <div style='font-size:38px;font-weight:900;color:{color};line-height:1;'>{safe_pct(pct)}</div>
                    <div style='font-size:18px;font-weight:900;color:{USJ_BLUE};line-height:1.25;'>{int(pos_n):,} / {int(total_n):,}</div>
                </div>
                <div style='font-size:13px;color:#667085;margin-top:8px;'>{html_escape(subtitle)}</div>
            </div>
            """.replace(",", " "),
            unsafe_allow_html=True
        )
    if question_col not in df_original.columns and question_col not in original_filtered.columns:
        return

    # Conditional bases requested for the current/last employment block.
    conditional_parent_col = None
    conditional_non_applicable_n = 0
    question_key = _graduates_normalize(question_col)

    def _find_graduate_parent(prefix):
        target = _graduates_normalize(prefix)
        for candidate in original_filtered.columns:
            if _graduates_normalize(candidate).startswith(target):
                return candidate
        return None

    is_13a_dependent = bool(
        re.match(r"^14a_", question_key)
        or re.match(r"^15a(?:_|-)", question_key)
        or re.match(r"^16a(?:_|-)", question_key)
        or re.match(r"^17a_[ab](?:_|-)", question_key)
        or re.match(r"^18a_[a-j](?:_|-)", question_key)
    )
    is_17a_country = bool(re.match(r"^17a_pays(?:_|-)", question_key))
    is_18b_channel = bool(re.match(r"^18b_[a-j](?:_|-)", question_key))

    if is_18b_channel:
        channel_cols = [
            candidate for candidate in original_filtered.columns
            if re.match(r"^\s*18B_[a-j](?:_|-)", str(candidate).strip(), flags=re.IGNORECASE)
        ]
        if channel_cols:
            # Applicable first-employment cohort: respondents with at least one recorded 18B channel.
            # Within this cohort a blank channel is interpreted as Non, so all ten items share N=526.
            observed = pd.DataFrame({c: original_filtered[c].map(_clean_value) for c in channel_cols})
            eligible_mask = observed.notna().any(axis=1)
            eligible_data = original_filtered.loc[eligible_mask].copy()
            if len(eligible_data) == 526:
                original_filtered = eligible_data
            else:
                # Preserve the empirically detected cohort rather than fabricating rows if filters change.
                original_filtered = eligible_data
            original_filtered[question_col] = original_filtered[question_col].map(_clean_value).fillna("Non")
            df_original = original_filtered
            total_n = int(len(original_filtered))
            conditional_parent_col = "Cohorte premier emploi"
            conditional_non_applicable_n = int((~eligible_mask).sum())
    elif is_17a_country:
        conditional_parent_col = _find_graduate_parent("17A_b-")
        if conditional_parent_col is not None:
            parent_values = original_filtered[conditional_parent_col].map(_clean_value)
            eligible_mask = parent_values.map(
                lambda value: False if pd.isna(value) else _normalize_label(value).startswith("oui")
            )
            conditional_non_applicable_n = int((~eligible_mask).sum())
            original_filtered = original_filtered.loc[eligible_mask].copy()
            df_original = original_filtered
            total_n = int(len(original_filtered))
    elif is_13a_dependent:
        conditional_parent_col = _find_graduate_parent("13A-")
        if conditional_parent_col is not None:
            # Q13A contains the work-time answer (e.g. Plein / Partiel).
            # Any valid Q13A answer makes the respondent applicable.
            parent_values = original_filtered[conditional_parent_col].map(_clean_value)
            eligible_mask = parent_values.notna()
            conditional_non_applicable_n = int((~eligible_mask).sum())
            original_filtered = original_filtered.loc[eligible_mask].copy()
            df_original = original_filtered
            total_n = int(len(original_filtered))

    # Q7 only: blanks represent 0 emplois, not missing data.
    q7_zero_imputation = bool(re.match(r"^\s*7(?:_|-)", str(question_col).strip(), flags=re.IGNORECASE))
    if q7_zero_imputation and question_col in original_filtered.columns:
        original_filtered = original_filtered.copy()
        original_filtered[question_col] = original_filtered[question_col].map(_clean_value).fillna("0")
        df_original = original_filtered

    if coded_filter_data is not None:
        selected_series, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(
            df_original,
            coded_filter_data,
            question_col
        )
        valid_series = selected_series.dropna()
        eligible_n = int(len(eligible_index))
        valid_n = int(valid_series.shape[0])
        missing_n = int(selected_series.isna().sum()) if eligible_n > 0 else 0
        missing_pct = missing_n / eligible_n * 100 if eligible_n > 0 else np.nan
        modalities_n = int(valid_series.nunique()) if valid_n > 0 else 0
        base_label = "Base applicable" if parent_col else "Base filtrée"
        base_subtitle = "Répondants concernés" if parent_col else "Répondants sélectionnés"
        base_n = eligible_n
        dependency_label = clean_other_question_label(parent_col) if parent_col else None

        if valid_series.empty:
            dist = pd.DataFrame()
        else:
            dist = valid_series.value_counts().reset_index()
            dist.columns = ["Réponse", "N"]
            dist["Pourcentage"] = dist["N"] / dist["N"].sum() * 100
    else:
        if question_col not in original_filtered.columns:
            return
        dist = _build_distribution(original_filtered, question_col)
        if q7_zero_imputation and not dist.empty:
            def _q7_label(value):
                try:
                    number = float(str(value).replace(",", "."))
                    return str(int(number)) if number.is_integer() else str(number)
                except Exception:
                    return str(value)
            dist["Réponse"] = dist["Réponse"].map(_q7_label)
            dist = dist.groupby("Réponse", as_index=False)["N"].sum()
            dist["Pourcentage"] = dist["N"] / dist["N"].sum() * 100
        valid_n = int(original_filtered[question_col].map(_clean_value).dropna().shape[0])
        missing_n = int(total_n - valid_n)
        missing_pct = missing_n / total_n * 100 if total_n > 0 else np.nan
        modalities_n = int(original_filtered[question_col].map(_clean_value).dropna().nunique())
        if conditional_parent_col is not None:
            base_label = "Base applicable"
            base_subtitle = "Répondants concernés"
            base_n = int(total_n)
            parent_col = conditional_parent_col
            non_applicable_n = int(conditional_non_applicable_n)
            dependency_label = str(conditional_parent_col)
        else:
            base_label = "Base filtrée"
            base_subtitle = "Répondants sélectionnés"
            base_n = int(total_n)
            parent_col = None
            non_applicable_n = 0
            dependency_label = None

    condition_html = ""
    if parent_col:
        condition_html = (
            f"<div style='font-size:13px;color:#667085;margin-top:8px;'>"
            f"Question conditionnelle liée à : <b>{html_escape(dependency_label)}</b>"
            f"</div>"
            f"<div style='font-size:13px;color:#667085;margin-top:4px;'>"
            f"Non applicables exclus du dénominateur : <b>{int(non_applicable_n):,}</b>"
            f"</div>"
        ).replace(',', ' ')

    st.markdown(
        f"""
        <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 12px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
            <div style='font-size:13px;font-weight:800;color:#667085;margin-bottom:6px;'>Question / variable</div>
            <div style='font-size:20px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(question_label)}</div>
            <div style='font-size:13px;color:#667085;margin-top:8px;'>Variable Excel : {html_escape(question_col)}</div>
            {condition_html}
        </div>
        """,
        unsafe_allow_html=True
    )

    # Temporary display rule for Diplômés un an:
    # show 0% for Données manquantes on every result card until conditional rules are finalized.
    # This changes only the displayed missing-data KPI, not the distributions or valid-response percentages.
    missing_pct_display = 0.0

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        insight_card(base_label, base_n, base_subtitle, USJ_BLUE_2)
    with m2:
        insight_card("N valide", valid_n, "Réponses non manquantes", USJ_GREEN if valid_n > 0 else USJ_RED)
    with m3:
        insight_card("Données manquantes", safe_pct(missing_pct_display), "Dans la base applicable" if parent_col else "Dans la base filtrée", USJ_GREEN)
    with m4:
        insight_card("Modalités", modalities_n, "Réponses distinctes", USJ_GOLD)

    if dist.empty:
        st.warning("Aucune réponse valide disponible pour cette question avec les filtres sélectionnés.")
        return

    if modalities_n > 30:
        display_dist = dist.sort_values("N", ascending=False).head(30).copy()
        display_dist["Pourcentage"] = display_dist["Pourcentage"].map(lambda x: f"{x:.2f}%")
        st.markdown(f"<h4 style='color:{USJ_BLUE};'>Réponses les plus fréquentes</h4>", unsafe_allow_html=True)
        st.dataframe(display_dist, use_container_width=True, hide_index=True)
        return

    dist_ordered = _sort_responses(dist)
    dist_chart = dist_ordered.iloc[::-1].copy()
    fig = px.bar(
        dist_chart,
        x="Pourcentage",
        y="Réponse",
        orientation="h",
        text="Pourcentage",
        color="Pourcentage",
        color_continuous_scale=[[0, "#EAF2FF"], [0.5, "#7FA6D9"], [1, USJ_BLUE]],
        hover_data={"N": True, "Pourcentage": ":.2f"},
        title="Distribution des réponses"
    )
    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        marker_line_color="white",
        marker_line_width=1,
        cliponaxis=False
    )
    fig.update_layout(
        xaxis_title="Pourcentage des réponses valides",
        yaxis_title="",
        coloraxis_showscale=False,
        margin=dict(l=40, r=80, t=75, b=45)
    )
    theme_layout(fig, height=max(390, 38 * len(dist_chart)), showlegend=False)

    positive_summary = _positive_summary(dist)

    chart_col, table_col = st.columns([1.55, 1])
    with chart_col:
        st.plotly_chart(
            fig,
            use_container_width=True,
            config={"displayModeBar": False},
            key=f"all_questions_chart_{re.sub(r'[^A-Za-z0-9_]+', '_', str(question_col))}"
        )

    with table_col:
        if positive_summary:
            _render_positive(positive_summary)
        display_dist = _sort_responses(dist).copy()
        display_dist["Pourcentage"] = display_dist["Pourcentage"].map(lambda x: f"{x:.2f}%")
        st.markdown(f"<h4 style='color:{USJ_BLUE}; margin-top:0;'>Tableau des fréquences</h4>", unsafe_allow_html=True)
        st.dataframe(display_dist, use_container_width=True, hide_index=True)

    top_dist = dist.sort_values("Pourcentage", ascending=False).iloc[0]
    conditional_note = " Cette lecture est calculée uniquement sur la base applicable à la question conditionnelle." if parent_col else ""
    st.markdown(
        f"""
        <div style='background:#F7F9FC;border-left:6px solid {USJ_BLUE};border-radius:14px;padding:12px 16px;margin-top:4px;margin-bottom:8px;'>
            <b>Lecture descriptive :</b> la modalité la plus fréquente est <b>{html_escape(top_dist['Réponse'])}</b>,
            avec <b>{top_dist['Pourcentage']:.2f}%</b> des réponses valides.{conditional_note}
        </div>
        """,
        unsafe_allow_html=True
    )

def graduates_is_18b_channel(column_name):
    return bool(re.match(r"^\s*18B_[a-j](?:_|-)", str(column_name).strip(), flags=re.IGNORECASE))


def graduates_18b_applicable_data(data):
    channel_cols = [
        candidate for candidate in data.columns
        if graduates_is_18b_channel(candidate)
    ]
    if not channel_cols:
        return data.iloc[0:0].copy(), []
    observed = pd.DataFrame({c: data[c].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip()) for c in channel_cols})
    eligible_mask = observed.notna().any(axis=1)
    return data.loc[eligible_mask].copy(), channel_cols


def render_graduates_18b_channels_summary(data):
    """Summary of Q18B first-employment channels: common applicable base and % Oui."""
    eligible, channel_cols = graduates_18b_applicable_data(data)
    if eligible.empty:
        return
    rows=[]
    for code in list("abcdefghij"):
        prefix=f"18B_{code}-"
        col=next((c for c in channel_cols if _graduates_normalize(c).startswith(_graduates_normalize(prefix))),None)
        if col is None: continue
        values=eligible[col].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip()).fillna("Non")
        valid_n=int(len(values))
        yes_n=int(values.map(lambda value:_graduates_normalize(value).startswith("oui")).sum())
        yes_pct=yes_n/valid_n*100 if valid_n else 0
        label=str(col).split(":",1)[-1].strip() if ":" in str(col) else re.sub(r"^\s*18B_[a-j]-\s*","",str(col),flags=re.IGNORECASE).strip()
        rows.append({"Canal":label,"Oui (%)":yes_pct,"N Oui":yes_n,"N valide":valid_n})
    summary=pd.DataFrame(rows)
    if summary.empty:return
    summary=summary.sort_values("Oui (%)",ascending=True).reset_index(drop=True)
    st.markdown(f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:26px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);font-family:Candara,Arial,sans-serif;'><div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>VUE GÉNÉRALE</div><div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Canaux d’accès à votre premier emploi : pourcentage de réponses « Oui »</div><div style='font-size:14px;color:#667085;margin-top:8px;'>Base applicable commune : <b>N = {len(eligible)}</b>. Les cellules non cochées des dix canaux sont traitées comme « Non » dans cette cohorte.</div></div>""",unsafe_allow_html=True)
    fig=go.Figure()
    fig.add_trace(go.Bar(y=summary["Canal"],x=summary["Oui (%)"],orientation="h",marker=dict(color=USJ_BLUE),customdata=summary[["N Oui","N valide"]].to_numpy(),hovertemplate="<b>%{y}</b><br>Oui : %{x:.2f}%<br>n Oui = %{customdata[0]}<br>N valide = %{customdata[1]}<extra></extra>"))
    for _,row in summary.iterrows():
        fig.add_annotation(x=float(row["Oui (%)"]),y=row["Canal"],text=f"<b>{row['Oui (%)']:.2f}%</b>  <b>(n = {int(row['N Oui'])})</b>",showarrow=False,xanchor="left",xshift=8,font=dict(family="Candara, Arial",size=15,color=USJ_BLUE),align="left")
    max_pct=float(summary["Oui (%)"].max()); x_axis_max=min(100.0,max(10.0,max_pct*1.18))
    fig.update_layout(title=dict(text="Canaux d’accès au premier emploi : réponses « Oui »",font=dict(family="Candara, Arial",size=22,color=USJ_BLUE)),xaxis_title="Pourcentage des réponses valides",yaxis_title="",showlegend=False,margin=dict(l=420,r=180,t=80,b=55),font=dict(family="Candara, Arial",color=USJ_TEXT))
    fig.update_xaxes(range=[0,x_axis_max],ticksuffix="%",showgrid=False,zeroline=False); fig.update_yaxes(showgrid=False,automargin=True)
    theme_layout(fig,height=max(620,52*len(summary)+175),showlegend=False)
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="graduates_18b_channels_summary")


def render_graduates_18a_18b_comparison_summary(data):
    """Compare % Oui for current-job and first-job access channels in one figure."""
    current_parent = next((c for c in data.columns if _graduates_normalize(c).startswith(_graduates_normalize("13A-"))), None)
    if current_parent is None:
        return

    parent_values = data[current_parent].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip())
    current_eligible = data.loc[parent_values.notna()].copy()
    first_eligible, first_cols = graduates_18b_applicable_data(data)
    if current_eligible.empty or first_eligible.empty:
        return

    rows=[]
    for code in list("abcdefghij"):
        prefix_a=f"18A_{code}-"; prefix_b=f"18B_{code}-"
        col_a=next((c for c in data.columns if _graduates_normalize(c).startswith(_graduates_normalize(prefix_a))),None)
        col_b=next((c for c in first_cols if _graduates_normalize(c).startswith(_graduates_normalize(prefix_b))),None)
        if col_a is None and col_b is None: continue

        # Use a common channel label, preferring the current-job wording after the colon.
        source_col = col_a if col_a is not None else col_b
        label=str(source_col).split(":",1)[-1].strip() if ":" in str(source_col) else re.sub(r"^\s*18[AB]_[a-j]-\s*","",str(source_col),flags=re.IGNORECASE).strip()

        if col_a is not None:
            va=current_eligible[col_a].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip())
            va_valid=va.dropna(); na=int(len(va_valid)); ya=int(va_valid.map(lambda value:_graduates_normalize(value).startswith("oui")).sum())
            pa=ya/na*100 if na else 0
            rows.append({"Canal":label,"Type":"Emploi actuel","Oui (%)":pa,"N Oui":ya,"N valide":na})

        if col_b is not None:
            vb=first_eligible[col_b].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip()).fillna("Non")
            nb=int(len(vb)); yb=int(vb.map(lambda value:_graduates_normalize(value).startswith("oui")).sum()); pb=yb/nb*100 if nb else 0
            rows.append({"Canal":label,"Type":"Premier emploi","Oui (%)":pb,"N Oui":yb,"N valide":nb})

    comp=pd.DataFrame(rows)
    if comp.empty:return
    order=(comp.groupby("Canal")["Oui (%)"].max().sort_values(ascending=True).index.tolist())
    comp["Canal"]=pd.Categorical(comp["Canal"],categories=order,ordered=True)
    comp=comp.sort_values("Canal")

    st.markdown(f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:28px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);font-family:Candara,Arial,sans-serif;'><div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>VUE COMPARATIVE</div><div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Canaux d’accès à l’emploi : emploi actuel vs premier emploi</div><div style='font-size:14px;color:#667085;margin-top:8px;'>Comparaison du pourcentage de réponses « Oui » pour les mêmes canaux d’accès à l’emploi actuel et au premier emploi.</div></div>""",unsafe_allow_html=True)

    colors={"Emploi actuel":USJ_BLUE,"Premier emploi":"#86A9D8"}
    fig=go.Figure()
    for typ in ["Emploi actuel","Premier emploi"]:
        part=comp[comp["Type"]==typ]
        fig.add_trace(go.Bar(y=part["Canal"],x=part["Oui (%)"],orientation="h",name=typ,marker=dict(color=colors[typ]),customdata=part[["N Oui","N valide"]].to_numpy(),text=part["Oui (%)"],texttemplate="%{text:.2f}%",textposition="outside",cliponaxis=False,hovertemplate=f"<b>%{{y}}</b><br>{typ} : %{{x:.2f}}%<br>n Oui = %{{customdata[0]}}<br>N valide = %{{customdata[1]}}<extra></extra>"))
    max_pct=float(comp["Oui (%)"].max()); x_axis_max=min(100.0,max(10.0,max_pct*1.20))
    fig.update_layout(barmode="group",title=dict(text="Canaux d’accès à l’emploi : comparaison des réponses « Oui »",font=dict(family="Candara, Arial",size=22,color=USJ_BLUE)),xaxis_title="Pourcentage des réponses valides",yaxis_title="",legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="left",x=0,font=dict(family="Candara, Arial",size=13)),margin=dict(l=420,r=130,t=105,b=55),font=dict(family="Candara, Arial",color=USJ_TEXT))
    fig.update_xaxes(range=[0,x_axis_max],ticksuffix="%",showgrid=False,zeroline=False); fig.update_yaxes(showgrid=False,automargin=True)
    theme_layout(fig,height=max(650,56*len(order)+190),showlegend=True)
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="graduates_18a_18b_comparison_summary")


def graduates_is_18a_channel(column_name):
    return bool(re.match(r"^\s*18A_[a-j](?:_|-)", str(column_name).strip(), flags=re.IGNORECASE))


def render_graduates_18a_channels_summary(data):
    """Summary of Q18A channels, ranked by percentage of Oui before detailed items."""
    parent_col = None
    for candidate in data.columns:
        if _graduates_normalize(candidate).startswith(_graduates_normalize("13A-")):
            parent_col = candidate
            break
    if parent_col is None:
        return

    parent_values = data[parent_col].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip())
    eligible = data.loc[parent_values.notna()].copy()
    rows = []

    for code in list("abcdefghij"):
        prefix = f"18A_{code}-"
        col = next((candidate for candidate in data.columns if _graduates_normalize(candidate).startswith(_graduates_normalize(prefix))), None)
        if col is None:
            continue
        values = eligible[col].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip())
        valid = values.dropna()
        valid_n = int(len(valid))
        if valid_n == 0:
            continue
        yes_n = int(valid.map(lambda value: _graduates_normalize(value).startswith("oui")).sum())
        yes_pct = yes_n / valid_n * 100
        label = str(col).split(":", 1)[-1].strip() if ":" in str(col) else re.sub(r"^\s*18A_[a-j]-\s*", "", str(col), flags=re.IGNORECASE).strip()
        rows.append({"Canal": label, "Oui (%)": yes_pct, "N Oui": yes_n, "N valide": valid_n})

    summary = pd.DataFrame(rows)
    if summary.empty:
        return
    summary = summary.sort_values("Oui (%)", ascending=True).reset_index(drop=True)

    st.markdown(
        f"""
        <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:26px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);font-family:Candara,Arial,sans-serif;'>
            <div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>VUE GÉNÉRALE</div>
            <div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Canaux d’accès à votre emploi actuel : pourcentage de réponses « Oui »</div>
            <div style='font-size:14px;color:#667085;margin-top:8px;'>Les canaux sont classés du pourcentage le plus élevé au plus faible parmi les répondants concernés par la question 13A.</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=summary["Canal"],
        x=summary["Oui (%)"],
        orientation="h",
        name="Oui",
        marker=dict(color=USJ_BLUE),
        customdata=summary[["N Oui", "N valide"]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>Oui : %{x:.2f}%<br>n Oui = %{customdata[0]}<br>N valide = %{customdata[1]}<extra></extra>"
    ))

    for _, row in summary.iterrows():
        fig.add_annotation(
            x=float(row["Oui (%)"]),
            y=row["Canal"],
            text=f"<b>{row['Oui (%)']:.2f}%</b>  <b>(n = {int(row['N Oui'])})</b>",
            showarrow=False,
            xanchor="left",
            xshift=8,
            font=dict(family="Candara, Arial", size=15, color=USJ_BLUE),
            align="left"
        )

    max_pct = float(summary["Oui (%)"].max())
    x_axis_max = min(100.0, max(10.0, max_pct * 1.18))
    fig.update_layout(
        title=dict(text="Canaux d’accès à l’emploi actuel : réponses « Oui »", font=dict(family="Candara, Arial", size=22, color=USJ_BLUE)),
        xaxis_title="Pourcentage des réponses valides",
        yaxis_title="",
        showlegend=False,
        margin=dict(l=420, r=180, t=80, b=55),
        font=dict(family="Candara, Arial", color=USJ_TEXT)
    )
    fig.update_xaxes(range=[0, x_axis_max], ticksuffix="%", showgrid=False, zeroline=False)
    fig.update_yaxes(showgrid=False, automargin=True)
    theme_layout(fig, height=max(620, 52 * len(summary) + 175), showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key="graduates_18a_channels_summary")


def graduates_is_q35_item(column_name):
    return bool(re.match(r"^\s*35[AB](?:_|-)", str(column_name).strip(), flags=re.IGNORECASE))


def graduates_is_q37_workshop(column_name):
    return bool(re.match(r"^\s*37_[a-i](?:_|-)", str(column_name).strip(), flags=re.IGNORECASE))


def render_graduates_q35_stage_employment_summary(data):
    """One stacked comparison figure for Q35A stage and Q35B employment offers."""
    items=[]
    for prefix,label in [("35A-","Stage"),("35B-","Emploi")]:
        col=next((c for c in data.columns if _graduates_normalize(c).startswith(_graduates_normalize(prefix))),None)
        if col is None: continue
        values=data[col].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip()).dropna()
        if values.empty: continue
        counts=values.value_counts().reset_index(); counts.columns=["Réponse","N"]
        counts["Pourcentage"]=counts["N"]/counts["N"].sum()*100
        for _,row in counts.iterrows():
            items.append({"Proposition":label,"Réponse":str(row["Réponse"]),"Pourcentage":float(row["Pourcentage"]),"N":int(row["N"]),"N valide":int(counts["N"].sum())})
    chart=pd.DataFrame(items)
    if chart.empty:return
    response_order=[]
    preferred=["oui","non","ne sait pas","je ne sais pas","pas concerne","pas concernee","pas au courant"]
    found=chart["Réponse"].drop_duplicates().tolist()
    for target in preferred:
        response_order.extend([x for x in found if x not in response_order and _graduates_normalize(x)==target])
    response_order.extend([x for x in found if x not in response_order])
    palette=[USJ_BLUE,"#86A9D8","#D8E4F5","#B7BEC9"]
    colors={response:palette[i%len(palette)] for i,response in enumerate(response_order)}

    st.markdown(f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:26px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);font-family:Candara,Arial,sans-serif;'><div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>VUE COMPARATIVE</div><div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Propositions du Service de l’insertion professionnelle</div><div style='font-size:14px;color:#667085;margin-top:8px;'>Comparaison des réponses à « Vous a-t-il proposé un stage ? » et « Vous a-t-il proposé un emploi ? ».</div></div>""",unsafe_allow_html=True)
    fig=go.Figure()
    order_y=["Stage","Emploi"]
    for response in response_order:
        part=chart[chart["Réponse"]==response].set_index("Proposition").reindex(order_y).reset_index()
        part["Pourcentage"]=part["Pourcentage"].fillna(0); part["N"]=part["N"].fillna(0).astype(int); part["N valide"]=part["N valide"].fillna(0).astype(int)
        text=[f"{pct:.2f}%<br>(n={n})" if pct>=7 else "" for pct,n in zip(part["Pourcentage"],part["N"])]
        fig.add_trace(go.Bar(y=part["Proposition"],x=part["Pourcentage"],name=response,orientation="h",marker=dict(color=colors[response]),text=text,textposition="inside",insidetextanchor="middle",textfont=dict(family="Candara, Arial",size=17,color="white" if colors[response] not in {"#D8E4F5","#B7BEC9"} else USJ_BLUE),customdata=part[["N","N valide"]].to_numpy(),hovertemplate=f"<b>%{{y}}</b><br>Réponse : <b>{response}</b><br>%{{x:.2f}}%<br>n = %{{customdata[0]}}<br>N valide = %{{customdata[1]}}<extra></extra>"))
        # Small segments cannot fit 17 px text inside the bar. Add an explicit annotation
        # so every response category remains visible, including « Oui, et je l’ai accepté ».
        for _, small_row in part.iterrows():
            pct=float(small_row["Pourcentage"]); n=int(small_row["N"])
            if pct > 0 and pct < 7:
                # Position at the center of this response segment in the 100% stacked bar.
                prior = chart[(chart["Proposition"]==small_row["Proposition"]) & (chart["Réponse"].map(lambda x: response_order.index(x)) < response_order.index(response))]["Pourcentage"].sum()
                x_center=float(prior)+pct/2
                fig.add_annotation(x=x_center,y=small_row["Proposition"],text=f"{pct:.2f}%<br>(n={n})",showarrow=False,font=dict(family="Candara, Arial",size=17,color=USJ_BLUE),align="center")
    fig.update_layout(barmode="stack",title=dict(text="Stage et emploi proposés par le Service de l’insertion professionnelle",font=dict(family="Candara, Arial",size=22,color=USJ_BLUE)),xaxis_title="Pourcentage des réponses valides",yaxis_title="",legend=dict(orientation="h",yanchor="bottom",y=1.03,xanchor="left",x=0,font=dict(family="Candara, Arial",size=13)),margin=dict(l=150,r=70,t=115,b=55),uniformtext_minsize=15,uniformtext_mode="hide",font=dict(family="Candara, Arial",color=USJ_TEXT))
    fig.update_xaxes(range=[0,100],ticksuffix="%",showgrid=False,zeroline=False); fig.update_yaxes(showgrid=False,categoryorder="array",categoryarray=["Emploi","Stage"])
    theme_layout(fig,height=450,showlegend=True)
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="graduates_q35_stage_employment_summary")


def render_graduates_q37_workshops_summary(data):
    """Positive workshop utility: Tout à fait + Plutôt oui, stacked and ranked."""
    rows=[]
    for code in list("abcdefghi"):
        prefix=f"37_{code}-"
        col=next((c for c in data.columns if _graduates_normalize(c).startswith(_graduates_normalize(prefix))),None)
        if col is None: continue
        valid=data[col].map(lambda value: np.nan if pd.isna(value) or str(value).strip().lower() in {"", "nan", "none", "nat", "<na>"} else str(value).strip()).dropna()
        if valid.empty: continue
        norm=valid.map(_graduates_normalize)
        tout_n=int(norm.eq("tout a fait").sum()); plutot_n=int(norm.eq("plutot oui").sum()); valid_n=int(len(valid)); pos_n=tout_n+plutot_n
        label=str(col).split(":",1)[-1].strip() if ":" in str(col) else re.sub(r"^\s*37_[a-i]-\s*","",str(col),flags=re.IGNORECASE).strip()
        rows.append({"Workshop":label,"Tout à fait (%)":tout_n/valid_n*100,"Plutôt oui (%)":plutot_n/valid_n*100,"Total positif (%)":pos_n/valid_n*100,"N Tout à fait":tout_n,"N Plutôt oui":plutot_n,"N positif":pos_n,"N valide":valid_n})
    summary=pd.DataFrame(rows)
    if summary.empty:return
    summary=summary.sort_values("Total positif (%)",ascending=True).reset_index(drop=True)
    st.markdown(f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:26px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);font-family:Candara,Arial,sans-serif;'><div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>VUE GÉNÉRALE</div><div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Participation aux workshops organisés par le service et niveau d’utilité</div><div style='font-size:14px;color:#667085;margin-top:8px;'>Chaque barre présente séparément « Tout à fait » et « Plutôt oui ». Le total positif est affiché à droite.</div></div>""",unsafe_allow_html=True)
    fig=go.Figure()
    fig.add_trace(go.Bar(y=summary["Workshop"],x=summary["Tout à fait (%)"],name="Tout à fait",orientation="h",marker=dict(color=USJ_BLUE),customdata=summary[["N Tout à fait","N valide"]].to_numpy(),hovertemplate="<b>%{y}</b><br>Tout à fait : %{x:.2f}%<br>n = %{customdata[0]}<br>N valide = %{customdata[1]}<extra></extra>"))
    fig.add_trace(go.Bar(y=summary["Workshop"],x=summary["Plutôt oui (%)"],name="Plutôt oui",orientation="h",marker=dict(color="#86A9D8"),customdata=summary[["N Plutôt oui","N valide"]].to_numpy(),hovertemplate="<b>%{y}</b><br>Plutôt oui : %{x:.2f}%<br>n = %{customdata[0]}<br>N valide = %{customdata[1]}<extra></extra>"))
    for _,row in summary.iterrows():
        fig.add_annotation(x=float(row["Total positif (%)"]),y=row["Workshop"],text=f"<b>{row['Total positif (%)']:.2f}%</b>  <b>(n = {int(row['N positif'])})</b>",showarrow=False,xanchor="left",xshift=8,font=dict(family="Candara, Arial",size=15,color=USJ_BLUE),align="left")
    max_pct=float(summary["Total positif (%)"].max()); x_axis_max=min(100.0,max(10.0,max_pct*1.16))
    fig.update_layout(barmode="stack",title=dict(text="Utilité positive des workshops : Tout à fait + Plutôt oui",font=dict(family="Candara, Arial",size=22,color=USJ_BLUE)),xaxis_title="Pourcentage des réponses valides",yaxis_title="",legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="right",x=1,font=dict(family="Candara, Arial",size=13)),margin=dict(l=420,r=180,t=105,b=55),font=dict(family="Candara, Arial",color=USJ_TEXT))
    fig.update_xaxes(range=[0,x_axis_max],ticksuffix="%",showgrid=False,zeroline=False); fig.update_yaxes(showgrid=False,automargin=True)
    theme_layout(fig,height=max(580,54*len(summary)+175),showlegend=True)
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="graduates_q37_workshops_summary")


def graduates_render_section_header(title, subtitle=""):
    st.markdown(f"""
    <div style='background:linear-gradient(135deg,#F7F9FC 0%,#EEF4FF 100%);border:1px solid #DDE5F0;border-left:8px solid {USJ_BLUE};border-radius:20px;padding:20px 22px;margin:30px 0 15px 0;box-shadow:0 6px 18px rgba(0,27,117,0.07);font-family:Candara,Arial,sans-serif;'>
      <div style='font-size:23px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(title)}</div>
      <div style='font-size:14px;color:#5F6B7A;margin-top:8px;'>{html_escape(subtitle)}</div>
    </div>""",unsafe_allow_html=True)


def graduates_all_questions_page(data, question_columns, section_map):
    section_header(
        "Résultats descriptifs de toutes les questions",
        "Présentation descriptive question par question, avant le traitement des questions conditionnelles."
    )
    summary_box(
        """
        Cette page présente les résultats bruts de chaque question du questionnaire avant toute agrégation en scores ou KPI.
        Les résultats sont affichés pour la promotion 2024. Les bases applicables des questions conditionnelles seront corrigées
        dans l’étape dédiée aux filtres conditionnels.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    available_sections = [section for section in GRADUATES_ONE_YEAR_SECTIONS if section_map.get(section)]
    selected_section = st.selectbox(
        "Choisir une section du questionnaire",
        available_sections,
        key="graduates_all_questions_section_selector"
    )
    cols = section_map[selected_section]
    question_count = len(cols)

    c1,c2,c3,c4=st.columns(4)
    with c1: insight_card("Section",selected_section,"Section du questionnaire",USJ_BLUE)
    with c2: insight_card("Promotion","2024","Promotion affichée",USJ_BLUE_2)
    with c3: insight_card("Questions",question_count,"Variables affichées",USJ_GOLD)
    with c4: insight_card("Base filtrée",len(data),"Répondants sélectionnés",USJ_GREEN if len(data)>0 else USJ_RED)

    summary_box(
        f"""
        La section <b>{html_escape(selected_section)}</b> contient <b>{question_count}</b> question(s) ou variable(s).
        Toutes les questions de cette section sont affichées directement ci-dessous, sans menu de sélection question par question.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    if selected_section == "Profil des répondants":
        graduates_render_profile(data)
        return

    summary_q35_rendered = False
    summary_q37_rendered = False

    if selected_section == "II- Emploi":
        current=sorted([c for c in cols if graduates_employment_block(c) in {"COMMON", "A"}], key=graduates_questionnaire_sort_key)
        first=sorted([c for c in cols if graduates_employment_block(c) == "B"], key=graduates_questionnaire_sort_key)
        for subtitle,subcols in [("A- Emploi actuel ou dernier emploi",current),("B- Premier emploi",first)]:
            if not subcols: continue
            graduates_render_section_header(subtitle,"")
            summary_18a_rendered = False
            summary_18b_rendered = False
            for col in subcols:
                if not summary_18a_rendered and graduates_is_18a_channel(col):
                    render_graduates_18a_18b_comparison_summary(data)
                    render_graduates_18a_channels_summary(data)
                    summary_18a_rendered = True
                if not summary_18b_rendered and graduates_is_18b_channel(col):
                    render_graduates_18b_channels_summary(data)
                    summary_18b_rendered = True
                render_graduates_exit_style_single_result(col,col,data,len(data))
        return

    for col in cols:
        if not summary_q35_rendered and graduates_is_q35_item(col):
            render_graduates_q35_stage_employment_summary(data)
            summary_q35_rendered = True
        if not summary_q37_rendered and graduates_is_q37_workshop(col):
            render_graduates_q37_workshops_summary(data)
            summary_q37_rendered = True
        render_graduates_exit_style_single_result(col,col,data,len(data))

def graduates_sections_page(data, section_map):
    section_header(
        "Résultats descriptifs par section",
        "Présentation des questions selon les sections officielles du questionnaire Diplômés 2024."
    )
    available=[section for section in GRADUATES_ONE_YEAR_SECTIONS if section_map.get(section)]
    selected=st.selectbox("Choisir une section du questionnaire",available,key="graduates_section_page_selector")
    cols=section_map[selected]
    summary_q35_rendered = False
    summary_q37_rendered = False
    summary_box(
        f"La section <b>{html_escape(selected)}</b> contient <b>{len(cols)}</b> variable(s) affichée(s) ci-dessous dans l’ordre du questionnaire.",
        color=USJ_BLUE,background="#F7F9FC"
    )
    if selected == "Profil des répondants":
        graduates_render_profile(data)
    elif selected=="II- Emploi":
        groups=[
            ("A- Emploi actuel ou dernier emploi",sorted([c for c in cols if graduates_employment_block(c) in {"COMMON", "A"}], key=graduates_questionnaire_sort_key)),
            ("B- Premier emploi",sorted([c for c in cols if graduates_employment_block(c) == "B"], key=graduates_questionnaire_sort_key))
        ]
        for subtitle,subcols in groups:
            if not subcols: continue
            st.markdown(f"<h3 style='color:{USJ_BLUE};font-family:Candara,Arial;margin:24px 0 10px 0;'>{subtitle}</h3>",unsafe_allow_html=True)
            summary_18a_rendered = False
            summary_18b_rendered = False
            for idx,col in enumerate(subcols,start=1):
                if not summary_18a_rendered and graduates_is_18a_channel(col):
                    render_graduates_18a_18b_comparison_summary(data)
                    render_graduates_18a_channels_summary(data)
                    summary_18a_rendered = True
                if not summary_18b_rendered and graduates_is_18b_channel(col):
                    render_graduates_18b_channels_summary(data)
                    summary_18b_rendered = True
                render_graduates_exit_style_single_result(col, col, data, len(data))
    else:
        for idx,col in enumerate(cols,start=1):
            if not summary_q35_rendered and graduates_is_q35_item(col):
                render_graduates_q35_stage_employment_summary(data)
                summary_q35_rendered = True
            if not summary_q37_rendered and graduates_is_q37_workshop(col):
                render_graduates_q37_workshops_summary(data)
                summary_q37_rendered = True
            render_graduates_exit_style_single_result(col, col, data, len(data))

def render_graduates_one_year_module():
    if "graduates_dashboard_started" not in st.session_state:
        st.session_state["graduates_dashboard_started"] = False
    if not st.session_state["graduates_dashboard_started"]:
        preview_path=find_graduates_one_year_file()
        if preview_path:
            stat=os.stat(preview_path); sheets=load_graduates_one_year_workbook(preview_path,stat.st_mtime,stat.st_size)
            preview_data=next(iter(sheets.values())) if sheets else pd.DataFrame()
        else: preview_data=pd.DataFrame()
        render_graduates_one_year_landing_page(preview_data); return

    data,selected_sheet=graduates_prepare_data()

    header_left,header_right=st.columns([4.5,1.5])
    with header_left:
        st.markdown(f"<h1 style='color:{USJ_BLUE};margin-bottom:0;font-family:Candara,Arial;'>Tableau de bord - Diplômés un an USJ 2024</h1><p style='font-size:18px;color:#555;margin-top:4px;font-family:Candara,Arial;'>Résultats descriptifs de l’enquête 12 à 15 mois après l’obtention du diplôme</p>",unsafe_allow_html=True)
        b1,b2,_=st.columns([1.05,1.1,3.2])
        with b1:
            if st.button("Revoir l’introduction",use_container_width=True,key="grad_review_intro"):
                st.session_state["graduates_dashboard_started"]=False; st.rerun()
        with b2:
            if st.button("← Portail",use_container_width=True,key="grad_back_portal"):
                st.session_state["selected_portal_app"]=None; st.session_state["graduates_dashboard_started"]=False; st.rerun()
    with header_right:
        if os.path.exists("LogoUAQ.png"): st.image("LogoUAQ.png",width=360)
        elif os.path.exists("usj_logo.png"): st.image("usj_logo.png",width=230)
    st.divider()

    a1,a2,_=st.columns([1.05,1.25,4])
    with a1:
        if st.button("↺ Réinitialiser les filtres",use_container_width=True,key="grad_reset_filters"):
            for k in ["grad_main_genre","grad_main_faculty","grad_main_level"]: st.session_state.pop(k,None)
            st.rerun()
    with a2:
        if st.button("⟳ Actualiser les données Excel",use_container_width=True,key="grad_refresh_excel"):
            st.cache_data.clear(); st.rerun()

    st.markdown(
        """
        <style>
        .graduates-population-banner {
            display:block !important;
            width:100% !important;
            box-sizing:border-box !important;
            background:#303B86 !important;
            border-radius:20px !important;
            padding:18px 20px !important;
            margin:18px 0 16px 0 !important;
            min-height:80px !important;
            box-shadow:0 10px 24px rgba(27,41,112,.14) !important;
            font-family:Candara,Arial,sans-serif !important;
            color:#FFFFFF !important;
        }
        .graduates-population-banner table,
        .graduates-population-banner tbody,
        .graduates-population-banner tr,
        .graduates-population-banner td {
            background:transparent !important;
            border:0 !important;
        }
        .graduates-pop-title { color:#FFFFFF !important;font-size:15px !important;font-weight:900 !important;line-height:1.2 !important; }
        .graduates-pop-subtitle { color:#FFFFFF !important;font-size:12px !important;font-weight:700 !important;margin-top:10px !important; }
        .graduates-pop-value { color:#FFFFFF !important;font-size:30px !important;font-weight:900 !important;line-height:1 !important;text-align:right !important; }
        </style>
        """,
        unsafe_allow_html=True
    )
    filtered=graduates_main_filters(data)
    graduates_population_banner(filtered)
    question_columns,section_map=graduates_build_section_map(filtered)

    pages=["Résultats descriptifs de toutes les questions"]
    page=st.radio("",pages,horizontal=True,key="graduates_navigation",label_visibility="collapsed")
    graduates_all_questions_page(filtered,question_columns,section_map)


if "selected_portal_app" not in st.session_state:
    st.session_state["selected_portal_app"] = None

if "dashboard_started" not in st.session_state:
    st.session_state["dashboard_started"] = False

if "selected_factbook_section" not in st.session_state:
    st.session_state["selected_factbook_section"] = None

# First screen: institutional portal. This is intentionally separate from the
# Exit Survey introduction and from the analytical dashboard pages.
if st.session_state["selected_portal_app"] is None:
    render_survey_portal()
    st.stop()

if st.session_state["selected_portal_app"] == "graduates_one_year":
    render_graduates_one_year_module()
    st.stop()

if st.session_state["selected_portal_app"] == "factbook":
    render_factbook_module()
    st.stop()

if st.session_state["selected_portal_app"] == "qs_ranking":
    if not st.session_state["dashboard_started"]:
        render_qs_ranking_landing_page()
    else:
        render_qs_ranking_module()
    st.stop()

if st.session_state["selected_portal_app"] == "course_unit_evaluation":
    if not st.session_state["dashboard_started"]:
        render_course_unit_evaluation_landing_page()
    else:
        render_course_unit_evaluation_module()
    st.stop()

if st.session_state["selected_portal_app"] == "strategic_plan_2027":
    if not st.session_state["dashboard_started"]:
        render_strategic_plan_2027_landing_page()
    else:
        render_strategic_plan_2027_module()
    st.stop()

if st.session_state["selected_portal_app"] != "exit_students":
    st.warning("Ce module n’est pas encore connecté." if LANG == "Français" else "This module is not connected yet.")
    st.stop()

if not st.session_state["dashboard_started"]:
    render_landing_page()
    st.stop()


# =====================================================
# Header
# =====================================================

header_left, header_right = st.columns([4.5, 1.5])

with header_left:
    st.markdown(
        f"""
        <h1 style="color:{USJ_BLUE}; margin-bottom:0;">
            {tr("title")}
        </h1>
        <p style="font-size:18px; color:#555; margin-top:4px;">
            {tr("subtitle")}
        </p>
        """,
        unsafe_allow_html=True
    )
    header_button_cols = st.columns([1.05, 1.1, 3.2])
    with header_button_cols[0]:
        if st.button(tr("review_intro"), use_container_width=True):
            st.session_state["dashboard_started"] = False
            st.rerun()
    with header_button_cols[1]:
        back_to_portal_label = "← Portail" if LANG == "Français" else "← Portal"
        if st.button(back_to_portal_label, use_container_width=True, key="back_to_portal_from_dashboard"):
            st.session_state["selected_portal_app"] = None
            st.session_state["dashboard_started"] = False
            st.rerun()

with header_right:
    if os.path.exists("LogoUAQ.png"):
        st.image("LogoUAQ.png", width=360)
    elif os.path.exists("usj_logo.png"):
        st.image("usj_logo.png", width=230)

st.divider()

# =====================================================
# Page state used to adapt filters
# =====================================================

PAGE_OPTIONS = [
    "Résultats descriptifs de toutes les questions",
    "Comparaison historique",
    "Statistiques inférentielles",
    "Vue générale des indicateurs",
    "Facteurs clés d’amélioration",
    "Méthodologie des composantes",
    "Rapport synthétique imprimable"
]

CURRENT_PAGE = st.session_state.get("nav_page", "Vue générale des indicateurs")
if CURRENT_PAGE not in PAGE_OPTIONS:
    CURRENT_PAGE = "Vue générale des indicateurs"
IS_HISTORICAL_PAGE = CURRENT_PAGE == "Comparaison historique"

# =====================================================
# Professional control panel and linked filters
# =====================================================

last_update_label = pd.to_datetime(excel_file_mtime, unit="s").strftime("%Y-%m-%d %H:%M:%S")
file_size_mb = excel_file_size / (1024 * 1024)

filter_action_cols = st.columns([1.15, 1.35, 6.5])

with filter_action_cols[0]:
    if st.button(tr("reset_filters"), use_container_width=True):
        available_years_reset = year_filter_options(df_coded, "Year")
        st.session_state["filter_year"] = available_years_reset[-1] if available_years_reset else ""
        st.session_state["filter_genre"] = "Tous"
        st.session_state["filter_faculte"] = "Tous"
        st.session_state["filter_campus"] = "Tous"
        st.session_state["filter_cursus"] = "Tous"
        st.session_state["filter_niveau"] = "Tous"
        st.rerun()

with filter_action_cols[1]:
    if st.button(tr("refresh_data"), use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.markdown(
    f"""
    <div style="
        margin-top:12px;
        margin-bottom:8px;
        color:{USJ_BLUE};
        font-family:Candara, Arial, sans-serif;
        font-weight:900;
        font-size:17px;
    ">
        {tr("filters_title")}
    </div>
    """,
    unsafe_allow_html=True
)

filter_cols = st.columns(5 if IS_HISTORICAL_PAGE else 6)
df_filter_base = df_coded.copy()

# Campus can have slightly different names depending on the Excel file.
CAMPUS_COLUMN = next(
    (col for col in ["Campus", "campus", "Campus_g", "Campus principal", "Campus_principal", "Site", "site"] if col in df_filter_base.columns),
    None
)

# Faculty column can differ between Excel versions. Do not hardcode only Faculté_Institut_g.
FACULTY_COLUMN = next(
    (col for col in ["Faculté_Institut_g", "Faculté_Institut", "Faculté / Institut", "Faculté", "Faculty", "Institut"] if col in df_filter_base.columns),
    None
)

available_years = year_filter_options(df_filter_base, "Year")
if not available_years:
    st.error("Aucune année valide n’est disponible dans le fichier Excel.")
    st.stop()

# The global year filter intentionally excludes "Tous".
# This prevents the overview and descriptive pages from combining several survey years.
if st.session_state.get("filter_year") not in available_years:
    st.session_state["filter_year"] = available_years[-1]

if IS_HISTORICAL_PAGE:
    year = "Tous"
    df_after_year = df_filter_base.copy()
    filter_offset = 0
else:
    with filter_cols[0]:
        year = st.selectbox(tr("year"), available_years, key="filter_year")
    df_after_year = df_filter_base[df_filter_base["Year"].astype(str) == year].copy()
    filter_offset = 1

with filter_cols[filter_offset + 0]:
    genre = st.selectbox(tr("gender"), filter_options(df_after_year, "Genre"), key="filter_genre")

df_after_genre = df_after_year.copy()
if genre != "Tous":
    df_after_genre = df_after_genre[df_after_genre["Genre"].astype(str) == genre]

with filter_cols[filter_offset + 1]:
    if FACULTY_COLUMN:
        faculte = st.selectbox(tr("faculty"), filter_options(df_after_genre, FACULTY_COLUMN), key="filter_faculte")
    else:
        faculte = "Tous"
        st.selectbox(tr("faculty"), ["Tous"], key="filter_faculte", disabled=True)

df_after_faculte = df_after_genre.copy()
if FACULTY_COLUMN and faculte != "Tous":
    df_after_faculte = df_after_faculte[df_after_faculte[FACULTY_COLUMN].astype(str) == faculte]

with filter_cols[filter_offset + 2]:
    if CAMPUS_COLUMN:
        campus = st.selectbox(tr("campus"), filter_options(df_after_faculte, CAMPUS_COLUMN), key="filter_campus")
    else:
        campus = "Tous"
        st.selectbox(tr("campus"), ["Tous"], key="filter_campus", disabled=True)

df_after_campus = df_after_faculte.copy()
if CAMPUS_COLUMN and campus != "Tous":
    df_after_campus = df_after_campus[df_after_campus[CAMPUS_COLUMN].astype(str) == campus]

with filter_cols[filter_offset + 3]:
    cursus = st.selectbox(tr("program"), filter_options(df_after_campus, "Cursus"), key="filter_cursus")

df_after_cursus = df_after_campus.copy()
if cursus != "Tous":
    df_after_cursus = df_after_cursus[df_after_cursus["Cursus"].astype(str) == cursus]

with filter_cols[filter_offset + 4]:
    niveau = st.selectbox(tr("level"), filter_options(df_after_cursus, "Niveau"), key="filter_niveau")

df_filtered = df_after_cursus.copy()
if niveau != "Tous":
    df_filtered = df_filtered[df_filtered["Niveau"].astype(str) == niveau]

active_filter_labels = []
if year != "Tous" and not IS_HISTORICAL_PAGE:
    active_filter_labels.append(f"Année : {year}")
if genre != "Tous":
    active_filter_labels.append(f"Genre : {genre}")
if faculte != "Tous":
    active_filter_labels.append(f"Faculté : {faculte}")
if CAMPUS_COLUMN and campus != "Tous":
    active_filter_labels.append(f"Campus : {campus}")
if cursus != "Tous":
    active_filter_labels.append(f"Cursus : {cursus}")
if niveau != "Tous":
    active_filter_labels.append(f"Niveau : {niveau}")
active_filter_text = " | ".join(active_filter_labels) if active_filter_labels else tr("no_specific_filter")

st.markdown(
    f"""
    <div class="respondent-card">
        <div>
            <div class="label">{tr("population")}</div>
            <div style="font-size:13px; opacity:0.90; margin-top:4px;">{active_filter_text}</div>
        </div>
        <div class="value">{len(df_filtered):,}</div>
    </div>
    """.replace(",", " "),
    unsafe_allow_html=True
)

# =====================================================
# Navigation
# =====================================================

# The navigation is displayed directly as a unified capsule without an extra title above it.
page = st.radio(
    tr("nav_title"),
    PAGE_OPTIONS,
    horizontal=True,
    label_visibility="collapsed",
    key="nav_page",
    format_func=page_label
)

year_summary_all = build_year_summary(df_coded, q43)
year_summary_filtered = build_year_summary(df_filtered, q43)
component_long_filtered = build_component_long(df_filtered)


def get_single_year_context(page_key, label="Année à afficher"):
    """For selected pages, force one year instead of combining all years when global year is Tous."""
    years_available = sorted(df_coded["Year"].dropna().astype(str).unique().tolist()) if "Year" in df_coded.columns else []
    if not years_available:
        return year, df_filtered.copy(), df_original.loc[df_filtered.index].copy()

    if year != "Tous":
        page_year = str(year)
    else:
        default_index = len(years_available) - 1
        st.info("Cette page n’agrège pas les années. Sélectionnez une année spécifique pour afficher les résultats.")
        page_year = st.selectbox(label, years_available, index=default_index, key=f"single_year_{page_key}")

    data_page = df_filtered[df_filtered["Year"].astype(str) == page_year].copy()
    original_page = df_original.loc[data_page.index].copy()
    return page_year, data_page, original_page


# =====================================================
# Page 1 - Overview
# =====================================================

def page_indicators():
    section_header(
        "Vue générale des indicateurs",
        "Synthèse dynamique des principaux indicateurs de satisfaction et de recommandation pour une année sélectionnée."
    )

    selected_year, data_ind, original_ind = get_single_year_context("indicators")

    if data_ind.empty:
        st.warning("Aucune donnée disponible pour l’année et les filtres sélectionnés.")
        return

    local_year_summary = build_year_summary(data_ind, q43)

    satisfaction_pct = pct_from_mean(data_ind["Score satisfaction globale"].mean())
    recommandation_pct = calculate_recommendation_rate(data_ind, q43)

    delta_sat = compute_previous_delta(local_year_summary, selected_year, "Satisfaction globale")
    delta_rec = compute_previous_delta(local_year_summary, selected_year, "Taux de recommandation")

    c1, c2, c3 = st.columns(3)

    with c1:
        kpi_card(
            "Satisfaction globale à l’Université",
            data_ind["Score satisfaction globale"].mean(),
            "Pourcentage de satisfaction",
            delta=delta_sat
        )

    with c2:
        percent_card(
            "Taux de recommandation de l’USJ",
            recommandation_pct,
            "Réponses Oui",
            delta=delta_rec
        )

    with c3:
        kpi_card(
            "Expérience globale USJ",
            data_ind["Score expérience globale USJ"].mean(),
            "Expérience académique et personnelle"
        )

    c4, c5, c6 = st.columns(3)

    with c4:
        kpi_card("Enseignement et apprentissage", data_ind["Score enseignement et apprentissage"].mean())

    with c5:
        kpi_card("Accompagnement et encadrement", data_ind["Score accompagnement et encadrement"].mean())

    with c6:
        kpi_card("Développement des compétences", data_ind["Score développement des compétences"].mean())

    c7, c8, c9 = st.columns(3)

    with c7:
        kpi_card("Services de l’USJ", data_ind["Score services USJ"].mean())

    with c8:
        kpi_card(
            "Vie étudiante et activités",
            data_ind["Score vie étudiante et activités"].mean(),
            "Pas au courant exclu"
        )

    with c9:
        kpi_card("Infrastructures et équipements", data_ind["Score infrastructures et équipements"].mean())

    c10, c11 = st.columns(2)

    with c10:
        kpi_card("Frais de scolarité / qualité de l’enseignement", data_ind["Score frais / qualité enseignement"].mean())

    with c11:
        kpi_card("Frais de scolarité / autres universités", data_ind["Score frais / autres universités"].mean())

    component_summary = pd.DataFrame({
        "Dimension": [
            "Enseignement et apprentissage",
            "Accompagnement et encadrement",
            "Développement des compétences",
            "Expérience globale USJ",
            "Services de l’USJ",
            "Vie étudiante et activités",
            "Infrastructures et équipements",
            "Frais / qualité de l’enseignement",
            "Frais / autres universités"
        ],
        "Pourcentage": [
            pct_from_mean(data_ind["Score enseignement et apprentissage"].mean()),
            pct_from_mean(data_ind["Score accompagnement et encadrement"].mean()),
            pct_from_mean(data_ind["Score développement des compétences"].mean()),
            pct_from_mean(data_ind["Score expérience globale USJ"].mean()),
            pct_from_mean(data_ind["Score services USJ"].mean()),
            pct_from_mean(data_ind["Score vie étudiante et activités"].mean()),
            pct_from_mean(data_ind["Score infrastructures et équipements"].mean()),
            pct_from_mean(data_ind["Score frais / qualité enseignement"].mean()),
            pct_from_mean(data_ind["Score frais / autres universités"].mean())
        ]
    }).dropna()

    if not component_summary.empty and pd.notna(satisfaction_pct):
        best_dimension = component_summary.sort_values("Pourcentage", ascending=False).iloc[0]
        weakest_dimension = component_summary.sort_values("Pourcentage", ascending=True).iloc[0]

        summary_box(
            f"""
            <span style="font-size:20px; font-weight:800; color:{USJ_BLUE};">Lecture synthétique</span><br>
            Pour les filtres sélectionnés, la satisfaction globale atteint
            <b>{safe_pct(satisfaction_pct)}</b>, tandis que le taux de recommandation de l’USJ est de
            <b>{safe_pct(recommandation_pct)}</b>. La dimension la mieux évaluée est
            <b>{best_dimension["Dimension"]}</b> avec <b>{best_dimension["Pourcentage"]:.1f}%</b>.
            La dimension la plus faible est <b>{weakest_dimension["Dimension"]}</b> avec
            <b>{weakest_dimension["Pourcentage"]:.1f}%</b>. Cette lecture permet d’identifier rapidement
            les forces institutionnelles et les dimensions à prioriser.
            """,
            color=USJ_BLUE,
            background="#F7F9FC"
        )

    if False and year == "Tous" and len(local_year_summary) > 1:
        section_header("Évolution synthétique", "Tendance globale des indicateurs principaux sur les années disponibles.")

        trend = local_year_summary[["Année", "Satisfaction globale", "Taux de recommandation"]].melt(
            id_vars="Année",
            var_name="Indicateur",
            value_name="Pourcentage"
        )

        fig = px.line(
            trend,
            x="Année",
            y="Pourcentage",
            color="Indicateur",
            markers=True,
            text="Pourcentage",
            color_discrete_sequence=[USJ_BLUE, "#7BC4FF"]
        )

        fig.update_traces(texttemplate="%{text:.2f}%", textposition="top center", mode="lines+markers+text")
        fig.update_layout(
            title="Évolution de la satisfaction globale et de la recommandation",
            yaxis_title="Pourcentage",
            xaxis_title="Année"
        )
        theme_layout(fig, height=430)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# =====================================================
# Page 2 - Historical comparison
# =====================================================

def page_historical_comparison():
    section_header(
        "Comparaison historique",
        "Comparaison des questions de la section sélectionnée sur toutes les années disponibles."
    )

    summary_box(
        """
        Cette page compare automatiquement toutes les années disponibles. Le filtre Année n’est pas utilisé dans cette page afin de garder une vraie lecture historique. Les autres filtres actifs restent appliqués.
        """,
        color=USJ_BLUE,
        background="#F7F8FC"
    )

    data_hist = df_coded.copy()

    if genre != "Tous" and "Genre" in data_hist.columns:
        data_hist = data_hist[data_hist["Genre"].astype(str) == str(genre)]
    if FACULTY_COLUMN and faculte != "Tous" and FACULTY_COLUMN in data_hist.columns:
        data_hist = data_hist[data_hist[FACULTY_COLUMN].astype(str) == str(faculte)]
    if CAMPUS_COLUMN and campus != "Tous" and CAMPUS_COLUMN in data_hist.columns:
        data_hist = data_hist[data_hist[CAMPUS_COLUMN].astype(str) == str(campus)]
    if cursus != "Tous" and "Cursus" in data_hist.columns:
        data_hist = data_hist[data_hist["Cursus"].astype(str) == str(cursus)]
    if niveau != "Tous" and "Niveau" in data_hist.columns:
        data_hist = data_hist[data_hist["Niveau"].astype(str) == str(niveau)]

    if data_hist.empty:
        st.warning("Aucune donnée disponible pour les filtres sélectionnés.")
        return

    years_hist = sorted(data_hist["Year"].dropna().astype(str).unique().tolist()) if "Year" in data_hist.columns else []
    if len(years_hist) < 2:
        st.warning("La comparaison historique nécessite au moins deux années disponibles après application des filtres.")
        return

    def compact_card(title, value, subtitle, color=USJ_BLUE):
        st.markdown(
            f"""
            <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-radius:14px;padding:12px 14px;min-height:92px;box-shadow:0 3px 10px rgba(0,0,0,0.04);font-family:Candara, Arial, sans-serif;'>
                <div style='font-size:13px;font-weight:900;color:{USJ_TEXT};'>{html_escape(title)}</div>
                <div style='font-size:26px;font-weight:900;color:{color};margin-top:6px;line-height:1;'>{html_escape(value)}</div>
                <div style='font-size:12px;color:#667085;margin-top:8px;'>{html_escape(subtitle)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    available_sections = list(ALL_SURVEY_SECTION_NUMBERS.keys())
    selected_section_comp = st.selectbox(
        "Choisir une section du questionnaire",
        available_sections,
        key="historical_section_selector_clean"
    )

    question_map = get_columns_for_all_questions_section(df_original, selected_section_comp)
    if not question_map:
        st.warning("Aucune colonne trouvée dans le fichier Excel pour cette section.")
        return

    base_by_year = data_hist.groupby("Year").size().reindex(years_hist).fillna(0).astype(int)
    k1, k2, k3 = st.columns([1, 1, 1.8])
    with k1:
        compact_card("Années comparées", str(len(years_hist)), " | ".join(years_hist), USJ_BLUE)
    with k2:
        compact_card("Base totale", f"{len(data_hist):,}".replace(",", " "), "Toutes années", USJ_BLUE_2)
    with k3:
        base_txt = " | ".join([f"{y}: {int(base_by_year.loc[y]):,}".replace(',', ' ') for y in years_hist])
        compact_card("Bases annuelles", base_txt, "Répondants par année", USJ_GOLD)

    summary_box(
        f"""
        La section <b>{html_escape(selected_section_comp)}</b> contient <b>{len(question_map)}</b> question(s). Toutes les questions de cette section sont affichées ci-dessous, sans menu de sélection question par question.
        """,
        color=USJ_BLUE,
        background="#F7F8FC"
    )

    def build_historical_distribution_for_question(question_col):
        rows = []
        meta_rows = []
        for year_value in years_hist:
            year_data = data_hist[data_hist["Year"].astype(str) == str(year_value)].copy()
            if year_data.empty:
                continue
            responses, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(
                df_original,
                year_data,
                question_col
            )
            valid = responses.dropna()
            eligible_n = int(len(eligible_index))
            valid_n = int(valid.shape[0])
            missing_n = int(responses.isna().sum()) if eligible_n > 0 else 0
            missing_pct = missing_n / eligible_n * 100 if eligible_n > 0 else np.nan
            meta_rows.append({
                "Année": str(year_value),
                "Base applicable": eligible_n,
                "N valide": valid_n,
                "Données manquantes (%)": missing_pct,
                "Non applicable": int(non_applicable_n),
                "Question filtre": clean_other_question_label(parent_col) if parent_col else "Aucune condition",
            })
            if valid_n > 0:
                counts = valid.value_counts(dropna=True).reset_index()
                counts.columns = ["Réponse", "N"]
                counts["Pourcentage"] = counts["N"] / counts["N"].sum() * 100
                for _, row in counts.iterrows():
                    rows.append({
                        "Année": str(year_value),
                        "Réponse": row["Réponse"],
                        "N": int(row["N"]),
                        "Pourcentage": float(row["Pourcentage"]),
                    })
        return pd.DataFrame(rows), pd.DataFrame(meta_rows)

    def render_comparison_pivot(dist_hist, years_hist, response_label="Réponse", max_rows=None):
        """USJ-styled comparison table: modalities in rows and years in columns."""
        if dist_hist.empty:
            return

        pivot_pct = dist_hist.pivot_table(index="Réponse", columns="Année", values="Pourcentage", aggfunc="sum").fillna(0)
        pivot_n = dist_hist.pivot_table(index="Réponse", columns="Année", values="N", aggfunc="sum").fillna(0)
        order = pivot_pct.mean(axis=1).sort_values(ascending=False).index
        pivot_pct = pivot_pct.loc[order]
        pivot_n = pivot_n.loc[order]

        if max_rows is not None:
            pivot_pct = pivot_pct.head(max_rows)
            pivot_n = pivot_n.loc[pivot_pct.index]

        year_colors = [USJ_BLUE, USJ_RED, USJ_GOLD, USJ_BLUE_2]

        header_cells = [f"<th class='first-col'>{html_escape(response_label)}</th>"]
        for i, y in enumerate(years_hist):
            header_cells.append(
                f"<th><span class='year-dot' style='background:{year_colors[i % len(year_colors)]};'></span>{html_escape(y)}</th>"
            )

        body_rows = []
        for resp in pivot_pct.index:
            cells = [f"<td class='modalite-cell'>{html_escape(resp)}</td>"]
            for i, y in enumerate(years_hist):
                pct_val = float(pivot_pct.loc[resp, y]) if y in pivot_pct.columns else 0.0
                n_val = int(pivot_n.loc[resp, y]) if y in pivot_n.columns else 0
                color = year_colors[i % len(year_colors)]
                bar_width = min(100, max(0, pct_val))
                cells.append(
                    f"""
                    <td>
                        <div class='cell-wrap'>
                            <div class='mini-bar'>
                                <div class='mini-fill' style='width:{bar_width:.1f}%; background:{color};'></div>
                            </div>
                            <div class='cell-value'>{pct_val:.2f}% <span>({n_val})</span></div>
                        </div>
                    </td>
                    """
                )
            body_rows.append("<tr>" + "".join(cells) + "</tr>")

        height = 72 + min(360, 38 * max(1, len(pivot_pct)))
        table_html = f"""
        <html>
        <head>
        <style>
            body {{
                margin:0;
                font-family:Candara, Arial, sans-serif;
                color:{USJ_TEXT};
                background:white;
            }}
            .table-card {{
                border:1px solid #DDE5F0;
                border-radius:18px;
                overflow:hidden;
                box-shadow:0 8px 22px rgba(0,27,117,0.08);
                background:white;
            }}
            .scroll-area {{
                max-height:{min(360, 38 * max(1, len(pivot_pct)) + 44)}px;
                overflow:auto;
            }}
            table {{
                width:100%;
                border-collapse:collapse;
                font-size:14px;
            }}
            thead th {{
                position:sticky;
                top:0;
                z-index:2;
                background:{USJ_BLUE};
                color:white;
                padding:9px 12px;
                text-align:left;
                font-weight:900;
                border-right:1px solid rgba(255,255,255,0.20);
                white-space:nowrap;
            }}
            th.first-col {{ min-width:280px; }}
            tbody td {{
                padding:7px 12px;
                border-bottom:1px solid #E6ECF3;
                border-right:1px solid #EEF2F8;
                vertical-align:middle;
                background:#FFFFFF;
            }}
            tbody tr:nth-child(even) td {{ background:#FBFCFE; }}
            tbody tr:hover td {{ background:#F3F6FF; }}
            .modalite-cell {{
                font-weight:900;
                color:{USJ_BLUE};
                line-height:1.25;
            }}
            .year-dot {{
                display:inline-block;
                width:10px;
                height:10px;
                border-radius:50%;
                margin-right:8px;
                vertical-align:middle;
            }}
            .cell-wrap {{
                display:flex;
                align-items:center;
                gap:12px;
                min-width:170px;
            }}
            .mini-bar {{
                height:8px;
                width:90px;
                background:#EEF2F8;
                border-radius:999px;
                overflow:hidden;
                box-shadow:inset 0 1px 2px rgba(0,0,0,0.08);
            }}
            .mini-fill {{
                height:8px;
                border-radius:999px;
            }}
            .cell-value {{
                font-weight:900;
                color:{USJ_TEXT};
                white-space:nowrap;
            }}
            .cell-value span {{
                font-weight:600;
                color:#667085;
            }}
        </style>
        </head>
        <body>
            <div class='table-card'>
                <div class='scroll-area'>
                    <table>
                        <thead><tr>{''.join(header_cells)}</tr></thead>
                        <tbody>{''.join(body_rows)}</tbody>
                    </table>
                </div>
            </div>
        </body>
        </html>
        """
        st_components.html(table_html, height=height, scrolling=False)

    def render_clear_comparison_chart(dist_hist, years_hist, title="Comparaison des modalités par année", top_n=12):
        """Clear grouped horizontal chart using the USJ logo palette."""
        if dist_hist.empty:
            return
        order = (
            dist_hist.groupby("Réponse", as_index=False)["Pourcentage"].mean()
            .sort_values("Pourcentage", ascending=False)
            .head(top_n)["Réponse"].tolist()
        )
        chart_df = dist_hist[dist_hist["Réponse"].isin(order)].copy()
        chart_df["Réponse"] = pd.Categorical(chart_df["Réponse"], categories=list(reversed(order)), ordered=True)
        fig = px.bar(
            chart_df,
            x="Pourcentage",
            y="Réponse",
            color="Année",
            text="Pourcentage",
            barmode="group",
            orientation="h",
            color_discrete_sequence=[USJ_BLUE, USJ_RED, USJ_GOLD, USJ_BLUE_2],
            hover_data={"N": True, "Pourcentage": ":.2f"},
            title=title
        )
        fig.update_traces(
            texttemplate="%{text:.2f}%",
            textposition="outside",
            marker_line_color="white",
            marker_line_width=1.1,
            cliponaxis=False
        )
        fig.update_layout(
            xaxis_title="Pourcentage des réponses valides",
            yaxis_title="",
            legend_title="Année",
            legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="left", x=0, font=dict(size=12)),
            margin=dict(l=40, r=110, t=95, b=45),
        )
        fig.update_xaxes(range=[0, min(105, max(10, chart_df["Pourcentage"].max() + 8))])
        theme_layout(fig, height=max(380, 36 * len(order)), showlegend=True)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "displaylogo": False})

    def render_historical_positive_kpis(dist_hist, years_hist):
        """Add yearly positive-answer KPIs for recognized scale questions while keeping original modalities."""
        if dist_hist is None or dist_hist.empty:
            return

        positive_rows = []
        for year_value in years_hist:
            year_dist = dist_hist[dist_hist["Année"].astype(str) == str(year_value)][["Réponse", "N", "Pourcentage"]].copy()
            if year_dist.empty:
                continue
            positive_summary = get_positive_scale_summary(year_dist)
            if positive_summary:
                positive_rows.append({
                    "Année": str(year_value),
                    "Label": positive_summary.get("label", "Réponses positives"),
                    "Subtitle": positive_summary.get("subtitle", "Total des réponses positives"),
                    "N positif": int(positive_summary.get("N positif", 0)),
                    "N total": int(positive_summary.get("N total", 0)),
                    "Pourcentage positif": float(positive_summary.get("Pourcentage positif", np.nan)),
                })

        if not positive_rows:
            return

        positive_df = pd.DataFrame(positive_rows)
        kpi_label = positive_df["Label"].iloc[0]
        kpi_subtitle = positive_df["Subtitle"].iloc[0]

        st.markdown(
            f"""
            <div style='margin:8px 0 8px 0;font-family:Candara, Arial, sans-serif;'>
                <div style='font-size:18px;font-weight:900;color:{USJ_BLUE};'>{html_escape(kpi_label)} par année</div>
                <div style='font-size:13px;color:#667085;margin-top:2px;'>{html_escape(kpi_subtitle)}. Les modalités originales restent affichées dans le graphique et le tableau ci-dessous.</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        card_cols = st.columns(len(positive_df))
        for col, (_, row) in zip(card_cols, positive_df.iterrows()):
            pct = row["Pourcentage positif"]
            color = kpi_color_percentage(pct)
            with col:
                st.markdown(
                    f"""
                    <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {color};border-radius:16px;padding:13px 15px;min-height:104px;box-shadow:0 5px 14px rgba(0,27,117,0.06);font-family:Candara, Arial, sans-serif;'>
                        <div style='font-size:13px;font-weight:900;color:{USJ_TEXT};'>{html_escape(row['Année'])}</div>
                        <div style='font-size:31px;font-weight:900;color:{color};line-height:1;margin-top:7px;'>{safe_pct(pct)}</div>
                        <div style='font-size:13px;font-weight:800;color:{USJ_BLUE};margin-top:7px;'>{int(row['N positif']):,} / {int(row['N total']):,}</div>
                    </div>
                    """.replace(",", " "),
                    unsafe_allow_html=True
                )


    def render_age_comparison(question_col):
        age_rows = []
        band_rows = []
        labels = ["Moins de 20 ans", "20-21 ans", "22-23 ans", "24-25 ans", "26-29 ans", "30-34 ans", "35 ans et plus"]
        bins = [0, 20, 22, 24, 26, 30, 35, 150]
        for year_value in years_hist:
            year_data = data_hist[data_hist["Year"].astype(str) == str(year_value)].copy()
            responses, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(df_original, year_data, question_col)
            age_numeric = pd.to_numeric(responses, errors="coerce").dropna()
            if age_numeric.empty:
                continue
            age_rows.append({
                "Année": str(year_value),
                "Moyenne": float(age_numeric.mean()),
                "Médiane": float(age_numeric.median()),
                "N valide": int(age_numeric.shape[0]),
            })
            grouped = pd.cut(age_numeric, bins=bins, labels=labels, right=False)
            counts = grouped.value_counts().reindex(labels).fillna(0).astype(int)
            total = int(counts.sum())
            for band, n in counts.items():
                band_rows.append({
                    "Année": str(year_value),
                    "Tranche d’âge": str(band),
                    "N": int(n),
                    "Pourcentage": (int(n) / total * 100) if total > 0 else np.nan,
                })
        age_df = pd.DataFrame(age_rows)
        band_df = pd.DataFrame(band_rows)
        if age_df.empty:
            st.warning("Aucune donnée numérique valide disponible pour l’âge.")
            return

        c1, c2, c3 = st.columns(3)
        with c1:
            compact_card("Âge moyen", f"{age_df.iloc[-1]['Moyenne']:.1f}", f"Dernière année : {age_df.iloc[-1]['Année']}", USJ_BLUE)
        with c2:
            compact_card("Âge médian", f"{age_df.iloc[-1]['Médiane']:.1f}", "Dernière année", USJ_BLUE_2)
        with c3:
            delta = age_df.sort_values("Année").iloc[-1]["Moyenne"] - age_df.sort_values("Année").iloc[0]["Moyenne"] if len(age_df) >= 2 else np.nan
            compact_card("Évolution moyenne", f"{delta:+.1f} an" if pd.notna(delta) else "NA", f"{years_hist[0]} à {years_hist[-1]}", USJ_RED if pd.notna(delta) and delta < 0 else USJ_GOLD)

        fig_mean = go.Figure()
        fig_mean.add_trace(go.Scatter(
            x=age_df["Année"], y=age_df["Moyenne"], mode="lines+markers+text",
            name="Moyenne", text=age_df["Moyenne"].map(lambda x: f"{x:.1f}"), textposition="top center",
            line=dict(color=USJ_BLUE, width=4), marker=dict(size=11, color=USJ_BLUE, line=dict(color="white", width=2)),
            hovertemplate="Année=%{x}<br>Âge moyen=%{y:.2f}<extra></extra>"
        ))
        fig_mean.add_trace(go.Scatter(
            x=age_df["Année"], y=age_df["Médiane"], mode="lines+markers+text",
            name="Médiane", text=age_df["Médiane"].map(lambda x: f"{x:.1f}"), textposition="bottom center",
            line=dict(color=USJ_RED, width=3, dash="dot"), marker=dict(size=10, color=USJ_RED, line=dict(color="white", width=2)),
            hovertemplate="Année=%{x}<br>Âge médian=%{y:.2f}<extra></extra>"
        ))
        fig_mean.update_layout(title="Évolution de l’âge moyen et médian", xaxis_title="Année", yaxis_title="Âge")
        theme_layout(fig_mean, height=360, showlegend=True)
        st.plotly_chart(fig_mean, use_container_width=True, config={"displayModeBar": False})

        if not band_df.empty:
            fig_band = px.bar(
                band_df,
                x="Tranche d’âge",
                y="Pourcentage",
                color="Année",
                text="Pourcentage",
                barmode="group",
                color_discrete_sequence=[USJ_BLUE, USJ_RED, USJ_GOLD, USJ_BLUE_2],
                hover_data={"N": True, "Pourcentage": ":.2f"},
                title="Comparaison par tranches d’âge"
            )
            fig_band.update_traces(texttemplate="%{text:.2f}%", textposition="outside", marker_line_color="white", marker_line_width=1.2)
            fig_band.update_layout(xaxis_title="Tranche d’âge", yaxis_title="Pourcentage des âges valides", legend_title="Année")
            fig_band.update_xaxes(tickangle=-20)
            theme_layout(fig_band, height=420, showlegend=True)
            st.plotly_chart(fig_band, use_container_width=True, config={"displayModeBar": False})

        display_age = age_df.copy()
        display_age["Moyenne"] = display_age["Moyenne"].map(lambda x: f"{x:.2f}")
        display_age["Médiane"] = display_age["Médiane"].map(lambda x: f"{x:.2f}")
        st.dataframe(display_age, use_container_width=True, hide_index=True)

    current_main_group = None
    for idx, (question_label, question_col) in enumerate(question_map.items(), start=1):
        group_info = get_main_question_group_header(question_col)
        group_code = group_info["code"] if group_info else None
        if group_code and group_code != current_main_group:
            render_main_question_group_header(group_info)
            current_main_group = group_code
        elif not group_code:
            current_main_group = None

        st.markdown(
            f"""
            <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:16px;padding:10px 14px;margin:6px 0 2px 0;box-shadow:0 3px 10px rgba(0,0,0,0.04);font-family:Candara, Arial, sans-serif;'>
                <div style='font-size:12px;font-weight:900;color:#667085;margin-bottom:4px;'>Question / variable</div>
                <div style='font-size:19px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(question_label)}</div>
                <div style='font-size:12px;color:#667085;margin-top:6px;'>Variable Excel : {html_escape(question_col)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if normalize_question_key(question_col) in {"age", "âge"} or normalize_question_key(question_label) in {"age", "âge"}:
            render_age_comparison(question_col)
            continue

        dist_hist, metadata = build_historical_distribution_for_question(question_col)
        if metadata.empty:
            st.warning("Aucune information disponible pour cette question.")
            continue

        parent_label = metadata["Question filtre"].iloc[0] if "Question filtre" in metadata.columns else "Aucune condition"
        if parent_label != "Aucune condition":
            st.markdown(
                f"<div style='font-size:12px;color:#667085;margin-top:-2px;margin-bottom:6px;'>Question conditionnelle liée à : <b>{html_escape(parent_label)}</b></div>",
                unsafe_allow_html=True
            )

        total_valid = int(metadata["N valide"].sum())
        total_base = int(metadata["Base applicable"].sum())
        avg_missing = metadata["Données manquantes (%)"].replace([np.inf, -np.inf], np.nan).mean()
        modalities_n = int(dist_hist["Réponse"].dropna().nunique()) if not dist_hist.empty else 0

        c1, c2, c3 = st.columns(3)
        with c1:
            compact_card("Base applicable", f"{total_base:,}".replace(",", " "), "Somme annuelle", USJ_BLUE_2)
        with c2:
            compact_card("N valide", f"{total_valid:,}".replace(",", " "), "Réponses valides", USJ_BLUE)
        with c3:
            compact_card("Données manquantes moy.", safe_pct(avg_missing), "Moyenne annuelle", USJ_RED if pd.notna(avg_missing) and avg_missing > 10 else USJ_GOLD)

        if dist_hist.empty or total_valid == 0:
            st.warning("Aucune réponse valide disponible pour cette question sur les années comparées.")
            continue

        with st.expander("Voir les bases de calcul par année", expanded=False):
            meta_display = metadata.copy()
            meta_display["Données manquantes (%)"] = meta_display["Données manquantes (%)"].map(lambda x: "" if pd.isna(x) else f"{x:.1f}%")
            st.dataframe(meta_display[["Année", "Base applicable", "N valide", "Données manquantes (%)", "Non applicable"]], use_container_width=True, hide_index=True)

        if modalities_n > 30:
            st.markdown(f"<h3 style='color:{USJ_BLUE}; margin-top:4px;margin-bottom:2px;'>Tableau comparatif des modalités les plus fréquentes</h3>", unsafe_allow_html=True)
            render_comparison_pivot(dist_hist, years_hist, response_label="Modalité", max_rows=60)
            continue

        render_historical_positive_kpis(dist_hist, years_hist)

        st.markdown(f"<h3 style='color:{USJ_BLUE}; margin-top:4px;margin-bottom:2px;'>Distribution comparative</h3>", unsafe_allow_html=True)
        render_clear_comparison_chart(
            dist_hist,
            years_hist,
            title="Comparaison des réponses par année",
            top_n=12
        )
        st.markdown(f"<h3 style='color:{USJ_BLUE}; margin-top:4px;margin-bottom:2px;'>Tableau comparatif par année</h3>", unsafe_allow_html=True)
        render_comparison_pivot(dist_hist, years_hist, response_label="Réponse")


# =====================================================
# Page 3 - Variable importance
# =====================================================

def page_importance():
    section_header(
        "Facteurs clés d’amélioration",
        "Modèles explicatifs pour identifier les dimensions qui influencent le plus la satisfaction globale et la recommandation."
    )

    summary_box(
        """
        Cette section étudie l’impact des principales dimensions de l’expérience étudiante sur deux variables dépendantes :
        <b>la satisfaction globale à l’Université</b> et <b>la recommandation de l’USJ</b>.
        L’objectif est d’identifier les leviers les plus utiles pour guider les décisions d’amélioration.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    feature_columns = [
        "Score enseignement et apprentissage",
        "Score accompagnement et encadrement",
        "Score développement des compétences",
        "Score services USJ",
        "Score vie étudiante et activités",
        "Score infrastructures et équipements",
        "Score frais / qualité enseignement",
        "Score frais / autres universités"
    ]

    feature_columns = [col for col in feature_columns if col in df_filtered.columns]
    display_names = {col: clean_component_name(col) for col in feature_columns}

    st.markdown(f"<h3 style='color:{USJ_BLUE};'>1. Impact sur la satisfaction globale</h3>", unsafe_allow_html=True)

    model_sat = df_filtered[feature_columns + ["Score satisfaction globale"]].dropna()

    if len(model_sat) < 30:
        st.warning("Pas assez de données valides pour analyser la satisfaction globale.")
    else:
        importances = train_satisfaction_importance(model_sat, feature_columns)

        importance_sat = pd.DataFrame({
            "Dimension": [display_names[col] for col in feature_columns],
            "Importance": importances
        })

        importance_sat["Importance (%)"] = (
            importance_sat["Importance"] / importance_sat["Importance"].sum() * 100
        ).round(1)

        importance_sat = importance_sat.sort_values("Importance (%)", ascending=False)
        top_sat = importance_sat.iloc[0]
        second_sat = importance_sat.iloc[1] if len(importance_sat) > 1 else top_sat

        c1, c2, c3 = st.columns(3)

        with c1:
            importance_card("Principal levier", top_sat["Importance (%)"], top_sat["Dimension"])

        with c2:
            importance_card("Base d’analyse", len(model_sat) / len(df_filtered) * 100, f"{len(model_sat)} répondants valides")

        with c3:
            importance_card("Dimensions analysées", len(feature_columns) / 8 * 100, f"{len(feature_columns)} dimensions")

        fig_sat = px.bar(
            importance_sat,
            x="Importance (%)",
            y="Dimension",
            orientation="h",
            text="Importance (%)",
            color="Importance (%)",
            color_continuous_scale=PLOTLY_CONT,
            title="Importance relative des dimensions dans la satisfaction globale"
        )

        fig_sat.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_sat.update_layout(xaxis_title="Importance relative (%)", yaxis_title="")
        theme_layout(fig_sat, height=500, showlegend=False)
        st.plotly_chart(fig_sat, use_container_width=True, config={"displayModeBar": False})

        summary_box(
            f"""
            <span style="font-size:20px; font-weight:800; color:{USJ_ORANGE};">Interprétation décisionnelle</span><br>
            La dimension <b>{top_sat["Dimension"]}</b> est le facteur le plus déterminant
            pour expliquer la satisfaction globale, avec une importance relative de
            <b>{top_sat["Importance (%)"]:.1f}%</b>. La deuxième dimension la plus importante est
            <b>{second_sat["Dimension"]}</b>. Ces résultats indiquent que les efforts d’amélioration
            devraient prioritairement cibler ces dimensions.
            """,
            color=USJ_ORANGE,
            background="#FFF8F0"
        )

    st.divider()

    st.markdown(f"<h3 style='color:{USJ_BLUE};'>2. Impact sur la recommandation de l’USJ</h3>", unsafe_allow_html=True)

    model_rec = df_filtered[feature_columns + [q43]].copy()
    model_rec[q43] = model_rec[q43].astype(str).str.strip()
    model_rec = model_rec[model_rec[q43].isin(["Oui", "Non"])]
    model_rec["Recommandation"] = model_rec[q43].map({"Oui": 1, "Non": 0})
    model_rec = model_rec[feature_columns + ["Recommandation"]].dropna()

    if len(model_rec) < 30 or model_rec["Recommandation"].nunique() < 2:
        st.warning("Pas assez de données valides pour analyser la recommandation.")
    else:
        importances = train_recommendation_importance(model_rec, feature_columns)

        importance_rec = pd.DataFrame({
            "Dimension": [display_names[col] for col in feature_columns],
            "Importance": importances
        })

        importance_rec["Importance (%)"] = (
            importance_rec["Importance"] / importance_rec["Importance"].sum() * 100
        ).round(1)

        importance_rec = importance_rec.sort_values("Importance (%)", ascending=False)
        top_rec = importance_rec.iloc[0]
        second_rec = importance_rec.iloc[1] if len(importance_rec) > 1 else top_rec

        c1, c2, c3 = st.columns(3)

        with c1:
            importance_card("Principal levier", top_rec["Importance (%)"], top_rec["Dimension"])

        with c2:
            importance_card("Taux de recommandation", calculate_recommendation_rate(df_filtered, q43), "Réponses Oui")

        with c3:
            importance_card("Base d’analyse", len(model_rec) / len(df_filtered) * 100, f"{len(model_rec)} répondants valides")

        fig_rec = px.bar(
            importance_rec,
            x="Importance (%)",
            y="Dimension",
            orientation="h",
            text="Importance (%)",
            color="Importance (%)",
            color_continuous_scale=PLOTLY_CONT,
            title="Importance relative des dimensions dans la recommandation de l’USJ"
        )

        fig_rec.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_rec.update_layout(xaxis_title="Importance relative (%)", yaxis_title="")
        theme_layout(fig_rec, height=500, showlegend=False)
        st.plotly_chart(fig_rec, use_container_width=True, config={"displayModeBar": False})

        summary_box(
            f"""
            <span style="font-size:20px; font-weight:800; color:{USJ_GREEN};">Interprétation décisionnelle</span><br>
            La dimension <b>{top_rec["Dimension"]}</b> est le facteur le plus déterminant
            pour expliquer la recommandation de l’USJ, avec une importance relative de
            <b>{top_rec["Importance (%)"]:.1f}%</b>. La deuxième dimension la plus importante est
            <b>{second_rec["Dimension"]}</b>. Cette lecture permet d’identifier les leviers qui
            peuvent renforcer l’image positive de l’Université.
            """,
            color=USJ_GREEN,
            background="#F3FAF5"
        )


# =====================================================
# Page 4 - Descriptive results by section
# =====================================================

def page_descriptive_sections():
    section_header(
        "Résultats descriptifs par section",
        "Analyse détaillée des questions par section, avec évolution, distributions et corrélations internes."
    )

    available_sections = [sec for sec, items in components.items() if len(items) > 0]

    if not available_sections:
        st.warning("Aucune section disponible.")
        return

    selected_section = st.selectbox("Choisir une section", available_sections)
    items = components[selected_section]

    if len(items) == 0:
        st.warning("Aucune question disponible pour cette section.")
        return

    section_score = None
    for col in SCORE_COLUMNS:
        if SCORE_LABELS.get(col, "") == selected_section or selected_section.lower() in SCORE_LABELS.get(col, "").lower():
            section_score = col
            break

    question_summary = section_question_summary(df_filtered, items)

    if question_summary.empty:
        st.warning("Aucun résultat disponible pour cette section.")
        return

    top_q = question_summary.iloc[0]
    weak_q = question_summary.iloc[-1]

    c1, c2, c3 = st.columns(3)

    with c1:
        insight_card("Nombre de questions", len(items), selected_section, USJ_BLUE)

    with c2:
        insight_card("Question la mieux évaluée", safe_pct(top_q["Résultat (%)"]), plain_question_label(top_q["Question"]), USJ_GREEN)

    with c3:
        insight_card("Question la plus faible", safe_pct(weak_q["Résultat (%)"]), plain_question_label(weak_q["Question"]), USJ_RED if weak_q["Résultat (%)"] < 50 else USJ_ORANGE)

    summary_box(
        f"""
        <span style="font-size:20px; font-weight:800; color:{USJ_BLUE};">Lecture de la section</span><br>
        Dans la section <b>{selected_section}</b>, la question la mieux évaluée est
        <b>{score_question_label(top_q["Question"])}</b> avec <b>{top_q["Résultat (%)"]:.1f}%</b>.
        La question la moins bien évaluée est <b>{score_question_label(weak_q["Question"])}</b>
        avec <b>{weak_q["Résultat (%)"]:.1f}%</b>. Cette lecture permet d’identifier les points forts
        et les aspects à prioriser au sein de la même section.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    # Ranking bar chart
    fig_rank = px.bar(
        question_summary.sort_values("Résultat (%)"),
        x="Résultat (%)",
        y="Libellé affiché",
        orientation="h",
        text="Résultat (%)",
        color="Résultat (%)",
        color_continuous_scale=PLOTLY_CONT,
        hover_data={"Question": True, "Moyenne /4": ":.2f", "N valide": True, "Taux de données manquantes (%)": ":.1f"}
    )
    fig_rank.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    fig_rank.update_layout(
        title=f"Classement des questions - {selected_section}",
        xaxis_title="Résultat (%)",
        yaxis_title="Question"
    )
    theme_layout(fig_rank, height=max(440, 45 * len(question_summary)), showlegend=False)
    st.plotly_chart(fig_rank, use_container_width=True, config={"displayModeBar": False})

    # Table
    display_q = question_summary.copy()
    display_q["Résultat (%)"] = display_q["Résultat (%)"].map(lambda x: f"{x:.1f}%" if pd.notna(x) else "")
    display_q["Moyenne /4"] = display_q["Moyenne /4"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "")
    display_q["Taux de données manquantes (%)"] = display_q["Taux de données manquantes (%)"].map(lambda x: f"{x:.1f}%" if pd.notna(x) else "")
    st.dataframe(
        display_q[["Libellé question", "Résultat (%)", "Moyenne /4", "N valide", "Taux de données manquantes (%)"]].rename(columns={"Libellé question": "Question"}),
        use_container_width=True,
        hide_index=True
    )

    # Evolution by year
    trend_q = section_trend(df_filtered, items)
    if not trend_q.empty and trend_q["Année"].nunique() > 1:
        all_questions = list(dict.fromkeys(trend_q["Question complète"].tolist()))
        default_questions = all_questions[: min(4, len(all_questions))]
        selected_questions = st.multiselect(
            "Questions à afficher dans le graphique d’évolution",
            options=all_questions,
            default=default_questions,
            help="Sélectionnez quelques questions pour garder un graphique lisible et interactif."
        )

        trend_selected = trend_q[trend_q["Question complète"].isin(selected_questions)].copy()
        if trend_selected.empty:
            st.info("Sélectionnez au moins une question pour afficher l’évolution.")
        else:
            trend_selected["Libellé valeur"] = trend_selected["Résultat (%)"].apply(lambda x: "" if pd.isna(x) else f"{x:.2f}%")
            fig_q_trend = px.line(
                trend_selected,
                x="Année",
                y="Résultat (%)",
                color="Question complète",
                markers=True,
                text="Libellé valeur",
                color_discrete_sequence=PLOTLY_SEQ,
                hover_data={"Question": False, "Question complète": True, "Résultat (%)": ":.2f"}
            )
            fig_q_trend.update_traces(
                textposition="top center",
                mode="lines+markers+text",
                line=dict(width=3),
                marker=dict(size=9, line=dict(width=1, color="white")),
                hovertemplate="<b>%{fullData.name}</b><br>Année: %{x}<br>Résultat: %{y:.2f}%<extra></extra>"
            )
            y_min = max(0, float(trend_selected["Résultat (%)"].min()) - 5)
            y_max = min(100, float(trend_selected["Résultat (%)"].max()) + 5)
            fig_q_trend.update_layout(
                title=f"Évolution des questions - {selected_section}",
                xaxis_title="Année",
                yaxis_title="Résultat (%)",
                legend_title="Question",
                hovermode="x unified"
            )
            fig_q_trend.update_yaxes(range=[y_min, y_max])
            theme_layout(fig_q_trend, height=650, showlegend=True)
            fig_q_trend.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.25, xanchor="left", x=0, font=dict(size=11)),
                margin=dict(l=40, r=30, t=80, b=170),
                hovermode="x unified"
            )
            st.plotly_chart(fig_q_trend, use_container_width=True, config={"displayModeBar": True})

            trend_change = trend_selected.sort_values("Année").groupby("Question complète").agg(
                Début=("Résultat (%)", "first"),
                Fin=("Résultat (%)", "last")
            ).reset_index()
            trend_change["Évolution"] = trend_change["Fin"] - trend_change["Début"]
            best_trend = trend_change.sort_values("Évolution", ascending=False).iloc[0]
            summary_box(
                f"""
                <span style=\"font-size:20px; font-weight:800; color:{USJ_BLUE};\">Lecture de l’évolution des questions</span><br>
                Parmi les questions affichées, la progression la plus favorable concerne
                <b>{best_trend["Question complète"]}</b>, avec une variation de
                <b>{best_trend["Évolution"]:+.2f} points</b> entre la première et la dernière année visibles.
                Le sélecteur permet de comparer uniquement les questions pertinentes et d’éviter une légende trop chargée.
                """,
                color=USJ_BLUE,
                background="#F7F9FC"
            )

    # Distribution
    dist = response_distribution(df_original.loc[df_filtered.index], df_filtered, items)
    if not dist.empty:
        selected_question_short = st.selectbox(
            "Choisir une question pour afficher la distribution des réponses",
            sorted(dist["Question"].unique())
        )

        dist_q = dist[dist["Question"] == selected_question_short]

        fig_dist = px.bar(
            dist_q,
            x="Année",
            y="Pourcentage",
            color="Réponse",
            text="Pourcentage",
            barmode="stack",
            color_discrete_map=RESPONSE_COLORS,
            hover_data={"Question complète": True, "N": True}
        )
        fig_dist.update_traces(texttemplate="%{text:.2f}%", textposition="inside", hovertemplate="Réponse: %{fullData.name}<br>Année: %{x}<br>Pourcentage: %{y:.2f}%<extra></extra>")
        fig_dist.update_layout(
            title=f"Distribution des réponses - {selected_question_short}",
            xaxis_title="Année",
            yaxis_title="Pourcentage des réponses"
        )
        theme_layout(fig_dist, height=500)
        st.plotly_chart(fig_dist, use_container_width=True, config={"displayModeBar": False})

    # Correlation matrix
    corr, ranking = correlation_with_section_mean(df_filtered, items)

    if not corr.empty:
        labels = [question_display_label(c, width=34) if c != "Moyenne de la section" else c for c in corr.columns]
        corr_display = corr.copy()
        corr_display.index = labels
        corr_display.columns = labels

        fig_corr = px.imshow(
            corr_display,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale=PLOTLY_DIVERGING,
            zmin=-1,
            zmax=1,
            title=f"Heatmap de corrélation - {selected_section}"
        )
        fig_corr.update_layout(
            xaxis_title="Questions",
            yaxis_title="Questions",
            coloraxis_colorbar=dict(title="Corrélation")
        )
        theme_layout(fig_corr, height=max(520, 35 * len(corr_display)), showlegend=False)
        st.plotly_chart(fig_corr, use_container_width=True, config={"displayModeBar": False})

        fig_corr_rank = px.bar(
            ranking.sort_values("Corrélation avec la moyenne"),
            x="Corrélation avec la moyenne",
            y="Question affichée",
            orientation="h",
            text="Corrélation avec la moyenne",
            color="Corrélation avec la moyenne",
            color_continuous_scale=PLOTLY_CONT,
            hover_data={"Question": True}
        )
        fig_corr_rank.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        fig_corr_rank.update_layout(
            title="Questions les plus liées à la moyenne de la section",
            xaxis_title="Corrélation avec la moyenne de section",
            yaxis_title="Question"
        )
        theme_layout(fig_corr_rank, height=max(420, 42 * len(ranking)), showlegend=False)
        st.plotly_chart(fig_corr_rank, use_container_width=True, config={"displayModeBar": False})

        top_corr = ranking.iloc[0]
        summary_box(
            f"""
            <span style="font-size:20px; font-weight:800; color:{USJ_GREEN};">Lecture corrélationnelle</span><br>
            La question la plus fortement associée à la moyenne de la section est
            <b>{score_question_label(top_corr["Question"])}</b>, avec une corrélation de
            <b>{top_corr["Corrélation avec la moyenne"]:.2f}</b>. Cette question peut être considérée
            comme particulièrement représentative de la dimension analysée.
            """,
            color=USJ_GREEN,
            background="#F3FAF5"
        )



# =====================================================
# Page 5 - Inferential statistics by demographic variables
# =====================================================

def clean_question_name(question):
    """Return the full question wording without the leading code."""
    q = str(question).strip()
    if "-" in q:
        return q.split("-", 1)[1].strip()
    return q


def wrap_plot_label(text, width=46):
    text = str(text)
    return "<br>".join(textwrap.wrap(text, width=width))


def format_p_value(p):
    if pd.isna(p):
        return "NA"
    return f"{p:.3f}"


def effect_size_label(value, test_name):
    if pd.isna(value):
        return "NA"
    if test_name == "Welch t-test":
        return f"d = {value:.2f}"
    return f"η² = {value:.2f}"


def inferential_test(data, group_col, value_col):
    temp = data[[group_col, value_col]].copy()
    temp[group_col] = temp[group_col].astype(str).str.strip()
    temp = temp.replace({"nan": np.nan, "None": np.nan, "": np.nan})
    temp[value_col] = pd.to_numeric(temp[value_col], errors="coerce")
    temp = temp.dropna(subset=[group_col, value_col])

    group_values = [g[value_col].values for _, g in temp.groupby(group_col) if g[value_col].notna().sum() >= 2]
    group_names = [name for name, g in temp.groupby(group_col) if g[value_col].notna().sum() >= 2]

    if len(group_values) < 2 or stats is None:
        return {
            "Test": "Non calculable",
            "p-value": np.nan,
            "Effet": np.nan,
            "Groupes valides": len(group_values),
            "N valide": len(temp),
        }

    try:
        if len(group_values) == 2:
            _, p = stats.ttest_ind(group_values[0], group_values[1], equal_var=False, nan_policy="omit")
            n1, n2 = len(group_values[0]), len(group_values[1])
            s1, s2 = np.nanstd(group_values[0], ddof=1), np.nanstd(group_values[1], ddof=1)
            pooled_sd = np.sqrt(((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / max(n1 + n2 - 2, 1))
            effect = (np.nanmean(group_values[0]) - np.nanmean(group_values[1])) / pooled_sd if pooled_sd > 0 else np.nan
            test_name = "Welch t-test"
        else:
            _, p = stats.f_oneway(*group_values)
            grand_mean = temp[value_col].mean()
            ss_between = sum(len(vals) * (np.nanmean(vals) - grand_mean) ** 2 for vals in group_values)
            ss_total = sum((temp[value_col] - grand_mean) ** 2)
            effect = ss_between / ss_total if ss_total > 0 else np.nan
            test_name = "ANOVA"
    except Exception:
        p = np.nan
        effect = np.nan
        test_name = "Non calculable"

    return {
        "Test": test_name,
        "p-value": p,
        "Effet": effect,
        "Groupes valides": len(group_values),
        "N valide": len(temp),
    }


def significance_badge(p):
    if pd.isna(p):
        return "Non calculable"
    if p < 0.001:
        return "Différence hautement significative"
    if p < 0.01:
        return "Différence très significative"
    if p < 0.05:
        return "Différence significative"
    return "Différence non significative"


def build_group_mean_table(data, group_col, variables_dict):
    rows = []
    for var_col, label in variables_dict.items():
        if var_col not in data.columns:
            continue
        temp = data[[group_col, var_col]].copy()
        temp[group_col] = temp[group_col].astype(str).str.strip()
        temp = temp.replace({"nan": np.nan, "None": np.nan, "": np.nan})
        temp[var_col] = pd.to_numeric(temp[var_col], errors="coerce")
        temp = temp.dropna(subset=[group_col, var_col])
        for group_name, g in temp.groupby(group_col):
            rows.append({
                "Variable": label,
                "Variable courte": wrap_plot_label(label, 42),
                "Groupe": group_name,
                "Moyenne (%)": pct_from_mean(g[var_col].mean()),
                "Écart-type (%)": g[var_col].std() / 4 * 100 if pd.notna(g[var_col].std()) else np.nan,
                "N": len(g),
            })
    return pd.DataFrame(rows)


def build_inferential_results(data, group_col, variables_dict):
    rows = []
    for var_col, label in variables_dict.items():
        if var_col not in data.columns:
            continue
        res = inferential_test(data, group_col, var_col)
        rows.append({
            "Indicateur": label,
            "Test": res["Test"],
            "p-value": format_p_value(res["p-value"]),
            "Taille d’effet": effect_size_label(res["Effet"], res["Test"]),
            "N valide": res["N valide"],
            "Groupes valides": res["Groupes valides"],
            "Interprétation": significance_badge(res["p-value"]),
            "p_numeric": res["p-value"],
        })
    return pd.DataFrame(rows)



def page_inferential_statistics():
    section_header(
        "Statistiques inférentielles par question",
        "Comparaison statistique des réponses aux questions du questionnaire selon le genre, la faculté, le campus et le niveau."
    )

    summary_box(
        """
        Cette section teste directement les réponses brutes des questions du questionnaire, sans utiliser les scores agrégés.
        Dans le profil des répondants, les autres variables démographiques restent comparées à la variable sélectionnée, en excluant seulement l’auto-comparaison directe comme Genre selon Genre.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    data_inf = df_filtered.copy()
    original_inf = df_original.loc[data_inf.index].copy()

    if data_inf.empty:
        st.warning("Aucune donnée disponible avec les filtres sélectionnés.")
        return

    inferential_group_candidates = {
        "Genre": ["Genre"],
        "Faculté": ["Faculté_Institut_g", "Faculté_Institut", "Faculté", "Institut"],
        "Campus": ["Campus", "campus", "Campus_g", "Campus principal", "Campus_principal", "Site", "site"],
        "Niveau": ["Niveau", "Niveau_Lib"],
    }

    available_groups = {}
    for display_name, candidates in inferential_group_candidates.items():
        found_col = resolve_first_existing_column(data_inf, candidates)
        if found_col:
            available_groups[display_name] = found_col

    if not available_groups:
        st.warning("Aucune des variables de comparaison demandées n’est disponible dans le fichier filtré.")
        return

    control_cols = st.columns([1.1, 2.2])
    with control_cols[0]:
        selected_group_label = st.selectbox(
            "Comparer les réponses selon",
            list(available_groups.keys()),
            key="inferential_question_group_selector"
        )
    selected_group_col = available_groups[selected_group_label]

    with control_cols[1]:
        available_sections = list(ALL_SURVEY_SECTION_NUMBERS.keys())
        selected_section_inf = st.selectbox(
            "Choisir une section du questionnaire",
            available_sections,
            key="inferential_question_section_selector"
        )

    question_map = get_columns_for_all_questions_section(df_original, selected_section_inf)
    if not question_map:
        st.warning("Aucune colonne trouvée dans le fichier Excel pour cette section.")
        return

    def is_self_comparison_question(question_label, question_col):
        """Exclude comparisons where the tested question is the same concept as the comparison variable."""
        q_label_norm = normalize_question_key(question_label)
        q_col_norm = normalize_question_key(question_col)
        group_col_norm = normalize_question_key(selected_group_col)
        group_label_norm = normalize_question_key(selected_group_label)

        if q_col_norm == group_col_norm:
            return True

        if selected_group_label == "Genre":
            return q_label_norm == "genre" or q_col_norm == "genre"

        if selected_group_label == "Faculté":
            return (
                "faculte" in q_label_norm
                or "faculte" in q_col_norm
                or "institut" in q_label_norm
                or q_col_norm in {"faculte_institut", "faculte_institut_g", "faculty"}
            )

        if selected_group_label == "Campus":
            return "campus" in q_label_norm or q_col_norm in {"campus", "campus_g", "site"}

        if selected_group_label == "Niveau":
            return q_label_norm == "niveau" or q_col_norm in {"niveau", "niveau_lib"}

        return group_label_norm in q_label_norm or group_col_norm == q_col_norm

    def chi_square_question_test(question_label, question_col):
        if is_self_comparison_question(question_label, question_col):
            return None, None, "Question identique à la variable de comparaison"

        responses, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(
            df_original,
            data_inf,
            question_col
        )

        if len(eligible_index) == 0:
            return None, None, "Base applicable nulle"

        response_values = responses.map(clean_response_value)

        # In the demographic profile section, keep the comparison between demographic variables.
        # Age is treated as age groups instead of raw single-year values, otherwise it becomes unreadable
        # and most ages are excluded because of small frequencies.
        is_profile_section = selected_section_inf == "Profil des répondants"
        q_norm_for_profile = normalize_question_key(question_col)
        q_label_norm_for_profile = normalize_question_key(question_label)
        if is_profile_section and (q_norm_for_profile in {"age", "âge"} or q_label_norm_for_profile in {"age", "âge"}):
            age_numeric = pd.to_numeric(responses, errors="coerce")
            bins = [0, 20, 22, 24, 26, 29, 34, 39, 49, 150]
            labels = ["Moins de 20 ans", "20-21 ans", "22-23 ans", "24-25 ans", "26-29 ans", "30-34 ans", "35-39 ans", "40-49 ans", "50 ans et plus"]
            response_values = pd.cut(age_numeric, bins=bins, labels=labels, right=False).astype(object)

        temp = pd.DataFrame({
            "Groupe": data_inf.loc[eligible_index, selected_group_col].map(clean_response_value),
            "Réponse": response_values,
        }).dropna(subset=["Groupe", "Réponse"])

        n_valid = int(len(temp))

        group_counts = temp["Groupe"].value_counts()
        response_counts = temp["Réponse"].value_counts()

        if group_counts.shape[0] < 2:
            return None, None, "Moins de deux groupes valides"
        if response_counts.shape[0] < 2:
            return None, None, "Moins de deux modalités de réponse"

        contingency = pd.crosstab(temp["Réponse"], temp["Groupe"])
        if contingency.shape[0] < 2 or contingency.shape[1] < 2:
            return None, None, "Tableau croisé insuffisant"

        if stats is None:
            return None, None, "SciPy non disponible"

        try:
            chi2, p_value, dof, expected = stats.chi2_contingency(contingency)
        except Exception:
            return None, None, "Test non calculable"

        total = contingency.to_numpy().sum()
        min_dim = min(contingency.shape[0] - 1, contingency.shape[1] - 1)
        cramers_v = np.sqrt((chi2 / total) / min_dim) if total > 0 and min_dim > 0 else np.nan

        if pd.isna(p_value):
            interpretation = "Non calculable"
        elif p_value < 0.001:
            interpretation = "Différence hautement significative"
        elif p_value < 0.01:
            interpretation = "Différence très significative"
        elif p_value < 0.05:
            interpretation = "Différence significative"
        else:
            interpretation = "Différence non significative"

        if pd.isna(cramers_v):
            effect_label = "NA"
        elif cramers_v < 0.10:
            effect_label = "Très faible"
        elif cramers_v < 0.30:
            effect_label = "Faible"
        elif cramers_v < 0.50:
            effect_label = "Modéré"
        else:
            effect_label = "Fort"

        row = {
            "Section": selected_section_inf,
            "Question": question_label,
            "Variable Excel": question_col,
            "Variable de comparaison": selected_group_label,
            "Base applicable": int(len(eligible_index)),
            "Non applicable": int(non_applicable_n),
            "N valide": n_valid,
            "Groupes": int(group_counts.shape[0]),
            "Modalités": int(response_counts.shape[0]),
            "p-value": float(p_value),
            "V de Cramer": float(cramers_v) if pd.notna(cramers_v) else np.nan,
            "Effet": effect_label,
            "Interprétation": interpretation,
            "Question filtre": clean_other_question_label(parent_col) if parent_col else "Aucune condition",
        }
        return row, temp, None

    results = []
    details = {}
    excluded = []

    for question_label, question_col in question_map.items():
        if should_exclude_question_from_presentation(question_col):
            continue
        row, temp, reason = chi_square_question_test(question_label, question_col)
        if row is not None:
            results.append(row)
            details[question_label] = temp
        else:
            excluded.append({"Question": question_label, "Variable Excel": question_col, "Raison d’exclusion": reason})

    results_df = pd.DataFrame(results)
    excluded_df = pd.DataFrame(excluded)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        insight_card("Variable comparée", selected_group_label, "Groupes de comparaison", USJ_BLUE)
    with c2:
        insight_card("Questions testées", len(results_df), "Tests calculés", USJ_GREEN if len(results_df) > 0 else USJ_RED)
    with c3:
        significant_n = int(results_df["p-value"].lt(0.05).sum()) if not results_df.empty else 0
        insight_card("Différences significatives", significant_n, "p-value < 0.050", USJ_GREEN if significant_n > 0 else USJ_GOLD)
    with c4:
        insight_card("Questions exclues", len(excluded_df), "Base nulle ou auto-comparaison", USJ_ORANGE if len(excluded_df) > 0 else USJ_GREEN)

    if results_df.empty:
        st.warning("Aucune question de cette section ne peut être testée avec les filtres sélectionnés.")
        if not excluded_df.empty:
            with st.expander("Voir les questions exclues"):
                st.dataframe(excluded_df, use_container_width=True, hide_index=True)
        return

    results_df = results_df.sort_values(["p-value", "V de Cramer"], ascending=[True, False]).reset_index(drop=True)

    # The inferential page remains simple by default.
    # Detailed statistical tables and visual comparisons are available only through buttons,
    # so readers are not overloaded unless they choose to go deeper.

    significant = results_df[results_df["p-value"] < 0.05]
    if not significant.empty:
        strongest = significant.iloc[0]
        summary_box(
            f"""
            <span style="font-size:20px; font-weight:800; color:{USJ_BLUE};">Lecture inférentielle</span><br>
            La différence la plus marquée concerne <b>{html_escape(str(strongest['Question']))}</b> selon
            <b>{html_escape(selected_group_label)}</b>, avec une p-value de <b>{strongest['p-value']:.4f}</b>
            et un V de Cramer de <b>{strongest['V de Cramer']:.3f}</b>. Les tableaux statistiques et les comparaisons visuelles sont masqués par défaut afin de garder la page simple pour les lecteurs.
            """,
            color=USJ_BLUE,
            background="#F7F9FC"
        )
    else:
        summary_box(
            f"""
            <span style="font-size:20px; font-weight:800; color:{USJ_GOLD};">Lecture inférentielle</span><br>
            Aucune question de la section <b>{html_escape(selected_section_inf)}</b> ne présente une différence statistiquement significative
            selon <b>{html_escape(selected_group_label)}</b> au seuil de 0.050.
            """,
            color=USJ_GOLD,
            background="#FFF8F0"
        )

    summary_button_key = f"inferential_show_summary_{selected_group_label}_{selected_section_inf}"
    if summary_button_key not in st.session_state:
        st.session_state[summary_button_key] = False

    if st.button("Afficher / masquer la synthèse statistique", key=f"btn_{summary_button_key}", use_container_width=True):
        st.session_state[summary_button_key] = not st.session_state[summary_button_key]

    if st.session_state[summary_button_key]:
        st.markdown(f"<h3 style='color:{USJ_BLUE};'>Synthèse des tests par question</h3>", unsafe_allow_html=True)
        display_results = results_df.copy()
        display_results["p-value"] = display_results["p-value"].map(lambda x: f"{x:.4f}" if pd.notna(x) else "")
        display_results["V de Cramer"] = display_results["V de Cramer"].map(lambda x: f"{x:.3f}" if pd.notna(x) else "")
        st.dataframe(
            display_results[[
                "Question", "Variable de comparaison", "N valide", "Groupes", "Modalités",
                "p-value", "V de Cramer", "Effet", "Interprétation"
            ]],
            use_container_width=True,
            hide_index=True
        )

    # The detailed visual comparisons are shown automatically.
    # Only the statistical synthesis table remains behind a button to keep the page readable.
    detail_source = results_df.sort_values(["p-value", "V de Cramer"], ascending=[True, False]).copy()

    st.markdown(
        f"<h3 style='color:{USJ_BLUE};'>Comparaisons détaillées par question</h3>",
        unsafe_allow_html=True
    )

    for _, selected_row in detail_source.iterrows():
        selected_question_detail = selected_row["Question"]
        detail_temp = details[selected_question_detail].copy()
        dist = detail_temp.groupby(["Groupe", "Réponse"]).size().reset_index(name="N")
        dist["Pourcentage"] = dist.groupby("Groupe")["N"].transform(lambda x: x / x.sum() * 100)

        with st.expander(f"{selected_question_detail} | p-value = {selected_row['p-value']:.4f}", expanded=True):
            positive_group_rows = []
            for grp_name, grp_dist in dist.groupby("Groupe"):
                positive_summary = get_positive_scale_summary(grp_dist[["Réponse", "N", "Pourcentage"]].copy())
                if positive_summary:
                    positive_group_rows.append({
                        "Groupe": grp_name,
                        "Label": positive_summary.get("label", "Réponses positives"),
                        "Subtitle": positive_summary.get("subtitle", "Total des réponses positives"),
                        "N positif": int(positive_summary.get("N positif", 0)),
                        "N total": int(positive_summary.get("N total", 0)),
                        "Pourcentage positif": float(positive_summary.get("Pourcentage positif", np.nan)),
                    })

            if positive_group_rows:
                positive_group_df = pd.DataFrame(positive_group_rows).sort_values("Pourcentage positif", ascending=False)
                positive_label = positive_group_df["Label"].iloc[0]
                positive_subtitle = positive_group_df["Subtitle"].iloc[0]
                st.markdown(
                    f"<h4 style='color:{USJ_BLUE}; margin-top:6px;'>{html_escape(positive_label)} selon {html_escape(selected_group_label)}</h4>"
                    f"<div style='color:#667085; font-size:13px; margin-top:-8px; margin-bottom:10px;'>{html_escape(positive_subtitle)}. Les modalités originales restent affichées dans le graphique et le tableau ci-dessous.</div>",
                    unsafe_allow_html=True
                )
                kpi_cols = st.columns(min(4, len(positive_group_df)))
                for k, (_, pos_row) in enumerate(positive_group_df.iterrows()):
                    with kpi_cols[k % len(kpi_cols)]:
                        color = kpi_color_percentage(pos_row["Pourcentage positif"])
                        st.markdown(
                            f"""
                            <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {color};border-radius:16px;padding:12px 14px;margin:4px 0 12px 0;box-shadow:0 4px 12px rgba(0,0,0,0.04);font-family:Candara, Arial, sans-serif;'>
                                <div style='font-size:13px;font-weight:900;color:{USJ_BLUE};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{html_escape(str(pos_row['Groupe']))}</div>
                                <div style='font-size:25px;font-weight:900;color:{color};margin-top:5px;'>{safe_pct(pos_row['Pourcentage positif'])}</div>
                                <div style='font-size:12px;color:{USJ_BLUE};font-weight:800;margin-top:3px;'>{int(pos_row['N positif']):,} / {int(pos_row['N total']):,}</div>
                            </div>
                            """.replace(",", " "),
                            unsafe_allow_html=True
                        )

            use_table_only = (dist["Réponse"].nunique() > 6) or (dist["Groupe"].nunique() > 4)

            if not use_table_only:
                fig = px.bar(
                    dist,
                    x="Pourcentage",
                    y="Réponse",
                    color="Groupe",
                    orientation="h",
                    barmode="group",
                    text="Pourcentage",
                    color_discrete_sequence=[USJ_BLUE, USJ_RED, USJ_GOLD, USJ_BLUE_2, USJ_DARK_RED, "#B49C88", "#5E6C84"],
                    hover_data={"N": True, "Pourcentage": ":.2f"},
                    title=f"Distribution des réponses selon {selected_group_label}"
                )
                fig.update_traces(
                    texttemplate="%{text:.2f}%",
                    textposition="outside",
                    marker_line_color="white",
                    marker_line_width=1.1,
                    cliponaxis=False
                )
                fig.update_layout(
                    xaxis_title="Pourcentage des réponses valides dans chaque groupe",
                    yaxis_title="",
                    legend_title=selected_group_label,
                    margin=dict(l=40, r=90, t=90, b=45),
                )
                theme_layout(fig, height=max(390, 42 * dist["Réponse"].nunique()), showlegend=True)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "displaylogo": False}, key=f"inferential_detail_fig_{selected_group_label}_{selected_section_inf}_{re.sub(r'[^A-Za-z0-9_]+', '_', str(selected_question_detail))}")
            else:
                st.markdown(
                    f"""
                    <div style='background:#F7F9FC;border-left:6px solid {USJ_BLUE};border-radius:14px;padding:12px 16px;margin:8px 0 14px 0;font-family:Candara, Arial, sans-serif;'>
                        <b>Lecture adaptée :</b> cette question comporte plusieurs modalités ou groupes. Le graphique est remplacé par un tableau interactif afin de garder une lecture claire et professionnelle.
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            render_usj_interactive_cross_table(
                dist,
                selected_group_label,
                title=f"Tableau comparatif par {str(selected_group_label).lower()}"
            )

    with st.expander("Questions exclues des tests inférentiels", expanded=False):
        if excluded_df.empty:
            st.info("Aucune question exclue pour cette sélection.")
        else:
            st.dataframe(excluded_df, use_container_width=True, hide_index=True)


# =====================================================
# Page 6 - Printable synthetic faculty report
# =====================================================



def render_usj_interactive_cross_table(dist, group_label, title=None):
    """USJ-styled cross table for inferential detail comparisons.

    The variable with fewer modalities is placed in columns to keep horizontal
    scrolling limited. Percentages remain calculated within each comparison group.
    """
    if dist is None or dist.empty:
        return

    temp = dist.copy()
    temp["Réponse"] = temp["Réponse"].astype(str)
    temp["Groupe"] = temp["Groupe"].astype(str)

    n_resp = temp["Réponse"].nunique()
    n_group = temp["Groupe"].nunique()

    if n_resp <= n_group:
        row_var = "Groupe"
        col_var = "Réponse"
        first_label = group_label
        column_label = "Réponse"
    else:
        row_var = "Réponse"
        col_var = "Groupe"
        first_label = "Réponse"
        column_label = group_label

    pivot_pct = temp.pivot_table(index=row_var, columns=col_var, values="Pourcentage", aggfunc="sum").fillna(0)
    pivot_n = temp.pivot_table(index=row_var, columns=col_var, values="N", aggfunc="sum").fillna(0)

    # Sort rows by their strongest percentage to make the table easy to scan.
    row_order = pivot_pct.max(axis=1).sort_values(ascending=False).index
    pivot_pct = pivot_pct.loc[row_order]
    pivot_n = pivot_n.loc[row_order]

    # Sort columns by overall weight, while keeping only the low-modality variable in columns.
    col_order = pivot_pct.mean(axis=0).sort_values(ascending=False).index
    pivot_pct = pivot_pct[col_order]
    pivot_n = pivot_n[col_order]

    usj_colors = [USJ_BLUE, USJ_RED, USJ_GOLD, USJ_BLUE_2, USJ_DARK_RED, "#B49C88", "#5E6C84"]

    header_cells = [f"<th class='first-col'>{html_escape(first_label)}</th>"]
    for i, col in enumerate(pivot_pct.columns):
        header_cells.append(
            f"<th><span class='year-dot' style='background:{usj_colors[i % len(usj_colors)]};'></span>{html_escape(col)}</th>"
        )

    body_rows = []
    for idx_val in pivot_pct.index:
        cells = [f"<td class='modalite-cell'>{html_escape(idx_val)}</td>"]
        for i, col in enumerate(pivot_pct.columns):
            pct_val = float(pivot_pct.loc[idx_val, col]) if col in pivot_pct.columns else 0.0
            n_val = int(pivot_n.loc[idx_val, col]) if col in pivot_n.columns else 0
            color = usj_colors[i % len(usj_colors)]
            bar_width = min(100, max(0, pct_val))
            cells.append(
                f"""
                <td>
                    <div class='cell-wrap'>
                        <div class='mini-bar'>
                            <div class='mini-fill' style='width:{bar_width:.1f}%; background:{color};'></div>
                        </div>
                        <div class='cell-value'>{pct_val:.2f}% <span>({n_val})</span></div>
                    </div>
                </td>
                """
            )
        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    table_title = title or f"Tableau comparatif par {html_escape(str(group_label).lower())}"
    scroll_height = min(430, 36 * max(1, len(pivot_pct)) + 44)
    component_height = 86 + scroll_height

    table_html = f"""
    <html>
    <head>
    <style>
        body {{
            margin:0;
            font-family:Candara, Arial, sans-serif;
            color:{USJ_TEXT};
            background:white;
        }}
        .title {{
            font-size:22px;
            font-weight:900;
            color:{USJ_BLUE};
            margin:0 0 10px 0;
        }}
        .subtitle {{
            font-size:12px;
            color:#667085;
            margin:-6px 0 10px 0;
        }}
        .table-card {{
            border:1px solid #DDE5F0;
            border-radius:18px;
            overflow:hidden;
            box-shadow:0 8px 22px rgba(0,27,117,0.08);
            background:white;
        }}
        .scroll-area {{
            max-height:{scroll_height}px;
            overflow:auto;
        }}
        table {{
            width:100%;
            border-collapse:collapse;
            font-size:14px;
        }}
        thead th {{
            position:sticky;
            top:0;
            z-index:2;
            background:{USJ_BLUE};
            color:white;
            padding:9px 12px;
            text-align:left;
            font-weight:900;
            border-right:1px solid rgba(255,255,255,0.20);
            white-space:nowrap;
        }}
        th.first-col {{ min-width:270px; }}
        tbody td {{
            padding:7px 12px;
            border-bottom:1px solid #E6ECF3;
            border-right:1px solid #EEF2F8;
            vertical-align:middle;
            background:#FFFFFF;
        }}
        tbody tr:nth-child(even) td {{ background:#FBFCFE; }}
        tbody tr:hover td {{ background:#F3F6FF; }}
        .modalite-cell {{
            font-weight:900;
            color:{USJ_BLUE};
            line-height:1.25;
        }}
        .year-dot {{
            display:inline-block;
            width:10px;
            height:10px;
            border-radius:50%;
            margin-right:8px;
            vertical-align:middle;
        }}
        .cell-wrap {{
            display:flex;
            align-items:center;
            gap:12px;
            min-width:165px;
        }}
        .mini-bar {{
            height:8px;
            width:86px;
            background:#EEF2F8;
            border-radius:999px;
            overflow:hidden;
            box-shadow:inset 0 1px 2px rgba(0,0,0,0.08);
        }}
        .mini-fill {{
            height:8px;
            border-radius:999px;
        }}
        .cell-value {{
            font-weight:900;
            color:{USJ_TEXT};
            white-space:nowrap;
        }}
        .cell-value span {{
            font-weight:600;
            color:#667085;
        }}
    </style>
    </head>
    <body>
        <div class='title'>{html_escape(table_title)}</div>
        <div class='subtitle'>Les colonnes affichent la variable qui contient le moins de modalités afin de faciliter la lecture et limiter le défilement horizontal.</div>
        <div class='table-card'>
            <div class='scroll-area'>
                <table>
                    <thead><tr>{''.join(header_cells)}</tr></thead>
                    <tbody>{''.join(body_rows)}</tbody>
                </table>
            </div>
        </div>
    </body>
    </html>
    """
    st_components.html(table_html, height=component_height, scrolling=False)


def apply_current_filters_without_faculty(data):
    base = data.copy()
    if year != "Tous":
        base = base[base["Year"].astype(str) == str(year)]
    if genre != "Tous" and "Genre" in base.columns:
        base = base[base["Genre"].astype(str) == str(genre)]
    if CAMPUS_COLUMN and campus != "Tous" and CAMPUS_COLUMN in base.columns:
        base = base[base[CAMPUS_COLUMN].astype(str) == str(campus)]
    if cursus != "Tous" and "Cursus" in base.columns:
        base = base[base["Cursus"].astype(str) == str(cursus)]
    if niveau != "Tous" and "Niveau" in base.columns:
        base = base[base["Niveau"].astype(str) == str(niveau)]
    return base


def build_report_dimension_table(data):
    rows = []
    for col in SCORE_COLUMNS:
        if col in data.columns and col != "Score satisfaction globale":
            value = pct_from_mean(data[col].mean())
            if pd.notna(value):
                rows.append({"Dimension": SCORE_LABELS.get(col, col), "Résultat": value})
    return pd.DataFrame(rows).sort_values("Résultat", ascending=False)


def report_badge(value):
    if pd.isna(value):
        return "Non disponible", "#777777"
    if value < 50:
        return "Zone d’alerte", USJ_RED
    if value <= 75:
        return "Zone de consolidation", USJ_BLUE
    return "Zone de force", USJ_GREEN


def html_escape(value):
    return html_lib.escape(str(value))


# =====================================================
# Additional survey questions helpers
# =====================================================


def get_excluded_non_question_columns():
    """Columns that should not be treated as questionnaire items."""
    base_cols = {
        "Year", "Année", "Genre", "Faculté_Institut_g", "Faculté", "Faculté_Institut", "Faculty", "Institut",
        "Cursus", "Campus", "campus", "Campus_g", "Campus principal", "Campus_principal", "Site", "site", "Niveau", "Niveau_Lib", "startlanguage", "StartLanguage", "Language", "Langue", "Age",
        "Date", "Horodateur", "Timestamp", "Institution", "Responsable", "Email", "Adresse e-mail", "ID", "Id", "id",
        "Code", "Nom", "Prénom", "StartDate", "EndDate", "Status", "IPAddress", "Progress", "Duration",
        "Finished", "RecordedDate", "ResponseId", "RecipientLastName", "RecipientFirstName", "RecipientEmail",
        "ExternalReference", "LocationLatitude", "LocationLongitude", "DistributionChannel", "UserLanguage"
    }
    base_cols.update(SCORE_COLUMNS)
    return base_cols


def get_used_dashboard_question_columns():
    """Original questionnaire columns already used in KPIs/components."""
    used = set()
    for item_list in components.values():
        used.update([str(x).strip() for x in item_list])
    for q in [q42, q43, q26, q27]:
        if q:
            used.add(str(q).strip())
    return used


def is_probable_survey_question(col_name):
    """Detect actual survey-question columns dynamically from the Excel file.

    This intentionally captures numbered questions such as:
    3- Dans votre institution..., 6- Etudié à l'étranger..., 14_a-..., etc.
    """
    import re
    c = str(col_name).strip()
    if not c:
        return False
    c_lower = c.lower()

    # Strong signal: survey item starts with a number, optionally followed by _a, a, -, or spaces.
    if re.match(r"^\s*\d+\s*[_a-zA-Z]?\s*[-–—]", c):
        return True
    if re.match(r"^\s*\d+\s*[_a-zA-Z]\s*[-–—]", c):
        return True
    if re.match(r"^\s*\d+[_a-zA-Z]+\s*[-–—]", c):
        return True

    # Secondary signal: looks like a survey wording even without a numeric prefix.
    question_terms = [
        "satisf", "recommand", "tuteur", "mobilité", "etranger", "étranger", "échange", "stage",
        "emploi", "travail", "programme", "parcours", "université", "institution", "faculté", "institut",
        "école", "enseignement", "service", "activité", "campus", "bibliothèque", "laboratoire", "frais",
        "avez-vous", "vous a-t-on", "dans votre", "durant votre", "après l’obtention", "après l'obtention", "?"
    ]
    return any(term in c_lower for term in question_terms)


def classify_other_question(col_name, series=None):
    c = str(col_name).lower()
    if any(k in c for k in ["tuteur", "orientation", "conseil", "encadrement"]):
        return "Accompagnement / tutorat"
    if any(k in c for k in ["étranger", "etranger", "mobilité", "mobilite", "échange", "echange"]):
        return "Mobilité internationale"
    if any(k in c for k in ["stage", "emploi", "travail", "carrière", "carriere", "insertion"]):
        return "Insertion / parcours professionnel"
    if any(k in c for k in ["admission", "inscription", "administratif", "dossier"]):
        return "Processus administratifs"
    if any(k in c for k in ["langue", "language"]):
        return "Langues / profil"
    if any(k in c for k in ["commentaire", "remarque", "suggestion", "précisez", "precisez", "autre"]):
        return "Questions complémentaires détaillées"
    if series is not None:
        nunique = series.map(clean_response_value).dropna().nunique()
        if nunique > 30:
            return "Questions complémentaires détaillées"
    return "Autres informations complémentaires"


def get_other_question_columns(original_data):
    """Return all survey questions not already used in the main indicators/components."""
    excluded = get_excluded_non_question_columns().union(get_used_dashboard_question_columns())
    candidate_cols = []

    for col in original_data.columns:
        col_str = str(col).strip()
        col_norm = normalize_question_key(col_str)

        if should_exclude_question_from_presentation(col_str):
            continue

        if col_str in excluded:
            continue

        if col_norm in {"faculte_institut", "faculte institut", "faculte_institut_g", "faculty", "faculte", "institut"}:
            continue

        if "faculte_institut" in col_norm or col_norm.startswith("faculte institut"):
            continue

        # Keep only one dropdown item for Q44 financing.
        # 44_a is used as the representative option, while the chart uses all Q44 items.
        if any(col_norm.startswith(normalize_question_key(prefix)) for prefix in [
            "44_b-", "44_c-", "44_d-", "44_e-", "44_f-", "44_g-"
        ]):
            continue

        if col_str.startswith("Score "):
            continue

        if original_data[col].dropna().empty:
            continue

        if not is_probable_survey_question(col_str):
            continue

        candidate_cols.append(col_str)

    import re

    def sort_key(x):
        m = re.match(r"^\s*(\d+)", str(x))
        return (int(m.group(1)) if m else 9999, str(x))

    return sorted(candidate_cols, key=sort_key)

    import re
    def sort_key(x):
        m = re.match(r"^\s*(\d+)", str(x))
        return (int(m.group(1)) if m else 9999, str(x))
    return sorted(candidate_cols, key=sort_key)


def get_other_question_inventory(original_data, coded_filter_data):
    rows = []
    for col in get_other_question_columns(original_data):
        s, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(original_data, coded_filter_data, col)
        valid = s.dropna()
        eligible_n = int(len(eligible_index))
        missing_n = int(s.isna().sum()) if eligible_n > 0 else 0
        missing_pct = (missing_n / eligible_n * 100) if eligible_n > 0 else np.nan
        rows.append({
            "Catégorie": classify_other_question(col, s),
            "Question": col,
            "Question affichée": clean_other_question_label(col),
            "Question filtre": clean_other_question_label(parent_col) if parent_col else "Aucun filtre conditionnel",
            "Base applicable": eligible_n,
            "Non applicable": non_applicable_n,
            "N valide": int(valid.shape[0]),
            "Données manquantes (%)": missing_pct,
            "Modalités": int(valid.nunique()) if not valid.empty else 0,
            "Type": "Fermée / catégorielle" if (not valid.empty and valid.nunique() <= 30) else "Ouverte / texte libre",
        })
    return pd.DataFrame(rows)


def clean_response_value(value):
    if pd.isna(value):
        return np.nan
    text = str(value).strip()
    if text.lower() in ["nan", "none", "nat", "", "<na>"]:
        return np.nan
    return text




def normalize_response_for_order(value):
    """Normalize labels only for display ordering. Does not change or remove responses."""
    if pd.isna(value):
        return ""
    import unicodedata
    text = str(value).strip().replace("\u00a0", " ")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().replace("’", "'")
    text = re.sub(r"\s+", " ", text).strip()
    return text


LIKERT_DISPLAY_ORDER = [
    # Very positive
    "tres satisfaisante", "tres satisfaisant", "tres satisfait", "tres satisfaite",
    "tout a fait d'accord", "tout a fait",
    # Positive
    "satisfaisante", "satisfaisant", "satisfait", "satisfaite",
    "d'accord", "plutot oui", "oui, suffisamment",
    # Neutral / partial positive when it exists
    "neutre", "moyennement satisfaisante", "moyennement satisfaisant",
    "oui, mais insuffisamment", "oui, mais pas suffisamment",
    # Negative
    "insatisfaisante", "insatisfaisant", "insatisfait", "insatisfaite",
    "pas d'accord", "plutot non", "non",
    # Very negative
    "tres insatisfaisante", "tres insatisfaisant", "tres insatisfait", "tres insatisfaite",
    "pas du tout d'accord", "pas du tout",
]
LIKERT_ORDER_RANK = {label: i for i, label in enumerate(LIKERT_DISPLAY_ORDER)}


def sort_likert_responses(df, response_col="Réponse"):
    """Sort only recognized Likert-scale modalities. Keeps every original response unchanged."""
    if df is None or df.empty or response_col not in df.columns:
        return df
    out = df.copy()
    norm = out[response_col].map(normalize_response_for_order)
    ranks = norm.map(LIKERT_ORDER_RANK)
    recognized = ranks.notna().sum()
    # Apply only when at least two modalities belong to a known ordered scale.
    if recognized >= 2:
        out["_likert_order"] = ranks.fillna(9999)
        out["_original_order"] = range(len(out))
        sort_cols = ["_likert_order"]
        if "Pourcentage" in out.columns:
            sort_cols.append("Pourcentage")
            out = out.sort_values(sort_cols, ascending=[True, False], kind="mergesort")
        else:
            out = out.sort_values(sort_cols + ["_original_order"], ascending=[True, True], kind="mergesort")
        out = out.drop(columns=["_likert_order", "_original_order"], errors="ignore").reset_index(drop=True)
        return out
    return df


def build_other_question_distribution(original_data, coded_filter_data, question_col):
    if question_col not in original_data.columns:
        return pd.DataFrame()

    responses, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(original_data, coded_filter_data, question_col)
    if len(eligible_index) == 0:
        return pd.DataFrame()

    temp = pd.DataFrame({
        "Année": coded_filter_data.loc[eligible_index, "Year"].astype(str).values,
        "Réponse": responses.values,
    })
    temp = temp.dropna(subset=["Réponse"])
    if temp.empty:
        return pd.DataFrame()
    dist = temp.groupby(["Année", "Réponse"]).size().reset_index(name="N")
    dist["Pourcentage"] = dist.groupby("Année")["N"].transform(lambda x: x / x.sum() * 100)
    return sort_likert_responses(dist, "Réponse")




def clean_question_for_narrative(question_label):
    """Return a readable survey statement/question without technical prefixes."""
    text = str(question_label).strip()
    text = re.sub(r"^\s*\d+[a-zA-Z_]*\s*[-–—]\s*", "", text)
    text = re.sub(r"^\s*Evaluation\s*:\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_other_question_narrative(question_label, overall_distribution, n_valid, eligible_n, parent_col=None, dependency_label=None, non_applicable_n=0):
    """Build a professional, data-driven narrative for complementary questions."""
    if overall_distribution is None or overall_distribution.empty:
        return "Aucune distribution exploitable n’est disponible pour cette question avec les filtres sélectionnés."

    dist = overall_distribution.sort_values("Pourcentage", ascending=False).copy()
    question_text = clean_question_for_narrative(question_label)
    is_question = question_text.endswith("?")
    respondent_word = "répondants concernés" if parent_col else "répondants"

    first = dist.iloc[0]
    if is_question:
        opening = (
            f"À la question <b>« {html_escape(question_text)} »</b>, "
            f"<b>{first['Pourcentage']:.2f}%</b> des {respondent_word} ont répondu "
            f"<b>« {html_escape(first['Réponse'])} »</b>"
        )
    else:
        opening = (
            f"Pour l’énoncé <b>« {html_escape(question_text)} »</b>, "
            f"<b>{first['Pourcentage']:.2f}%</b> des {respondent_word} ont indiqué "
            f"<b>« {html_escape(first['Réponse'])} »</b>"
        )

    follow_parts = []
    for _, row in dist.iloc[1:4].iterrows():
        follow_parts.append(
            f"<b>{row['Pourcentage']:.2f}%</b> <b>« {html_escape(row['Réponse'])} »</b>"
        )

    if len(follow_parts) == 1:
        continuation = f", suivis de {follow_parts[0]}."
    elif len(follow_parts) == 2:
        continuation = f", suivis de {follow_parts[0]} et de {follow_parts[1]}."
    elif len(follow_parts) >= 3:
        continuation = f", suivis de {follow_parts[0]}, de {follow_parts[1]} et de {follow_parts[2]}."
    else:
        continuation = "."

    residual_text = ""
    if len(dist) > 4:
        residual = dist.iloc[4:]["Pourcentage"].sum()
        residual_text = f" Les autres modalités regroupent <b>{residual:.2f}%</b> des réponses valides."

    base_text = (
        f" La lecture repose sur <b>{n_valid}</b> réponses valides"
        f" sur une base applicable de <b>{eligible_n}</b> répondants."
    )

    conditional_text = ""
    if parent_col:
        conditional_text = (
            f" Cette base est conditionnelle : elle exclut <b>{non_applicable_n}</b> répondants non concernés par la question filtre "
            f"<b>« {html_escape(clean_question_for_narrative(dependency_label or parent_col))} »</b>."
        )

    dominant_share = float(first["Pourcentage"]) if pd.notna(first["Pourcentage"]) else np.nan
    if pd.notna(dominant_share) and dominant_share >= 50:
        decision_sentence = (
            " Cette concentration autour de la modalité dominante indique une tendance relativement claire, "
            "qui peut être mobilisée comme signal prioritaire dans l’analyse du périmètre sélectionné."
        )
    else:
        decision_sentence = (
            " La distribution montre une répartition relativement partagée des réponses, ce qui invite à interpréter le résultat avec nuance "
            "et à examiner les écarts par année, faculté ou niveau lorsque ces filtres sont utilisés."
        )

    return opening + continuation + residual_text + base_text + conditional_text + decision_sentence


def summarize_other_questions_for_report(original_data, coded_filter_data, max_questions=14):
    """Compact executive summary of complementary questions for the printable report.

    For conditional questions, the denominator is the applicable base only.
    Example: Q9a/Q9b/Q9c/Q9d are computed only among respondents who answered Oui to Q9.
    """
    rows = []
    priority_terms = [
        "tuteur", "mobilité", "mobilite", "étranger", "etranger", "échange", "echange",
        "stage", "emploi", "travail", "insertion", "admission", "administratif", "parcours"
    ]
    other_cols = get_other_question_columns(original_data)
    for col in other_cols:
        if col not in original_data.columns:
            continue
        series, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(original_data, coded_filter_data, col)
        series = series.dropna()
        if series.empty:
            continue
        n_valid = int(series.shape[0])
        unique_n = int(series.nunique())
        if unique_n < 2 or unique_n > 30:
            continue
        counts = series.value_counts(dropna=True)
        top_resp = counts.index[0]
        top_pct = counts.iloc[0] / counts.sum() * 100
        q_lower = str(col).lower()
        priority_score = 0
        if any(term in q_lower for term in priority_terms):
            priority_score += 1000
        if str(col).strip().startswith(("3-", "3 -", "6-", "6 -", "9-", "9a-", "9b_", "9c-")):
            priority_score += 1200
        priority_score += min(n_valid, 500)
        rows.append({
            "Catégorie": classify_other_question(col, series),
            "Question": col,
            "Question affichée": clean_other_question_label(col),
            "Question filtre": clean_other_question_label(parent_col) if parent_col else "Aucun filtre conditionnel",
            "Base applicable": int(len(eligible_index)),
            "Non applicable": int(non_applicable_n),
            "N valide": n_valid,
            "Réponse dominante": top_resp,
            "Pourcentage": top_pct,
            "Nombre de modalités": unique_n,
            "Priorité": priority_score,
        })
    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows)
    out = out.sort_values(["Priorité", "N valide", "Pourcentage"], ascending=[False, False, False]).head(max_questions)
    return out.drop(columns=["Priorité"], errors="ignore")



# =====================================================
# Page - Demographic profile
# =====================================================

def resolve_first_existing_column(data, candidates):
    for col in candidates:
        if col in data.columns:
            return col
    return None


def make_frequency_table(data, col, top_n=None, include_other=True):
    if col is None or col not in data.columns:
        return pd.DataFrame()
    s = data[col].map(clean_response_value).dropna()
    if s.empty:
        return pd.DataFrame()
    out = s.value_counts().reset_index()
    out.columns = ["Modalité", "N"]
    out["Pourcentage"] = out["N"] / out["N"].sum() * 100
    out = out.sort_values(["N", "Modalité"], ascending=[False, True]).reset_index(drop=True)
    if top_n is not None and len(out) > top_n:
        if include_other:
            top = out.head(top_n).copy()
            other = pd.DataFrame({
                "Modalité": ["Autres"],
                "N": [int(out.iloc[top_n:]["N"].sum())],
                "Pourcentage": [float(out.iloc[top_n:]["Pourcentage"].sum())]
            })
            out = pd.concat([top, other], ignore_index=True)
        else:
            out = out.head(top_n).copy()
    return out.reset_index(drop=True)


def render_professional_frequency_table(
    df,
    title,
    note=None,
    max_rows=None,
    show_rank=False,
    sort_by_frequency=True
):
    if df is None or df.empty:
        st.warning(f"Aucune donnée disponible pour {title}.")
        return

    table = df.copy()
    if max_rows is not None:
        table = table.head(max_rows).copy()

    if "Pourcentage" in table.columns:
        table["Pourcentage"] = pd.to_numeric(table["Pourcentage"], errors="coerce")

    if sort_by_frequency and "Pourcentage" in table.columns:
        table = table.sort_values(["Pourcentage", "N"], ascending=[False, False]) if "N" in table.columns else table.sort_values("Pourcentage", ascending=False)

    table = table.reset_index(drop=True)

    if show_rank:
        table.insert(0, "Rang", range(1, len(table) + 1))

    display = table.copy()
    if "Pourcentage" in display.columns:
        display["Pourcentage"] = display["Pourcentage"].map(lambda x: "" if pd.isna(x) else f"{x:.2f}%")
    if "N" in display.columns:
        display["N"] = display["N"].map(lambda x: "" if pd.isna(x) else f"{int(x):,}".replace(",", " "))

    numeric_cols = ["N", "Pourcentage"]

    header_html = "".join(
        f"<th style='text-align:{'right' if col in numeric_cols else 'left'};'>{html_escape(col)}</th>"
        for col in display.columns
    )

    body_html = ""
    for _, row in display.iterrows():
        cells = []
        for col in display.columns:
            align = "right" if col in numeric_cols else "left"
            weight = "800" if col in ["N", "Pourcentage"] else "500"
            cells.append(f"<td style='text-align:{align}; font-weight:{weight};'>{html_escape(row[col])}</td>")
        body_html += "<tr>" + "".join(cells) + "</tr>"

    note_html = f"<div style='font-size:13px;color:#667085;margin-top:6px;'>{note}</div>" if note else ""

    st.markdown(
        f"""
        <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-radius:18px;padding:18px 20px;margin:18px 0;box-shadow:0 6px 18px rgba(0,0,0,0.05);'>
            <div style='display:flex;justify-content:space-between;align-items:flex-end;gap:12px;margin-bottom:10px;'>
                <div>
                    <div style='font-size:20px;font-weight:900;color:{USJ_BLUE};font-family:Candara, Arial, sans-serif;'>{html_escape(title)}</div>
                    {note_html}
                </div>
                <div style='background:{USJ_LIGHT_BLUE};color:{USJ_BLUE};border-radius:999px;padding:7px 12px;font-size:13px;font-weight:800;'>
                    {len(table)} modalités
                </div>
            </div>
            <table style='width:100%;border-collapse:collapse;font-family:Candara, Arial, sans-serif;font-size:14px;'>
                <thead>
                    <tr style='background:{USJ_BLUE};color:white;'>{header_html}</tr>
                </thead>
                <tbody>{body_html}</tbody>
            </table>
        </div>
        <style>
            table td, table th {{ padding:10px 12px; border-bottom:1px solid #E6ECF3; vertical-align:top; }}
            table tbody tr:nth-child(even) td {{ background:#FBFCFE; }}
            table tbody tr:hover td {{ background:#F2F6FF; }}
        </style>
        """,
        unsafe_allow_html=True
    )


def make_age_group_table(age_series):
    age_numeric = pd.to_numeric(age_series, errors="coerce").dropna()
    if age_numeric.empty:
        return pd.DataFrame()

    bins = [0, 20, 22, 24, 26, 29, 34, 39, 49, 150]
    labels = ["Moins de 20 ans", "20-21 ans", "22-23 ans", "24-25 ans", "26-29 ans", "30-34 ans", "35-39 ans", "40-49 ans", "50 ans et plus"]
    grouped = pd.cut(age_numeric, bins=bins, labels=labels, right=False)
    out = grouped.value_counts().reindex(labels).dropna().reset_index()
    out.columns = ["Modalité", "N"]
    out = out[out["N"] > 0].copy()
    out["Pourcentage"] = out["N"] / out["N"].sum() * 100
    return out.reset_index(drop=True)


def make_diploma_faculty_table(data, diplome_col, fac_col, top_n=None):
    if diplome_col is None or diplome_col not in data.columns:
        return pd.DataFrame()
    temp = data[[diplome_col] + ([fac_col] if fac_col and fac_col in data.columns else [])].copy()
    temp[diplome_col] = temp[diplome_col].map(clean_response_value)
    if fac_col and fac_col in temp.columns:
        temp[fac_col] = temp[fac_col].map(clean_response_value)
    else:
        temp["Faculté / Institut"] = "Non disponible"
        fac_col = "Faculté / Institut"
    temp = temp.dropna(subset=[diplome_col])
    if temp.empty:
        return pd.DataFrame()

    rows = []
    total = len(temp)
    grouped = temp.groupby([diplome_col, fac_col], dropna=False).size().reset_index(name="N")
    grouped["Pourcentage"] = grouped["N"] / total * 100
    grouped = grouped.sort_values(["N", diplome_col], ascending=[False, True])
    for _, row in grouped.iterrows():
        rows.append({
            "Intitulé diplôme": row[diplome_col],
            "Faculté / Institut": row[fac_col] if pd.notna(row[fac_col]) else "Non renseigné",
            "N": int(row["N"]),
            "Pourcentage": float(row["Pourcentage"]),
        })
    out = pd.DataFrame(rows)
    if top_n is not None:
        out = out.head(top_n).copy()
    return out.reset_index(drop=True)


def demographic_bar_chart(freq, title, orientation="h", height=430):
    if freq.empty:
        st.warning(f"Aucune donnée disponible pour {title}.")
        return
    plot_df = freq.copy()
    if orientation == "h":
        plot_df = plot_df.sort_values("Pourcentage", ascending=True)
        fig = px.bar(
            plot_df,
            x="Pourcentage",
            y="Modalité",
            orientation="h",
            text="Pourcentage",
            color="Pourcentage",
            color_continuous_scale=[[0, "#EAF2FF"], [0.5, "#7FA6D9"], [1, USJ_BLUE]],
            hover_data={"N": True, "Pourcentage": ":.2f"},
            title=title
        )
        fig.update_layout(xaxis_title="Pourcentage", yaxis_title="")
    else:
        fig = px.bar(
            plot_df,
            x="Modalité",
            y="Pourcentage",
            text="Pourcentage",
            color="Pourcentage",
            color_continuous_scale=[[0, "#EAF2FF"], [0.5, "#7FA6D9"], [1, USJ_BLUE]],
            hover_data={"N": True, "Pourcentage": ":.2f"},
            title=title
        )
        fig.update_layout(xaxis_title="", yaxis_title="Pourcentage")
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside", marker_line_color="white", marker_line_width=1)
    fig.update_layout(coloraxis_showscale=False, margin=dict(l=30, r=70, t=70, b=50))
    theme_layout(fig, height=height, showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def page_demographics():
    section_header(
        "Profil des répondants selon le genre, l’âge, le campus, la faculté ou institut, le niveau et l’intitulé du diplôme."
    )

    selected_year, data_demo, original_demo = get_single_year_context("demographics")

    if data_demo.empty:
        st.warning("Aucune donnée disponible pour l’année et les filtres sélectionnés.")
        return

    genre_col = resolve_first_existing_column(data_demo, ["Genre"])
    age_col = resolve_first_existing_column(data_demo, ["Age", "Âge"])
    fac_col = resolve_first_existing_column(data_demo, ["Faculté_Institut", "Faculté_Institut_g", "Faculté", "Institut"])
    campus_col = resolve_first_existing_column(data_demo, ["Campus", "campus", "Campus_g", "Campus principal", "Campus_principal", "Site", "site"])
    niveau_col = resolve_first_existing_column(data_demo, ["Niveau", "Niveau_Lib"])
    diplome_col = resolve_first_existing_column(data_demo, ["Intitulé Diplôme", "Intitulé_Diplôme", "Intitulé Diplome", "Diplôme", "Intitule Diplome"])

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        insight_card("Année affichée", selected_year, "Analyse non agrégée", USJ_BLUE)
    with k2:
        insight_card("Répondants", len(data_demo), "Base filtrée", USJ_GREEN)
    with k3:
        fac_n = data_demo[fac_col].map(clean_response_value).dropna().nunique() if fac_col else 0
        insight_card("Facultés / Instituts", fac_n, "Modalités observées", USJ_BLUE_2)
    with k4:
        campus_n = data_demo[campus_col].map(clean_response_value).dropna().nunique() if campus_col else 0
        insight_card("Campus", campus_n, "Modalités observées", USJ_ORANGE)
    with k5:
        diplome_n = data_demo[diplome_col].map(clean_response_value).dropna().nunique() if diplome_col else 0
        insight_card("Diplômes", diplome_n, "Intitulés distincts", USJ_GOLD)

    st.markdown("<br>", unsafe_allow_html=True)

    genre_freq = make_frequency_table(data_demo, genre_col)
    age_numeric = pd.to_numeric(data_demo[age_col], errors="coerce") if age_col else pd.Series(dtype=float)
    age_group_freq = make_age_group_table(age_numeric) if age_col else pd.DataFrame()
    fac_freq = make_frequency_table(data_demo, fac_col, top_n=18, include_other=False)
    campus_freq = make_frequency_table(data_demo, campus_col)
    niveau_freq = make_frequency_table(data_demo, niveau_col)
    diplome_fac_table = make_diploma_faculty_table(data_demo, diplome_col, fac_col)

    c_left, c_right = st.columns([1, 1])

    with c_left:
        if not genre_freq.empty:
            fig_genre = px.pie(
                genre_freq,
                names="Modalité",
                values="N",
                hole=0.55,
                color_discrete_sequence=PLOTLY_SEQ,
                title="Répartition des répondants par genre"
            )
            fig_genre.update_traces(
                textposition="inside",
                textinfo="percent+label",
                hovertemplate="%{label}<br>N=%{value}<br>%{percent}<extra></extra>"
            )
            theme_layout(fig_genre, height=430, showlegend=True)
            st.plotly_chart(fig_genre, use_container_width=True, config={"displayModeBar": False})
        else:
            st.warning("Aucune donnée disponible pour le genre.")

    with c_right:
        if not age_group_freq.empty:
            plot_age = age_group_freq.copy()
            fig_age = px.bar(
                plot_age,
                x="Modalité",
                y="Pourcentage",
                text="Pourcentage",
                color="Pourcentage",
                color_continuous_scale=[[0, "#EAF2FF"], [0.5, "#7FA6D9"], [1, USJ_BLUE]],
                hover_data={"N": True, "Pourcentage": ":.2f"},
                title="Distribution de l’âge des répondants"
            )
            fig_age.update_traces(
                texttemplate="%{text:.2f}%",
                textposition="outside",
                marker_line_color="white",
                marker_line_width=1.2,
                cliponaxis=False
            )
            fig_age.update_layout(
                xaxis_title="Tranche d’âge",
                yaxis_title="Pourcentage des répondants",
                coloraxis_showscale=False,
                margin=dict(l=40, r=60, t=75, b=95)
            )
            fig_age.update_xaxes(tickangle=-25)
            theme_layout(fig_age, height=430, showlegend=False)
            st.plotly_chart(fig_age, use_container_width=True, config={"displayModeBar": False})
            st.markdown(
                f"""
                <div style='background:#F7F9FC;border-left:6px solid {USJ_BLUE};border-radius:14px;padding:12px 16px;margin-top:-6px;'>
                    <b>Âge moyen :</b> {safe_num(age_numeric.mean(), 1)} ans &nbsp; | &nbsp; <b>Âge médian :</b> {safe_num(age_numeric.median(), 1)} ans
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.warning("Aucune donnée numérique disponible pour l’âge.")

    st.divider()

    if campus_col:
        demographic_bar_chart(campus_freq, "Répartition par campus", orientation="h", height=max(360, 38 * len(campus_freq)))
        st.divider()

    c_fac, c_niveau = st.columns([1.35, 1])
    with c_fac:
        demographic_bar_chart(fac_freq, "Répartition par faculté / institut", orientation="h", height=max(470, 30 * len(fac_freq)))

    with c_niveau:
        demographic_bar_chart(niveau_freq, "Répartition par niveau", orientation="v", height=470)

    st.divider()

    st.markdown(f"<h3 style='color:{USJ_BLUE};'>Tableaux démographiques détaillés</h3>", unsafe_allow_html=True)
    summary_box(
        """
        Les tableaux ci-dessous remplacent le graphique des intitulés de diplôme afin de permettre une lecture plus précise.
        Les tableaux de fréquences sont triés automatiquement du pourcentage le plus élevé au plus faible, sauf l’âge qui est présenté selon l’ordre naturel des tranches. Pour les diplômes, la faculté ou l’institut associé est affiché à côté de chaque intitulé.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    t1, t2 = st.columns([1, 1])
    with t1:
        render_professional_frequency_table(
            genre_freq,
            "Genre des répondants",
            "Effectifs et pourcentages calculés sur les réponses valides."
        )
    with t2:
        render_professional_frequency_table(
            age_group_freq,
            "Âge des répondants par tranche",
            "Les pourcentages sont calculés sur les âges valides. Le tableau est trié selon l’ordre naturel des tranches d’âge.",
            show_rank=False,
            sort_by_frequency=False
        )

    if campus_col:
        render_professional_frequency_table(
            campus_freq,
            "Campus",
            "Répartition par campus dans l’année sélectionnée."
        )

    t3, t4 = st.columns([1.2, 1])
    with t3:
        render_professional_frequency_table(
            fac_freq,
            "Faculté / Institut",
            "Tableau trié du poids le plus élevé au plus faible."
        )
    with t4:
        render_professional_frequency_table(
            niveau_freq,
            "Niveau d’études",
            "Répartition par niveau dans l’année sélectionnée."
        )

    render_professional_frequency_table(
        diplome_fac_table,
        "Intitulés de diplôme avec faculté / institut associé",
        "Chaque ligne correspond à un couple diplôme + faculté/institut, trié du plus fréquent au moins fréquent."
    )


# =====================================================
# Page 5 - Results of all questions before KPI calculation
# =====================================================

DEMOGRAPHIC_FIELDS = {
    "Genre": ["Genre"],
    "Age": ["Age", "Âge"],
    "Faculté / Institut": ["Faculté_Institut", "Faculté_Institut_g", "Faculté", "Institut"],
    "Campus": ["Campus", "campus", "Campus_g", "Campus principal", "Campus_principal", "Site", "site"],
    "Niveau": ["Niveau", "Niveau_Lib"],
    "Intitulé Diplôme": ["Intitulé Diplôme", "Intitulé_Diplôme", "Intitulé Diplome", "Intitule Diplome", "Diplôme", "Diplome"],
}

ALL_SURVEY_SECTION_NUMBERS = {
    "Profil des répondants": "DEMOGRAPHICS",
    "Satisfaction dans l’expérience académique": [1, 2],
    "Politique d’accompagnement": [3, 4],
    "Développement des compétences et mobilité internationale": [5, 6, 7],
    "Plateforme Alumni et expérience de stage": [8, 9],
    "Apprentissage de l’anglais": [10, 11],
    "Service de l’insertion professionnelle de l’USJ": [12, 13, 14, 15],
    "Perspectives d’avenir": [16, 17, 18, 19, 20, 21, 22, 23],
    "Évaluation des services, des infrastructures et de la satisfaction globale à l’USJ": list(range(24, 44)),
    "Financement des études à l’USJ": [44, 45, 46],
    "Propositions et commentaires": [47],
}


def extract_question_number(col_name):
    text = str(col_name).strip()
    match = re.match(r"^\s*(\d+)", text)
    if match:
        return int(match.group(1))
    return None


def find_existing_demographic_columns(data):
    found = {}
    normalized_cols = {normalize_question_key(col): col for col in data.columns}

    for display_name, possible_cols in DEMOGRAPHIC_FIELDS.items():
        selected_col = None
        for col in possible_cols:
            if col in data.columns:
                selected_col = col
                break
            norm_col = normalize_question_key(col)
            if norm_col in normalized_cols:
                selected_col = normalized_cols[norm_col]
                break
        if selected_col is not None:
            found[display_name] = selected_col

    return found


def get_columns_for_all_questions_section(original_data, section_name):
    section_spec = ALL_SURVEY_SECTION_NUMBERS.get(section_name)

    if section_spec == "DEMOGRAPHICS":
        return find_existing_demographic_columns(original_data)

    selected_numbers = set(section_spec)
    cols = []

    for col in original_data.columns:
        col_str = str(col).strip()

        if should_exclude_question_from_presentation(col_str):
            continue

        if col_str in get_excluded_non_question_columns():
            continue

        if col_str.startswith("Score "):
            continue

        q_number = extract_question_number(col_str)
        if q_number in selected_numbers:
            cols.append(col_str)

    def sort_key(col):
        qn = extract_question_number(col)
        return (qn if qn is not None else 9999, str(col))

    cols = sorted(cols, key=sort_key)
    return {clean_other_question_label(col): col for col in cols}


def build_simple_distribution(data, col):
    if col not in data.columns:
        return pd.DataFrame()

    s = data[col].map(clean_response_value).dropna()

    if s.empty:
        return pd.DataFrame()

    dist = s.value_counts().reset_index()
    dist.columns = ["Réponse", "N"]
    dist["Pourcentage"] = dist["N"] / dist["N"].sum() * 100
    return sort_likert_responses(dist, "Réponse")


def build_simple_year_distribution(original_data, coded_data, col):
    if col not in original_data.columns or "Year" not in coded_data.columns:
        return pd.DataFrame()

    temp = pd.DataFrame({
        "Année": coded_data["Year"].astype(str),
        "Réponse": original_data.loc[coded_data.index, col].map(clean_response_value)
    }).dropna(subset=["Réponse"])

    if temp.empty:
        return pd.DataFrame()

    dist = temp.groupby(["Année", "Réponse"]).size().reset_index(name="N")
    dist["Pourcentage"] = dist.groupby("Année")["N"].transform(lambda x: x / x.sum() * 100)
    return dist




def normalize_response_label_for_kpi(value):
    """Normalize response labels to detect positive answers across satisfaction and agreement scales."""
    if pd.isna(value):
        return ""
    import unicodedata
    text = str(value).strip().replace("\u00a0", " ")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = text.replace("’", "'")
    text = re.sub(r"\s+", " ", text).strip()
    return text


POSITIVE_SCALE_RESPONSES = {
    # Satisfaction scale, feminine and masculine
    "satisfaisante",
    "tres satisfaisante",
    "satisfaisant",
    "tres satisfaisant",
    "satisfait",
    "tres satisfait",
    "satisfaite",
    "tres satisfaite",

    # Agreement scale
    "d'accord",
    "tout a fait d'accord",

    # Utility / usefulness scale used in some questions
    "plutot oui",
    "tout a fait",
    "oui, suffisamment",
    "oui et j'ai beaucoup appris",
    "oui et j'ai bien appris",
}

NEGATIVE_SCALE_RESPONSES = {
    # Satisfaction scale
    "insatisfaisante",
    "tres insatisfaisante",
    "insatisfaisant",
    "tres insatisfaisant",
    "insatisfait",
    "tres insatisfait",
    "insatisfaite",
    "tres insatisfaite",

    # Agreement scale
    "pas d'accord",
    "pas du tout d'accord",

    # Utility / usefulness scale used in some questions
    "plutot non",
    "pas du tout",
    "oui, mais pas suffisamment",
    "non",
    "oui mais j'ai peu appris",
}


SCALE_SIGNATURE_GROUPS = [
    {
        "positive": {"satisfaisante", "tres satisfaisante", "satisfaisant", "tres satisfaisant", "satisfait", "tres satisfait", "satisfaite", "tres satisfaite"},
        "negative": {"insatisfaisante", "tres insatisfaisante", "insatisfaisant", "tres insatisfaisant", "insatisfait", "tres insatisfait", "insatisfaite", "tres insatisfaite"},
        "label": "Satisfaction positive",
        "subtitle": "Satisfait(e) + très satisfait(e)"
    },
    {
        "positive": {"d'accord", "tout a fait d'accord"},
        "negative": {"pas d'accord", "pas du tout d'accord"},
        "label": "Accord positif",
        "subtitle": "D’accord + tout à fait d’accord"
    },
    {
        "positive": {"plutot oui", "tout a fait"},
        "negative": {"plutot non", "pas du tout"},
        "label": "Réponses positives",
        "subtitle": "Plutôt oui + tout à fait"
    },
    {
        "positive": {"oui, suffisamment"},
        "negative": {"oui, mais pas suffisamment", "non"},
        "label": "Formation suffisante",
        "subtitle": "Oui, suffisamment"
    },
]


def get_positive_scale_summary(dist):
    """Return positive percentage/frequency only for recognized scale questions.

    The original response distribution remains unchanged. This helper only adds an
    additional KPI when the response modalities clearly correspond to a satisfaction,
    agreement, usefulness, or sufficiency scale.
    """
    if dist is None or dist.empty or "Réponse" not in dist.columns or "N" not in dist.columns:
        return None

    temp = dist.copy()
    temp["_norm"] = temp["Réponse"].map(normalize_response_label_for_kpi)
    present = set(temp["_norm"].dropna().tolist())

    for signature in SCALE_SIGNATURE_GROUPS:
        has_positive = len(present.intersection(signature["positive"])) > 0
        has_negative = len(present.intersection(signature["negative"])) > 0
        if has_positive and has_negative:
            pos_n = int(temp.loc[temp["_norm"].isin(signature["positive"]), "N"].sum())
            total_n = int(temp["N"].sum())
            pos_pct = pos_n / total_n * 100 if total_n > 0 else np.nan
            return {
                "label": signature["label"],
                "subtitle": signature["subtitle"],
                "N positif": pos_n,
                "N total": total_n,
                "Pourcentage positif": pos_pct,
            }

    return None


def render_positive_scale_kpi(positive_summary):
    """Render an attractive KPI card for total positive answers."""
    if not positive_summary:
        return

    pct = positive_summary.get("Pourcentage positif", np.nan)
    pos_n = positive_summary.get("N positif", 0)
    total_n = positive_summary.get("N total", 0)
    label = positive_summary.get("label", "Réponses positives")
    subtitle = positive_summary.get("subtitle", "Total des réponses positives")
    color = kpi_color_percentage(pct)

    st.markdown(
        f"""
        <div style='
            background:linear-gradient(135deg, #FFFFFF 0%, #F7F9FC 100%);
            border:1px solid #DDE5F0;
            border-left:8px solid {color};
            border-radius:20px;
            padding:18px 20px;
            margin:0 0 14px 0;
            box-shadow:0 6px 18px rgba(0,0,0,0.06);
            font-family:Candara, Arial, sans-serif;
        '>
            <div style='font-size:14px;font-weight:900;color:{USJ_TEXT};margin-bottom:6px;'>{html_escape(label)}</div>
            <div style='display:flex;align-items:flex-end;gap:14px;flex-wrap:wrap;'>
                <div style='font-size:38px;font-weight:900;color:{color};line-height:1;'>{safe_pct(pct)}</div>
                <div style='font-size:18px;font-weight:900;color:{USJ_BLUE};line-height:1.25;'>{int(pos_n):,} / {int(total_n):,}</div>
            </div>
            <div style='font-size:13px;color:#667085;margin-top:8px;'>{html_escape(subtitle)}</div>
        </div>
        """.replace(",", " "),
        unsafe_allow_html=True
    )


def get_main_question_group_header(question_col):
    """Return the main questionnaire wording that should appear before grouped sub-items."""
    q_norm = normalize_question_key(question_col)

    if q_norm.startswith("14_") or q_norm.startswith("14-"):
        return {
            "code": "14",
            "title": "14- Avez-vous participé aux workshops organisés par le Service ? Si oui, dans quelle mesure les avez-vous trouvés utiles ?",
            "subtitle": "Les résultats ci-dessous présentent l’utilité perçue de chacun des workshops du Service de l’insertion professionnelle."
        }

    if q_norm.startswith("28_") or q_norm.startswith("28-"):
        return {
            "code": "28",
            "title": "28- Comment évaluez-vous la qualité des services suivants offerts par l’USJ ?",
            "subtitle": "Les résultats ci-dessous détaillent l’évaluation de chaque service proposé par l’USJ."
        }

    if q_norm.startswith("29_") or q_norm.startswith("29-"):
        return {
            "code": "29",
            "title": "29- Évaluez chacun des aspects suivants de votre expérience de vie étudiante à l’USJ :",
            "subtitle": "Les résultats ci-dessous détaillent les différents aspects de l’expérience de vie étudiante."
        }

    return None


def render_main_question_group_header(group_info):
    """Display the main question before its detailed sub-questions."""
    if not group_info:
        return

    st.markdown(
        f"""
        <div style='
            background:linear-gradient(135deg, #F7F9FC 0%, #EEF4FF 100%);
            border:1px solid #DDE5F0;
            border-left:8px solid {USJ_BLUE};
            border-radius:20px;
            padding:20px 22px;
            margin:28px 0 14px 0;
            box-shadow:0 6px 18px rgba(0,27,117,0.07);
            font-family:Candara, Arial, sans-serif;
        '>
            <div style='font-size:13px;font-weight:900;color:#667085;margin-bottom:6px;'>Question principale</div>
            <div style='font-size:23px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(group_info['title'])}</div>
            <div style='font-size:14px;color:#5F6B7A;margin-top:8px;'>{html_escape(group_info['subtitle'])}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_all_questions_single_result(question_label, question_col, original_filtered, total_n, coded_filter_data=None):
    """Render one complete descriptive result block for a question within the selected section.

    Conditional questions use the applicable denominator only. Example: 4a and 4b
    questions are calculated only among respondents who answered Oui to Q4.
    """
    if question_col not in df_original.columns and question_col not in original_filtered.columns:
        return

    if coded_filter_data is not None:
        selected_series, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(
            df_original,
            coded_filter_data,
            question_col
        )
        valid_series = selected_series.dropna()
        eligible_n = int(len(eligible_index))
        valid_n = int(valid_series.shape[0])
        missing_n = int(selected_series.isna().sum()) if eligible_n > 0 else 0
        missing_pct = missing_n / eligible_n * 100 if eligible_n > 0 else np.nan
        modalities_n = int(valid_series.nunique()) if valid_n > 0 else 0
        base_label = "Base applicable" if parent_col else "Base filtrée"
        base_subtitle = "Répondants concernés" if parent_col else "Répondants sélectionnés"
        base_n = eligible_n
        dependency_label = clean_other_question_label(parent_col) if parent_col else None

        if valid_series.empty:
            dist = pd.DataFrame()
        else:
            dist = valid_series.value_counts().reset_index()
            dist.columns = ["Réponse", "N"]
            dist["Pourcentage"] = dist["N"] / dist["N"].sum() * 100
    else:
        if question_col not in original_filtered.columns:
            return
        dist = build_simple_distribution(original_filtered, question_col)
        valid_n = int(original_filtered[question_col].map(clean_response_value).dropna().shape[0])
        missing_n = int(total_n - valid_n)
        missing_pct = missing_n / total_n * 100 if total_n > 0 else np.nan
        modalities_n = int(original_filtered[question_col].map(clean_response_value).dropna().nunique())
        base_label = "Base filtrée"
        base_subtitle = "Répondants sélectionnés"
        base_n = int(total_n)
        parent_col = None
        non_applicable_n = 0
        dependency_label = None

    condition_html = ""
    if parent_col:
        condition_html = (
            f"<div style='font-size:13px;color:#667085;margin-top:8px;'>"
            f"Question conditionnelle liée à : <b>{html_escape(dependency_label)}</b>"
            f"</div>"
            f"<div style='font-size:13px;color:#667085;margin-top:4px;'>"
            f"Non applicables exclus du dénominateur : <b>{int(non_applicable_n):,}</b>"
            f"</div>"
        ).replace(',', ' ')

    st.markdown(
        f"""
        <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 12px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
            <div style='font-size:13px;font-weight:800;color:#667085;margin-bottom:6px;'>Question / variable</div>
            <div style='font-size:20px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(question_label)}</div>
            <div style='font-size:13px;color:#667085;margin-top:8px;'>Variable Excel : {html_escape(question_col)}</div>
            {condition_html}
        </div>
        """,
        unsafe_allow_html=True
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        insight_card(base_label, base_n, base_subtitle, USJ_BLUE_2)
    with m2:
        insight_card("N valide", valid_n, "Réponses non manquantes", USJ_GREEN if valid_n > 0 else USJ_RED)
    with m3:
        insight_card("Données manquantes", safe_pct(missing_pct), "Dans la base applicable" if parent_col else "Dans la base filtrée", USJ_ORANGE if pd.notna(missing_pct) and missing_pct > 10 else USJ_GREEN)
    with m4:
        insight_card("Modalités", modalities_n, "Réponses distinctes", USJ_GOLD)

    if dist.empty:
        st.warning("Aucune réponse valide disponible pour cette question avec les filtres sélectionnés.")
        return

    if modalities_n > 30:
        display_dist = dist.sort_values("N", ascending=False).head(30).copy()
        display_dist["Pourcentage"] = display_dist["Pourcentage"].map(lambda x: f"{x:.2f}%")
        st.markdown(f"<h4 style='color:{USJ_BLUE};'>Réponses les plus fréquentes</h4>", unsafe_allow_html=True)
        st.dataframe(display_dist, use_container_width=True, hide_index=True)
        return

    dist_ordered = sort_likert_responses(dist, "Réponse")
    dist_chart = dist_ordered.iloc[::-1].copy()
    fig = px.bar(
        dist_chart,
        x="Pourcentage",
        y="Réponse",
        orientation="h",
        text="Pourcentage",
        color="Pourcentage",
        color_continuous_scale=[[0, "#EAF2FF"], [0.5, "#7FA6D9"], [1, USJ_BLUE]],
        hover_data={"N": True, "Pourcentage": ":.2f"},
        title="Distribution des réponses"
    )
    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        marker_line_color="white",
        marker_line_width=1,
        cliponaxis=False
    )
    fig.update_layout(
        xaxis_title="Pourcentage des réponses valides",
        yaxis_title="",
        coloraxis_showscale=False,
        margin=dict(l=40, r=80, t=75, b=45)
    )
    theme_layout(fig, height=max(390, 38 * len(dist_chart)), showlegend=False)

    positive_summary = get_positive_scale_summary(dist)

    chart_col, table_col = st.columns([1.55, 1])
    with chart_col:
        st.plotly_chart(
            fig,
            use_container_width=True,
            config={"displayModeBar": False},
            key=f"all_questions_chart_{re.sub(r'[^A-Za-z0-9_]+', '_', str(question_col))}"
        )

    with table_col:
        if positive_summary:
            render_positive_scale_kpi(positive_summary)
        display_dist = sort_likert_responses(dist, "Réponse").copy()
        display_dist["Pourcentage"] = display_dist["Pourcentage"].map(lambda x: f"{x:.2f}%")
        st.markdown(f"<h4 style='color:{USJ_BLUE}; margin-top:0;'>Tableau des fréquences</h4>", unsafe_allow_html=True)
        st.dataframe(display_dist, use_container_width=True, hide_index=True)

    top_dist = dist.sort_values("Pourcentage", ascending=False).iloc[0]
    conditional_note = " Cette lecture est calculée uniquement sur la base applicable à la question conditionnelle." if parent_col else ""
    st.markdown(
        f"""
        <div style='background:#F7F9FC;border-left:6px solid {USJ_BLUE};border-radius:14px;padding:12px 16px;margin-top:4px;margin-bottom:8px;'>
            <b>Lecture descriptive :</b> la modalité la plus fréquente est <b>{html_escape(top_dist['Réponse'])}</b>,
            avec <b>{top_dist['Pourcentage']:.2f}%</b> des réponses valides.{conditional_note}
        </div>
        """,
        unsafe_allow_html=True
    )

def render_q20_general_yes_chart(original_data, coded_filter_data):
    """Vue générale des 10 canaux Q20, sur la même base applicable issue de Q17."""
    channels = [
        ("20_a-", "Service de l’insertion professionnelle de l’USJ"),
        ("20_b-", "Institution USJ / enseignants"),
        ("20_c-", "Réseau des anciens – Plateforme AlumniUSJ"),
        ("20_d-", "Stage ou autre formation post-diplôme"),
        ("20_e-", "Démarche spontanée, envoi de CV"),
        ("20_f-", "Participation à des concours USJ"),
        ("20_g-", "Participation à des concours publics"),
        ("20_h-", "Agence de recrutement/ Services de recrutement/ Portails de recrutement"),
        ("20_i-", "Journaux, internet ou réseaux sociaux"),
        ("20_j-", "Relations personnelles et familiales"),
    ]
    found = []
    for prefix, label in channels:
        col = find_column_by_prefix(original_data.columns, [prefix])
        if col is not None:
            found.append((prefix, label, col))
    if not found:
        st.warning("Aucune colonne Q20_a à Q20_j n’a été détectée.")
        return
    first_col = found[0][2]
    _, eligible_index, _, _ = get_applicable_response_series(original_data, coded_filter_data, first_col)
    base_n = int(len(eligible_index))
    if base_n == 0:
        st.warning("La base applicable Q20 est nulle pour la sélection active.")
        return
    rows = []
    for _, label, col in found:
        responses = original_data.loc[eligible_index, col].map(clean_response_value)
        yes_n = int(responses.map(is_yes_response).fillna(False).sum())
        rows.append({"Canal": label, "Oui (%)": yes_n / base_n * 100, "N Oui": yes_n, "Base": base_n})
    summary = pd.DataFrame(rows).sort_values("Oui (%)", ascending=True).reset_index(drop=True)
    summary["Étiquette"] = summary["Oui (%)"].map(lambda x: f"{x:.2f}%")
    st.markdown(f"""
    <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
      <div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Vue générale</div>
      <div style='font-size:22px;font-weight:900;color:{USJ_BLUE};'>Canaux d’accès à votre emploi actuel</div>
      <div style='font-size:14px;color:#667085;margin-top:8px;'>Pourcentage de réponses « Oui » par canal, sur la base commune <b>N = {base_n}</b>.</div>
    </div>""", unsafe_allow_html=True)
    fig = px.bar(summary, x="Oui (%)", y="Canal", orientation="h", text="Étiquette", color="Oui (%)",
                 color_continuous_scale=[[0,"#EAF2FF"],[0.5,"#7FA6D9"],[1,USJ_BLUE]],
                 custom_data=["N Oui","Base"], title=f"Canaux d’accès à votre emploi actuel – réponses « Oui » (N = {base_n})")
    fig.update_traces(texttemplate="%{text}", textposition="outside", cliponaxis=False,
                      hovertemplate="<b>%{y}</b><br>Oui : %{x:.2f}%<br>N Oui : %{customdata[0]}<br>Base : %{customdata[1]}<extra></extra>")
    fig.update_layout(xaxis_title="Pourcentage de réponses « Oui »", yaxis_title="", coloraxis_showscale=False,
                      margin=dict(l=390,r=90,t=75,b=50))
    max_yes_pct = float(summary["Oui (%)"].max())
    x_axis_max = min(100.0, max_yes_pct * 1.12)
    fig.update_xaxes(range=[0, x_axis_max], ticksuffix="%", showgrid=False, zeroline=False)
    fig.update_yaxes(automargin=True)
    theme_layout(fig, height=max(560,48*len(summary)+160), showlegend=False)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)

    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar":False}, key="q20_general_yes_chart")


def render_q28_services_positive_summary(original_data, coded_filter_data):
    """Vue générale Q28 : toutes les modalités observées de l’échelle, dans l’ordre Likert."""
    services = [
        ("28_a-", "Processus d’admission"),
        ("28_b-", "Service d'aide psychologique"),
        ("28_c-", "Service de l’insertion professionnelle"),
        ("28_d-", "Service étudiant d’information et d’orientation"),
        ("28_e-", "Service social"),
        ("28_f-", "Service de la vie étudiante"),
        ("28_g-", "USJ en mission"),
        ("28_h-", "O7"),
        ("28_i-", "Service du sport"),
        ("28_j-", "Service de soins (Centre de soins dentaires, …)"),
        ("28_k-", "Aumônerie et pastorale"),
    ]

    rows = []
    response_labels = []
    for prefix, service_label in services:
        col = find_column_by_prefix(original_data.columns, [prefix])
        if col is None:
            continue
        responses, _, _, _ = get_applicable_response_series(original_data, coded_filter_data, col)
        valid = responses.dropna().astype(str).str.strip()
        valid = valid[valid.ne("")]
        valid_n = int(len(valid))
        if valid_n == 0:
            continue
        counts = valid.value_counts()
        for response, n in counts.items():
            response = str(response).strip()
            if response not in response_labels:
                response_labels.append(response)
            rows.append({
                "Service": service_label,
                "Réponse": response,
                "N": int(n),
                "N valide": valid_n,
                "Pourcentage": int(n) / valid_n * 100,
            })

    long_df = pd.DataFrame(rows)
    if long_df.empty:
        st.warning("Aucune donnée exploitable n’a été détectée pour les services de la question 28.")
        return

    # Reprendre exactement la hiérarchie Likert déjà utilisée dans les figures détaillées.
    order_df = pd.DataFrame({"Réponse": response_labels})
    ordered_df = sort_likert_responses(order_df, "Réponse")
    response_order = ordered_df["Réponse"].tolist()
    # Toute modalité non reconnue par la fonction Likert reste incluse à la fin,
    # ce qui garantit que les 5 réponses réellement présentes sont toutes affichées.
    for response in response_labels:
        if response not in response_order:
            response_order.append(response)

    service_order = [label for _, label in services if label in set(long_df["Service"])]
    # Affichage de haut en bas dans l’ordre du questionnaire.
    y_order = list(reversed(service_order))

    # Couleurs cohérentes avec les figures détaillées; fallback pour la 5e modalité si nécessaire.
    fallback_colors = [USJ_GREEN, USJ_BLUE_2, "#AEB8C4", USJ_RED, USJ_DARK_RED, "#8A94A6"]
    response_colors = {}
    for i, response in enumerate(response_order):
        response_colors[response] = RESPONSE_COLORS.get(response, fallback_colors[i % len(fallback_colors)])

    st.markdown(
        f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
        <div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Vue générale</div>
        <div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>28- Comment évaluez-vous la qualité des services suivants offerts par l’USJ ?</div>
        <div style='font-size:14px;color:#667085;margin-top:8px;'>Toutes les modalités de l’échelle sont affichées dans une seule barre empilée par service. L’ordre de la légende est identique à l’ordre des segments de la barre.</div>
        </div>""",
        unsafe_allow_html=True,
    )

    fig = go.Figure()
    for response in response_order:
        part = long_df[long_df["Réponse"] == response].set_index("Service").reindex(y_order).reset_index()
        part["Pourcentage"] = part["Pourcentage"].fillna(0.0)
        part["N"] = part["N"].fillna(0).astype(int)
        part["N valide"] = part["N valide"].fillna(0).astype(int)
        text_values = [f"{pct:.1f}%" if pct > 0 else "" for pct in part["Pourcentage"]]
        color = response_colors[response]
        fig.add_trace(go.Bar(
            y=part["Service"],
            x=part["Pourcentage"],
            name=response,
            orientation="h",
            marker=dict(color=color),
            text=text_values,
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(family="Candara, Arial", size=13, color="white"),
            customdata=part[["N", "N valide"]].to_numpy(),
            hovertemplate=(
                "<b>%{y}</b><br>" + response + ": %{x:.2f}%"
                + "<br>n = %{customdata[0]}"
                + "<br>N valide = %{customdata[1]}<extra></extra>"
            ),
            legendrank=response_order.index(response),
        ))

    fig.update_layout(
        barmode="stack",
        title=dict(text="Évaluation de la qualité des services de l’USJ", font=dict(size=22, color=USJ_BLUE)),
        xaxis_title="Pourcentage des réponses valides",
        yaxis_title="",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            traceorder="normal",
            font=dict(family="Candara, Arial", size=13),
        ),
        margin=dict(l=390, r=70, t=120, b=55),
        uniformtext_minsize=13,
        uniformtext_mode="show",
        font=dict(family="Candara, Arial", color=USJ_TEXT),
    )
    fig.update_xaxes(range=[0, 100], ticksuffix="%", dtick=20, showgrid=False, zeroline=False)
    fig.update_yaxes(automargin=True, showgrid=False, categoryorder="array", categoryarray=y_order)
    theme_layout(fig, height=max(650, 52 * len(y_order) + 190), showlegend=True)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
        key="q28_services_full_scale_summary",
    )


def render_q29_student_life_positive_summary(original_data, coded_filter_data):
    """Vue générale Q29 : une barre empilée Très satisfaisante + Satisfaisante par aspect."""
    aspects = [
        ("29_a-", "Activités organisées par la pastorale / l’Aumônerie"),
        ("29_b-", "Activités sociales par campus / Événements et clubs étudiants"),
        ("29_c-", "Vie sur le campus, environnement et ambiance sociales"),
        ("29_d-", "Liberté d'expression et respect des croyances religieuses d’autrui"),
        ("29_e-", "Activités sportives"),
        ("29_f-", "Clubs étudiants"),
        ("29_g-", "Leadership et bénévolat (O7/USJ en mission)"),
        ("29_h-", "Activités du Service de la vie étudiante"),
    ]
    rows=[]
    for prefix, label in aspects:
        col=find_column_by_prefix(original_data.columns,[prefix])
        if col is None: continue
        responses,_,_,_=get_applicable_response_series(original_data,coded_filter_data,col)
        valid=responses.dropna(); valid_n=int(len(valid))
        if valid_n==0: continue
        normalized=valid.map(normalize_response_for_order)
        very=normalized.isin(["tres satisfaisante","tres satisfaisant","tres satisfait","tres satisfaite"])
        sat=normalized.isin(["satisfaisante","satisfaisant","satisfait","satisfaite"])
        very_n=int(very.sum()); sat_n=int(sat.sum()); pos_n=very_n+sat_n
        rows.append({"Aspect":label,"Très satisfaisante (%)":very_n/valid_n*100,"Satisfaisante (%)":sat_n/valid_n*100,"Total positif (%)":pos_n/valid_n*100,"N Très satisfaisante":very_n,"N Satisfaisante":sat_n,"N positif":pos_n,"N valide":valid_n})
    summary=pd.DataFrame(rows)
    if summary.empty:
        st.warning("Aucune donnée exploitable n’a été détectée pour les aspects de la question 29."); return
    summary=summary.sort_values("Total positif (%)",ascending=True).reset_index(drop=True)
    st.markdown(f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'><div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Vue générale</div><div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>29- Évaluez chacun des aspects suivants de votre expérience de vie étudiante à l’USJ :</div><div style='font-size:14px;color:#667085;margin-top:8px;'>Chaque barre présente séparément <b>Très satisfaisante</b> et <b>Satisfaisante</b>. Le total affiché à droite correspond à la somme des deux modalités.</div></div>""",unsafe_allow_html=True)
    fig=go.Figure()
    fig.add_trace(go.Bar(y=summary["Aspect"],x=summary["Très satisfaisante (%)"],name="Très satisfaisante",orientation="h",marker=dict(color=USJ_BLUE),customdata=summary[["N Très satisfaisante","N valide"]].to_numpy(),hovertemplate="<b>%{y}</b><br>Très satisfaisante : %{x:.2f}%<br>n = %{customdata[0]}<br>N valide = %{customdata[1]}<extra></extra>"))
    fig.add_trace(go.Bar(y=summary["Aspect"],x=summary["Satisfaisante (%)"],name="Satisfaisante",orientation="h",marker=dict(color="#86A9D8"),customdata=summary[["N Satisfaisante","N valide"]].to_numpy(),hovertemplate="<b>%{y}</b><br>Satisfaisante : %{x:.2f}%<br>n = %{customdata[0]}<br>N valide = %{customdata[1]}<extra></extra>"))
    for _,row in summary.iterrows():
        fig.add_annotation(x=float(row["Total positif (%)"]),y=row["Aspect"],text=f"<b>{row['Total positif (%)']:.2f}%</b>  <b>(n = {int(row['N positif'])})</b>",showarrow=False,xanchor="left",xshift=8,font=dict(family="Candara, Arial",size=15,color=USJ_BLUE),align="left")
    fig.update_layout(barmode="stack",title="Satisfaction positive des aspects de la vie étudiante : Très satisfaisante + Satisfaisante",xaxis_title="Pourcentage des réponses valides",yaxis_title="",legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="left",x=0,font=dict(size=13)),margin=dict(l=420,r=180,t=110,b=55))
    max_pct=float(summary["Total positif (%)"].max()); x_axis_max=min(100.0,max_pct*1.16)
    fig.update_xaxes(range=[0,x_axis_max],ticksuffix="%",showgrid=False,zeroline=False); fig.update_yaxes(automargin=True)
    theme_layout(fig,height=max(570,54*len(summary)+175),showlegend=True)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)

    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="q29_student_life_positive_summary")


def render_q12_stage_employment_summary(original_data, coded_filter_data):
    """Q12_a et Q12_b dans une figure commune, en conservant les 3 modalités originales."""
    items = [
        ("12_a-", "Stage"),
        ("12_b-", "Emploi"),
    ]

    question_data = []
    response_order = []

    for prefix, label in items:
        col = find_column_by_prefix(original_data.columns, [prefix])
        if col is None:
            continue

        responses, _, non_applicable_n, _ = get_applicable_response_series(
            original_data,
            coded_filter_data,
            col
        )
        valid = responses.dropna()
        valid_n = int(len(valid))
        if valid_n == 0:
            continue

        counts = valid.value_counts(dropna=False)
        rows = []
        for response_label, n in counts.items():
            response_text = str(response_label).strip()
            n = int(n)
            pct = n / valid_n * 100
            rows.append({
                "Question": label,
                "Réponse": response_text,
                "Pourcentage": pct,
                "N": n,
                "N valide": valid_n,
                "Non applicable": non_applicable_n,
            })
            if response_text not in response_order:
                response_order.append(response_text)

        question_data.extend(rows)

    chart_df = pd.DataFrame(question_data)
    if chart_df.empty:
        st.warning("Aucune donnée exploitable n’a été détectée pour les questions 12_a et 12_b.")
        return

    # Lorsque les deux questions ont exactement trois modalités, les trois réponses
    # originales sont conservées telles quelles. Aucun regroupement Oui/Non n'est fait.
    normalized_order = [normalize_response_for_order(x) for x in response_order]
    preferred = []
    for target in ["oui", "non", "ne sait pas", "je ne sais pas", "pas concerne", "pas concernee"]:
        for original, normalized in zip(response_order, normalized_order):
            if original not in preferred and normalized == target:
                preferred.append(original)
    for response in response_order:
        if response not in preferred:
            preferred.append(response)
    response_order = preferred

    palette = [USJ_BLUE, "#86A9D8", "#D8E4F5"]
    color_map = {
        response: palette[i % len(palette)]
        for i, response in enumerate(response_order)
    }

    st.markdown(
        f"""
        <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
            <div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Vue comparative</div>
            <div style='font-size:22px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Propositions du Service de l’insertion professionnelle</div>
            <div style='font-size:14px;color:#667085;margin-top:8px;'>Les questions <b>Stage</b> et <b>Emploi</b> sont présentées dans une même figure en conservant séparément les <b>trois modalités de réponse originales</b>.</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    fig = go.Figure()

    for response in response_order:
        part = chart_df[chart_df["Réponse"] == response].copy()
        # Ensure both Stage and Emploi have a position even if one modality is absent.
        part = part.set_index("Question").reindex(["Stage", "Emploi"]).reset_index()
        part["Pourcentage"] = part["Pourcentage"].fillna(0)
        part["N"] = part["N"].fillna(0).astype(int)
        part["N valide"] = part["N valide"].fillna(0).astype(int)

        text_values = [
            f"{pct:.2f}%<br>(n={n})" if pct >= 7 else ""
            for pct, n in zip(part["Pourcentage"], part["N"])
        ]

        fig.add_trace(go.Bar(
            y=part["Question"],
            x=part["Pourcentage"],
            name=response,
            orientation="h",
            marker=dict(color=color_map[response]),
            text=text_values,
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(size=17, color="white" if color_map[response] != "#D8E4F5" else USJ_BLUE),
            customdata=part[["N", "N valide"]].to_numpy(),
            hovertemplate=(
                "<b>%{y}</b><br>"
                + f"Réponse : <b>{response}</b><br>"
                + "Pourcentage : %{x:.2f}%<br>"
                + "n = %{customdata[0]}<br>"
                + "N valide = %{customdata[1]}"
                + "<extra></extra>"
            )
        ))

    fig.update_layout(
        barmode="stack",
        title="Stage et emploi proposés par le Service de l’insertion professionnelle",
        xaxis_title="Pourcentage des réponses valides",
        yaxis_title="",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0,
            font=dict(size=13)
        ),
        margin=dict(l=150, r=70, t=115, b=55),
        uniformtext_minsize=15,
        uniformtext_mode="hide"
    )
    fig.update_xaxes(
        range=[0, 100],
        ticksuffix="%",
        dtick=20,
        showgrid=False,
        zeroline=False
    )
    fig.update_yaxes(
        categoryorder="array",
        categoryarray=["Emploi", "Stage"],
        automargin=True
    )

    theme_layout(fig, height=450, showlegend=True)

    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
        key="q12_stage_employment_summary"
    )



def render_q14_workshops_positive_summary(original_data, coded_filter_data):
    """Vue générale Q14 : participation et utilité pour les workshops 14_a à 14_i.

    Participation :
      - A participé = Tout à fait + Plutôt oui + Plutôt non + Pas du tout
      - N’a pas participé = Pas participé + Pas au courant
      - Dénominateur = les six modalités ci-dessus.

    Utilité parmi les participants uniquement :
      - Utile = Tout à fait + Plutôt oui
      - Pas utile = Plutôt non + Pas du tout
      - Dénominateur = participants uniquement; Pas participé et Pas au courant sont exclus.
    """
    workshops = [
        ("14_a-", "Recherche d’emploi"),
        ("14_b-", "Compétences en entretien"),
        ("14_c-", "Compétences en communication"),
        ("14_d-", "Compétences en présentation"),
        ("14_e-", "Compétences en leadership"),
        ("14_f-", "Connaissance de soi / prise de décision de carrière"),
        ("14_g-", "Démarrer votre propre entreprise"),
        ("14_h-", "Créer et gérer une persona publique sur les réseaux sociaux"),
        ("14_i-", "Créer votre propre blog"),
    ]

    participant_options = {"tout a fait", "plutot oui", "plutot non", "pas du tout"}
    non_participant_options = {"pas participe", "pas au courant"}
    useful_options = {"tout a fait", "plutot oui"}
    not_useful_options = {"plutot non", "pas du tout"}
    expected_options = participant_options | non_participant_options

    rows = []
    for prefix, label in workshops:
        col = find_column_by_prefix(original_data.columns, [prefix])
        if col is None:
            continue

        responses, _, _, _ = get_applicable_response_series(
            original_data, coded_filter_data, col
        )
        valid = responses.dropna()
        if valid.empty:
            continue

        norm = valid.map(normalize_response_for_order)
        norm = norm[norm.isin(expected_options)]
        total_n = int(len(norm))
        if total_n == 0:
            continue

        participated_n = int(norm.isin(participant_options).sum())
        non_participated_n = int(norm.isin(non_participant_options).sum())

        participant_responses = norm[norm.isin(participant_options)]
        participant_n = int(len(participant_responses))
        useful_n = int(participant_responses.isin(useful_options).sum())
        not_useful_n = int(participant_responses.isin(not_useful_options).sum())

        rows.append({
            "Workshop": label,
            "A participé (%)": participated_n / total_n * 100,
            "N’a pas participé (%)": non_participated_n / total_n * 100,
            "Utile parmi participants (%)": useful_n / participant_n * 100 if participant_n else 0.0,
            "Pas utile parmi participants (%)": not_useful_n / participant_n * 100 if participant_n else 0.0,
            "N total": total_n,
            "N participants": participated_n,
            "N non-participants": non_participated_n,
            "N utile": useful_n,
            "N pas utile": not_useful_n,
        })

    summary = pd.DataFrame(rows)
    if summary.empty:
        st.warning("Aucune donnée exploitable n’a été détectée pour les workshops de la question 14.")
        return

    # Conserver l’ordre 14_a à 14_i dans la figure.
    summary["Workshop"] = pd.Categorical(
        summary["Workshop"],
        categories=[label for _, label in workshops],
        ordered=True,
    )
    summary = summary.sort_values("Workshop", ascending=False).reset_index(drop=True)

    st.markdown(
        f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
        <div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Vue générale</div>
        <div style='font-size:24px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Q14 - Participation et utilité des workshops</div>
        <div style='font-size:15px;color:#667085;margin-top:8px;'>
        À gauche : participation calculée sur les six modalités. À droite : utilité calculée uniquement parmi les participants; « Pas participé » et « Pas au courant » sont exclus.
        </div></div>""",
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        fig_participation = go.Figure()
        fig_participation.add_trace(go.Bar(
            y=summary["Workshop"], x=summary["A participé (%)"], name="A participé",
            orientation="h", marker=dict(color=USJ_BLUE),
            text=summary["A participé (%)"].map(lambda v: f"{v:.1f}%"), textposition="outside", cliponaxis=False,
            customdata=summary[["N participants", "N total"]].to_numpy(),
            hovertemplate="<b>%{y}</b><br>A participé : %{x:.2f}%<br>n = %{customdata[0]}<br>Dénominateur = %{customdata[1]}<extra></extra>"
        ))
        fig_participation.add_trace(go.Bar(
            y=summary["Workshop"], x=summary["N’a pas participé (%)"], name="N’a pas participé",
            orientation="h", marker=dict(color="#B8C2CC"),
            text=summary["N’a pas participé (%)"].map(lambda v: f"{v:.1f}%"), textposition="outside", cliponaxis=False,
            customdata=summary[["N non-participants", "N total"]].to_numpy(),
            hovertemplate="<b>%{y}</b><br>N’a pas participé : %{x:.2f}%<br>n = %{customdata[0]}<br>Dénominateur = %{customdata[1]}<extra></extra>"
        ))
        fig_participation.update_layout(
            barmode="group", title=dict(text="Participation aux workshops", font=dict(size=20, color=USJ_BLUE)),
            xaxis_title="Pourcentage", yaxis_title="",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=14)),
            margin=dict(l=260, r=55, t=110, b=55), bargap=0.28, bargroupgap=0.08,
            font=dict(family="Candara, Arial", size=15, color=USJ_TEXT)
        )
        fig_participation.update_traces(textfont=dict(size=15, family="Candara, Arial"))
        fig_participation.update_xaxes(range=[0,108], ticksuffix="%", dtick=20, showgrid=False, zeroline=False, tickfont=dict(size=14), title_font=dict(size=15))
        fig_participation.update_yaxes(automargin=True, showgrid=False, tickfont=dict(size=14))
        theme_layout(fig_participation, height=max(720, 74*len(summary)+180), showlegend=True)
        fig_participation.update_xaxes(showgrid=False); fig_participation.update_yaxes(showgrid=False)
        st.plotly_chart(fig_participation, use_container_width=True, config={"displayModeBar":False}, key="q14_workshops_participation_summary")

    with right_col:
        fig_utility = go.Figure()
        fig_utility.add_trace(go.Bar(
            y=summary["Workshop"], x=summary["Utile parmi participants (%)"], name="Utile",
            orientation="h", marker=dict(color=USJ_GREEN),
            text=summary["Utile parmi participants (%)"].map(lambda v: f"{v:.1f}%"), textposition="outside", cliponaxis=False,
            customdata=summary[["N utile", "N participants"]].to_numpy(),
            hovertemplate="<b>%{y}</b><br>Utile : %{x:.2f}%<br>n = %{customdata[0]}<br>Participants = %{customdata[1]}<extra></extra>"
        ))
        fig_utility.add_trace(go.Bar(
            y=summary["Workshop"], x=summary["Pas utile parmi participants (%)"], name="Pas utile",
            orientation="h", marker=dict(color="#D96C75"),
            text=summary["Pas utile parmi participants (%)"].map(lambda v: f"{v:.1f}%"), textposition="outside", cliponaxis=False,
            customdata=summary[["N pas utile", "N participants"]].to_numpy(),
            hovertemplate="<b>%{y}</b><br>Pas utile : %{x:.2f}%<br>n = %{customdata[0]}<br>Participants = %{customdata[1]}<extra></extra>"
        ))
        fig_utility.update_layout(
            barmode="group", title=dict(text="Utilité parmi les participants", font=dict(size=20, color=USJ_BLUE)),
            xaxis_title="Pourcentage", yaxis_title="",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=14)),
            margin=dict(l=260, r=55, t=110, b=55), bargap=0.28, bargroupgap=0.08,
            font=dict(family="Candara, Arial", size=15, color=USJ_TEXT)
        )
        fig_utility.update_traces(textfont=dict(size=15, family="Candara, Arial"))
        fig_utility.update_xaxes(range=[0,108], ticksuffix="%", dtick=20, showgrid=False, zeroline=False, tickfont=dict(size=14), title_font=dict(size=15))
        fig_utility.update_yaxes(automargin=True, showgrid=False, tickfont=dict(size=14))
        theme_layout(fig_utility, height=max(720, 74*len(summary)+180), showlegend=True)
        fig_utility.update_xaxes(showgrid=False); fig_utility.update_yaxes(showgrid=False)
        st.plotly_chart(fig_utility, use_container_width=True, config={"displayModeBar":False}, key="q14_workshops_utility_summary")


def page_all_questions_results():
    section_header(
        "Résultats descriptifs de toutes les questions",
        "Présentation descriptive question par question, avant le calcul des scores et des indicateurs."
    )

    summary_box(
        """
        Cette page présente les résultats bruts de chaque question du questionnaire avant toute agrégation en scores ou KPI.
        Les résultats sont affichés pour une seule année à la fois. Les comparaisons historiques seront traitées séparément dans la page dédiée.
        Les bases applicables des questions conditionnelles sont corrigées automatiquement lorsque la question filtre est identifiée.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    selected_year, data_questions, original_questions = get_single_year_context("all_questions")

    if data_questions.empty:
        st.warning("Aucune donnée disponible pour l’année et les filtres sélectionnés.")
        return

    available_sections = list(ALL_SURVEY_SECTION_NUMBERS.keys())

    selected_section_all = st.selectbox(
        "Choisir une section du questionnaire",
        available_sections,
        key="all_questions_section_selector"
    )

    question_map = get_columns_for_all_questions_section(df_original, selected_section_all)

    if not question_map:
        st.warning("Aucune colonne trouvée dans le fichier Excel pour cette section.")
        return

    original_filtered = original_questions.copy()
    total_n = int(len(original_filtered))
    question_count = len(question_map)

    valid_counts = []
    for _, col in question_map.items():
        if col in original_filtered.columns:
            valid_counts.append(int(original_filtered[col].map(clean_response_value).dropna().shape[0]))
    average_valid_n = np.mean(valid_counts) if valid_counts else np.nan

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        insight_card("Section", selected_section_all, "Titre du questionnaire", USJ_BLUE)
    with c2:
        insight_card("Année", selected_year, "Année affichée", USJ_BLUE_2)
    with c3:
        insight_card("Questions", question_count, "Variables affichées", USJ_GOLD)
    with c4:
        insight_card("Base filtrée", total_n, "Répondants sélectionnés", USJ_GREEN if total_n > 0 else USJ_RED)

    summary_box(
        f"""
        La section <b>{html_escape(selected_section_all)}</b> contient <b>{question_count}</b> question(s) ou variable(s) affichées directement sur cette page.
        Il n’y a plus de sélection question par question. Chaque bloc présente la distribution, le tableau des fréquences, le nombre de réponses valides et les données manquantes.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    if question_count > 12:
        st.info("Cette section contient plusieurs questions. Les blocs ci-dessous peuvent être longs à afficher, mais toutes les questions de la section sont présentées sans menu de sélection supplémentaire.")

    current_main_group = None
    q12_stage_employment_summary_rendered = False
    q14_workshops_summary_rendered = False
    q20_general_chart_rendered = False
    q28_services_summary_rendered = False
    q29_student_life_summary_rendered = False
    for question_label, question_col in question_map.items():
        question_key = normalize_question_key(question_col)

        if (
            not q12_stage_employment_summary_rendered
            and question_key.startswith(normalize_question_key("12_a-"))
        ):
            render_q12_stage_employment_summary(
                original_filtered,
                data_questions
            )
            q12_stage_employment_summary_rendered = True

        if (
            not q14_workshops_summary_rendered
            and extract_question_number(question_col) == 14
        ):
            render_q14_workshops_positive_summary(
                original_filtered,
                data_questions
            )
            q14_workshops_summary_rendered = True

        if not q20_general_chart_rendered and re.match(r"^20_[a-j]-", question_key):
            render_q20_general_yes_chart(original_filtered, data_questions)
            q20_general_chart_rendered = True

        # Render the Q28 overview immediately before the first detailed Q28 item.
        # extract_question_number() is used instead of a strict regex because the
        # Excel column labels may include spaces, punctuation or wording variations.
        if (
            not q28_services_summary_rendered
            and extract_question_number(question_col) == 28
        ):
            render_q28_services_positive_summary(
                original_filtered,
                data_questions
            )
            q28_services_summary_rendered = True

        if (
            not q29_student_life_summary_rendered
            and extract_question_number(question_col) == 29
        ):
            render_q29_student_life_positive_summary(
                original_filtered,
                data_questions
            )
            q29_student_life_summary_rendered = True

        group_info = get_main_question_group_header(question_col)
        group_code = group_info["code"] if group_info else None
        if group_code and group_code != current_main_group:
            render_main_question_group_header(group_info)
            current_main_group = group_code
        elif not group_code:
            current_main_group = None

        render_all_questions_single_result(question_label, question_col, original_filtered, total_n, data_questions)


Q44_FINANCING_ITEMS = {
    "44_a- Financé vos études à l’USJ : Parents": "Parents",
    "44_b- Financé vos études à l’USJ : Moi-même (emploi)": "Moi-même par un emploi",
    "44_c- Financé vos études à l’USJ : Bourse accordée par l'USJ sur bases de critères sociaux (Service social)": "Bourse USJ sur critères sociaux",
    "44_d- Financé vos études à l’USJ : Bourse accordée par l'USJ sur bases de critères non sociaux": "Bourse USJ sur critères non sociaux",
    "44_e- Financé vos études à l’USJ : Autre bourse": "Autre bourse",
    "44_f- Financé vos études à l’USJ : Prêt USJ": "Prêt USJ",
    "44_g- Financé vos études à l’USJ : Autre prêt": "Autre prêt",
}


def page_other_questions():
    section_header(
        "Autres questions du questionnaire",
        "Résultats complémentaires issus des questions non intégrées dans les indicateurs principaux."
    )

    summary_box(
        """
        Cette page détecte automatiquement, à partir du fichier Excel, les questions qui ne sont pas utilisées dans les scores principaux.
        Pour les questions conditionnelles, la base de calcul est corrigée : les répondants non concernés sont classés comme <b>non applicables</b> et ne sont pas comptés comme données manquantes.
        Par exemple, les questions liées au stage sont calculées uniquement parmi les répondants ayant déclaré avoir réalisé un stage.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    inventory = get_other_question_inventory(df_original, df_filtered)
    if inventory.empty:
        st.warning("Aucune question complémentaire n’a été détectée en dehors des composantes déjà analysées.")
        return

    col_a, col_b, col_c, col_d = st.columns(4)
    with col_a:
        insight_card("Questions complémentaires", len(inventory), "Détectées dans Excel", USJ_BLUE)
    with col_b:
        insight_card("Répondants filtrés", len(df_filtered), "Base active", USJ_GREEN if len(df_filtered) > 0 else USJ_RED)
    with col_c:
        insight_card("Questions fermées", int((inventory["Type"] == "Fermée / catégorielle").sum()), "Analysables en graphique", USJ_GOLD)
    with col_d:
        conditional_n = int((inventory["Question filtre"] != "Aucun filtre conditionnel").sum())
        insight_card("Questions conditionnelles", conditional_n, "Base applicable corrigée", USJ_BLUE_2)

    st.markdown(f"<h3 style='color:{USJ_BLUE}; margin-top:22px;'>Inventaire des autres questions détectées</h3>", unsafe_allow_html=True)
    inv_display = inventory.copy()
    inv_display["Données manquantes (%)"] = inv_display["Données manquantes (%)"].map(lambda x: "" if pd.isna(x) else f"{x:.1f}%")
    st.dataframe(
        inv_display[["Catégorie", "Question affichée", "Question filtre", "Base applicable", "Non applicable", "N valide", "Données manquantes (%)", "Modalités", "Type"]],
        use_container_width=True,
        hide_index=True
    )

    categories = ["Toutes les catégories"] + sorted(inventory["Catégorie"].dropna().unique().tolist())
    cfilter, qfilter = st.columns([1, 2])
    with cfilter:
        selected_category = st.selectbox("Filtrer par catégorie", categories)
    filtered_inventory = inventory.copy()
    if selected_category != "Toutes les catégories":
        filtered_inventory = filtered_inventory[filtered_inventory["Catégorie"] == selected_category]

    with qfilter:
        question_options = {
            row["Question affichée"]: row["Question"]
            for _, row in filtered_inventory.iterrows()
        }
        selected_other_question_label = st.selectbox(
            "Choisir une question complémentaire",
            options=list(question_options.keys()),
            key="other_question_dropdown"
        )
        selected_other_question = question_options[selected_other_question_label]

    selected_series, eligible_index, non_applicable_n, parent_col = get_applicable_response_series(
        df_original,
        df_filtered,
        selected_other_question
    )
    valid_series = selected_series.dropna()
    eligible_n = int(len(eligible_index))
    n_valid = int(valid_series.shape[0])
    missing_n = int(selected_series.isna().sum()) if eligible_n > 0 else 0
    missing_pct = missing_n / eligible_n * 100 if eligible_n > 0 else np.nan
    unique_n = int(valid_series.nunique()) if n_valid > 0 else 0
    selected_category_label = classify_other_question(selected_other_question, selected_series)
    dependency_label = clean_other_question_label(parent_col) if parent_col else "Aucune condition"

    if selected_other_question.startswith("44_"):
        rows = []

        for col, label in Q44_FINANCING_ITEMS.items():
            if col in df_original.columns:
                responses, q44_eligible_index, q44_non_applicable_n, q44_parent_col = get_applicable_response_series(
                    df_original,
                    df_filtered,
                    col
                )

                valid = responses.dropna()
                total = len(valid)

                yes_n = valid.astype(str).str.strip().str.lower().eq("oui").sum()
                no_n = valid.astype(str).str.strip().str.lower().eq("non").sum()

                if total > 0:
                    rows.append({
                        "Modalité": label,
                        "Oui (%)": yes_n / total * 100,
                        "Non (%)": no_n / total * 100,
                        "N valide": total
                    })

        q44_df = pd.DataFrame(rows)

        if q44_df.empty:
            st.warning("Aucune donnée valide disponible pour les modes de financement.")
            return

        q44_base = int(q44_df["N valide"].max()) if "N valide" in q44_df.columns and not q44_df.empty else 0
        q44_missing_pct = missing_pct
        q44_modalities = int(len(Q44_FINANCING_ITEMS))

        q1, q2, q3, q4 = st.columns(4)
        with q1:
            insight_card("Catégorie", selected_category_label, "Lecture thématique", USJ_BLUE)
        with q2:
            insight_card("Base applicable", q44_base, "Répondants concernés", USJ_GREEN if q44_base > 0 else USJ_RED)
        with q3:
            insight_card("Données manquantes", safe_pct(q44_missing_pct), "Parmi les répondants concernés", USJ_ORANGE if pd.notna(q44_missing_pct) and q44_missing_pct > 10 else USJ_GREEN)
        with q4:
            insight_card("Nombre de modalités", q44_modalities, "Modes de financement", USJ_GOLD)

        st.markdown(
            f"""
            <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:18px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
                <div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Question analysée</div>
                <div style='font-size:20px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(selected_other_question_label)}</div>
                <div style='font-size:13px;color:#667085;margin-top:8px;'>Analyse groupée des modalités de financement déclarées dans le questionnaire.</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        q44_long = q44_df.melt(
            id_vars=["Modalité", "N valide"],
            value_vars=["Oui (%)", "Non (%)"],
            var_name="Réponse",
            value_name="Pourcentage"
        )

        fig_q44 = px.bar(
            q44_long,
            x="Modalité",
            y="Pourcentage",
            color="Réponse",
            text="Pourcentage",
            barmode="group",
            color_discrete_map={
                "Oui (%)": USJ_GREEN,
                "Non (%)": USJ_DARK_RED
            },
            hover_data={"N valide": True},
            title="Modes de financement des études à l’USJ"
        )

        fig_q44.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_q44.update_layout(
            xaxis_title="Mode de financement",
            yaxis_title="Pourcentage des réponses valides",
            legend_title="Réponse",
            yaxis=dict(range=[0, 100])
        )

        theme_layout(fig_q44, height=560)
        st.plotly_chart(fig_q44, use_container_width=True, config={"displayModeBar": False})

        q44_yes = q44_df.sort_values("Oui (%)", ascending=False)
        top_q44 = q44_yes.iloc[0]
        second_q44 = q44_yes.iloc[1] if len(q44_yes) > 1 else None

        second_q44_text = ""
        if second_q44 is not None:
            second_q44_text = (
                f" La deuxième modalité la plus déclarée est <b>{html_escape(second_q44['Modalité'])}</b> "
                f"avec <b>{second_q44['Oui (%)']:.2f}%</b> de réponses « Oui »."
            )

        summary_box(
            f"""
            <span style='font-size:20px; font-weight:800; color:{USJ_BLUE};'>Lecture décisionnelle</span><br>
            Concernant les modes de financement des études à l’USJ, <b>{top_q44['Oui (%)']:.2f}%</b> des répondants concernés
            déclarent avoir mobilisé la modalité <b>{html_escape(top_q44['Modalité'])}</b>.{second_q44_text}
            Cette lecture permet d’identifier les principales sources de financement utilisées par les étudiants et d’éclairer
            les décisions relatives aux aides financières, aux bourses et aux dispositifs de soutien économique.
            """,
            color=USJ_BLUE,
            background="#F7F9FC"
        )

        q44_display = q44_df.copy()
        q44_display["Oui (%)"] = q44_display["Oui (%)"].map(lambda x: f"{x:.2f}%")
        q44_display["Non (%)"] = q44_display["Non (%)"].map(lambda x: f"{x:.2f}%")

        st.dataframe(
            q44_display[["Modalité", "N valide", "Oui (%)", "Non (%)"]],
            use_container_width=True,
            hide_index=True
        )

        return


    k1, k2, k3, k4 = st.columns(4)
    with k1:
        insight_card("Catégorie", selected_category_label, "Lecture thématique", USJ_BLUE)
    with k2:
        insight_card("Base applicable", eligible_n, "Répondants concernés", USJ_GREEN if eligible_n > 0 else USJ_RED)
    with k3:
        insight_card("Données manquantes", safe_pct(missing_pct), "Parmi les répondants concernés", USJ_ORANGE if pd.notna(missing_pct) and missing_pct > 10 else USJ_GREEN)
    with k4:
         insight_card("Nombre de modalités", unique_n, "Réponses distinctes", USJ_GOLD)

    if eligible_n == 0:
        st.warning("Aucun répondant n’est applicable pour cette question avec les filtres sélectionnés.")
        return

    if n_valid == 0:
        st.warning("Aucune réponse valide pour cette question parmi les répondants concernés.")
        return

    st.markdown(
        f"""
        <div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:18px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'>
            <div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Question analysée</div>
            <div style='font-size:20px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>{html_escape(selected_other_question_label)}</div>
            <div style='font-size:13px;color:#667085;margin-top:8px;'>Variable Excel : {html_escape(selected_other_question)}</div>
            <div style='font-size:13px;color:#667085;margin-top:4px;'>Condition d’applicabilité : {html_escape(dependency_label)}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if unique_n <= 30:
        dist_year = build_other_question_distribution(df_original, df_filtered, selected_other_question)
        overall = valid_series.value_counts(dropna=True).reset_index()
        overall.columns = ["Réponse", "N"]
        overall["Pourcentage"] = overall["N"] / overall["N"].sum() * 100
        overall = overall.sort_values("Pourcentage", ascending=True)

        fig_overall = px.bar(
            overall,
            x="Pourcentage",
            y="Réponse",
            orientation="h",
            text="Pourcentage",
            color="Pourcentage",
            color_continuous_scale=[[0, "#EAF2FF"], [0.5, "#7FA6D9"], [1, USJ_BLUE]],
            hover_data={"N": True, "Pourcentage": ":.2f"},
            title="Distribution globale des réponses parmi les répondants concernés"
        )
        fig_overall.update_traces(texttemplate="%{text:.2f}%", textposition="outside", marker_line_color="white", marker_line_width=1, cliponaxis=False)
        fig_overall.update_layout(xaxis_title="Pourcentage des réponses valides", yaxis_title="", coloraxis_showscale=False, margin=dict(l=40, r=80, t=90, b=50))
        theme_layout(fig_overall, height=max(460, 42 * len(overall)), showlegend=False)
        st.plotly_chart(fig_overall, use_container_width=True, config={"displayModeBar": False})

        if not dist_year.empty and dist_year["Année"].nunique() > 1:
            response_count = dist_year["Réponse"].nunique()
            fig_stack = px.bar(
                dist_year,
                x="Année",
                y="Pourcentage",
                color="Réponse",
                text="Pourcentage",
                barmode="stack",
                color_discrete_sequence=PLOTLY_SEQ,
                hover_data={"N": True, "Pourcentage": ":.2f"},
                title="Évolution de la distribution par année"
            )
            fig_stack.update_traces(texttemplate="%{text:.2f}%", textposition="inside", cliponaxis=False)
            fig_stack.update_layout(
                yaxis_title="Pourcentage des réponses valides",
                xaxis_title="Année",
                legend_title="Réponse",
                legend=dict(orientation="h", yanchor="bottom", y=1.14, xanchor="left", x=0, font=dict(size=10)),
                margin=dict(l=40, r=30, t=150 if response_count > 6 else 100, b=50),
            )
            theme_layout(fig_stack, height=620 if response_count > 6 else 540)
            st.plotly_chart(fig_stack, use_container_width=True, config={"displayModeBar": False})

        top_resp = overall.sort_values("Pourcentage", ascending=False).iloc[0]
        second_resp = overall.sort_values("Pourcentage", ascending=False).iloc[1] if len(overall) > 1 else None
        second_text = ""
        if second_resp is not None:
            second_text = f" La deuxième réponse la plus fréquente est <b>{html_escape(second_resp['Réponse'])}</b> ({second_resp['Pourcentage']:.2f}%)."

        conditional_text = ""
        if parent_col:
            conditional_text = (
                f" Cette question est conditionnelle : le calcul est basé uniquement sur les <b>{eligible_n}</b> répondants concernés, "
                f"tandis que <b>{non_applicable_n}</b> répondants sont considérés comme non applicables et exclus du taux de non-réponse."
            )

        narrative_text = build_other_question_narrative(
            selected_other_question_label,
            overall.sort_values("Pourcentage", ascending=False),
            n_valid=n_valid,
            eligible_n=eligible_n,
            parent_col=parent_col,
            dependency_label=dependency_label,
            non_applicable_n=non_applicable_n
        )

        summary_box(
            f"""
            <span style='font-size:20px; font-weight:800; color:{USJ_BLUE};'>Lecture décisionnelle</span><br>
            {narrative_text}
            """,
            color=USJ_BLUE,
            background="#F7F9FC"
        )

        display_overall = overall.sort_values("Pourcentage", ascending=False).copy()
        display_overall["Pourcentage"] = display_overall["Pourcentage"].map(lambda x: f"{x:.2f}%")
        st.dataframe(display_overall, use_container_width=True, hide_index=True)

    else:
        freq = valid_series.value_counts().head(25).reset_index()
        freq.columns = ["Réponse", "N"]
        freq["Pourcentage"] = freq["N"] / n_valid * 100
        freq["Pourcentage"] = freq["Pourcentage"].map(lambda x: f"{x:.2f}%")
        st.markdown(f"<h3 style='color:{USJ_BLUE};'>Réponses les plus fréquentes</h3>", unsafe_allow_html=True)
        st.dataframe(freq, use_container_width=True, hide_index=True)
        summary_box(
            """
            Cette question comporte un nombre élevé de réponses distinctes. Elle est donc traitée comme une question ouverte ou quasi ouverte.
            Le tableau présente les réponses les plus fréquentes parmi les répondants concernés afin d’identifier les signaux récurrents sans surcharger la lecture.
            """,
            color=USJ_ORANGE,
            background="#FFF8F0"
        )





def build_printable_report_html():
    """Build a detailed, decision-oriented printable HTML report.

    The report uses the active dashboard filters and combines:
    - KPI results
    - dimensional ranking
    - historical evolution
    - faculty benchmarking when a faculty is selected
    - key improvement drivers from the Random Forest models
    - statistical significance tests across years
    - question-level strengths and priorities
    - automatic operational recommendations
    """

    def fmt_pct2(value):
        return "NA" if pd.isna(value) else f"{value:.2f}%"

    def fmt_pts(value):
        return "NA" if pd.isna(value) else f"{value:+.2f} pts"

    def fmt_num(value, digits=2):
        return "NA" if pd.isna(value) else f"{value:.{digits}f}"

    def clean_text(value):
        return html_escape(value)

    def performance_class(value):
        if pd.isna(value):
            return "Non disponible", "#777777"
        if value < 50:
            return "Zone d’alerte", USJ_RED
        if value <= 75:
            return "Zone de consolidation", USJ_ORANGE
        return "Zone de force", USJ_GREEN

    def row_color(value):
        if pd.isna(value):
            return "#F3F4F6"
        if value < 50:
            return "#FDE2E1"
        if value <= 75:
            return "#FFF3D6"
        return "#E5F4E7"

    def gap_color(value):
        if pd.isna(value):
            return "#667085"
        if value > 0:
            return USJ_GREEN
        if value < 0:
            return USJ_RED
        return "#667085"

    def html_table(rows, headers, empty_message="Aucune donnée disponible."):
        """Render report tables with consistent column alignment.

        Numeric columns are right-aligned in both header and body, so values sit exactly
        under their titles. Text columns remain left-aligned. The function also keeps
        older pre-built <td> cells working while normalizing header alignment.
        """
        numeric_headers = {
            "Résultat", "Faculté", "USJ", "USJ filtré", "Écart", "p-value",
            "Importance", "Poids", "Base applicable", "N valide", "N", "Moyenne", "Moyenne (%)",
            "Évolution", "Rang"
        }
        if not rows:
            colspan = max(1, len(headers))
            return f"<table class='report-table'><tbody><tr><td colspan='{colspan}'>{empty_message}</td></tr></tbody></table>"

        head_cells = []
        for h in headers:
            align = "right" if h in numeric_headers else "left"
            head_cells.append(f"<th style='text-align:{align};'>{clean_text(h)}</th>")
        head = "".join(head_cells)

        body = ""
        for row in rows:
            cells = []
            for h in headers:
                cell = str(row.get(h, ""))
                # Most report rows already provide a complete <td>...</td> cell.
                # If not, wrap safely and align it according to the header type.
                if not cell.lstrip().lower().startswith("<td"):
                    align = "right" if h in numeric_headers else "left"
                    cell = f"<td style='text-align:{align};'>{cell}</td>"
                elif h in numeric_headers and "text-align" not in cell.lower():
                    cell = cell.replace("<td", "<td style='text-align:right;'", 1)
                cells.append(cell)
            body += "<tr>" + "".join(cells) + "</tr>"

        return f"<table class='report-table'><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    report_data = df_filtered.copy()
    comparison_data = apply_current_filters_without_faculty(df_coded)

    faculty_label = faculte if faculte != "Tous" else "Ensemble de l’Université"
    period_label = year if year != "Tous" else "Toutes les années disponibles"
    report_title = f"Rapport analytique Exit Survey - {faculty_label}"

    n_resp = len(report_data)
    sat = pct_from_mean(report_data["Score satisfaction globale"].mean()) if "Score satisfaction globale" in report_data.columns else np.nan
    rec = calculate_recommendation_rate(report_data, q43)
    exp = pct_from_mean(report_data["Score expérience globale USJ"].mean()) if "Score expérience globale USJ" in report_data.columns else np.nan

    # Benchmark variables used later in the customized conclusion.
    usj_sat = np.nan
    usj_rec = np.nan
    usj_exp = np.nan
    sat_gap = np.nan
    rec_gap = np.nan
    exp_gap = np.nan
    best_benchmark_dim = None
    weakest_benchmark_dim = None

    badge_text, badge_color = performance_class(sat)
    dim_table = build_report_dimension_table(report_data)

    if not dim_table.empty:
        dim_table = dim_table.copy().sort_values("Résultat", ascending=False)
        top_dims = dim_table.head(3)
        weak_dims = dim_table.tail(3).sort_values("Résultat", ascending=True)
        best = dim_table.iloc[0]
        weak = dim_table.iloc[-1]
    else:
        top_dims = pd.DataFrame()
        weak_dims = pd.DataFrame()
        best = {"Dimension": "Non disponible", "Résultat": np.nan}
        weak = {"Dimension": "Non disponible", "Résultat": np.nan}

    generated_filters = f"Année : {year} | Genre : {genre} | Faculté : {faculte} | Campus : {campus if CAMPUS_COLUMN else 'Non disponible'} | Niveau : {niveau}"

    # -------------------------------------------------
    # Dimensional ranking table
    # -------------------------------------------------
    dim_rows = []
    for i, row in dim_table.iterrows():
        status_text, status_color = performance_class(row["Résultat"])
        dim_rows.append({
            "Dimension": f"<td>{clean_text(row['Dimension'])}</td>",
            "Résultat": f"<td style='text-align:right; background:{row_color(row['Résultat'])}; font-weight:800;'>{fmt_pct2(row['Résultat'])}</td>",
            "Lecture": f"<td><span class='mini-badge' style='background:{status_color};'>{clean_text(status_text)}</span></td>",
        })
    dim_table_html = html_table(dim_rows, ["Dimension", "Résultat", "Lecture"])

    # -------------------------------------------------
    # Strengths and priorities tables
    # -------------------------------------------------
    strength_rows = []
    for rank, (_, row) in enumerate(top_dims.iterrows(), start=1):
        strength_rows.append({
            "Rang": f"<td>{rank}</td>",
            "Dimension": f"<td>{clean_text(row['Dimension'])}</td>",
            "Résultat": f"<td style='text-align:right; font-weight:800; color:{USJ_GREEN};'>{fmt_pct2(row['Résultat'])}</td>",
        })
    strengths_html = html_table(strength_rows, ["Rang", "Dimension", "Résultat"])

    priority_rows = []
    for rank, (_, row) in enumerate(weak_dims.iterrows(), start=1):
        priority_rows.append({
            "Rang": f"<td>{rank}</td>",
            "Dimension": f"<td>{clean_text(row['Dimension'])}</td>",
            "Résultat": f"<td style='text-align:right; font-weight:800; color:{USJ_RED if row['Résultat'] < 75 else USJ_ORANGE};'>{fmt_pct2(row['Résultat'])}</td>",
        })
    priorities_html = html_table(priority_rows, ["Rang", "Dimension", "Résultat"])

    # -------------------------------------------------
    # Historical trend, using all available years in the filtered scope
    # -------------------------------------------------
    trend_html = ""
    trend_dimension_html = ""
    ys = build_year_summary(report_data, q43)
    if len(ys) >= 2 and "Satisfaction globale" in ys.columns:
        ys = ys.sort_values("Année")
        first_year = ys["Année"].iloc[0]
        last_year = ys["Année"].iloc[-1]
        first_sat = ys["Satisfaction globale"].iloc[0]
        last_sat = ys["Satisfaction globale"].iloc[-1]
        delta_sat = last_sat - first_sat if pd.notna(first_sat) and pd.notna(last_sat) else np.nan
        first_rec = ys["Taux de recommandation"].iloc[0] if "Taux de recommandation" in ys.columns else np.nan
        last_rec = ys["Taux de recommandation"].iloc[-1] if "Taux de recommandation" in ys.columns else np.nan
        delta_rec = last_rec - first_rec if pd.notna(first_rec) and pd.notna(last_rec) else np.nan

        trend_html = f"""
        <div class='report-card'>
            <h3>Évolution historique globale</h3>
            <p>
                Entre <b>{clean_text(first_year)}</b> et <b>{clean_text(last_year)}</b>, la satisfaction globale évolue de
                <b>{fmt_pct2(first_sat)}</b> à <b>{fmt_pct2(last_sat)}</b>, soit <b style='color:{gap_color(delta_sat)};'>{fmt_pts(delta_sat)}</b>.
                Le taux de recommandation évolue de <b>{fmt_pct2(first_rec)}</b> à <b>{fmt_pct2(last_rec)}</b>, soit
                <b style='color:{gap_color(delta_rec)};'>{fmt_pts(delta_rec)}</b>. Cette évolution permet de distinguer les progrès réels
                des dimensions nécessitant une attention continue.
            </p>
        </div>
        """

        comp_long = build_component_long(report_data)
        if not comp_long.empty:
            hp = comp_long.pivot_table(index="Dimension", columns="Année", values="Pourcentage", aggfunc="mean")
            hp = hp.sort_index(axis=1)
            if hp.shape[1] >= 2:
                first_col = hp.columns[0]
                last_col = hp.columns[-1]
                diff = (hp[last_col] - hp[first_col]).dropna().sort_values(ascending=False)
                dim_evo_rows = []
                for dim, val in diff.items():
                    dim_evo_rows.append({
                        "Dimension": f"<td>{clean_text(dim)}</td>",
                        f"{first_col}": f"<td style='text-align:right;'>{fmt_pct2(hp.loc[dim, first_col])}</td>",
                        f"{last_col}": f"<td style='text-align:right;'>{fmt_pct2(hp.loc[dim, last_col])}</td>",
                        "Évolution": f"<td style='text-align:right; font-weight:800; color:{gap_color(val)};'>{fmt_pts(val)}</td>",
                    })
                trend_dimension_html = f"""
                <div class='report-card'>
                    <h3>Évolution par dimension</h3>
                    {html_table(dim_evo_rows, ["Dimension", str(first_col), str(last_col), "Évolution"])}
                </div>
                """

    # -------------------------------------------------
    # Benchmark against filtered USJ when a faculty is selected
    # -------------------------------------------------
    benchmark_html = ""
    if faculte != "Tous" and "Faculté_Institut_g" in comparison_data.columns and len(comparison_data) > 0:
        usj_sat = pct_from_mean(comparison_data["Score satisfaction globale"].mean()) if "Score satisfaction globale" in comparison_data.columns else np.nan
        usj_rec = calculate_recommendation_rate(comparison_data, q43)
        usj_exp = pct_from_mean(comparison_data["Score expérience globale USJ"].mean()) if "Score expérience globale USJ" in comparison_data.columns else np.nan
        sat_gap = sat - usj_sat if pd.notna(sat) and pd.notna(usj_sat) else np.nan
        rec_gap = rec - usj_rec if pd.notna(rec) and pd.notna(usj_rec) else np.nan
        exp_gap = exp - usj_exp if pd.notna(exp) and pd.notna(usj_exp) else np.nan

        bench_rows = []
        benchmark_scores = {
            "Satisfaction globale": (sat, usj_sat, sat_gap),
            "Recommandation": (rec, usj_rec, rec_gap),
            "Expérience globale": (exp, usj_exp, exp_gap),
        }
        for label, values in benchmark_scores.items():
            fac_val, usj_val, gap = values
            bench_rows.append({
                "Indicateur": f"<td>{clean_text(label)}</td>",
                "Faculté": f"<td style='text-align:right; font-weight:800;'>{fmt_pct2(fac_val)}</td>",
                "USJ filtré": f"<td style='text-align:right;'>{fmt_pct2(usj_val)}</td>",
                "Écart": f"<td style='text-align:right; font-weight:800; color:{gap_color(gap)};'>{fmt_pts(gap)}</td>",
            })

        # Dimension-level benchmark
        fac_dims = build_report_dimension_table(report_data).rename(columns={"Résultat": "Faculté"})
        usj_dims = build_report_dimension_table(comparison_data).rename(columns={"Résultat": "USJ"})
        merged_bench = fac_dims.merge(usj_dims, on="Dimension", how="inner")
        merged_bench["Écart"] = merged_bench["Faculté"] - merged_bench["USJ"]
        merged_bench = merged_bench.sort_values("Écart", ascending=False)
        if not merged_bench.empty:
            best_benchmark_dim = merged_bench.iloc[0]
            weakest_benchmark_dim = merged_bench.iloc[-1]

        bench_dim_rows = []
        for _, row in merged_bench.iterrows():
            bench_dim_rows.append({
                "Dimension": f"<td>{clean_text(row['Dimension'])}</td>",
                "Faculté": f"<td style='text-align:right; font-weight:800;'>{fmt_pct2(row['Faculté'])}</td>",
                "USJ filtré": f"<td style='text-align:right;'>{fmt_pct2(row['USJ'])}</td>",
                "Écart": f"<td style='text-align:right; font-weight:800; color:{gap_color(row['Écart'])};'>{fmt_pts(row['Écart'])}</td>",
            })

        best_gap_text = ""
        weak_gap_text = ""
        if not merged_bench.empty:
            best_gap = merged_bench.iloc[0]
            weak_gap = merged_bench.iloc[-1]
            best_gap_text = f"Le positionnement le plus favorable concerne <b>{clean_text(best_gap['Dimension'])}</b> ({fmt_pts(best_gap['Écart'])})."
            weak_gap_text = f"Le principal retrait relatif concerne <b>{clean_text(weak_gap['Dimension'])}</b> ({fmt_pts(weak_gap['Écart'])})."

        benchmark_html = f"""
        <div class='report-card'>
            <h3>Positionnement par rapport à l’ensemble USJ filtré</h3>
            <p>
                La comparaison ci-dessous situe <b>{clean_text(faculty_label)}</b> par rapport à l’ensemble USJ, en conservant les mêmes filtres
                d’année, de genre et de niveau. {best_gap_text} {weak_gap_text}
            </p>
            {html_table(bench_rows, ["Indicateur", "Faculté", "USJ filtré", "Écart"])}
            <div style='height:14px;'></div>
            <h4>Écarts par dimension</h4>
            {html_table(bench_dim_rows, ["Dimension", "Faculté", "USJ filtré", "Écart"])}
        </div>
        """
    else:
        key_points = []
        if pd.notna(sat):
            key_points.append(f"La satisfaction globale du périmètre analysé atteint <b>{fmt_pct2(sat)}</b>, ce qui le situe en <b>{clean_text(badge_text)}</b>.")
        if pd.notna(rec):
            key_points.append(f"Le taux de recommandation atteint <b>{fmt_pct2(rec)}</b>, indicateur central de l’attachement des répondants à l’USJ.")
        if not dim_table.empty:
            key_points.append(f"Le principal point fort est <b>{clean_text(best['Dimension'])}</b> avec <b>{fmt_pct2(best['Résultat'])}</b>.")
            key_points.append(f"La principale priorité d’amélioration concerne <b>{clean_text(weak['Dimension'])}</b> avec <b>{fmt_pct2(weak['Résultat'])}</b>.")
        key_points_html = "".join(f"<li>{item}</li>" for item in key_points)
        benchmark_html = f"""
        <div class='report-card decision-card'>
            <h3>Points clés à retenir</h3>
            <p>
                Cette lecture synthétise les résultats institutionnels selon les filtres sélectionnés. Elle met en évidence les forces,
                les zones à consolider et les priorités d’action à discuter dans une logique d’amélioration continue.
            </p>
            <ul>{key_points_html}</ul>
        </div>
        """

    # -------------------------------------------------
    # Key improvement drivers, using the same RF models as the dashboard
    # -------------------------------------------------
    feature_columns = [
        "Score enseignement et apprentissage",
        "Score accompagnement et encadrement",
        "Score développement des compétences",
        "Score services USJ",
        "Score vie étudiante et activités",
        "Score infrastructures et équipements",
        "Score frais / qualité enseignement",
        "Score frais / autres universités",
    ]
    feature_columns = [c for c in feature_columns if c in report_data.columns]
    display_names = {col: clean_component_name(col) for col in feature_columns}

    importance_html = ""
    model_base = report_data
    sat_model = model_base[feature_columns + ["Score satisfaction globale"]].dropna() if feature_columns else pd.DataFrame()
    if len(sat_model) < 30:
        # Use the broader filtered comparison sample as fallback so the report still gives decision support.
        sat_model = comparison_data[feature_columns + ["Score satisfaction globale"]].dropna() if feature_columns and "Score satisfaction globale" in comparison_data.columns else pd.DataFrame()

    if len(sat_model) >= 30 and feature_columns:
        try:
            importances = train_satisfaction_importance(sat_model, feature_columns)
            imp_df = pd.DataFrame({
                "Dimension": [display_names[c] for c in feature_columns],
                "Importance": importances,
            })
            total_imp = imp_df["Importance"].sum()
            imp_df["Importance (%)"] = imp_df["Importance"] / total_imp * 100 if total_imp > 0 else np.nan
            imp_df = imp_df.sort_values("Importance (%)", ascending=False).head(5)
            imp_rows = []
            for rank, (_, row) in enumerate(imp_df.iterrows(), start=1):
                imp_rows.append({
                    "Rang": f"<td>{rank}</td>",
                    "Levier": f"<td>{clean_text(row['Dimension'])}</td>",
                    "Importance": f"<td style='text-align:right; font-weight:800; color:{USJ_BLUE};'>{fmt_pct2(row['Importance (%)'])}</td>",
                })
            top_driver = imp_df.iloc[0]
            importance_html = f"""
            <div class='report-card driver-card'>
                <h3>Facteurs clés d’amélioration de la satisfaction globale</h3>
                <p>
                    Le modèle explicatif met en évidence les dimensions qui contribuent le plus à la satisfaction globale. Le levier principal est
                    <b>{clean_text(top_driver['Dimension'])}</b> avec une importance relative de <b>{fmt_pct2(top_driver['Importance (%)'])}</b>.
                    Ces résultats orientent les priorités d’action vers les dimensions les plus influentes, et non uniquement vers les scores les plus faibles.
                </p>
                {html_table(imp_rows, ["Rang", "Levier", "Importance"])}
            </div>
            """
        except Exception:
            importance_html = """
            <div class='report-card'>
                <h3>Facteurs clés d’amélioration</h3>
                <p>Les facteurs clés n’ont pas pu être recalculés pour les filtres actuels. Les données filtrées sont probablement insuffisantes.</p>
            </div>
            """
    else:
        importance_html = """
        <div class='report-card'>
            <h3>Facteurs clés d’amélioration</h3>
            <p>
                L’échantillon filtré ne contient pas assez de réponses complètes pour recalculer un modèle explicatif fiable. Pour interpréter les leviers,
                il est recommandé de consulter la page <b>Facteurs clés d’amélioration</b> avec un périmètre plus large.
            </p>
        </div>
        """

    # -------------------------------------------------
    # Statistical tests across years
    # -------------------------------------------------
    stats_rows = []
    if report_data["Year"].nunique() >= 2 and stats is not None:
        for col in SCORE_COLUMNS:
            if col in report_data.columns:
                p_value, test_name = anova_or_kruskal(report_data, col)
                stats_rows.append({
                    "Indicateur": f"<td>{clean_text(SCORE_LABELS.get(col, col))}</td>",
                    "p-value": f"<td style='text-align:right; font-weight:800;'>{format_p_value(p_value)}</td>",
                    "Interprétation": f"<td>{clean_text(p_interpretation(p_value))}</td>",
                })
        p_rec = chi_square_recommendation(report_data, q43)
        stats_rows.append({
            "Indicateur": "<td>Taux de recommandation</td>",
            "p-value": f"<td style='text-align:right; font-weight:800;'>{format_p_value(p_rec)}</td>",
            "Interprétation": f"<td>{clean_text(p_interpretation(p_rec))}</td>",
        })
    stats_html = ""
    if stats_rows:
        significant_count = sum(1 for row in stats_rows if "non significative" not in str(row["Interprétation"]).lower() and "Non calculable" not in str(row["Interprétation"]))
        stats_html = f"""
        <div class='report-card'>
            <h3>Résultats statistiques historiques</h3>
            <p>
                Les tests ci-dessous indiquent si les écarts observés entre années sont statistiquement significatifs. Ils permettent de distinguer
                les fluctuations descriptives des différences plus solides. Nombre d’indicateurs significatifs : <b>{significant_count}</b>.
            </p>
            {html_table(stats_rows, ["Indicateur", "p-value", "Interprétation"])}
        </div>
        """

    # -------------------------------------------------
    # Question-level diagnostics
    # -------------------------------------------------
    question_rows = []
    for section_name, item_list in components.items():
        valid_items = [item for item in item_list if item in report_data.columns]
        if not valid_items:
            continue
        qsum = section_question_summary(report_data, valid_items)
        if qsum.empty:
            continue
        q_best = qsum.iloc[0]
        q_weak = qsum.iloc[-1]
        question_rows.append({
            "Section": f"<td>{clean_text(section_name)}</td>",
            "Point fort question": f"<td>{clean_text(score_question_label(q_best['Question']))}<br><b style='color:{USJ_GREEN};'>{fmt_pct2(q_best['Résultat (%)'])}</b></td>",
            "Point à améliorer": f"<td>{clean_text(score_question_label(q_weak['Question']))}<br><b style='color:{USJ_RED if q_weak['Résultat (%)'] < 75 else USJ_ORANGE};'>{fmt_pct2(q_weak['Résultat (%)'])}</b></td>",
        })
    question_html = f"""
    <div class='report-card'>
        <h3>Diagnostic détaillé par section et par question</h3>
        <p>
            Ce tableau descend au niveau des questions afin d’identifier les aspects concrets qui soutiennent les résultats ou qui expliquent les faiblesses.
            Il est particulièrement utile pour transformer les constats statistiques en actions opérationnelles.
        </p>
        {html_table(question_rows, ["Section", "Point fort question", "Point à améliorer"])}
    </div>
    """

    # -------------------------------------------------
    # Complementary questions not included in components
    # -------------------------------------------------
    other_report_df = summarize_other_questions_for_report(df_original, report_data, max_questions=14)
    other_questions_html = ""
    if not other_report_df.empty:
        other_rows = []
        for _, row in other_report_df.iterrows():
            other_rows.append({
                "Catégorie": f"<td>{clean_text(row.get('Catégorie', ''))}</td>",
                "Question": f"<td>{clean_text(row.get('Question affichée', clean_other_question_label(row['Question'])))}</td>",
                "Base applicable": f"<td style='text-align:right;'>{int(row.get('Base applicable', row['N valide']))}</td>",
                "N valide": f"<td style='text-align:right;'>{int(row['N valide'])}</td>",
                "Réponse dominante": f"<td>{clean_text(row['Réponse dominante'])}</td>",
                "Poids": f"<td style='text-align:right; font-weight:800; color:{USJ_BLUE};'>{fmt_pct2(row['Pourcentage'])}</td>",
            })

        # Specific operational signals, when available in the Excel file.
        signal_lines = []
        for _, row in other_report_df.iterrows():
            q_lower = str(row["Question"]).lower()
            if any(term in q_lower for term in ["tuteur", "mobilité", "mobilite", "étranger", "etranger", "échange", "echange"]):
                signal_lines.append(
                    f"<li><b>{clean_text(row.get('Question affichée', clean_other_question_label(row['Question'])))}</b> : réponse dominante <b>{clean_text(row['Réponse dominante'])}</b> ({fmt_pct2(row['Pourcentage'])}, base applicable={int(row.get('Base applicable', row['N valide']))}, N valide={int(row['N valide'])}).</li>"
                )
        signals_html = ""
        if signal_lines:
            signals_html = f"""
            <div class='zone-explain' style='border-left-color:{USJ_GOLD};'>
                <b>Signaux opérationnels à lire avec attention</b>
                <ul>{''.join(signal_lines[:6])}</ul>
            </div>
            """

        other_questions_html = f"""
        <div class='report-card'>
            <h3>Questions complémentaires non intégrées aux composantes</h3>
            <p>
                Cette section exploite les questions du questionnaire qui ne sont pas incluses dans les scores principaux. Elles donnent un contexte essentiel
                pour comprendre les résultats et orienter les décisions. Les questions de tutorat, de mobilité internationale, de parcours et d’administration
                sont automatiquement détectées lorsqu’elles existent dans le fichier Excel.
            </p>
            {signals_html}
            {html_table(other_rows, ["Catégorie", "Question", "Base applicable", "N valide", "Réponse dominante", "Poids"])}
        </div>
        """
    else:
        other_questions_html = """
        <div class='report-card'>
            <h3>Questions complémentaires non intégrées aux composantes</h3>
            <p>Aucune question complémentaire fermée suffisamment exploitable n’a été détectée pour les filtres sélectionnés.</p>
        </div>
        """

    # -------------------------------------------------
    # Recommendations
    # -------------------------------------------------
    rec_items = []
    if not weak_dims.empty:
        for _, row in weak_dims.iterrows():
            rec_items.append(f"Prioriser un plan d’action ciblé sur <b>{clean_text(row['Dimension'])}</b>, dont le résultat est de <b>{fmt_pct2(row['Résultat'])}</b>.")
    if not top_dims.empty:
        for _, row in top_dims.head(2).iterrows():
            rec_items.append(f"Préserver et valoriser <b>{clean_text(row['Dimension'])}</b>, qui constitue un acquis solide à <b>{fmt_pct2(row['Résultat'])}</b>.")
    if importance_html and len(sat_model) >= 30 and feature_columns:
        try:
            main_driver = top_driver["Dimension"]
            rec_items.append(f"Aligner les actions d’amélioration avec le levier explicatif principal : <b>{clean_text(main_driver)}</b>.")
        except Exception:
            pass
    if faculte != "Tous":
        rec_items.append("Comparer les résultats avec la moyenne USJ filtrée afin de distinguer les enjeux propres à la faculté des enjeux institutionnels transversaux.")

    recommendations_html = "".join(f"<li>{item}</li>" for item in rec_items[:7])
    decision_html = f"""
    <div class='report-card decision-card'>
        <h3>Recommandations décisionnelles</h3>
        <ul>{recommendations_html}</ul>
    </div>
    """

    # -------------------------------------------------
    # Executive narrative
    # -------------------------------------------------
    if not dim_table.empty:
        action_text = (
            f"La priorité d’amélioration immédiate concerne <b>{clean_text(weak['Dimension'])}</b>, qui présente le résultat le plus faible "
            f"(<b>{fmt_pct2(weak['Résultat'])}</b>). À l’inverse, <b>{clean_text(best['Dimension'])}</b> constitue le principal point fort "
            f"à préserver et à valoriser (<b>{fmt_pct2(best['Résultat'])}</b>)."
        )
    else:
        action_text = "Les dimensions ne sont pas disponibles pour les filtres sélectionnés."

    executive_text = f"""
    Ce rapport présente une lecture décisionnelle des résultats de l’Exit Survey pour <b>{clean_text(faculty_label)}</b>.
    La satisfaction globale atteint <b>{fmt_pct2(sat)}</b>, le taux de recommandation atteint <b>{fmt_pct2(rec)}</b> et l’expérience globale est évaluée à
    <b>{fmt_pct2(exp)}</b>. {action_text} Les résultats doivent être interprétés conjointement avec les tendances historiques, les écarts par rapport à l’ensemble USJ
    et les facteurs clés d’amélioration, afin de prioriser les actions les plus susceptibles d’améliorer l’expérience étudiante.
    """

    # -------------------------------------------------
    # Customized operational conclusion
    # -------------------------------------------------
    try:
        driver_text = clean_text(top_driver["Dimension"]) if len(sat_model) >= 30 and feature_columns else None
    except Exception:
        driver_text = None

    if faculte != "Tous":
        benchmark_sentence = ""
        if pd.notna(sat_gap):
            if sat_gap >= 1:
                benchmark_sentence = f"Son niveau de satisfaction globale est supérieur à la moyenne USJ filtrée de <b style='color:{USJ_GREEN};'>{fmt_pts(sat_gap)}</b>, ce qui traduit un positionnement favorable à consolider."
            elif sat_gap <= -1:
                benchmark_sentence = f"Son niveau de satisfaction globale est inférieur à la moyenne USJ filtrée de <b style='color:{USJ_RED};'>{fmt_pts(sat_gap)}</b>, ce qui justifie un suivi spécifique au niveau facultaire."
            else:
                benchmark_sentence = f"Son niveau de satisfaction globale est proche de la moyenne USJ filtrée (<b>{fmt_pts(sat_gap)}</b>), ce qui indique un positionnement globalement aligné sur la tendance institutionnelle."

        dim_gap_sentence = ""
        if best_benchmark_dim is not None and weakest_benchmark_dim is not None:
            dim_gap_sentence = (
                f"Par rapport à l’ensemble USJ filtré, le meilleur avantage relatif concerne <b>{clean_text(best_benchmark_dim['Dimension'])}</b> "
                f"(<b style='color:{gap_color(best_benchmark_dim['Écart'])};'>{fmt_pts(best_benchmark_dim['Écart'])}</b>), tandis que le principal retrait concerne "
                f"<b>{clean_text(weakest_benchmark_dim['Dimension'])}</b> (<b style='color:{gap_color(weakest_benchmark_dim['Écart'])};'>{fmt_pts(weakest_benchmark_dim['Écart'])}</b>)."
            )

        driver_sentence = f"Le facteur clé d’amélioration prioritaire à considérer est <b>{driver_text}</b>, car il présente le poids explicatif le plus élevé dans la satisfaction globale." if driver_text else "Les facteurs clés d’amélioration doivent être interprétés avec prudence pour ce périmètre, car l’échantillon disponible peut limiter la robustesse du modèle explicatif."

        conclusion_text = f"""
        Pour <b>{clean_text(faculty_label)}</b>, les résultats doivent être lus comme un outil d’aide à la décision propre au périmètre facultaire sélectionné, et non comme une conclusion générale sur l’ensemble de l’Université.
        La situation actuelle se caractérise par une satisfaction globale de <b>{fmt_pct2(sat)}</b>, un taux de recommandation de <b>{fmt_pct2(rec)}</b> et une expérience globale de <b>{fmt_pct2(exp)}</b>.
        {benchmark_sentence} {dim_gap_sentence}
        Sur le plan opérationnel, la priorité consiste à agir d’abord sur <b>{clean_text(weak['Dimension'])}</b>, qui représente le point le plus fragile du profil facultaire, tout en maintenant les acquis observés sur <b>{clean_text(best['Dimension'])}</b>.
        {driver_sentence} La combinaison du diagnostic par dimension, du positionnement par rapport à l’USJ, des questions complémentaires et des facteurs explicatifs permet de transformer ce rapport en plan d’action facultaire ciblé, mesurable et directement exploitable par l’équipe de direction.
        """
    else:
        driver_sentence = f"Le levier explicatif le plus important pour améliorer la satisfaction globale est <b>{driver_text}</b>." if driver_text else "Les facteurs explicatifs doivent être analysés sur un périmètre suffisamment large pour garantir une interprétation robuste."
        conclusion_text = f"""
        Pour <b>l’ensemble de l’Université</b>, ce rapport fournit une lecture institutionnelle consolidée destinée à orienter les priorités transversales d’amélioration.
        La satisfaction globale atteint <b>{fmt_pct2(sat)}</b>, le taux de recommandation atteint <b>{fmt_pct2(rec)}</b> et l’expérience globale est évaluée à <b>{fmt_pct2(exp)}</b>.
        La priorité institutionnelle concerne <b>{clean_text(weak['Dimension'])}</b>, tandis que <b>{clean_text(best['Dimension'])}</b> constitue un point fort à préserver.
        {driver_sentence} Les résultats doivent être utilisés pour arbitrer les actions communes, identifier les dimensions nécessitant un accompagnement institutionnel et soutenir une amélioration continue fondée sur des données comparables entre années et entre facultés.
        """

    return f"""
    <html>
    <head>
    <meta charset='utf-8'>
    <style>
        body {{
            font-family: Candara, Arial, sans-serif;
            color: {USJ_TEXT};
            background: #ffffff;
            margin: 0;
            padding: 0;
        }}
        .report-container {{
            max-width: 1120px;
            margin: 0 auto;
            padding: 30px 36px;
            border: 1px solid #DDE5F0;
            border-radius: 22px;
            background: linear-gradient(180deg, #FFFFFF 0%, #F7F9FC 100%);
        }}
        .report-header {{
            border-bottom: 4px solid {USJ_BLUE};
            padding-bottom: 16px;
            margin-bottom: 20px;
        }}
        .report-title {{
            font-size: 32px;
            font-weight: 900;
            color: {USJ_BLUE};
            margin: 0;
            line-height: 1.15;
        }}
        .report-subtitle {{
            font-size: 16px;
            color: #5F6B7A;
            margin-top: 8px;
        }}
        .badge {{
            display: inline-block;
            background: {badge_color};
            color: white;
            padding: 8px 14px;
            border-radius: 999px;
            font-size: 14px;
            font-weight: 800;
            margin-top: 12px;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 14px;
            margin: 20px 0;
        }}
        .kpi-box {{
            background: #ffffff;
            border: 1px solid #DDE5F0;
            border-left: 7px solid {USJ_BLUE};
            border-radius: 18px;
            padding: 16px;
            box-shadow: 0 5px 16px rgba(0,0,0,0.06);
        }}
        .kpi-label {{
            font-size: 13px;
            font-weight: 800;
            color: #303742;
        }}
        .kpi-value {{
            font-size: 28px;
            font-weight: 900;
            color: {USJ_BLUE};
            margin-top: 6px;
        }}
        .two-col {{
            display:grid;
            grid-template-columns: 1fr 1fr;
            gap:16px;
        }}
        .report-card {{
            background: #ffffff;
            border: 1px solid #DDE5F0;
            border-radius: 18px;
            padding: 18px 20px;
            margin-top: 16px;
            box-shadow: 0 5px 16px rgba(0,0,0,0.05);
        }}
        .report-card h3 {{
            color: {USJ_BLUE};
            margin-top: 0;
            margin-bottom: 8px;
            font-size: 20px;
        }}
        .report-card h4 {{
            color: {USJ_BLUE};
            margin: 10px 0 8px 0;
            font-size: 17px;
        }}
        .report-card p {{
            font-size: 15.5px;
            line-height: 1.65;
            text-align: justify;
            margin: 0 0 12px 0;
        }}
        .driver-card {{ border-left: 7px solid {USJ_GOLD}; }}
        .decision-card {{ border-left: 7px solid {USJ_GREEN}; background: #F8FCF8; }}
        .decision-card li {{ margin-bottom: 8px; line-height: 1.5; }}
        table.report-table {{
            width: 100%;
            border-collapse: collapse;
            table-layout: auto;
            font-size: 14.2px;
            margin-top: 10px;
        }}
        table.report-table th {{
            background: {USJ_BLUE};
            color: white;
            padding: 10px 12px;
            vertical-align: middle;
            white-space: nowrap;
        }}
        table.report-table td {{
            border-bottom: 1px solid #E6ECF3;
            padding: 9px 12px;
            vertical-align: top;
            overflow-wrap: break-word;
        }}
        table.report-table tr:nth-child(even) td {{
            background-color: #FBFCFE;
        }}
        table.report-table td:last-child,
        table.report-table th:last-child {{
            padding-right: 18px;
        }}
        .zone-explain {{
            margin-top: 12px;
            background: #F7F9FC;
            border: 1px solid #DDE5F0;
            border-left: 6px solid {badge_color};
            border-radius: 14px;
            padding: 12px 14px;
            font-size: 14px;
            line-height: 1.55;
        }}
        .mini-badge {{
            display:inline-block;
            color:#fff;
            padding:4px 9px;
            border-radius:999px;
            font-size:12px;
            font-weight:800;
        }}
        .print-note {{
            margin-top: 16px;
            font-size: 13px;
            color: #667085;
        }}
        @media print {{
            body {{ margin: 0; }}
            .no-print {{ display: none !important; }}
            .report-container {{ border: none; box-shadow: none; padding: 10px; }}
            .report-card {{ page-break-inside: avoid; }}
        }}
    </style>
    </head>
    <body>
        <div class='report-container'>
            <div class='no-print' style='display:flex; justify-content:flex-end; margin-bottom:12px;'>
                <button onclick='window.print()' style='background:#001B75;color:white;border:0;border-radius:12px;padding:10px 16px;font-family:Candara, Arial, sans-serif;font-size:14px;font-weight:800;cursor:pointer;'>Imprimer ce rapport</button>
            </div>
            <div class='report-header'>
                <h1 class='report-title'>{clean_text(report_title)}</h1>
                <div class='report-subtitle'>Période : {clean_text(period_label)} | {clean_text(generated_filters)}</div>
                <div class='badge'>{clean_text(badge_text)}</div>
                <div class='zone-explain'>
                    <b>Comment lire cette classification ?</b> La mention <b>{clean_text(badge_text)}</b> est calculée à partir de la satisfaction globale du périmètre sélectionné.
                    <b>Zone de force</b> signifie que le résultat est supérieur à 75% et peut être considéré comme un acquis solide à préserver.
                    <b>Zone de consolidation</b> indique un résultat entre 50% et 75%, nécessitant un suivi régulier. <b>Zone d’alerte</b> signale un résultat inférieur à 50%, nécessitant une action prioritaire.
                </div>
            </div>

            <div class='kpi-grid'>
                <div class='kpi-box'><div class='kpi-label'>Répondants</div><div class='kpi-value'>{n_resp}</div></div>
                <div class='kpi-box'><div class='kpi-label'>Satisfaction globale</div><div class='kpi-value'>{fmt_pct2(sat)}</div></div>
                <div class='kpi-box'><div class='kpi-label'>Recommandation</div><div class='kpi-value'>{fmt_pct2(rec)}</div></div>
                <div class='kpi-box'><div class='kpi-label'>Expérience globale</div><div class='kpi-value'>{fmt_pct2(exp)}</div></div>
            </div>

            <div class='report-card'>
                <h3>Synthèse exécutive</h3>
                <p>{executive_text}</p>
            </div>

            <div class='two-col'>
                <div class='report-card'>
                    <h3>Forces principales</h3>
                    <p>Ces dimensions constituent les acquis les plus solides du périmètre analysé.</p>
                    {strengths_html}
                </div>
                <div class='report-card'>
                    <h3>Priorités d’amélioration</h3>
                    <p>Ces dimensions doivent être examinées en priorité pour orienter les actions d’amélioration.</p>
                    {priorities_html}
                </div>
            </div>

            {benchmark_html}
            {trend_html}
            {trend_dimension_html}
            {importance_html}
            {stats_html}
            {question_html}
            {other_questions_html}

            <div class='report-card'>
                <h3>Classement complet des dimensions</h3>
                {dim_table_html}
            </div>

            {decision_html}

            <div class='report-card'>
                <h3>Conclusion opérationnelle personnalisée</h3>
                <p>{conclusion_text}</p>
            </div>

            <div class='print-note'>Université Saint-Joseph de Beyrouth - Unité Assurance Qualité / CCAD</div>
        </div>
    </body>
    </html>
    """

def page_printable_report():
    section_header(
        "Rapport synthétique imprimable",
        "Rapport court, personnalisé selon les filtres sélectionnés, destiné à être lu ou imprimé par chaque faculté."
    )

    summary_box(
        """
        Ce rapport analytique synthétise les indicateurs clés, les forces, les priorités d’amélioration, les évolutions historiques,
        les facteurs explicatifs et les questions complémentaires selon les filtres actuellement sélectionnés.
        Il est conçu pour servir de support direct à la lecture, à l’impression et à la prise de décision.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    try:
        report_html = build_printable_report_html()
    except Exception as exc:
        st.error("Le rapport synthétique n’a pas pu être généré. Vérifiez les filtres ou les colonnes disponibles.")
        st.exception(exc)
        return

    faculty_part = faculte if faculte != "Tous" else "USJ"
    safe_faculty_part = str(faculty_part).replace(" ", "_").replace("/", "_").replace("\\", "_")
    file_name = f"rapport_exit_survey_{safe_faculty_part}.html"

    st.download_button(
        "Télécharger le rapport HTML",
        data=report_html.encode("utf-8"),
        file_name=file_name,
        mime="text/html",
        use_container_width=True,
    )

    st_components.html(
        report_html,
        height=1450,
        scrolling=True,
    )


# =====================================================
# Page 6 - Methodology
# =====================================================

def page_methodology():
    section_header(
        "Méthodologie des composantes",
        "Mode de calcul des dimensions, recodage des réponses et fiabilité interne."
    )

    summary_box(
        """
        <b>Principe général :</b><br>
        Chaque composante est calculée comme la moyenne des items qui la constituent.
        Les réponses sont recodées sur une échelle allant de <b>1 à 4</b>, où 1 représente
        le niveau le plus faible de satisfaction ou d’accord, et 4 le niveau le plus élevé.
        Les réponses non valides ou non applicables sont exclues du calcul.
        """,
        color=USJ_BLUE,
        background="#F7F9FC"
    )

    alpha_rows = []

    for component_name, items in components.items():
        valid_items = [col for col in items if col in df_coded.columns]

        if len(valid_items) >= 2:
            alpha = cronbach_alpha(df_coded[valid_items])
        else:
            alpha = np.nan

        alpha_rows.append({
            "Composante": component_name,
            "Nombre d’items": len(valid_items),
            "Alpha de Cronbach": round(alpha, 3) if pd.notna(alpha) else np.nan,
            "Interprétation": alpha_interpretation(alpha)
        })

    alpha_df = pd.DataFrame(alpha_rows)

    st.subheader("Fiabilité interne des composantes")
    st.dataframe(alpha_df, use_container_width=True, hide_index=True)

    st.markdown(f"<h3 style='color:{USJ_BLUE};'>Détail des composantes</h3>", unsafe_allow_html=True)

    for component_name, items in components.items():
        valid_items = [col for col in items if col in df_coded.columns]

        with st.expander(component_name):
            st.markdown(
                f"""
                <b>Mode de calcul :</b> moyenne des items disponibles.<br>
                <b>Nombre d’items utilisés :</b> {len(valid_items)}
                """,
                unsafe_allow_html=True
            )

            for item in valid_items:
                st.markdown(f"- {item}")

    summary_box(
        """
        <b>Note méthodologique :</b><br>
        L’alpha de Cronbach permet d’évaluer la cohérence interne des items composant chaque dimension.
        Une valeur élevée indique que les items mesurent de manière relativement cohérente une même
        dimension latente. Toutefois, l’alpha doit être interprété avec prudence et toujours en lien avec
        la cohérence conceptuelle des items.
        """,
        color=USJ_ORANGE,
        background="#FFF8F0"
    )


# =====================================================
# Display selected page
# =====================================================

if page == "Vue générale des indicateurs":
    page_indicators()


elif page == "Résultats descriptifs de toutes les questions":
    page_all_questions_results()

elif page == "Comparaison historique":
    page_historical_comparison()

elif page == "Facteurs clés d’amélioration":
    page_importance()

elif page == "Résultats descriptifs par section":
    page_descriptive_sections()

elif page == "Autres questions du questionnaire":
    page_other_questions()

elif page == "Statistiques inférentielles":
    page_inferential_statistics()

elif page == "Méthodologie des composantes":
    page_methodology()

elif page == "Rapport synthétique imprimable":
    page_printable_report()


# =====================================================
# Footer
# =====================================================

st.markdown(
    f"""
    <div style="
        margin-top:35px;
        padding:15px;
        background-color:{USJ_BLUE};
        color:white;
        border-radius:14px;
        text-align:center;
        font-size:14px;
        box-shadow:0 4px 14px rgba(0,0,0,0.08);
    ">
        {tr("footer")}
    </div>
    """,
    unsafe_allow_html=True
)
