import base64
import datetime
import html
import io
from pathlib import Path
import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="S&OP — Analyse SARR SKU × Agence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        :root {
            --bg-obsidian: #051F20;
            --bg-surface: #0B2B26;
            --bg-elevated: #123A34;
            --border-subtle: rgba(142, 182, 155, 0.24);
            --border-accent: rgba(190, 242, 100, 0.50);
            --text-light: #FFFFFF;
            --text-soft: #E6F2EC;
            --text-dark: #000000;
            --text-dark-muted: #000000;
            --accent-mint: #6EE7B7;s
            --accent-lime: #BEF264;
            --accent-teal: #14B8A6;
        }

        .stApp,
        .stApp p,
        .stApp div,
        .stApp label,
        .stMarkdown,
        .stMarkdown p,
        h1, h2, h3, h4, h5, h6 {
            color: var(--text-light);
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        /* Ne pas écraser la police des icônes Material de Streamlit */
        .stApp span:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(.material-icons) {
            color: var(--text-light);
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        [data-testid="stIconMaterial"],
        .material-symbols-rounded,
        .material-icons {
            font-family: 'Material Symbols Rounded', 'Material Icons' !important;
            font-feature-settings: 'liga' 1 !important;
        }

        .stApp {
            background: radial-gradient(circle at 82% 14%, rgba(20, 184, 166, 0.15) 0%, rgba(5, 31, 32, 0.0) 42%),
                        radial-gradient(circle at 12% 88%, rgba(190, 242, 100, 0.07) 0%, rgba(5, 31, 32, 0.0) 45%),
                        linear-gradient(180deg, #04191A 0%, #051F20 52%, #072627 100%);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #072425 0%, #041819 100%);
            border-right: 1px solid var(--border-subtle);
        }

        [data-testid="stSidebar"] *:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(.material-icons),
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p {
            color: var(--text-light) !important;
        }

        /* Zones claires : texte en noir (#000000) pour une lisibilité maximale */
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"],
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] div,
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] p,
        [data-testid="stFileUploaderDropzone"],
        [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] div,
        [data-testid="stFileUploaderDropzone"] p,
        [data-baseweb="popover"] *,
        [role="listbox"] *,
        [role="option"] *,
        ul[data-testid="stSelectboxVirtualDropdown"] *,
        .stDateInput input,
        .stTimeInput input {
            color: #000000 !important;
        }

        [data-testid="stFileUploaderDropzone"] {
            background-color: #EAF4EE !important;
            border: 1.5px dashed #147A68 !important;
            border-radius: 14px !important;
        }

        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzone"] small {
            color: #000000 !important;
            font-weight: 600 !important;
            opacity: 1 !important;
        }

        /* Suppression de l'icône/texte 'upload' qui chevauchait le bouton dans la dropzone */
        [data-testid="stFileUploaderDropzone"] [data-testid="stIconMaterial"],
        [data-testid="stFileUploaderDropzone"] .material-symbols-rounded,
        [data-testid="stFileUploaderDropzone"] .material-icons {
            display: none !important;
        }

        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button,
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button *,
        [data-testid="stFileUploaderDropzone"] button,
        [data-testid="stFileUploaderDropzone"] button * {
            background-color: #092927 !important;
            color: #FFFFFF !important;
            border: 1px solid #092927 !important;
        }

        [data-baseweb="popover"],
        [data-baseweb="popover"] > div,
        [role="listbox"],
        ul[data-testid="stSelectboxVirtualDropdown"] {
            background-color: #F2F8F4 !important;
            color: var(--text-dark) !important;
            border-color: #9BB8AA !important;
        }

        [role="option"]:hover,
        [role="option"][aria-selected="true"] {
            background-color: #CFEAD9 !important;
            color: var(--text-dark) !important;
        }

        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div,
        .stNumberInput input,
        .stTextInput input,
        .stTextArea textarea {
            background-color: #092927 !important;
            color: var(--text-light) !important;
            border-color: var(--border-subtle) !important;
            border-radius: 10px !important;
        }

        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [data-baseweb="tag"] span {
            color: var(--text-light) !important;
        }

        [data-baseweb="tag"] {
            background-color: rgba(20, 184, 166, 0.24) !important;
            border: 1px solid rgba(110, 231, 183, 0.4) !important;
        }

        [data-testid="stMainBlockContainer"],
        [data-testid="stAppViewBlockContainer"],
        .main .block-container {
            padding-top: 1.25rem !important;
        }
        [data-testid="stHeader"] {
            background: transparent !important;
            height: 2.1rem !important;
        }

        .sop-hero {
            background: linear-gradient(125deg, rgba(11, 43, 38, 0.94) 0%, rgba(5, 31, 32, 0.90) 65%, rgba(20, 184, 166, 0.16) 100%);
            border: 1px solid var(--border-subtle);
            border-radius: 20px;
            padding: 1.4rem 2rem;
            margin-bottom: 1.25rem;
            position: relative;
            overflow: hidden;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.38);
        }

        .sop-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            color: var(--accent-mint) !important;
            background: rgba(110, 231, 183, 0.12);
            border: 1px solid rgba(110, 231, 183, 0.30);
            padding: 0.3rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.7rem;
        }

        .sop-hero-title {
            font-family: 'Cormorant Garamond', Georgia, serif !important;
            font-size: 2.35rem;
            font-weight: 700;
            line-height: 1.08;
            color: #FFFFFF !important;
            margin: 0 0 0.45rem 0;
            letter-spacing: -0.01em;
        }

        .sop-hero-title em {
            font-style: italic;
            color: var(--accent-mint) !important;
            font-weight: 600;
        }

        .sop-hero-sub {
            color: var(--text-soft) !important;
            font-size: 0.95rem;
            line-height: 1.5;
            margin: 0;
            max-width: 78ch;
        }

        [data-testid="stMetric"] {
            background: linear-gradient(160deg, rgba(13, 49, 44, 0.90) 0%, rgba(7, 30, 31, 0.94) 100%);
            border: 1px solid var(--border-subtle);
            border-radius: 16px;
            padding: 0.95rem 1.1rem;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.26);
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] * {
            color: var(--text-soft) !important;
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] * {
            color: #FFFFFF !important;
            font-weight: 700 !important;
            font-size: 1.45rem !important;
        }

        [data-testid="stMetricDelta"],
        [data-testid="stMetricDelta"] > div,
        [data-testid="stMetricDelta"] span,
        [data-testid="stMetricDelta"] svg {
            background-color: rgba(110, 231, 183, 0.16) !important;
            color: #6EE7B7 !important;
            fill: #6EE7B7 !important;
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background-color: rgba(7, 30, 31, 0.80);
            padding: 0.35rem;
            border-radius: 14px;
            border: 1px solid var(--border-subtle);
            margin-bottom: 1rem;
        }

        .stTabs [data-baseweb="tab"],
        .stTabs [data-baseweb="tab"] * {
            border-radius: 10px;
            color: var(--text-soft) !important;
            font-weight: 600;
        }

        .stTabs [data-baseweb="tab"] {
            padding: 0.55rem 1.1rem;
        }

        .stTabs [aria-selected="true"],
        .stTabs [aria-selected="true"] * {
            background: linear-gradient(135deg, rgba(190, 242, 100, 0.18), rgba(110, 231, 183, 0.16)) !important;
            color: #FFFFFF !important;
            border-color: var(--border-accent) !important;
        }

        /* Tableaux S&OP : fond sombre, police claire, en-tête plus sombre en gras, grilles en vert fluo (#39FF14) */
        .sop-table-wrap {
            max-height: 460px;
            overflow: auto;
            border: 1.5px solid #39FF14;
            border-radius: 12px;
            background-color: #082425;
            margin-bottom: 1rem;
        }

        table.sop-grid-table {
            width: 100%;
            border-collapse: collapse;
            background-color: #082425;
            color: #FFFFFF;
            font-size: 0.85rem;
        }

        table.sop-grid-table thead th {
            position: sticky;
            top: 0;
            z-index: 2;
            background-color: #020C0D !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
            text-align: left;
            padding: 0.65rem 0.75rem;
            border: 1px solid #39FF14 !important;
            border-bottom: 2px solid #39FF14 !important;
            white-space: nowrap;
        }

        table.sop-grid-table tbody td {
            background-color: #082425 !important;
            color: #FFFFFF !important;
            padding: 0.52rem 0.75rem;
            border: 1px solid #39FF14 !important;
            white-space: nowrap;
        }

        table.sop-grid-table tbody td.num {
            text-align: right;
            font-variant-numeric: tabular-nums;
        }

        table.sop-grid-table tbody tr:nth-child(even) td {
            background-color: #0C2E30 !important;
            color: #FFFFFF !important;
        }

        table.sop-grid-table tbody tr:hover td {
            background-color: #133F42 !important;
        }

        [data-testid="stDataFrame"],
        [data-testid="stTable"] {
            border: 1.5px solid #39FF14 !important;
            border-radius: 12px !important;
            background-color: #082425 !important;
        }

        .stAlert,
        .stAlert * {
            color: var(--text-light) !important;
            background-color: rgba(11, 43, 38, 0.85) !important;
            border-color: var(--border-subtle) !important;
        }

        /* Boutons / badges clairs : police foncée (#051F20) */
        button[kind="primary"],
        button[kind="primary"] *,
        .stDownloadButton > button,
        .stDownloadButton > button * {
            color: #051F20 !important;
            font-weight: 700 !important;
        }

        .stDownloadButton > button {
            background: linear-gradient(135deg, #BEF264 0%, #86EFAC 100%) !important;
            border: none !important;
            border-radius: 999px !important;
            padding: 0.6rem 1.4rem !important;
            box-shadow: 0 10px 24px rgba(190, 242, 100, 0.22);
        }

        .stDownloadButton > button:hover {
            filter: brightness(1.05);
            transform: translateY(-1px);
        }

        /* Texte clair lisible uniquement sur les libellés des graphes sans altérer leurs couleurs */
        .js-plotly-plot .gtitle,
        .js-plotly-plot .xtitle,
        .js-plotly-plot .ytitle,
        .js-plotly-plot .legendtext,
        .js-plotly-plot .xtick text,
        .js-plotly-plot .ytick text {
            fill: #FFFFFF !important;
            color: #FFFFFF !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

MOIS_LBL = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]

COLOR_MAP_SOP = {
    "ALIGNÉ : Reconduire SARR": "#6EE7B7",
    "CRITIQUE OFFRE : Sécuriser capacité/stock + Rehausser PV": "#38BDF8",
    "SOUS-PRÉVISION : Rehausser PV 2027": "#BEF264",
    "SUR-PRÉVISION : Raboter PV 2027": "#FB7185",
    "TENSION MODÉRÉE : Réintégrer ruptures": "#FBBF24",
    "INACTIF (Purger 2027)": "#94A3B8",
}

MADAGASCAR_AGENCIES_GEO = {
    "00-Siege": {"ville": "Siège (Tana)", "lat": -18.8950, "lon": 47.5210, "region": "Analamanga", "textpos": "middle right"},
    "01-Agence Tanjombato": {"ville": "Tanjombato", "lat": -18.9560, "lon": 47.5280, "region": "Analamanga", "textpos": "bottom left"},
    "11-Agence Andranomahery": {"ville": "Andranomahery", "lat": -18.8420, "lon": 47.4920, "region": "Analamanga", "textpos": "top left"},
    "03-Agence-Usine-Diego": {"ville": "Diego", "lat": -12.2787, "lon": 49.2917, "region": "Diana", "textpos": "top right"},
    "04-Agence Tulear": {"ville": "Tuléar", "lat": -23.3500, "lon": 43.6667, "region": "Atsimo-Andrefana", "textpos": "middle left"},
    "05-Agence Fianarantsoa": {"ville": "Fianarantsoa", "lat": -21.4527, "lon": 47.0857, "region": "Haute Matsiatra", "textpos": "middle left"},
    "06-Agence Ihosy": {"ville": "Ihosy", "lat": -22.4000, "lon": 46.1333, "region": "Ihorombe", "textpos": "bottom left"},
    "07-Agence Majunga": {"ville": "Majunga", "lat": -15.7167, "lon": 46.3167, "region": "Boeny", "textpos": "middle left"},
    "08-Agence Manakara": {"ville": "Manakara", "lat": -22.1486, "lon": 48.0106, "region": "Fitovinany", "textpos": "middle right"},
    "09-Agence Tamatave": {"ville": "Tamatave", "lat": -18.1492, "lon": 49.4023, "region": "Atsinanana", "textpos": "middle right"},
    "12-Agence Antsirabe": {"ville": "Antsirabe", "lat": -19.8659, "lon": 47.0333, "region": "Vakinankaratra", "textpos": "bottom right"},
    "18-Agence Ambanja": {"ville": "Ambanja", "lat": -13.6833, "lon": 48.4500, "region": "Diana", "textpos": "bottom right"},
    "19-Agence Sambava": {"ville": "Sambava", "lat": -14.2667, "lon": 50.1667, "region": "Sava", "textpos": "middle right"},
    "21-Agence Nosy-Be": {"ville": "Nosy-Be", "lat": -13.3800, "lon": 48.2600, "region": "Diana", "textpos": "top left"},
    "23-Agence Morondava": {"ville": "Morondava", "lat": -20.2833, "lon": 44.2833, "region": "Menabe", "textpos": "middle left"},
    "24-Agence Fort-Dauphin": {"ville": "Fort-Dauphin", "lat": -25.0325, "lon": 46.9922, "region": "Anosy", "textpos": "bottom right"},
}


def resolve_agency_geo(agence_name: str):
    if not isinstance(agence_name, str):
        return None
    if agence_name in MADAGASCAR_AGENCIES_GEO:
        return MADAGASCAR_AGENCIES_GEO[agence_name]
    low = agence_name.lower()
    keyword_map = [
        ("tanjombato", "01-Agence Tanjombato"),
        ("andranomahery", "11-Agence Andranomahery"),
        ("siege", "00-Siege"),
        ("diego", "03-Agence-Usine-Diego"),
        ("antsiranana", "03-Agence-Usine-Diego"),
        ("tulear", "04-Agence Tulear"),
        ("toliara", "04-Agence Tulear"),
        ("fianar", "05-Agence Fianarantsoa"),
        ("ihosy", "06-Agence Ihosy"),
        ("majunga", "07-Agence Majunga"),
        ("mahajanga", "07-Agence Majunga"),
        ("manakara", "08-Agence Manakara"),
        ("tamatave", "09-Agence Tamatave"),
        ("toamasina", "09-Agence Tamatave"),
        ("antsirabe", "12-Agence Antsirabe"),
        ("ambanja", "18-Agence Ambanja"),
        ("sambava", "19-Agence Sambava"),
        ("nosy", "21-Agence Nosy-Be"),
        ("morondava", "23-Agence Morondava"),
        ("fort-dauphin", "24-Agence Fort-Dauphin"),
        ("tolanaro", "24-Agence Fort-Dauphin"),
    ]
    for kw, ref_key in keyword_map:
        if kw in low:
            return MADAGASCAR_AGENCIES_GEO[ref_key]
    return None

ACTIVE_SKUS_2027 = [
    "Booster Appel-Mix 50CL VER",
    "Booster Tornado 50CL VER VER",
    "Caprice Ananas 100 cl VER",
    "Caprice Ananas 150 cl PET",
    "Caprice Ananas 30 cl VER",
    "Caprice Bonbon Anglais 100 cl VER",
    "Caprice Bonbon Anglais 150 cl PET",
    "Caprice Bonbon Anglais 30 cl VER",
    "Caprice Bonbon Anglais 35 cl PET",
    "Caprice Bonbon Anglais 50 cl PET",
    "Caprice Grenadine 100 cl VER",
    "Caprice Grenadine 150 cl PET",
    "Caprice Grenadine 30 cl VER",
    "Caprice Grenadine 33 cl CAN",
    "Caprice Grenadine 35 cl PET",
    "Caprice Grenadine 50 cl PET",
    "Caprice Orange 100 cl VER",
    "Caprice Orange 150 cl PET",
    "Caprice Orange 30 cl VER",
    "Caprice Orange 33 cl CAN",
    "Caprice Orange 35 cl PET",
    "Caprice Orange 50 cl PET",
    "Caprice Bonbon Anglais 33 cl CAN",
    "Caprice Citron 100 cl VER",
    "Caprice Citron 150 cl PET",
    "Caprice Citron 30 cl VER",
    "Caprice Citron 50 cl PET",
    "Tonic 100 cl VER",
    "Tonic 30 cl VER",
    "World Cola 100cl VER",
    "World Cola 100cl WOCO VER",
    "World Cola 150cl PET",
    "World Cola 30cl VER",
    "World Cola 30cl WOCO VER",
    "World Cola 33 cl CAN",
    "World Cola 35cl PET",
    "World Cola 50cl PET",
    "Beaufort 33 CL CAN",
    "Beaufort 33CL VER",
    "FRESH 33 cl CAN",
    "THB Fresh 33 cl VER",
    "THB Fresh 65 cl VER",
    "Gold 8 50 cl CAN",
    "Gold 8 50 cl VER",
    "Gold Blanche 33cl VER",
    "Gold Blanche 50 cl CAN",
    "Gold Blanche 50 cl VER",
    "Gold Blonde 33 cl VER",
    "Gold Blonde 50 cl CAN",
    "Gold Blonde 50 cl VER",
    "Gold Blonde 65 cl VER",
    "Queen s 65 cl VER",
    "THB Pilsener 33 cl VER",
    "THB Pilsener 50 cl CAN",
    "THB Pilsener 65 cl VER",
    "Cristal 100 cl VER",
    "Cristal 150 cl PET",
    "Cristal 30 cl VER",
    "Cristal 50 cl VER",
    "Cristalline 100 cl PET",
    "Cristalline 200 cl PET",
    "Eau vive 150 cl PET",
    "Eau vive 50 cl PET",
    "Eau vive 50 cl VER",
    "FOSA 50 cl CAN",
    "XXL 30cl BOB VER",
    "XXL 30cl VER",
    "XXL 33 cl CAN",
    "XXL 35cl PET",
]
ACTIVE_SKUS_2027_NORM = {s.strip().lower() for s in ACTIVE_SKUS_2027}

DEFAULT_NEW_SKU_VOLUMES_2027 = {
    "caprice grenadine 33 cl can": 2693.7,
    "caprice orange 33 cl can": 3447.2,
    "caprice bonbon anglais 33 cl can": 4513.6,
    "caprice citron 100 cl ver": 5589.9,
    "caprice citron 150 cl pet": 29901.8,
    "caprice citron 30 cl ver": 4026.7,
    "caprice citron 50 cl pet": 12739.1,
    "world cola 33 cl can": 2800.7,
    "beaufort 33 cl can": 12347.1,
    "eau vive 50 cl ver": 998.2,
    "fosa 50 cl can": 15000.0,
    "xxl 33 cl can": 3079.4,
}


AGENCY_REGIONS_SOP = {
    "11": "CENTRE",
    "12": "CENTRE",
    "03": "NORD",
    "07": "NORD",
    "18": "NORD",
    "19": "NORD",
    "21": "NORD",
    "09": "EST",
    "01": "EST",
    "04": "SUD",
    "05": "SUD",
    "06": "SUD",
    "08": "SUD",
    "23": "SUD",
    "24": "SUD",
}
REGION_ORDER_SOP = ["CENTRE", "NORD", "EST", "SUD"]


def get_agency_region_sop(ag_value: str) -> str:
    s = str(ag_value or "").strip()
    m = re.match(r"^(\d{1,2})", s)
    if m:
        code2 = m.group(1).zfill(2)
        if code2 in AGENCY_REGIONS_SOP:
            return AGENCY_REGIONS_SOP[code2]
    return "AUTRE"


NORD_AGENCIES_2027 = {"03", "18", "19", "21"}
AUTRES_AGENCIES_2027 = {"01", "04", "05", "06", "07", "08", "09", "11", "12", "23", "24"}


def norm_article_name(article: str) -> str:
    s = str(article).strip()
    return (s.split("-", 1)[1] if "-" in s else s).strip().lower()


def is_sku_present_in_agency_2027(article: str, ag_code: str, use_overrides: bool = True) -> bool:
    m_ag = re.match(r"^(\d{2})", str(ag_code).strip())
    if not m_ag:
        return True
    ag2 = m_ag.group(1)
    norm = norm_article_name(article)
    if use_overrides:
        try:
            overrides = st.session_state.get("sku_agency_overrides_2027")
            if overrides and (norm, ag2) in overrides:
                return bool(overrides[(norm, ag2)])
        except Exception:
            pass
    compact = re.sub(r"\s+", " ", norm)
    tokens = set(re.findall(r"[a-z0-9]+", compact))
    seg, _ = classify_segment_brand(article)

    if "bob" in tokens:
        return ag2 in AUTRES_AGENCIES_2027
    if "gold" in tokens and "blonde" in tokens and "65" in tokens and "ver" in tokens:
        return ag2 in NORD_AGENCIES_2027
    if "cristal" in tokens and ("30 cl" in compact or "30cl" in compact):
        return ag2 in NORD_AGENCIES_2027
    if "cristal" in tokens and ("100 cl" in compact or "100cl" in compact):
        return ag2 in NORD_AGENCIES_2027
    if seg == "BG" and "pet" in tokens and ("35 cl" in compact or "35cl" in compact):
        return ag2 in AUTRES_AGENCIES_2027
    return True


def has_reactivation_rule_2027(article: str, ag_code: str, date_rules: list[dict] | None = None) -> bool:
    rules = date_rules if date_rules is not None else st.session_state.get("sku_agency_date_rules_2027", [])
    if not rules:
        return False
    m_ag = re.match(r"^(\d{2})", str(ag_code).strip())
    ag2 = m_ag.group(1) if m_ag else str(ag_code).strip()
    art_norm = norm_article_name(article)
    for r in rules:
        if str(r.get("Action", "")).strip() != "Réactiver":
            continue
        r_sku = str(r.get("SKU", "") or "").strip()
        r_ag = str(r.get("Agence", "") or "").strip()
        if r_sku != "Tous les SKU" and norm_article_name(r_sku) != art_norm:
            continue
        if r_ag != "Toutes les agences":
            m_ra = re.match(r"^(\d{2})", r_ag)
            r_ag2 = m_ra.group(1) if m_ra else r_ag
            if r_ag2 != ag2:
                continue
        return True
    return False



def _parse_iso_date_safe(val):
    if isinstance(val, pd.Timestamp):
        return val.date()
    if isinstance(val, datetime.date):
        return val
    if isinstance(val, str):
        try:
            return datetime.date.fromisoformat(val.strip()[:10])
        except ValueError:
            return None
    return None


def is_sku_agency_active_any_day_2027(
    article: str,
    ag_code: str,
    date_rules: list[dict] | None = None,
) -> bool:
    base_ok = bool(is_sku_present_in_agency_2027(article, ag_code))
    rules = date_rules if date_rules is not None else st.session_state.get("sku_agency_date_rules_2027", [])
    if not rules:
        return base_ok
    m_ag = re.match(r"^(\d{2})", str(ag_code).strip())
    ag2 = m_ag.group(1) if m_ag else str(ag_code).strip()
    art_norm = norm_article_name(article)
    d_start = datetime.date(2027, 1, 1)
    d_end = datetime.date(2027, 12, 31)
    n_days = 365

    matching = []
    for r in rules:
        r_sku = str(r.get("SKU", "") or "").strip()
        r_ag = str(r.get("Agence", "") or "").strip()
        if r_sku != "Tous les SKU" and norm_article_name(r_sku) != art_norm:
            continue
        if r_ag != "Toutes les agences":
            m_ra = re.match(r"^(\d{2})", r_ag)
            r_ag2 = m_ra.group(1) if m_ra else r_ag
            if r_ag2 != ag2:
                continue
        d0 = _parse_iso_date_safe(r.get("Date_debut"))
        d1 = _parse_iso_date_safe(r.get("Date_fin"))
        if d0 is None or d1 is None:
            continue
        if d1 < d0:
            d0, d1 = d1, d0
        d0_c = max(d_start, d0)
        d1_c = min(d_end, d1)
        if d1_c < d0_c:
            continue
        matching.append((
            (d0_c - d_start).days,
            (d1_c - d_start).days,
            str(r.get("Action", "Désactiver") or "Désactiver").strip() == "Réactiver",
        ))
    if not matching:
        return base_ok
    day_vec = np.ones(n_days, dtype=bool) if base_ok else np.zeros(n_days, dtype=bool)
    for i0, i1, is_en in matching:
        day_vec[i0 : i1 + 1] = is_en
    return bool(day_vec.any())


def is_sku_agency_active_on_date_2027(
    article: str,
    ag_code: str,
    ref_date: datetime.date | None = None,
    date_rules: list[dict] | None = None,
) -> bool:
    """Retourne le statut effectif (coché/décoché) d'un couple SKU × Agence à une date donnée."""
    d_ref = ref_date if ref_date is not None else datetime.date.today()
    status = bool(is_sku_present_in_agency_2027(article, ag_code))
    rules = date_rules if date_rules is not None else st.session_state.get("sku_agency_date_rules_2027", [])
    if not rules:
        return status
    m_ag = re.match(r"^(\d{2})", str(ag_code).strip())
    ag2 = m_ag.group(1) if m_ag else str(ag_code).strip()
    art_norm = norm_article_name(article)
    for r in rules:
        r_sku = str(r.get("SKU", "") or "").strip()
        r_ag = str(r.get("Agence", "") or "").strip()
        if r_sku != "Tous les SKU" and norm_article_name(r_sku) != art_norm:
            continue
        if r_ag != "Toutes les agences":
            m_ra = re.match(r"^(\d{2})", r_ag)
            r_ag2 = m_ra.group(1) if m_ra else r_ag
            if r_ag2 != ag2:
                continue
        d0 = _parse_iso_date_safe(r.get("Date_debut"))
        d1 = _parse_iso_date_safe(r.get("Date_fin"))
        if d0 is None or d1 is None:
            continue
        if d1 < d0:
            d0, d1 = d1, d0
        if d0 <= d_ref <= d1:
            status = (str(r.get("Action", "Désactiver") or "Désactiver").strip() == "Réactiver")
    return status

def build_sku_agency_date_alerts_df(
    date_rules: list[dict] | None = None,
    today: datetime.date | None = None,
) -> pd.DataFrame:
    rules = date_rules if date_rules is not None else st.session_state.get("sku_agency_date_rules_2027", [])
    cols = ["SKU", "Agence", "Action", "Date début", "Date fin", "Jours restants", "Statut", "Commentaire", "_sort_key", "_active_alert"]
    if not rules:
        return pd.DataFrame(columns=cols)
    ref_day = today if today is not None else datetime.date.today()
    rows = []
    for r in rules:
        d0 = _parse_iso_date_safe(r.get("Date_debut"))
        d1 = _parse_iso_date_safe(r.get("Date_fin"))
        if d0 is None or d1 is None:
            continue
        if d1 < d0:
            d0, d1 = d1, d0
        days_to_start = (d0 - ref_day).days
        days_to_end = (d1 - ref_day).days
        if days_to_end < 0:
            statut = "✅ Terminé"
            j_rest_txt = f"Terminé ({abs(days_to_end)} j)"
            active_al = False
            sort_k = 4
        elif days_to_start <= 0 <= days_to_end:
            statut = "🚨 En cours"
            j_rest_txt = f"En cours (fin dans {days_to_end} j)"
            active_al = True
            sort_k = 0
        elif days_to_start <= 7:
            statut = "⚠️ Imminent (≤ 7 j)"
            j_rest_txt = f"J-{days_to_start}"
            active_al = True
            sort_k = 1
        elif days_to_start <= 30:
            statut = "⏳ Bientôt (≤ 30 j)"
            j_rest_txt = f"J-{days_to_start}"
            active_al = True
            sort_k = 2
        else:
            statut = "📅 Planifié"
            j_rest_txt = f"J-{days_to_start}"
            active_al = True
            sort_k = 3
        rows.append({
            "SKU": str(r.get("SKU", "") or ""),
            "Agence": str(r.get("Agence", "") or ""),
            "Action": str(r.get("Action", "Désactiver") or "Désactiver"),
            "Date début": d0.strftime("%d/%m/%Y"),
            "Date fin": d1.strftime("%d/%m/%Y"),
            "Jours restants": j_rest_txt,
            "Statut": statut,
            "Commentaire": str(r.get("Commentaire", "") or ""),
            "_sort_key": (sort_k, days_to_start),
            "_active_alert": active_al,
        })
    if not rows:
        return pd.DataFrame(columns=cols)
    df_al = pd.DataFrame(rows).sort_values("_sort_key").reset_index(drop=True)
    return df_al

def apply_sku_agency_presence_2027(
    df_in: pd.DataFrame,
    week_labels: list[str],
    week_meta: pd.DataFrame | None = None,
    date_rules: list[dict] | None = None,
    use_overrides: bool = True,
) -> pd.DataFrame:
    if df_in.empty:
        return df_in
    df_out = df_in.copy()
    rules = date_rules if date_rules is not None else []

    mask_base = pd.Series(
        [is_sku_present_in_agency_2027(a, g, use_overrides=use_overrides) for a, g in zip(df_out["Article"], df_out["ag_code"])],
        index=df_out.index,
    )

    if not rules:
        if mask_base.all():
            return df_out
        zero_cols = (
            ["SARR_NC_hl_m", "Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl"]
            + [f"Prev_2027_{m}" for m in MOIS_LBL]
            + [f"Rup_2027_{m}" for m in MOIS_LBL]
            + [f"Net_2027_{m}" for m in MOIS_LBL]
            + [f"W_NC_{w}" for w in week_labels]
            + [f"W_Rup_{w}" for w in week_labels]
            + [f"W_Net_{w}" for w in week_labels]
        )
        zero_cols = [c for c in zero_cols if c in df_out.columns]
        df_out.loc[~mask_base, zero_cols] = 0.0
        df_out["Ajustement_2027_hl"] = df_out["Baseline_2027_NC_hl"] - df_out["PV_Annualise_2026_hl"]
        df_out["Ajustement_2027_%"] = np.where(
            df_out["PV_Annualise_2026_hl"] > 0,
            (df_out["Baseline_2027_NC_hl"] / df_out["PV_Annualise_2026_hl"] - 1.0) * 100.0,
            np.nan,
        )
        return df_out

    # Calendrier 2027 (365 jours)
    d_start_2027 = datetime.date(2027, 1, 1)
    n_days_2027 = 365
    cal_dates = [d_start_2027 + datetime.timedelta(days=i) for i in range(n_days_2027)]
    month_masks = [
        np.array([d.month == (mi + 1) for d in cal_dates], dtype=bool)
        for mi in range(12)
    ]
    week_masks = {}
    if week_meta is not None and not week_meta.empty:
        for _, wm_r in week_meta.iterrows():
            w_lbl = str(wm_r["week_label"])
            d0 = max(d_start_2027, wm_r["Debut"])
            d1 = min(datetime.date(2027, 12, 31), wm_r["Fin"])
            i0 = (d0 - d_start_2027).days
            i1 = (d1 - d_start_2027).days
            if 0 <= i0 <= i1 < n_days_2027:
                week_masks[w_lbl] = (i0, i1)

    # Normaliser les règles une seule fois
    parsed_rules = []
    for r in rules:
        r_sku = str(r.get("SKU", "") or "").strip()
        r_ag = str(r.get("Agence", "") or "").strip()
        r_act = str(r.get("Action", "Désactiver") or "Désactiver").strip()
        d_deb = r.get("Date_debut")
        d_fin = r.get("Date_fin")
        if isinstance(d_deb, str):
            try:
                d_deb = datetime.date.fromisoformat(d_deb[:10])
            except ValueError:
                continue
        if isinstance(d_fin, str):
            try:
                d_fin = datetime.date.fromisoformat(d_fin[:10])
            except ValueError:
                continue
        if not isinstance(d_deb, datetime.date) or not isinstance(d_fin, datetime.date):
            continue
        if d_fin < d_deb:
            d_deb, d_fin = d_fin, d_deb
        d_deb_c = max(d_start_2027, d_deb)
        d_fin_c = min(datetime.date(2027, 12, 31), d_fin)
        if d_fin_c < d_deb_c:
            continue
        m_ra = re.match(r"^(\d{2})", r_ag)
        r_ag2 = m_ra.group(1) if m_ra else r_ag
        parsed_rules.append({
            "sku_all": (r_sku == "Tous les SKU"),
            "sku_norm": norm_article_name(r_sku),
            "ag_all": (r_ag == "Toutes les agences"),
            "ag2": r_ag2,
            "is_enable": (r_act == "Réactiver"),
            "i0": (d_deb_c - d_start_2027).days,
            "i1": (d_fin_c - d_start_2027).days,
        })

    zero_cols = (
        ["SARR_NC_hl_m", "Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl"]
        + [f"Prev_2027_{m}" for m in MOIS_LBL]
        + [f"Rup_2027_{m}" for m in MOIS_LBL]
        + [f"Net_2027_{m}" for m in MOIS_LBL]
        + [f"W_NC_{w}" for w in week_labels]
        + [f"W_Rup_{w}" for w in week_labels]
        + [f"W_Net_{w}" for w in week_labels]
    )
    zero_cols = [c for c in zero_cols if c in df_out.columns]

    for idx in df_out.index:
        art = str(df_out.at[idx, "Article"])
        art_norm = norm_article_name(art)
        ag_raw = str(df_out.at[idx, "ag_code"]).strip()
        m_ag = re.match(r"^(\d{2})", ag_raw)
        ag2 = m_ag.group(1) if m_ag else ag_raw
        base_ok = bool(mask_base.at[idx])

        matching = [
            pr for pr in parsed_rules
            if (pr["sku_all"] or pr["sku_norm"] == art_norm)
            and (pr["ag_all"] or pr["ag2"] == ag2)
        ]
        if not matching:
            if not base_ok:
                df_out.loc[idx, zero_cols] = 0.0
            continue

        day_vec = np.ones(n_days_2027, dtype=bool) if base_ok else np.zeros(n_days_2027, dtype=bool)
        for pr in matching:
            day_vec[pr["i0"] : pr["i1"] + 1] = pr["is_enable"]

        if not day_vec.any():
            df_out.loc[idx, zero_cols] = 0.0
            continue

        for mi, m_lbl in enumerate(MOIS_LBL):
            ratio_m = float(day_vec[month_masks[mi]].mean())
            for pref in ("Prev_2027_", "Rup_2027_", "Net_2027_"):
                col_m = f"{pref}{m_lbl}"
                if col_m in df_out.columns:
                    df_out.at[idx, col_m] = float(df_out.at[idx, col_m]) * ratio_m

        for w_lbl in week_labels:
            if w_lbl in week_masks:
                i0, i1 = week_masks[w_lbl]
                ratio_w = float(day_vec[i0 : i1 + 1].mean())
            else:
                ratio_w = 1.0 if base_ok else 0.0
            for pref in ("W_NC_", "W_Rup_", "W_Net_"):
                col_w = f"{pref}{w_lbl}"
                if col_w in df_out.columns:
                    df_out.at[idx, col_w] = float(df_out.at[idx, col_w]) * ratio_w

        prev_cols_m = [f"Prev_2027_{m}" for m in MOIS_LBL if f"Prev_2027_{m}" in df_out.columns]
        rup_cols_m = [f"Rup_2027_{m}" for m in MOIS_LBL if f"Rup_2027_{m}" in df_out.columns]
        net_cols_m = [f"Net_2027_{m}" for m in MOIS_LBL if f"Net_2027_{m}" in df_out.columns]
        if prev_cols_m:
            df_out.at[idx, "Baseline_2027_NC_hl"] = float(df_out.loc[idx, prev_cols_m].sum())
        if rup_cols_m:
            df_out.at[idx, "Rupture_2027_hl"] = float(df_out.loc[idx, rup_cols_m].sum())
        if net_cols_m:
            df_out.at[idx, "Prev_2027_Contrainte_hl"] = float(df_out.loc[idx, net_cols_m].sum())

    df_out["Ajustement_2027_hl"] = df_out["Baseline_2027_NC_hl"] - df_out["PV_Annualise_2026_hl"]
    df_out["Ajustement_2027_%"] = np.where(
        df_out["PV_Annualise_2026_hl"] > 0,
        (df_out["Baseline_2027_NC_hl"] / df_out["PV_Annualise_2026_hl"] - 1.0) * 100.0,
        np.nan,
    )
    return df_out


def get_hist_zero_sku_codes(dh_df: pd.DataFrame) -> set[str]:
    if dh_df is None or dh_df.empty:
        return set()
    m_cols = [c for c in dh_df.columns if re.match(r"^(2023|2024|2025)\s+\d{2}$", str(c))]
    if not m_cols:
        return set()
    tmp = dh_df[["sku_code"] + m_cols].copy()
    for c in m_cols:
        tmp[c] = pd.to_numeric(tmp[c], errors="coerce").fillna(0.0)
    tot_sku = tmp.groupby("sku_code")[m_cols].sum().sum(axis=1)
    return set(tot_sku[tot_sku > 0].index)


def apply_new_sku_volume_overrides(
    df_in: pd.DataFrame,
    overrides_map: dict[str, float],
    target_mode: str,
    week_labels: list[str],
    only_active_scope: bool = True,
) -> pd.DataFrame:
    if df_in.empty or not overrides_map:
        return df_in
    df_out = df_in.copy()
    art_norm_ser = df_out["Article"].astype(str).apply(norm_article_name)
    target_col = "Baseline_2027_NC_hl" if target_mode.startswith("Baseline") else "Prev_2027_Contrainte_hl"

    scale_cols = (
        ["SARR_NC_hl_m", "Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl"]
        + [f"Prev_2027_{m}" for m in MOIS_LBL]
        + [f"Rup_2027_{m}" for m in MOIS_LBL]
        + [f"Net_2027_{m}" for m in MOIS_LBL]
        + [f"W_NC_{w}" for w in week_labels]
        + [f"W_Net_{w}" for w in week_labels]
    )
    scale_cols = [c for c in scale_cols if c in df_out.columns]

    prev_m_cols = [f"Prev_2027_{m}" for m in MOIS_LBL if f"Prev_2027_{m}" in df_out.columns]
    nat_m_shares = None
    if len(prev_m_cols) == 12:
        _nat_m_sums = df_out[prev_m_cols].sum(axis=0).to_numpy(dtype=float)
        _nat_m_tot = float(_nat_m_sums.sum())
        nat_m_shares = (_nat_m_sums / _nat_m_tot) if _nat_m_tot > 0 else np.full(12, 1.0 / 12.0)

    for k_norm, target_vol in overrides_map.items():
        if target_vol is None or pd.isna(target_vol):
            continue
        mask_sku = art_norm_ser == k_norm
        if not mask_sku.any():
            continue
        mask_denom = (mask_sku & df_out["Actif_3M"]) if only_active_scope else mask_sku
        if not mask_denom.any():
            mask_denom = mask_sku
        cur_tot = float(df_out.loc[mask_denom, target_col].sum())
        if cur_tot <= 0:
            continue
        ratio = float(target_vol) / cur_tot
        # Si un nouveau SKU sans historique complet a des mois à 0 (ex: Beaufort 33 CL CAN,
        # FRESH 33 cl CAN, Caprice Citron, etc.), on réajuste son profil mensuel/hebdomadaire
        # à partir des références similaires ayant un historique complet sur 12 mois :
        # 1) même Marque + même Format, 2) même Marque, 3) même Segment + même Format,
        # 4) même Segment, 5) saisonnalité nationale.
        sku_m_sums = df_out.loc[mask_denom, prev_m_cols].sum(axis=0).to_numpy(dtype=float) if len(prev_m_cols) == 12 else np.array([])
        has_zero_month = (len(sku_m_sums) == 12) and bool(np.any(sku_m_sums <= 0.0)) and float(target_vol) > 0.0
        if has_zero_month and nat_m_shares is not None:
            _sku_seg = str(df_out.loc[mask_sku, "Segment"].iloc[0]) if "Segment" in df_out.columns else ""
            _sku_br = str(df_out.loc[mask_sku, "Marque"].iloc[0]) if "Marque" in df_out.columns else ""
            _sku_fmt = str(df_out.loc[mask_sku, "Format"].iloc[0]) if "Format" in df_out.columns else ""
            _ref_mask_candidates = []
            if "Marque" in df_out.columns and "Format" in df_out.columns:
                _ref_mask_candidates.append((~mask_sku) & (df_out["Marque"] == _sku_br) & (df_out["Format"] == _sku_fmt))
            if "Marque" in df_out.columns:
                _ref_mask_candidates.append((~mask_sku) & (df_out["Marque"] == _sku_br))
            if "Segment" in df_out.columns and "Format" in df_out.columns:
                _ref_mask_candidates.append((~mask_sku) & (df_out["Segment"] == _sku_seg) & (df_out["Format"] == _sku_fmt))
            if "Segment" in df_out.columns:
                _ref_mask_candidates.append((~mask_sku) & (df_out["Segment"] == _sku_seg))

            ref_m_shares = nat_m_shares
            ref_mask_used = None
            for _rm in _ref_mask_candidates:
                if _rm.any():
                    _rm_sums = df_out.loc[_rm, prev_m_cols].sum(axis=0).to_numpy(dtype=float)
                    _rm_tot = float(_rm_sums.sum())
                    if _rm_tot > 0 and bool(np.all(_rm_sums > 0.0)):
                        ref_m_shares = _rm_sums / _rm_tot
                        ref_mask_used = _rm
                        break

            ag_vols = df_out.loc[mask_sku, target_col].to_numpy(dtype=float)
            ag_sum = float(ag_vols.sum())
            ag_shares = (ag_vols / ag_sum) if ag_sum > 0 else np.full(len(ag_vols), 1.0 / max(len(ag_vols), 1))
            base_vals = df_out.loc[mask_sku, "Baseline_2027_NC_hl"].to_numpy(dtype=float)
            rup_vals = df_out.loc[mask_sku, "Rupture_2027_hl"].to_numpy(dtype=float) if "Rupture_2027_hl" in df_out.columns else np.zeros_like(base_vals)
            tx_r = np.where(base_vals > 0, np.clip(rup_vals / base_vals, 0.0, 0.95), 0.0)
            target_nc_tot = float(target_vol) if target_mode.startswith("Baseline") else float(target_vol) / max(1.0 - float(np.mean(tx_r)), 0.05)
            # Hybride : les mois sans historique prennent le poids de la référence similaire,
            # et les mois ayant déjà de l'historique conservent strictement leurs poids relatifs propres.
            _pos_m = sku_m_sums > 0.0
            _zero_m = ~_pos_m
            if _pos_m.any() and _zero_m.any():
                _zero_w = float(ref_m_shares[_zero_m].sum())
                _rem_w = max(1.0 - _zero_w, 0.0)
                _own_pos_tot = float(sku_m_sums[_pos_m].sum())
                _hybrid_shares = np.zeros(12, dtype=float)
                _hybrid_shares[_zero_m] = ref_m_shares[_zero_m]
                if _own_pos_tot > 0:
                    _hybrid_shares[_pos_m] = _rem_w * (sku_m_sums[_pos_m] / _own_pos_tot)
                else:
                    _hybrid_shares[_pos_m] = _rem_w * (ref_m_shares[_pos_m] / max(float(ref_m_shares[_pos_m].sum()), 1e-12))
                _hs_sum = float(_hybrid_shares.sum())
                final_m_shares = (_hybrid_shares / _hs_sum) if _hs_sum > 0 else ref_m_shares
            else:
                final_m_shares = ref_m_shares
            new_nc_m = (ag_shares[:, None] * target_nc_tot) * final_m_shares[None, :]
            new_rup_m = new_nc_m * tx_r[:, None]
            new_net_m = new_nc_m - new_rup_m
            for _mi, _ml in enumerate(MOIS_LBL):
                if f"Prev_2027_{_ml}" in df_out.columns:
                    df_out.loc[mask_sku, f"Prev_2027_{_ml}"] = new_nc_m[:, _mi]
                if f"Rup_2027_{_ml}" in df_out.columns:
                    df_out.loc[mask_sku, f"Rup_2027_{_ml}"] = new_rup_m[:, _mi]
                if f"Net_2027_{_ml}" in df_out.columns:
                    df_out.loc[mask_sku, f"Net_2027_{_ml}"] = new_net_m[:, _mi]
            df_out.loc[mask_sku, "Baseline_2027_NC_hl"] = new_nc_m.sum(axis=1)
            df_out.loc[mask_sku, "Rupture_2027_hl"] = new_rup_m.sum(axis=1)
            df_out.loc[mask_sku, "Prev_2027_Contrainte_hl"] = new_net_m.sum(axis=1)
            df_out.loc[mask_sku, "SARR_NC_hl_m"] = new_nc_m.sum(axis=1) / 12.0
            # Re-ventilation hebdomadaire basée sur le profil des références similaires
            _w_src = df_out.loc[ref_mask_used] if ref_mask_used is not None else df_out
            _w_nc_c = [f"W_NC_{w}" for w in week_labels if f"W_NC_{w}" in df_out.columns]
            _w_net_c = [f"W_Net_{w}" for w in week_labels if f"W_Net_{w}" in df_out.columns]
            if _w_nc_c:
                _tot_w_nc = _w_src[_w_nc_c].sum(axis=0).to_numpy(dtype=float)
                _tot_w_nc_s = float(_tot_w_nc.sum())
                if _tot_w_nc_s > 0:
                    _w_sh = _tot_w_nc / _tot_w_nc_s
                    df_out.loc[mask_sku, _w_nc_c] = (new_nc_m.sum(axis=1)[:, None]) * _w_sh[None, :]
            if _w_net_c:
                _tot_w_net = _w_src[_w_net_c].sum(axis=0).to_numpy(dtype=float)
                _tot_w_net_s = float(_tot_w_net.sum())
                if _tot_w_net_s > 0:
                    _w_sh_n = _tot_w_net / _tot_w_net_s
                    df_out.loc[mask_sku, _w_net_c] = (new_net_m.sum(axis=1)[:, None]) * _w_sh_n[None, :]
        else:
            df_out.loc[mask_sku, scale_cols] = df_out.loc[mask_sku, scale_cols] * ratio

    df_out["Ajustement_2027_hl"] = df_out["Baseline_2027_NC_hl"] - df_out["PV_Annualise_2026_hl"]
    df_out["Ajustement_2027_%"] = np.where(
        df_out["PV_Annualise_2026_hl"] > 0,
        (df_out["Baseline_2027_NC_hl"] / df_out["PV_Annualise_2026_hl"] - 1.0) * 100.0,
        np.nan,
    )
    return df_out


def add_custom_new_products_2027(
    df_in: pd.DataFrame,
    custom_products: list[dict],
    nat_coeff_2026: np.ndarray,
    week_labels: list[str],
    week_meta: pd.DataFrame,
) -> pd.DataFrame:
    if not custom_products:
        return df_in
    df_out = df_in.copy()

    # Mix agences basé sur les volumes existants
    ag_ref = (
        df_out.groupby(["ag_code", "nom agence"], as_index=False)["Baseline_2027_NC_hl"]
        .sum()
    )
    ag_tot = float(ag_ref["Baseline_2027_NC_hl"].sum())
    if ag_tot > 0:
        ag_ref["share"] = ag_ref["Baseline_2027_NC_hl"] / ag_tot
    else:
        ag_ref["share"] = 1.0 / max(len(ag_ref), 1)

    coeff_arr = np.asarray(nat_coeff_2026, dtype=float)
    if coeff_arr.shape != (12,) or coeff_arr.sum() <= 0:
        coeff_arr = np.ones(12, dtype=float)

    # Poids hebdomadaires nationaux depuis les prévisions existantes
    w_nc_cols = [f"W_NC_{w}" for w in week_labels if f"W_NC_{w}" in df_out.columns]
    w_shares_global = {}
    if w_nc_cols:
        w_sums = df_out[w_nc_cols].sum()
        w_tot_all = float(w_sums.sum())
        if w_tot_all > 0:
            for w in week_labels:
                c = f"W_NC_{w}"
                if c in w_sums.index:
                    w_shares_global[w] = float(w_sums[c]) / w_tot_all

    existing_arts = set(df_out["Article"].astype(str).apply(norm_article_name))
    new_rows = []
    for item in custom_products:
        art_name = str(item.get("Article", "")).strip()
        vol_tot = float(item.get("Volume_2027_hl", 0.0) or 0.0)
        fmt_val = str(item.get("Format", "") or "").strip() or classify_format(art_name)
        if not art_name or vol_tot <= 0 or norm_article_name(art_name) in existing_arts:
            continue
        sku_cd = extract_code(pd.Series([art_name])).iloc[0]
        if not sku_cd or sku_cd == art_name:
            sku_cd = f"NEW_{len(new_rows) + 1}"

        ag_ok = ag_ref[ag_ref["ag_code"].apply(lambda g: is_sku_present_in_agency_2027(art_name, g))].copy()
        if ag_ok.empty:
            ag_ok = ag_ref.copy()
        ag_ok_sum = float(ag_ok["share"].sum())
        if ag_ok_sum > 0:
            ag_ok["share"] = ag_ok["share"] / ag_ok_sum
        for _, ag_r in ag_ok.iterrows():
            v_ag = vol_tot * float(ag_r["share"])
            if v_ag <= 0:
                continue
            row_dict = {c: 0.0 for c in df_out.columns}
            row_dict["ag_code"] = ag_r["ag_code"]
            row_dict["nom agence"] = ag_r["nom agence"]
            row_dict["sku_code"] = sku_cd
            row_dict["Article"] = art_name
            row_dict["Format"] = fmt_val
            row_dict["Actif_3M"] = True
            row_dict["Est_Nouveau_Produit_2027"] = True
            row_dict["SARR_NC_hl_m"] = v_ag / 12.0
            row_dict["Baseline_2027_NC_hl"] = v_ag
            row_dict["Rupture_2027_hl"] = 0.0
            row_dict["Prev_2027_Contrainte_hl"] = v_ag
            row_dict["Ajustement_2027_hl"] = v_ag
            row_dict["Ajustement_2027_%"] = np.nan
            row_dict["Ecart_PV_%"] = np.nan
            row_dict["Tx_Rupture_%"] = 0.0
            row_dict["Coef_Action_SOP"] = 1.0
            row_dict["Impact_Action_SOP_%"] = 0.0
            row_dict["Source_Saisonnalite"] = "National 2026 (Nouveau produit)"
            row_dict["Action_SOP"] = "ALIGNÉ : Reconduire SARR"

            m_vols = (v_ag / 12.0) * coeff_arr
            for i, m_lbl in enumerate(MOIS_LBL):
                row_dict[f"Prev_2027_{m_lbl}"] = float(m_vols[i])
                row_dict[f"Rup_2027_{m_lbl}"] = 0.0
                row_dict[f"Net_2027_{m_lbl}"] = float(m_vols[i])
            for w_lbl, w_sh in w_shares_global.items():
                if f"W_NC_{w_lbl}" in row_dict:
                    row_dict[f"W_NC_{w_lbl}"] = float(v_ag) * float(w_sh)
                if f"W_Net_{w_lbl}" in row_dict:
                    row_dict[f"W_Net_{w_lbl}"] = float(v_ag) * float(w_sh)
            new_rows.append(row_dict)

    if new_rows:
        df_new = pd.DataFrame(new_rows)
        for col in df_out.columns:
            if col not in df_new.columns:
                df_new[col] = np.nan
        df_out = pd.concat([df_out, df_new[df_out.columns]], ignore_index=True)
    return df_out


def apply_other_constraints_2027(
    df_in: pd.DataFrame,
    constraints_list: list[dict],
    week_labels: list[str],
) -> pd.DataFrame:
    if df_in.empty or not constraints_list:
        return df_in
    df_out = df_in.copy()
    if "Autre_Contrainte_hl" not in df_out.columns:
        df_out["Autre_Contrainte_hl"] = 0.0
    if "Commentaire_Contrainte" not in df_out.columns:
        df_out["Commentaire_Contrainte"] = ""

    w_net_cols = [f"W_Net_{w}" for w in week_labels if f"W_Net_{w}" in df_out.columns]
    old_row_net = df_out["Prev_2027_Contrainte_hl"].to_numpy(dtype=float).copy()

    for item in constraints_list:
        ag = str(item.get("Agence", "Toutes les agences") or "Toutes les agences").strip()
        sku = str(item.get("SKU", "Tous les SKU") or "Tous les SKU").strip()
        mois = str(item.get("Mois", "Tous les mois") or "Tous les mois").strip()
        mode = str(item.get("Mode", "Ajustement (%)") or "Ajustement (%)").strip()
        val = float(item.get("Valeur", 0.0) or 0.0)
        comment = str(item.get("Commentaire", "") or "").strip()

        mask = pd.Series(True, index=df_out.index)
        if ag != "Toutes les agences":
            mask = mask & (df_out["nom agence"].astype(str) == ag)
        if sku != "Tous les SKU":
            mask = mask & (df_out["Article"].astype(str) == sku)
        if not mask.any():
            continue

        target_months = MOIS_LBL if mois == "Tous les mois" else ([mois] if mois in MOIS_LBL else [])
        if not target_months:
            continue

        for m_lbl in target_months:
            col_net = f"Net_2027_{m_lbl}"
            if col_net not in df_out.columns:
                continue
            cur = df_out.loc[mask, col_net].to_numpy(dtype=float)
            if mode == "Ajustement (%)":
                new_v = np.maximum(0.0, cur * (1.0 + val / 100.0))
            elif mode == "Ajustement (hl)":
                tot_cur = float(cur.sum())
                if tot_cur > 0:
                    shares = cur / tot_cur
                else:
                    shares = np.ones(len(cur), dtype=float) / max(len(cur), 1)
                new_v = np.maximum(0.0, cur + val * shares)
            elif mode == "Plafond max (hl)":
                tot_cur = float(cur.sum())
                if val >= 0 and tot_cur > val and tot_cur > 0:
                    new_v = cur * (val / tot_cur)
                else:
                    new_v = cur
            else:
                new_v = cur

            delta = new_v - cur
            df_out.loc[mask, col_net] = new_v
            df_out.loc[mask, "Autre_Contrainte_hl"] = df_out.loc[mask, "Autre_Contrainte_hl"] + delta

        if comment:
            prev_c = df_out.loc[mask, "Commentaire_Contrainte"].astype(str)
            df_out.loc[mask, "Commentaire_Contrainte"] = np.where(
                prev_c.str.len() > 0,
                prev_c + " | " + comment,
                comment,
            )

    net_m_cols = [f"Net_2027_{m}" for m in MOIS_LBL if f"Net_2027_{m}" in df_out.columns]
    if net_m_cols:
        new_row_net = df_out[net_m_cols].sum(axis=1).to_numpy(dtype=float)
        df_out["Prev_2027_Contrainte_hl"] = new_row_net
        if w_net_cols:
            ratios = np.where(old_row_net > 0, new_row_net / old_row_net, 1.0)
            df_out[w_net_cols] = df_out[w_net_cols].to_numpy(dtype=float) * ratios[:, None]

    return df_out


Q1_2027_TARGETS = {
    "Jan": 333790.0,
    "Fév": 274080.0,
    "Mar": 370641.0,
}


def calibrate_q1_2027_targets(
    df_in: pd.DataFrame,
    targets: dict[str, float],
    target_base: str,
    holidays_iso: tuple[str, ...],
    only_active_scope: bool = True,
    filter_active_2027: bool = True,
    custom_products: list[dict] | None = None,
    W_mat_override: np.ndarray | None = None,
    week_labels_override: list[str] | None = None,
) -> pd.DataFrame:
    if df_in.empty or not targets:
        return df_in
    df_out = df_in.copy()

    mask_scope = df_out["Actif_3M"].copy() if only_active_scope else pd.Series(True, index=df_out.index)
    if filter_active_2027:
        custom_norms = {norm_article_name(x.get("Article", "")) for x in (custom_products or [])}
        mask_pres = pd.Series(
            [is_sku_agency_active_any_day_2027(a, g) for a, g in zip(df_out["Article"], df_out["ag_code"])],
            index=df_out.index,
        )
        mask_scope = (
            mask_scope
            & df_out["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM | custom_norms)
            & mask_pres
        )
    if not mask_scope.any():
        mask_scope = pd.Series(True, index=df_out.index)

    is_net = target_base.startswith("Ventes Nettes")
    for m_lbl, target_val in targets.items():
        ref_col = f"Net_2027_{m_lbl}" if is_net else f"Prev_2027_{m_lbl}"
        if ref_col not in df_out.columns:
            continue
        cur_sum = float(df_out.loc[mask_scope, ref_col].sum())
        if cur_sum <= 0:
            continue
        ratio = float(target_val) / cur_sum
        for pref in ("Prev_2027_", "Rup_2027_", "Net_2027_"):
            col_m = f"{pref}{m_lbl}"
            if col_m in df_out.columns:
                df_out[col_m] = df_out[col_m].to_numpy(dtype=float) * ratio

    prev_cols = [f"Prev_2027_{m}" for m in MOIS_LBL if f"Prev_2027_{m}" in df_out.columns]
    rup_cols = [f"Rup_2027_{m}" for m in MOIS_LBL if f"Rup_2027_{m}" in df_out.columns]
    net_cols = [f"Net_2027_{m}" for m in MOIS_LBL if f"Net_2027_{m}" in df_out.columns]

    if prev_cols:
        df_out["Baseline_2027_NC_hl"] = df_out[prev_cols].sum(axis=1)
    if rup_cols:
        df_out["Rupture_2027_hl"] = df_out[rup_cols].sum(axis=1)
    if net_cols:
        df_out["Prev_2027_Contrainte_hl"] = df_out[net_cols].sum(axis=1)

    df_out["Ajustement_2027_hl"] = df_out["Baseline_2027_NC_hl"] - df_out["PV_Annualise_2026_hl"]
    df_out["Ajustement_2027_%"] = np.where(
        df_out["PV_Annualise_2026_hl"] > 0,
        (df_out["Baseline_2027_NC_hl"] / df_out["PV_Annualise_2026_hl"] - 1.0) * 100.0,
        np.nan,
    )

    if W_mat_override is not None and week_labels_override is not None:
        week_labels, W_mat = week_labels_override, W_mat_override
    else:
        week_labels, W_mat, _ = build_2027_worked_days_weights(holidays_iso)
    if len(prev_cols) == 12 and len(net_cols) == 12:
        pred_nc_m = df_out[prev_cols].to_numpy(dtype=float)
        pred_net_m = df_out[net_cols].to_numpy(dtype=float)
        pred_nc_w = pred_nc_m @ W_mat
        pred_net_w = pred_net_m @ W_mat
        for j, w_lbl in enumerate(week_labels):
            if f"W_NC_{w_lbl}" in df_out.columns:
                df_out[f"W_NC_{w_lbl}"] = pred_nc_w[:, j]
            if f"W_Net_{w_lbl}" in df_out.columns:
                df_out[f"W_Net_{w_lbl}"] = pred_net_w[:, j]

    return df_out







# ==============================================================================
# 1. FONCTIONS CALENDAIRES (JOURS TRAVAILLÉS LUN→SAM & FÉRIÉS 2027)
# ==============================================================================

def compute_easter_date(year: int) -> datetime.date:
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(year, month, day)


def get_default_holidays_2027() -> list[str]:
    easter = compute_easter_date(2027)
    lundi_paques = easter + datetime.timedelta(days=1)
    ascension = easter + datetime.timedelta(days=39)
    lundi_pentecote = easter + datetime.timedelta(days=50)
    fixed = [
        datetime.date(2027, 1, 1),   # Jour de l'An
        datetime.date(2027, 3, 8),   # Journée des droits des femmes
        datetime.date(2027, 3, 29),  # Martyrs 1947
        datetime.date(2027, 5, 1),   # Fête du Travail
        datetime.date(2027, 6, 26),  # Fête Nationale
        datetime.date(2027, 8, 15),  # Assomption
        datetime.date(2027, 11, 1),  # Toussaint
        datetime.date(2027, 12, 25), # Noël
    ]
    all_dates = sorted(set(fixed + [lundi_paques, ascension, lundi_pentecote]))
    return [d.isoformat() for d in all_dates]


def parse_holidays_text(raw_text: str) -> tuple[str, ...]:
    valid = []
    for token in re.split(r"[\s,;]+", raw_text.strip()):
        if not token:
            continue
        try:
            dt = datetime.date.fromisoformat(token)
            valid.append(dt.isoformat())
        except ValueError:
            continue
    return tuple(sorted(set(valid)))


DEFAULT_DOW_WEIGHTS_2026 = {
    0: 1.235,  # Lundi (~20.5%)
    1: 1.105,  # Mardi (~18.3%)
    2: 0.985,  # Mercredi (~16.3%)
    3: 0.972,  # Jeudi (~16.1%)
    4: 0.910,  # Vendredi (~15.1%)
    5: 0.793,  # Samedi (~13.1%)
    6: 0.0,    # Dimanche
}
DEFAULT_INTRA_MONTH_WEIGHTS_2026 = {
    0: 1.031,  # J01-07 (Début de mois)
    1: 0.900,  # J08-15 (Creux mi-mois)
    2: 0.987,  # J16-23 (Reprise)
    3: 1.082,  # J24-31 (Pic fin de mois)
}


def _intra_month_bucket(day_num: int) -> int:
    if day_num <= 7:
        return 0
    if day_num <= 15:
        return 1
    if day_num <= 23:
        return 2
    return 3


def extract_2026_weekly_profiles(df_2026_raw: pd.DataFrame | None) -> dict:
    """
    Extrait le profil réel jour-de-semaine (Lun->Sam) et intra-mois (J01-07..J24-31)
    depuis le fichier journalier 2026 (colonne 'Jour'), sinon utilise le profil empirique 2026.
    """
    dow_w = dict(DEFAULT_DOW_WEIGHTS_2026)
    intra_w = dict(DEFAULT_INTRA_MONTH_WEIGHTS_2026)
    source = "Profil empirique STAR 2026 (Lun→Sam × Intra-mois)"

    if df_2026_raw is not None and not df_2026_raw.empty and "Jour" in df_2026_raw.columns:
        df_tmp = df_2026_raw.copy()
        df_tmp.columns = df_tmp.columns.astype(str).str.strip()
        ag_col = "nom agence" if "nom agence" in df_tmp.columns else "Agence"
        if ag_col in df_tmp.columns:
            tot_rows = df_tmp[df_tmp[ag_col].astype(str).str.strip() == "Total"].copy()
            if tot_rows.empty:
                art_col = "Article" if "Article" in df_tmp.columns else "Produit"
                mask = (df_tmp[ag_col].astype(str).str.strip() != "Total") & df_tmp["Jour"].notna()
                if art_col in df_tmp.columns:
                    mask &= (df_tmp[art_col].astype(str).str.strip() != "Total") & df_tmp[art_col].notna()
                sub = df_tmp[mask].copy()
                sub["Jour"] = pd.to_datetime(sub["Jour"], errors="coerce")
                sub = sub[sub["Jour"].notna()]
                val_col = "Vtes A hecto" if "Vtes A hecto" in sub.columns else ("PV sem" if "PV sem" in sub.columns else None)
                if val_col and not sub.empty:
                    sub[val_col] = pd.to_numeric(sub[val_col], errors="coerce").fillna(0.0)
                    tot_rows = sub.groupby("Jour", as_index=False)[val_col].sum()
            else:
                tot_rows["Jour"] = pd.to_datetime(tot_rows["Jour"], errors="coerce")
                tot_rows = tot_rows[tot_rows["Jour"].notna()]

            val_col = "Vtes A hecto" if "Vtes A hecto" in tot_rows.columns else ("PV sem" if "PV sem" in tot_rows.columns else None)
            if val_col and len(tot_rows) >= 30:
                tot_rows[val_col] = pd.to_numeric(tot_rows[val_col], errors="coerce").fillna(0.0)
                tot_rows["dow"] = tot_rows["Jour"].dt.dayofweek
                tot_rows["bucket"] = tot_rows["Jour"].dt.day.map(_intra_month_bucket)
                wk = tot_rows[(tot_rows["dow"] < 6) & (tot_rows[val_col] > 0)]
                if len(wk) >= 24:
                    d_means = wk.groupby("dow")[val_col].mean()
                    if len(d_means) == 6 and float(d_means.mean()) > 0:
                        norm_d = d_means / float(d_means.mean())
                        dow_w = {int(k): float(v) for k, v in norm_d.items()}
                        dow_w[6] = 0.0
                    b_means = wk.groupby("bucket")[val_col].mean()
                    if len(b_means) == 4 and float(b_means.mean()) > 0:
                        norm_b = b_means / float(b_means.mean())
                        intra_w = {int(k): float(v) for k, v in norm_b.items()}
                    source = "Calibré dynamiquement sur le fichier journalier 2026"

    return {
        "dow_weights": dow_w,
        "intra_month_weights": intra_w,
        "source": source,
    }


def get_calendar_holidays_comparison(year_ref: int = 2026, year_target: int = 2027) -> pd.DataFrame:
    """Compare les fêtes calendaires (mois & semaine ISO) entre 2026 et 2027."""
    def _build_map(y: int) -> dict[str, tuple[datetime.date, float]]:
        p_dt = compute_easter_date(y)
        return {
            "Jour de l'An":        (datetime.date(y, 1, 1), 1.15),
            "Journée de la Femme": (datetime.date(y, 3, 8), 1.05),
            "Commémoration 1947":  (datetime.date(y, 3, 29), 1.00),
            "Pâques":              (p_dt, 1.25),
            "Lundi de Pâques":     (p_dt + datetime.timedelta(days=1), 1.15),
            "Fête du Travail":     (datetime.date(y, 5, 1), 1.05),
            "Ascension":           (p_dt + datetime.timedelta(days=39), 1.08),
            "Pentecôte":           (p_dt + datetime.timedelta(days=49), 1.08),
            "Lundi de Pentecôte":  (p_dt + datetime.timedelta(days=50), 1.05),
            "Fête Nationale":      (datetime.date(y, 6, 26), 1.20),
            "Assomption":          (datetime.date(y, 8, 15), 1.05),
            "Toussaint":           (datetime.date(y, 11, 1), 1.05),
            "Noël":                (datetime.date(y, 12, 25), 1.20),
        }

    m_ref = _build_map(year_ref)
    m_tgt = _build_map(year_target)
    rows = []
    for name, (d_ref, boost) in m_ref.items():
        d_tgt, _ = m_tgt[name]
        iy_r, iw_r, _ = d_ref.isocalendar()
        iy_t, iw_t, _ = d_tgt.isocalendar()
        rows.append({
            "Fete": name,
            "Date_2026": d_ref.isoformat(),
            "Mois_2026": d_ref.month,
            "Mois_2026_Lbl": MOIS_LBL[d_ref.month - 1],
            "Semaine_2026": f"S{iw_r:02d}-{iy_r}",
            "Date_2027": d_tgt.isoformat(),
            "Mois_2027": d_tgt.month,
            "Mois_2027_Lbl": MOIS_LBL[d_tgt.month - 1],
            "Semaine_2027": f"S{iw_t:02d}-{iy_t}",
            "Glissement_Mois": d_ref.month != d_tgt.month,
            "Boost_Pre_Fete": boost,
        })
    return pd.DataFrame(rows)


def apply_calendar_holiday_shift_2027(
    coeff_matrix: np.ndarray,
    holidays_cmp: pd.DataFrame | None = None,
) -> np.ndarray:
    """
    Échange les coefficients saisonniers entre le mois 2026 et le mois 2027 pour les fêtes
    qui changent de mois (Pâques : Avril 2026 -> Mars 2027), afin d'échanger Mars 2027 et Avril 2027
    à total annuel strictement constant.
    """
    c = np.asarray(coeff_matrix, dtype=float).copy()
    if c.size == 0:
        return c
    if holidays_cmp is None:
        holidays_cmp = get_calendar_holidays_comparison(2026, 2027)
    shifted = holidays_cmp[holidays_cmp["Glissement_Mois"]]
    if shifted.empty:
        return c
    for _, row in shifted[["Mois_2026", "Mois_2027"]].drop_duplicates().iterrows():
        idx_src = int(row["Mois_2026"]) - 1  # Avril = 3
        idx_dst = int(row["Mois_2027"]) - 1  # Mars  = 2
        c[:, [idx_dst, idx_src]] = c[:, [idx_src, idx_dst]]
    return c


def render_holidays_comparison_card(holidays_2027_iso: tuple[str, ...]) -> None:
    """Affiche un comparatif lisible des fêtes 2027 vs 2026 (date, semaine S, libellé, glissement)."""
    import html as _html
    cmp_df = get_calendar_holidays_comparison(2026, 2027)
    known_2027 = set(cmp_df["Date_2027"].tolist())

    rows_html = []
    for _, r in cmp_df.iterrows():
        d27 = datetime.date.fromisoformat(r["Date_2027"])
        d26 = datetime.date.fromisoformat(r["Date_2026"])
        s27 = r["Semaine_2027"].split("-")[0]
        s26 = r["Semaine_2026"].split("-")[0]
        fete = _html.escape(str(r["Fete"]))
        c27 = f"{d27.strftime('%d/%m')} · <b>{s27}</b>"
        c26 = f"{d26.strftime('%d/%m')} · {s26}"
        if r["Glissement_Mois"]:
            badge = (
                f"<span style='background:rgba(251,191,36,0.18);color:#FBBF24;"
                f"padding:1px 5px;border-radius:4px;font-weight:600;white-space:nowrap;'>"
                f"{r['Mois_2026_Lbl']}→{r['Mois_2027_Lbl']}</span>"
            )
        elif s27 != s26:
            badge = f"<span style='color:#8EB69B;white-space:nowrap;'>{s26}→{s27}</span>"
        else:
            badge = "<span style='color:#6EE7B7;'>=</span>"
        rows_html.append(
            f"<tr style='border-bottom:1px solid rgba(142,182,155,0.12);'>"
            f"<td style='padding:4px 4px;color:#E6F4EE;'>{fete}</td>"
            f"<td style='padding:4px 4px;color:#6EE7B7;white-space:nowrap;'>{c27}</td>"
            f"<td style='padding:4px 4px;color:#B6D3C4;white-space:nowrap;'>{c26}</td>"
            f"<td style='padding:4px 3px;text-align:right;'>{badge}</td>"
            f"</tr>"
        )

    for iso_s in sorted(set(holidays_2027_iso) - known_2027):
        try:
            dt_c = datetime.date.fromisoformat(iso_s)
            _, iw_c, _ = dt_c.isocalendar()
            rows_html.append(
                f"<tr style='border-bottom:1px solid rgba(142,182,155,0.12);'>"
                f"<td style='padding:4px 4px;color:#E6F4EE;'>Jour férié perso</td>"
                f"<td style='padding:4px 4px;color:#6EE7B7;white-space:nowrap;'>{dt_c.strftime('%d/%m')} · <b>S{iw_c:02d}</b></td>"
                f"<td style='padding:4px 4px;color:#8EB69B;'>—</td>"
                f"<td style='padding:4px 3px;text-align:right;color:#8EB69B;'>Perso</td>"
                f"</tr>"
            )
        except Exception:
            pass

    html_tbl = (
        "<div style='background:rgba(5,31,32,0.75);border:1px solid rgba(142,182,155,0.22);"
        "border-radius:8px;padding:6px 8px;margin-bottom:8px;font-size:11.5px;line-height:1.25;'>"
        "<table style='width:100%;border-collapse:collapse;'>"
        "<thead><tr style='border-bottom:1px solid rgba(142,182,155,0.3);color:#8EB69B;font-size:10.5px;text-align:left;'>"
        "<th style='padding:3px 4px;'>Fête</th>"
        "<th style='padding:3px 4px;'>2027 (S)</th>"
        "<th style='padding:3px 4px;'>2026 (S)</th>"
        "<th style='padding:3px 3px;text-align:right;'>Écart</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table></div>"
    )
    st.markdown(html_tbl, unsafe_allow_html=True)


def build_2027_worked_days_weights(
    holidays_iso: tuple[str, ...],
    dow_weights: dict[int, float] | None = None,
    intra_month_weights: dict[int, float] | None = None,
    apply_preholiday_boost: bool = True,
):
    """
    Répartit chaque mois 2027 sur les semaines 2027 (S00→S52) selon :
    - les jours travaillés Lun→Sam hors jours fériés (Dimanche = 0)
    - le profil réel 2026 par jour de semaine (Lun→Sam)
    - le profil intra-mois 2026 (J01-07, J08-15, J16-23, J24-31)
    - l'effet pré-fêtes mobiles (Pâques 2027 = 28 mars en S12 ; Fête Nationale 26 juin en S25)
    Normalisé mois par mois pour conserver 100 % des volumes mensuels et annuels.
    """
    holidays_set = {datetime.date.fromisoformat(s) for s in holidays_iso}
    d_w = dow_weights if dow_weights is not None else DEFAULT_DOW_WEIGHTS_2026
    b_w = intra_month_weights if intra_month_weights is not None else DEFAULT_INTRA_MONTH_WEIGHTS_2026
    easter_2027 = compute_easter_date(2027)
    nat_2027 = datetime.date(2027, 6, 26)

    rows = []
    dt = datetime.date(2027, 1, 1)
    while dt <= datetime.date(2027, 12, 31):
        iso_y, iso_w, _ = dt.isocalendar()
        if iso_y == 2026:
            week_order = 0
            week_label = "S00-2027"
        else:
            week_order = int(iso_w)
            week_label = f"S{iso_w:02d}-2027"
        is_worked = 1 if (dt.weekday() < 6 and dt not in holidays_set) else 0
        is_holiday = 1 if (dt.weekday() < 6 and dt in holidays_set) else 0

        if is_worked:
            boost = 1.0
            if apply_preholiday_boost:
                if 1 <= (easter_2027 - dt).days <= 6:
                    boost = 1.25
                elif 1 <= (nat_2027 - dt).days <= 6:
                    boost = 1.20
            day_score = float(d_w.get(dt.weekday(), 1.0)) * float(b_w.get(_intra_month_bucket(dt.day), 1.0)) * boost
        else:
            day_score = 0.0

        rows.append({
            "date": dt,
            "month": dt.month,
            "week_order": week_order,
            "week_label": week_label,
            "is_worked": is_worked,
            "is_holiday": is_holiday,
            "day_score": day_score,
        })
        dt += datetime.timedelta(days=1)

    cal = pd.DataFrame(rows)
    wm = cal.groupby(["week_order", "week_label", "month"], as_index=False)[["is_worked", "day_score"]].sum()
    m_tot = cal.groupby("month", as_index=False)["day_score"].sum().rename(columns={"day_score": "month_score"})
    wm = wm.merge(m_tot, on="month")
    wm["weight"] = np.where(wm["month_score"] > 0, wm["day_score"] / wm["month_score"], 0.0)

    week_meta = (
        cal.groupby(["week_order", "week_label"], as_index=False)
        .agg(
            Debut=("date", "min"),
            Fin=("date", "max"),
            Jours_Travailles=("is_worked", "sum"),
            Jours_Feries=("is_holiday", "sum"),
            Charge_Ponderee=("day_score", "sum"),
        )
        .sort_values("week_order")
    )
    week_meta["Indice_Charge"] = np.where(
        week_meta["Jours_Travailles"] > 0,
        (week_meta["Charge_Ponderee"] / week_meta["Jours_Travailles"]).round(3),
        0.0,
    )

    week_labels = week_meta["week_label"].tolist()
    pivot_w = wm.pivot(index="month", columns="week_label", values="weight").fillna(0.0)
    pivot_w = pivot_w.reindex(index=range(1, 13), columns=week_labels, fill_value=0.0)
    W_mat = pivot_w.to_numpy(dtype=float)

    week_meta.attrs["W_mat"] = W_mat
    return week_labels, W_mat, week_meta


# ==============================================================================
# 2. FONCTIONS DE CHARGEMENT & NETTOYAGE DES DONNÉES
# ==============================================================================

def extract_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.split("-").str[0].str.strip()


def extract_week_num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.extract(r"S(\d+)-")[0], errors="coerce")


def classify_format(name: str) -> str:
    u = str(name).upper()
    if "VER" in u:
        return "VER (Verre consigné)"
    if "PET" in u:
        return "PET"
    if "CAN" in u:
        return "CAN (Canette)"
    if "FUT" in u or "FÛT" in u:
        return "FÛT"
    return "Autre"


def classify_segment_brand(name: str) -> tuple[str, str]:
    """Retourne (Segment, Marque) à partir du libellé SKU."""
    clean = re.sub(r"^\s*[0-9A-Za-z]+-\s*", "", str(name)).strip().upper()
    if clean.startswith("BOOSTER"):
        return ("Alcomix", "Booster")
    if clean.startswith("CAPRICE"):
        return ("BG", "Caprice")
    if clean.startswith("TONIC"):
        return ("BG", "Tonic")
    if clean.startswith("WORLD COLA") or "WOCO" in clean:
        return ("BG", "World Cola")
    if clean.startswith("BEAUFORT"):
        return ("BIERES", "Beaufort")
    if clean.startswith("FRESH") or clean.startswith("THB FRESH"):
        return ("BIERES", "FRESH")
    if clean.startswith("GOLD"):
        return ("BIERES", "Gold")
    if clean.startswith("QUEEN"):
        return ("BIERES", "Queen")
    if clean.startswith("THB"):
        return ("BIERES", "THB")
    if clean.startswith("CRISTALLINE"):
        return ("EAUX", "Cristalline")
    if clean.startswith("CRISTAL"):
        return ("EAUX", "Cristal")
    if clean.startswith("EAU"):
        return ("EAUX", "Eau vive")
    if clean.startswith("FOSA"):
        return ("Energy", "FOSA")
    if clean.startswith("XXL"):
        return ("Energy", "XXL")
    return ("Autre", "Autre")


def clean_weekly_sales_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()

    ag_col = "nom agence" if "nom agence" in df.columns else "Agence"
    art_col = "Article" if "Article" in df.columns else "Produit"

    if "Jour" in df.columns and "Semaine" not in df.columns:
        missing_cols = [c for c in (ag_col, art_col, "Jour") if c not in df.columns]
        if missing_cols:
            raise ValueError(f"Colonnes manquantes dans le fichier journalier : {', '.join(missing_cols)}")

        d = df[
            (df[ag_col].astype(str).str.strip() != "Total")
            & (df[art_col].astype(str).str.strip() != "Total")
            & (df[art_col].notna())
            & (df["Jour"].notna())
        ].copy()
        jour_dt = pd.to_datetime(d["Jour"], errors="coerce")
        d = d[jour_dt.notna()].copy()
        jour_dt = jour_dt.loc[d.index]
        d["month"] = jour_dt.dt.month.astype(int)
        d["w_num"] = jour_dt.dt.isocalendar().week.to_numpy(dtype=int)
        d["nom agence"] = d[ag_col].astype(str).str.strip()
        d["Article"] = d[art_col].astype(str).str.strip()
        d["ag_code"] = extract_code(d["nom agence"])
        d["sku_code"] = extract_code(d["Article"])
        d["Vtes A hecto"] = pd.to_numeric(d.get("Vtes A hecto", 0.0), errors="coerce").fillna(0.0)
        d["PV sem"] = pd.to_numeric(d.get("PV sem", 0.0), errors="coerce").fillna(0.0)
        d = (
            d.groupby(["ag_code", "nom agence", "sku_code", "Article", "w_num", "month"], as_index=False)[
                ["Vtes A hecto", "PV sem"]
            ]
            .sum()
        )
        return d

    missing_cols = [c for c in (ag_col, art_col, "Semaine") if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Colonnes manquantes dans le fichier hebdomadaire : {', '.join(missing_cols)}")

    d = df[
        (df[ag_col].astype(str).str.strip() != "Total")
        & (df[art_col].astype(str).str.strip() != "Total")
        & (df["Semaine"].notna())
        & (df["Semaine"].astype(str).str.strip() != "Total")
    ].copy()
    d["w_num"] = extract_week_num(d["Semaine"])
    d = d[d["w_num"].notna()].copy()
    d["w_num"] = d["w_num"].astype(int)
    d["nom agence"] = d[ag_col].astype(str).str.strip()
    d["Article"] = d[art_col].astype(str).str.strip()
    d["ag_code"] = extract_code(d["nom agence"])
    d["sku_code"] = extract_code(d["Article"])
    d["Vtes A hecto"] = pd.to_numeric(d.get("Vtes A hecto", 0.0), errors="coerce").fillna(0.0)
    d["PV sem"] = pd.to_numeric(d.get("PV sem", 0.0), errors="coerce").fillna(0.0)
    if "Mois" in d.columns:
        d["Mois"] = d["Mois"].astype(str).str.strip().str.lower()
    return d


def parse_demand_plan_upload(bytes_dp: bytes, ref_df: pd.DataFrame) -> pd.DataFrame:
    """
    Lit le 5e fichier (Demand Plan réel Nov & Déc 2026), qu'il soit au format
    hebdomadaire dispatché (nom agence, Article, Semaine, PV sem, [Mois])
    ou au format mensuel brut (Agences, Articles, Mois1, Valeur en Hecto).
    """
    df_dp_raw = pd.read_excel(io.BytesIO(bytes_dp))
    df_dp_raw.columns = df_dp_raw.columns.astype(str).str.strip()

    ref_valid = ref_df.dropna(subset=["nom agence", "Article"]).copy()
    ag_map = ref_valid.drop_duplicates("ag_code").set_index("ag_code")["nom agence"].to_dict()
    ref_valid["art_name_norm"] = (
        ref_valid["Article"].astype(str).str.split("-", n=1).str[-1].str.strip().str.lower()
    )
    art_map = ref_valid.drop_duplicates("art_name_norm").set_index("art_name_norm")["Article"].to_dict()

    if "Semaine" in df_dp_raw.columns and "PV sem" in df_dp_raw.columns:
        d_dp = clean_weekly_sales_df(df_dp_raw)
        if "Mois" not in d_dp.columns:
            d_dp["Mois"] = np.where(d_dp["w_num"] <= 48, "nov", "déc")
        d_dp["month"] = np.where(d_dp["Mois"].str.startswith("nov"), 11, 12)
        d_dp["DP_hl"] = d_dp["PV sem"]
        return d_dp[["ag_code", "nom agence", "sku_code", "Article", "w_num", "month", "DP_hl"]]

    if {"Agences", "Articles", "Mois1", "Valeur en Hecto"}.issubset(df_dp_raw.columns):
        nov_weights = {45: 6.0 / 25.0, 46: 6.0 / 25.0, 47: 6.0 / 25.0, 48: 6.0 / 25.0, 49: 1.0 / 25.0}
        dec_weights = {49: 5.0 / 26.0, 50: 6.0 / 26.0, 51: 6.0 / 26.0, 52: 6.0 / 26.0, 53: 3.0 / 26.0}
        rows = []
        for _, r in df_dp_raw.iterrows():
            ag_raw = str(r["Agences"]).strip()
            ag_code = ag_raw.split("-")[0].strip()
            nom_agence = ag_map.get(ag_code, ag_raw)

            art_raw = str(r["Articles"]).strip()
            article_full = art_map.get(art_raw.lower(), art_raw)
            sku_code = article_full.split("-")[0].strip() if "-" in article_full else art_raw

            mois = str(r["Mois1"]).strip().lower()
            val = float(pd.to_numeric(r["Valeur en Hecto"], errors="coerce") or 0.0)
            if mois.startswith("nov"):
                for wn, wt in nov_weights.items():
                    rows.append({
                        "ag_code": ag_code,
                        "nom agence": nom_agence,
                        "sku_code": sku_code,
                        "Article": article_full,
                        "w_num": wn,
                        "month": 11,
                        "DP_hl": val * wt,
                    })
            elif mois.startswith("d"):
                for wn, wt in dec_weights.items():
                    rows.append({
                        "ag_code": ag_code,
                        "nom agence": nom_agence,
                        "sku_code": sku_code,
                        "Article": article_full,
                        "w_num": wn,
                        "month": 12,
                        "DP_hl": val * wt,
                    })
        return pd.DataFrame(rows)

    raise ValueError(
        "Format du fichier 5 (Demand Plan Nov & Déc 2026) non reconnu. "
        "Utilisez le fichier hebdomadaire généré (nom agence, Article, Semaine, PV sem) "
        "ou le Demand Plan mensuel (Agences, Articles, Mois1, Valeur en Hecto)."
    )


def parse_real_mois_2026(bytes_rm: bytes, ref_df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """
    Lit le fichier optionnel 'Réal mois 2026.xlsx' (Mois année, Articles, Toutes agences)
    et retourne :
    - un DataFrame par (sku_code, month, Real_M_hl)
    - un vecteur national sur 12 mois (index 0..10 = Jan..Nov) issu des lignes Total.
    """
    df_rm = pd.read_excel(io.BytesIO(bytes_rm))
    col_m = df_rm.columns[0]
    col_a = df_rm.columns[1]
    col_v = df_rm.columns[2]

    ref_valid = ref_df.dropna(subset=["Article"]).copy()
    ref_valid["art_norm"] = (
        ref_valid["Article"].astype(str).str.split("-", n=1).str[-1].str.strip().str.lower()
    )
    art_to_sku = ref_valid.drop_duplicates("art_norm").set_index("art_norm")["sku_code"].to_dict()

    d_valid = df_rm[df_rm[col_m].astype(str).str.match(r"^\d{2}\s+2026$")].copy()
    d_valid["month"] = d_valid[col_m].astype(str).str.slice(0, 2).astype(int)
    d_valid["val"] = pd.to_numeric(d_valid[col_v], errors="coerce").fillna(0.0)

    nat_vec = np.zeros(12, dtype=float)
    d_tot = d_valid[d_valid[col_a].astype(str).str.strip() == "Total"]
    for _, r in d_tot.iterrows():
        m_idx = int(r["month"]) - 1
        if 0 <= m_idx < 12:
            nat_vec[m_idx] = float(r["val"])

    d_sku = d_valid[
        (d_valid[col_a].astype(str).str.strip() != "Total") & d_valid[col_a].notna()
    ].copy()
    d_sku["art_norm"] = d_sku[col_a].astype(str).str.strip().str.lower()
    d_sku["sku_code"] = d_sku["art_norm"].map(art_to_sku)
    d_sku = d_sku[d_sku["sku_code"].notna()].copy()
    d_sku = d_sku.groupby(["sku_code", "month"], as_index=False)["val"].sum().rename(columns={"val": "Real_M_hl"})
    return d_sku, nat_vec


def build_2026_jan_nov_week_weights() -> pd.DataFrame:
    """
    Calcule le prorata exact des jours calendaires 2026 par semaine ISO sur Janvier–Novembre.
    S49-2026 dans le fichier Jan–Nov correspond uniquement au lundi 30 novembre (poids 100 % sur Nov).
    """
    dates = pd.date_range("2026-01-01", "2026-11-30", freq="D")
    cal = pd.DataFrame({
        "w_num": dates.isocalendar().week.to_numpy(dtype=int),
        "month": dates.month.to_numpy(dtype=int),
    })
    w_m = cal.groupby(["w_num", "month"]).size().reset_index(name="days")
    w_tot = cal.groupby("w_num").size().reset_index(name="total_days")
    weights = w_m.merge(w_tot, on="w_num")
    weights["weight"] = weights["days"] / weights["total_days"]
    return weights[["w_num", "month", "weight"]]


def compute_2026_coefficients(
    d35: pd.DataFrame,
    d_dec: pd.DataFrame,
    d_dp: pd.DataFrame | None = None,
    d_rm: pd.DataFrame | None = None,
    nat_rm: np.ndarray | None = None,
):
    """
    Calcule les coefficients saisonniers 2026 à partir :
    - des réalisés 2026 Jan–Oct ('Vtes A hecto' dans d35, ventilés par mois au prorata calendaire 2026)
    - du Demand Plan réel Nov & Déc 2026 si fourni (sinon 'PV sem' de d35 pour Nov et d_dec pour Déc).
    """
    if "month" in d35.columns:
        sku_m = d35.groupby(["sku_code", "month"], as_index=False)[["Vtes A hecto", "PV sem"]].sum()
        sku_m["vol_m"] = np.where(
            (sku_m["month"] <= 10) | (sku_m["Vtes A hecto"] > 0),
            sku_m["Vtes A hecto"],
            sku_m["PV sem"],
        )
    else:
        w_weights = build_2026_jan_nov_week_weights()
        sku_w = d35.groupby(["sku_code", "w_num"])[["Vtes A hecto", "PV sem"]].sum().reset_index()
        sku_m = sku_w.merge(w_weights, on="w_num", how="inner")
        sku_m["vol_m"] = np.where(
            (sku_m["month"] <= 10) | (sku_m["Vtes A hecto"] > 0),
            sku_m["Vtes A hecto"] * sku_m["weight"],
            sku_m["PV sem"] * sku_m["weight"],
        )
    real_sku_m = sku_m.groupby(["sku_code", "month"])["vol_m"].sum().unstack(fill_value=0.0)
    for m in range(1, 12):
        if m not in real_sku_m.columns:
            real_sku_m[m] = 0.0
    real_sku_m = real_sku_m[list(range(1, 12))]

    dec_sku = d_dec.groupby("sku_code")["PV sem"].sum()

    if d_dp is not None and not d_dp.empty:
        dp_nov_sku = d_dp[d_dp["month"] == 11].groupby("sku_code")["DP_hl"].sum()
        dp_dec_sku = d_dp[d_dp["month"] == 12].groupby("sku_code")["DP_hl"].sum()
        all_skus = sorted(
            set(real_sku_m.index)
            .union(set(dec_sku.index))
            .union(set(dp_nov_sku.index))
            .union(set(dp_dec_sku.index))
        )
    else:
        dp_nov_sku = pd.Series(dtype=float)
        dp_dec_sku = pd.Series(dtype=float)
        all_skus = sorted(set(real_sku_m.index).union(set(dec_sku.index)))

    if d_rm is not None and not d_rm.empty:
        rm_piv = d_rm.groupby(["sku_code", "month"])["Real_M_hl"].sum().unstack(fill_value=0.0)
        for m in range(1, 12):
            if m in rm_piv.columns:
                real_sku_m[m] = rm_piv[m].reindex(real_sku_m.index, fill_value=0.0)

    nat_monthly_2026 = np.zeros(12)
    for m in range(1, 11):
        if nat_rm is not None and nat_rm[m - 1] > 0:
            nat_monthly_2026[m - 1] = float(nat_rm[m - 1])
        else:
            nat_monthly_2026[m - 1] = float(real_sku_m[m].sum())
    if d_dp is not None and not dp_nov_sku.empty:
        nat_monthly_2026[10] = float(dp_nov_sku.sum())
    elif nat_rm is not None and nat_rm[10] > 0:
        nat_monthly_2026[10] = float(nat_rm[10])
    else:
        nat_monthly_2026[10] = float(real_sku_m[11].sum())
    nat_monthly_2026[11] = (
        float(dp_dec_sku.sum()) if (d_dp is not None and not dp_dec_sku.empty) else float(dec_sku.sum())
    )

    nat_coeff_2026_base = (
        nat_monthly_2026 / nat_monthly_2026.mean()
        if nat_monthly_2026.mean() > 0
        else np.ones(12)
    )

    sku_coeff_2026_map = {}
    sku_coeff_2026_src = {}
    sku_vol_list = []
    sku_c_list = []
    for sku in all_skus:
        m_vals = np.zeros(12)
        if sku in real_sku_m.index:
            for m in range(1, 11):
                m_vals[m - 1] = float(real_sku_m.loc[sku, m])
            m_vals[10] = float(real_sku_m.loc[sku, 11])
        if d_dp is not None and sku in dp_nov_sku.index and dp_nov_sku.get(sku, 0.0) > 0:
            m_vals[10] = float(dp_nov_sku.get(sku, 0.0))

        m_vals[11] = (
            float(dp_dec_sku.get(sku, 0.0))
            if (d_dp is not None and sku in dp_dec_sku.index and dp_dec_sku.get(sku, 0.0) > 0)
            else float(dec_sku.get(sku, 0.0))
        )

        if m_vals.sum() > 100 and (m_vals > 0).sum() >= 10:
            c_sku = m_vals / m_vals.mean()
            sku_coeff_2026_map[sku] = c_sku
            sku_coeff_2026_src[sku] = "SKU 2026"
        else:
            c_sku = nat_coeff_2026_base
            sku_coeff_2026_map[sku] = c_sku
            sku_coeff_2026_src[sku] = "National 2026"

        sku_vol_list.append(m_vals)
        sku_c_list.append(c_sku)

    if sku_vol_list:
        v_mat = np.vstack(sku_vol_list)
        c_mat = np.vstack(sku_c_list)
        tot_m = v_mat.sum(axis=0)
        w_mat = np.divide(v_mat, tot_m[None, :], out=np.zeros_like(v_mat), where=tot_m[None, :] > 0)
        raw_weighted = (w_mat * c_mat).sum(axis=0)
        nat_coeff_2026 = (
            raw_weighted / raw_weighted.mean() if raw_weighted.mean() > 0 else nat_coeff_2026_base
        )
    else:
        nat_coeff_2026 = nat_coeff_2026_base

    for sku, src in sku_coeff_2026_src.items():
        if src == "National 2026":
            sku_coeff_2026_map[sku] = nat_coeff_2026

    return nat_coeff_2026, sku_coeff_2026_map, sku_coeff_2026_src


def compute_market_growth_2027(
    dh: pd.DataFrame,
    m_cols: list[str],
    df_2026_pairs: pd.DataFrame,
    exclude_2025: bool,
    apply_growth: bool,
    min_growth_pct: float,
) -> dict:
    """
    Calcule la hausse marché 2027 à partir des évolutions individuelles (SKU × Agence)
    à périmètre comparable (couples actifs sur les deux années comparées), pondérées par le volume.
    Le marché reste toujours orienté à la hausse.
    """
    years_present = sorted({str(c).split()[0] for c in m_cols})
    pair_hist = pd.DataFrame(index=pd.MultiIndex.from_tuples([], names=["ag_code", "sku_code"]))

    year_series = {}
    for y in years_present:
        if exclude_2025 and y == "2025":
            continue
        cols_y = [c for c in m_cols if str(c).startswith(f"{y} ")]
        if len(cols_y) >= 10:
            s_y = dh.groupby(["ag_code", "sku_code"])[cols_y].sum().sum(axis=1)
            year_series[int(y)] = s_y

    if not df_2026_pairs.empty:
        year_series[2026] = df_2026_pairs.set_index(["ag_code", "sku_code"])["Vol_2026_hl"]

    if year_series:
        pair_hist = pd.DataFrame(year_series).fillna(0.0)

    sorted_years = sorted(pair_hist.columns.tolist())
    yoy_details = []
    yoy_rates = []

    for y_prev, y_curr in zip(sorted_years[:-1], sorted_years[1:]):
        v_prev = pair_hist[y_prev].to_numpy(dtype=float)
        v_curr = pair_hist[y_curr].to_numpy(dtype=float)
        gap = y_curr - y_prev
        mask = (v_prev >= 10.0) & (v_curr > 0.0)
        if np.any(mask) and gap >= 1:
            vp = v_prev[mask]
            vc = v_curr[mask]
            pair_rates = np.clip((vc / vp) ** (1.0 / gap) - 1.0, -0.50, 0.50)
            weighted_rate = float(np.sum(vp * pair_rates) / np.sum(vp))
            yoy_rates.append(weighted_rate)
            label = f"{y_prev}→{y_curr}" if gap == 1 else f"{y_prev}→{y_curr} (annualisé)"
            yoy_details.append({"periode": label, "taux": weighted_rate, "nb_couples": int(mask.sum())})

    raw_mean_yoy = float(np.mean(yoy_rates)) if yoy_rates else (min_growth_pct / 100.0)
    min_floor = float(min_growth_pct) / 100.0

    if not apply_growth:
        applied_rate = 0.0
    elif raw_mean_yoy > 0:
        applied_rate = max(raw_mean_yoy, min_floor)
    else:
        pos_rates = [r for r in yoy_rates if r > 0]
        applied_rate = max(float(np.mean(pos_rates)), min_floor) if pos_rates else min_floor

    return {
        "yoy_details": yoy_details,
        "raw_mean_yoy": raw_mean_yoy,
        "applied_rate": applied_rate,
    }


@st.cache_data(show_spinner=False)
def load_and_prepare_data(
    bytes_hist: bytes,
    bytes_2026: bytes,
    bytes_rup: bytes,
    bytes_dec_pv: bytes,
    bytes_dp_nov_dec: bytes | None,
    holidays_2027_iso: tuple[str, ...],
    bytes_real_mois: bytes | None = None,
    use_dp_as_real_nov_dec: bool = False,
    cutoff_week: int = 49,
    exclude_2025_seasonality: bool = True,
    use_2026_coeffs_for_sarr: bool = True,
    apply_market_growth: bool = True,
    min_market_growth_pct: float = 1.0,
    active_lookback_weeks: int = 13,
    apply_sop_actions: bool = True,
    sop_rehausse_critique_pct: float = 5.0,
    sop_rehausse_sous_prev_pct: float = 5.0,
    sop_rabot_sur_prev_pct: float = -5.0,
    sop_purge_inactive: bool = True,
):
    # --- A. Historique mensuel 2023–2025 (Coefficients historiques) ---
    df_h_raw = pd.read_excel(io.BytesIO(bytes_hist))
    df_h_raw.columns = df_h_raw.columns.astype(str).str.strip()
    dh = df_h_raw[
        (df_h_raw["Année - mois"] != "Nom agence")
        & (df_h_raw["Année - mois"] != "Total")
        & (df_h_raw["Unnamed: 1"] != "Total")
        & (df_h_raw["Unnamed: 1"].notna())
    ].copy()
    dh["ag_code"] = extract_code(dh["Année - mois"])
    dh["sku_code"] = extract_code(dh["Unnamed: 1"])

    m_cols = [c for c in df_h_raw.columns if re.match(r"^\d{4}\s+\d{2}$", str(c))]
    for c in m_cols:
        dh[c] = pd.to_numeric(dh[c], errors="coerce").fillna(0.0)

    base_years = ("2023", "2024") if exclude_2025_seasonality else ("2023", "2024", "2025")

    nat_monthly_hist = np.zeros(12)
    for m in range(1, 13):
        cols_m = [f"{y} {m:02d}" for y in base_years if f"{y} {m:02d}" in dh.columns]
        nat_monthly_hist[m - 1] = dh[cols_m].sum().sum() / max(len(cols_m), 1)
    nat_coeff_hist_base = (
        nat_monthly_hist / nat_monthly_hist.mean()
        if nat_monthly_hist.mean() > 0
        else np.ones(12)
    )

    sku_hist = dh.groupby("sku_code")[m_cols].sum()
    sku_coeff_hist_map = {}
    sku_coeff_hist_src = {}
    hist_vol_list = []
    hist_c_list = []
    for sku, row in sku_hist.iterrows():
        m_vals = np.zeros(12)
        for m in range(1, 13):
            cols_m = [f"{y} {m:02d}" for y in base_years if f"{y} {m:02d}" in sku_hist.columns]
            m_vals[m - 1] = row[cols_m].mean() if cols_m else 0.0

        # Si aucun volume historique sur la période de référence -> coefficients à 0
        if m_vals.sum() <= 0:
            c_sku_h = np.zeros(12)
            sku_coeff_hist_map[sku] = c_sku_h
            sku_coeff_hist_src[sku] = "Sans hist. (0)"
        elif m_vals.sum() > 100 and (m_vals > 0).sum() >= 10:
            c_sku_h = m_vals / m_vals.mean()
            sku_coeff_hist_map[sku] = c_sku_h
            sku_coeff_hist_src[sku] = "SKU Hist."
            hist_vol_list.append(m_vals)
            hist_c_list.append(c_sku_h)
        else:
            c_sku_h = nat_coeff_hist_base
            sku_coeff_hist_map[sku] = c_sku_h
            sku_coeff_hist_src[sku] = "National Hist."
            hist_vol_list.append(m_vals)
            hist_c_list.append(c_sku_h)

    if hist_vol_list:
        vh_mat = np.vstack(hist_vol_list)
        ch_mat = np.vstack(hist_c_list)
        toth_m = vh_mat.sum(axis=0)
        wh_mat = np.divide(vh_mat, toth_m[None, :], out=np.zeros_like(vh_mat), where=toth_m[None, :] > 0)
        raw_hist_w = (wh_mat * ch_mat).sum(axis=0)
        nat_coeff_hist = (
            raw_hist_w / raw_hist_w.mean() if raw_hist_w.mean() > 0 else nat_coeff_hist_base
        )
    else:
        nat_coeff_hist = nat_coeff_hist_base

    for sku, src in sku_coeff_hist_src.items():
        if src == "National Hist.":
            sku_coeff_hist_map[sku] = nat_coeff_hist

    # --- B. Réalisé Jan–Oct & Réalisé Nov 2026 (fichier 2) ---
    df35 = pd.read_excel(io.BytesIO(bytes_2026))
    d35 = clean_weekly_sales_df(df35)

    # --- C. Réalisé Décembre 2026 (fichier 4) ---
    df_dec = pd.read_excel(io.BytesIO(bytes_dec_pv))
    d_dec = clean_weekly_sales_df(df_dec)

    # --- D. Demand Plan réel Nov & Déc 2026 (fichier 5 optionnel) ---
    has_dp = bytes_dp_nov_dec is not None
    if has_dp:
        ref_combined = pd.concat(
            [d35[["ag_code", "nom agence", "sku_code", "Article"]], d_dec[["ag_code", "nom agence", "sku_code", "Article"]]],
            ignore_index=True,
        )
        d_dp = parse_demand_plan_upload(bytes_dp_nov_dec, ref_combined)
    else:
        d_dp = pd.DataFrame(columns=["ag_code", "nom agence", "sku_code", "Article", "w_num", "month", "DP_hl"])

    ref_for_rm = pd.concat(
        [d35[["sku_code", "Article"]], d_dec[["sku_code", "Article"]]], ignore_index=True
    )
    if bytes_real_mois is not None:
        d_rm, nat_rm = parse_real_mois_2026(bytes_real_mois, ref_for_rm)
    else:
        d_rm, nat_rm = None, None

    nat_coeff_2026, sku_coeff_2026_map, sku_coeff_2026_src = compute_2026_coefficients(
        d35, d_dec, d_dp if has_dp else None, d_rm=d_rm, nat_rm=nat_rm
    )

    all_2026_skus = (
        set(d35["sku_code"].unique())
        .union(set(d_dec["sku_code"].unique()))
        .union(set(d_dp["sku_code"].unique()) if has_dp else set())
    )
    for sku in all_2026_skus:
        if sku not in sku_coeff_hist_map:
            sku_coeff_hist_map[sku] = np.zeros(12)
            sku_coeff_hist_src[sku] = "Sans hist. (0)"

    max_w = int(d35["w_num"].max()) if not d35.empty else cutoff_week
    active_start = max(1, max_w - active_lookback_weeks + 1)
    active_skus = set(
        d35[d35["w_num"] >= active_start]
        .groupby("Article")["Vtes A hecto"]
        .sum()
        .loc[lambda s: s > 0]
        .index
    )
    if has_dp and not d_dp.empty:
        active_skus = active_skus.union(set(d_dp["Article"].unique()))

    d35_cut = d35[d35["w_num"] <= cutoff_week].copy()
    w_weights = build_2026_jan_nov_week_weights()

    # --- E. Ruptures hebdomadaires 2026 ---
    df36 = pd.read_excel(io.BytesIO(bytes_rup))
    df36.columns = df36.columns.astype(str).str.strip()
    d36 = df36[
        (df36["Semaine"].astype(str).str.strip() != "Total")
        & (df36["Agence"].astype(str).str.strip() != "Total")
        & (df36["Produit"].astype(str).str.strip() != "Total")
        & (df36["Produit"].notna())
    ].copy()
    d36["w_num"] = extract_week_num(d36["Semaine"])
    d36 = d36[d36["w_num"].notna()].copy()
    d36["w_num"] = d36["w_num"].astype(int)
    d36["ag_code"] = extract_code(d36["Agence"])
    d36["sku_code"] = extract_code(d36["Produit"])
    d36["Rup Hl"] = pd.to_numeric(d36["Rup Hl"], errors="coerce").fillna(0.0)
    d36_cut = d36[d36["w_num"] <= cutoff_week].copy()

    # --- F. Agrégation sans double comptage : Jan–Oct + Nov (F2) + Déc (F4) / DP (F5) ---
    if "month" in d35_cut.columns:
        pair_m = (
            d35_cut.groupby(["ag_code", "nom agence", "sku_code", "Article", "month"], as_index=False)[
                ["Vtes A hecto", "PV sem"]
            ]
            .sum()
        )
        pair_m["weight"] = 1.0
    else:
        pair_w = (
            d35_cut.groupby(["ag_code", "nom agence", "sku_code", "Article", "w_num"])[["Vtes A hecto", "PV sem"]]
            .sum()
            .reset_index()
        )
        pair_m = pair_w.merge(w_weights, on="w_num", how="inner")

    jan_oct_m = pair_m[pair_m["month"] <= 10].copy()
    jan_oct_m["Real_JanOct_w"] = jan_oct_m["Vtes A hecto"] * jan_oct_m["weight"]
    jan_oct_m["PV_JanOct_w"] = jan_oct_m["PV sem"] * jan_oct_m["weight"]
    pairs_jan_oct = (
        jan_oct_m.groupby(["ag_code", "nom agence", "sku_code", "Article"], as_index=False)[
            ["Real_JanOct_w", "PV_JanOct_w"]
        ]
        .sum()
        .rename(columns={"Real_JanOct_w": "Real_JanOct_hl", "PV_JanOct_w": "PV_JanOct_hl"})
    )

    nov_m = pair_m[pair_m["month"] == 11].copy()
    nov_m["Real_Nov_w"] = nov_m["Vtes A hecto"] * nov_m["weight"]
    nov_m["PV_Nov_w"] = nov_m["PV sem"] * nov_m["weight"]
    real_nov_df = (
        nov_m.groupby(["ag_code", "sku_code"], as_index=False)[["Real_Nov_w", "PV_Nov_w"]]
        .sum()
        .rename(columns={"Real_Nov_w": "Real_Nov_hl", "PV_Nov_w": "PV_Nov_hl"})
    )

    rup_w = d36_cut.groupby(["ag_code", "sku_code", "w_num"], as_index=False)["Rup Hl"].sum()
    rup_m = rup_w.merge(w_weights, on="w_num", how="inner")
    rup_m["Rup_w"] = rup_m["Rup Hl"] * rup_m["weight"]
    rup_jan_oct_df = (
        rup_m[rup_m["month"] <= 10]
        .groupby(["ag_code", "sku_code"], as_index=False)["Rup_w"]
        .sum()
        .rename(columns={"Rup_w": "Rup_JanOct_hl"})
    )
    rup_jan_nov_df = (
        rup_m[rup_m["month"] <= 11]
        .groupby(["ag_code", "sku_code"], as_index=False)["Rup_w"]
        .sum()
        .rename(columns={"Rup_w": "Rup_JanNov_hl"})
    )

    # Réalisé / Prév Déc 2026 (issu de PV sem du fichier 4)
    if d_rm is not None and not d_rm.empty:
        rm_jan_oct = d_rm[d_rm["month"] <= 10].groupby("sku_code")["Real_M_hl"].sum()
        w_jan_oct = pairs_jan_oct.groupby("sku_code")["Real_JanOct_hl"].sum()
        ratio_jo = {
            k: (float(rm_jan_oct[k]) / float(w_jan_oct[k])) if (k in rm_jan_oct.index and w_jan_oct[k] > 0) else 1.0
            for k in w_jan_oct.index
        }
        pairs_jan_oct["Real_JanOct_hl"] = pairs_jan_oct["Real_JanOct_hl"] * pairs_jan_oct["sku_code"].map(ratio_jo).fillna(1.0)

        rm_nov = d_rm[d_rm["month"] == 11].groupby("sku_code")["Real_M_hl"].sum()
        w_nov = real_nov_df.groupby("sku_code")["Real_Nov_hl"].sum()
        ratio_nov = {
            k: (float(rm_nov[k]) / float(w_nov[k])) if (k in rm_nov.index and w_nov[k] > 0) else 1.0
            for k in w_nov.index
        }
        real_nov_df["Real_Nov_hl"] = real_nov_df["Real_Nov_hl"] * real_nov_df["sku_code"].map(ratio_nov).fillna(1.0)

    real_dec_df = (
        d_dec.groupby(["ag_code", "sku_code"], as_index=False)
        .agg(Real_Dec_hl=("PV sem", "sum"), nom_ag_dec=("nom agence", "first"), art_dec=("Article", "first"))
    )

    df_res = pairs_jan_oct.merge(rup_jan_oct_df, on=["ag_code", "sku_code"], how="left")
    df_res = df_res.merge(rup_jan_nov_df, on=["ag_code", "sku_code"], how="left")
    df_res = df_res.merge(real_nov_df, on=["ag_code", "sku_code"], how="outer")
    df_res = df_res.merge(real_dec_df, on=["ag_code", "sku_code"], how="outer")
    df_res["nom agence"] = df_res["nom agence"].fillna(df_res["nom_ag_dec"])
    df_res["Article"] = df_res["Article"].fillna(df_res["art_dec"])
    df_res.drop(columns=["nom_ag_dec", "art_dec"], inplace=True)

    if has_dp and not d_dp.empty:
        dp_nov_df = (
            d_dp[d_dp["month"] == 11]
            .groupby(["ag_code", "sku_code"], as_index=False)
            .agg(DP_Nov_hl=("DP_hl", "sum"), nom_ag_dp=("nom agence", "first"), art_dp=("Article", "first"))
        )
        dp_dec_df = (
            d_dp[d_dp["month"] == 12]
            .groupby(["ag_code", "sku_code"], as_index=False)
            .agg(DP_Dec_hl=("DP_hl", "sum"), nom_ag_dp2=("nom agence", "first"), art_dp2=("Article", "first"))
        )
        df_res = df_res.merge(dp_nov_df, on=["ag_code", "sku_code"], how="outer")
        df_res = df_res.merge(dp_dec_df, on=["ag_code", "sku_code"], how="outer")
        df_res["nom agence"] = (
            df_res["nom agence"]
            .fillna(df_res["nom_ag_dp"])
            .fillna(df_res["nom_ag_dp2"])
        )
        df_res["Article"] = (
            df_res["Article"]
            .fillna(df_res["art_dp"])
            .fillna(df_res["art_dp2"])
        )
        df_res.drop(columns=["nom_ag_dp", "art_dp", "nom_ag_dp2", "art_dp2"], inplace=True)
    else:
        df_res["DP_Nov_hl"] = 0.0
        df_res["DP_Dec_hl"] = 0.0

    ag_ref = d35.drop_duplicates("ag_code").set_index("ag_code")["nom agence"].to_dict()
    art_ref = d35.drop_duplicates("sku_code").set_index("sku_code")["Article"].to_dict()
    df_res["nom agence"] = df_res["nom agence"].fillna(df_res["ag_code"].map(ag_ref)).fillna(df_res["ag_code"])
    df_res["Article"] = df_res["Article"].fillna(df_res["sku_code"].map(art_ref)).fillna(df_res["sku_code"])

    for col_z in (
        "Real_JanOct_hl", "PV_JanOct_hl", "Rup_JanOct_hl", "Rup_JanNov_hl",
        "Real_Nov_hl", "PV_Nov_hl", "Real_Dec_hl", "DP_Nov_hl", "DP_Dec_hl",
    ):
        df_res[col_z] = df_res[col_z].fillna(0.0)

    df_res["Actif_3M"] = df_res["Article"].isin(active_skus)
    df_res["Format"] = df_res["Article"].apply(classify_format)

    def resolve_active_coeffs(sku: str) -> tuple[np.ndarray, str]:
        if use_2026_coeffs_for_sarr:
            return (
                sku_coeff_2026_map.get(sku, nat_coeff_2026),
                sku_coeff_2026_src.get(sku, "National 2026"),
            )
        c_h = sku_coeff_hist_map.get(sku, np.zeros(12))
        if np.any(c_h > 0):
            return c_h, sku_coeff_hist_src.get(sku, "SKU Hist.")
        return (
            sku_coeff_2026_map.get(sku, nat_coeff_2026),
            f"{sku_coeff_2026_src.get(sku, 'National 2026')} (sans hist.)",
        )

    resolved = df_res["sku_code"].map(resolve_active_coeffs)
    coeff_matrix = np.vstack(resolved.map(lambda t: t[0]).to_numpy()) if not df_res.empty else np.empty((0, 12))
    src_series = resolved.map(lambda t: t[1])

    real_jan_oct = df_res["Real_JanOct_hl"].to_numpy(dtype=float)
    pv_jan_oct = df_res["PV_JanOct_hl"].to_numpy(dtype=float)
    rup_jan_oct = df_res["Rup_JanOct_hl"].to_numpy(dtype=float)
    rup_jan_nov = df_res["Rup_JanNov_hl"].to_numpy(dtype=float)

    real_nov_f2 = df_res["Real_Nov_hl"].to_numpy(dtype=float)
    pv_nov_f2 = df_res["PV_Nov_hl"].to_numpy(dtype=float)
    real_dec_f4 = df_res["Real_Dec_hl"].to_numpy(dtype=float)
    dp_nov = df_res["DP_Nov_hl"].to_numpy(dtype=float)
    dp_dec = df_res["DP_Dec_hl"].to_numpy(dtype=float)

    sum_c_base = coeff_matrix[:, :12].sum(axis=1) if not df_res.empty else np.array([])

    if has_dp and use_dp_as_real_nov_dec:
        # Option 2 : Le 5e fichier (Demand Plan Nov & Déc) est pris comme réalisé Nov & Déc 2026
        real_nov_sel = dp_nov
        real_dec_sel = dp_dec
        rup_nov = np.zeros_like(real_jan_oct)
        rup_dec = np.zeros_like(real_jan_oct)
        real_2026_full = real_jan_oct + real_nov_sel + real_dec_sel
        rup_2026_full = rup_jan_nov
        pv_2026_full = real_jan_oct + dp_nov + dp_dec
    elif has_dp:
        # Option 1 : Réalisé à fin novembre (Fichier 2) + Prév Décembre (Fichier 4), écart vs Fichier 5 = ruptures
        real_nov_sel = real_nov_f2
        real_dec_sel = real_dec_f4
        rup_nov = np.maximum(0.0, dp_nov - real_nov_sel)
        rup_dec = np.maximum(0.0, dp_dec - real_dec_sel)
        real_2026_full = real_jan_oct + real_nov_sel + real_dec_sel
        rup_2026_full = rup_jan_oct + rup_nov + rup_dec
        pv_2026_full = real_jan_oct + dp_nov + dp_dec
    else:
        # Sans fichier 5 : Réalisé à fin novembre (Fichier 2) + Prév Décembre (Fichier 4)
        real_nov_sel = real_nov_f2
        real_dec_sel = real_dec_f4
        rup_nov = np.zeros_like(real_jan_oct)
        rup_dec = np.zeros_like(real_jan_oct)
        real_2026_full = real_jan_oct + real_nov_sel + real_dec_sel
        rup_2026_full = rup_jan_nov
        pv_2026_full = pv_jan_oct + pv_nov_f2 + real_dec_f4

    dem_nc_full = real_2026_full + rup_2026_full
    tx_rup_ratio = np.divide(rup_2026_full, dem_nc_full, out=np.zeros_like(dem_nc_full, dtype=float), where=dem_nc_full > 0)
    sarr_contraint_m = np.where(sum_c_base > 0, real_2026_full / sum_c_base, 0.0)
    sarr_nc_m = np.where(sum_c_base > 0, dem_nc_full / sum_c_base, 0.0)
    pv_annualise_2026 = pv_2026_full

    df_res["Real_Nov_Sel_hl"] = real_nov_sel
    df_res["Real_Dec_Sel_hl"] = real_dec_sel
    df_res["Real_2026_hl"] = real_2026_full
    df_res["Rup_Nov_2026_hl"] = rup_nov
    df_res["Rup_Dec_2026_hl"] = rup_dec
    df_res["Rup_Total_2026_hl"] = rup_2026_full
    df_res["Demande_NC_hl"] = dem_nc_full
    df_res["Tx_Rupture_%"] = tx_rup_ratio * 100.0

    df_res["Ecart_PV_hl"] = real_2026_full - pv_2026_full
    df_res["Ecart_PV_%"] = np.divide(real_2026_full - pv_2026_full, pv_2026_full, out=np.full_like(pv_2026_full, np.nan, dtype=float), where=pv_2026_full > 0) * 100.0

    df_res["SARR_Contraint_hl_m"] = sarr_contraint_m
    df_res["SARR_NC_hl_m"] = sarr_nc_m
    df_res["Proj_Nov_2026_NC_hl"] = dp_nov if has_dp else (sarr_nc_m * (coeff_matrix[:, 10] if not df_res.empty else 0.0))
    df_res["Proj_Dec_NC_hl"] = dp_dec if has_dp else (sarr_nc_m * (coeff_matrix[:, 11] if not df_res.empty else 0.0))
    df_res["Vol_2026_hl"] = real_2026_full
    df_res["PV_Annualise_2026_hl"] = pv_annualise_2026

    # --- G0. Momentum S&OP désaisonnalisé (SARR Récent Sep–Nov vs SARR Base Jan–Août 2026) ---
    if not df_res.empty:
        pair_m_mom = pair_m[pair_m["month"] <= 10].copy()
        pair_m_mom["Real_m"] = pair_m_mom["Vtes A hecto"] * pair_m_mom["weight"]
        real_m_piv = (
            pair_m_mom.groupby(["ag_code", "sku_code", "month"], as_index=False)["Real_m"]
            .sum()
            .pivot(index=["ag_code", "sku_code"], columns="month", values="Real_m")
            .reindex(columns=range(1, 11), fill_value=0.0)
            .fillna(0.0)
        )
        # Alignement si Réal mois 2026 est fourni (ratio_jo)
        if d_rm is not None and not d_rm.empty:
            rm_jo = d_rm[d_rm["month"] <= 10].groupby("sku_code")["Real_M_hl"].sum()
            w_jo = real_m_piv.groupby(level="sku_code").sum().sum(axis=1)
            r_map = {
                k: (float(rm_jo[k]) / float(w_jo[k])) if (k in rm_jo.index and w_jo[k] > 0) else 1.0
                for k in w_jo.index
            }
            scale_jo = real_m_piv.index.get_level_values("sku_code").map(r_map).fillna(1.0).to_numpy(dtype=float)
            real_m_piv = real_m_piv.mul(scale_jo, axis=0)

        rup_m_piv = (
            rup_m[rup_m["month"] <= 10]
            .groupby(["ag_code", "sku_code", "month"], as_index=False)["Rup_w"]
            .sum()
            .pivot(index=["ag_code", "sku_code"], columns="month", values="Rup_w")
            .reindex(columns=range(1, 11), fill_value=0.0)
            .fillna(0.0)
        )

        idx_pairs = pd.MultiIndex.from_frame(df_res[["ag_code", "sku_code"]])
        real_1_10 = real_m_piv.reindex(idx_pairs, fill_value=0.0).to_numpy(dtype=float)
        rup_1_10 = rup_m_piv.reindex(idx_pairs, fill_value=0.0).to_numpy(dtype=float)
        dem_nc_1_10 = real_1_10 + rup_1_10
        dem_nc_11 = (real_nov_sel + rup_nov)[:, None]
        dem_nc_1_11 = np.hstack([dem_nc_1_10, dem_nc_11])

        c_1_11 = np.where(coeff_matrix[:, :11] >= 0.15, coeff_matrix[:, :11], np.nan)
        sarr_m_1_11 = np.divide(dem_nc_1_11, c_1_11, out=np.zeros_like(dem_nc_1_11), where=np.isfinite(c_1_11))
        for m_i in range(11):
            df_res[f"Dem_NC_2026_{MOIS_LBL[m_i]}"] = dem_nc_1_11[:, m_i]
            df_res[f"Coef_Sais_2026_{MOIS_LBL[m_i]}"] = coeff_matrix[:, m_i]
            df_res[f"SARR_2026_{MOIS_LBL[m_i]}"] = sarr_m_1_11[:, m_i]

        sum_c_base_8 = coeff_matrix[:, :8].sum(axis=1)
        sum_c_rec_3 = coeff_matrix[:, 8:11].sum(axis=1)
        dem_base_8 = dem_nc_1_11[:, :8].sum(axis=1)
        dem_rec_3 = dem_nc_1_11[:, 8:11].sum(axis=1)

        sarr_base_8 = np.where(sum_c_base_8 > 0, dem_base_8 / sum_c_base_8, 0.0)
        sarr_rec_3 = np.where(sum_c_rec_3 > 0, dem_rec_3 / sum_c_rec_3, 0.0)
        mom_pct = np.where(
            sarr_base_8 > 0,
            (sarr_rec_3 / sarr_base_8 - 1.0) * 100.0,
            np.nan,
        )

        df_res["SARR_Base_8M_hl_m"] = sarr_base_8
        df_res["SARR_Recent_3M_hl_m"] = sarr_rec_3
        df_res["Momentum_%"] = mom_pct

        def _tag_momentum(row_m):
            b = row_m["SARR_Base_8M_hl_m"]
            r = row_m["SARR_Recent_3M_hl_m"]
            mp = row_m["Momentum_%"]
            if b <= 0 and r > 0:
                return "🆕 Lancement / Base nulle"
            if pd.isna(mp):
                return "⚪ Sans donnée"
            if mp >= 10.0:
                return "🚀 Forte accélération (≥ +10%)"
            if mp >= 3.0:
                return "📈 Tendance haussière (+3% à +10%)"
            if mp > -3.0:
                return "➡️ Stable (-3% à +3%)"
            if mp > -10.0:
                return "📉 Ralentissement (-10% à -3%)"
            return "🔻 Décrochage (≤ -10%)"

        df_res["Signal_Momentum"] = df_res.apply(_tag_momentum, axis=1)

    # --- G. Hausse marché 2027 calculée sur les évolutions SKU × Agence avec le vrai 2026 ---
    market_growth_info = compute_market_growth_2027(
        dh=dh,
        m_cols=m_cols,
        df_2026_pairs=df_res[["ag_code", "sku_code", "Vol_2026_hl"]],
        exclude_2025=exclude_2025_seasonality,
        apply_growth=apply_market_growth,
        min_growth_pct=min_market_growth_pct,
    )
    growth_factor_2027 = 1.0 + market_growth_info["applied_rate"]

    baseline_27_raw = df_res["SARR_NC_hl_m"] * 12.0 * growth_factor_2027
    df_res["Ajustement_2027_hl"] = baseline_27_raw - df_res["PV_Annualise_2026_hl"]
    df_res["Action_SOP"] = df_res.apply(tag_sop_action, axis=1)

    if apply_sop_actions and not df_res.empty:
        act_series = df_res["Action_SOP"].astype(str)
        coef_action = np.ones(len(df_res), dtype=float)
        if sop_purge_inactive:
            coef_action = np.where(act_series.str.startswith("INACTIF"), 0.0, coef_action)
        coef_action = np.where(
            act_series.str.startswith("CRITIQUE OFFRE"),
            1.0 + sop_rehausse_critique_pct / 100.0,
            coef_action,
        )
        coef_action = np.where(
            act_series.str.startswith("SOUS-PRÉVISION"),
            1.0 + sop_rehausse_sous_prev_pct / 100.0,
            coef_action,
        )
        coef_action = np.where(
            act_series.str.startswith("SUR-PRÉVISION"),
            np.maximum(0.0, 1.0 + sop_rabot_sur_prev_pct / 100.0),
            coef_action,
        )
    else:
        coef_action = np.ones(len(df_res), dtype=float)

    df_res["Coef_Action_SOP"] = coef_action
    df_res["Impact_Action_SOP_%"] = (coef_action - 1.0) * 100.0
    df_res["Baseline_2027_NC_hl"] = baseline_27_raw * coef_action
    df_res["Rupture_2027_hl"] = df_res["Baseline_2027_NC_hl"] * tx_rup_ratio
    df_res["Prev_2027_Contrainte_hl"] = df_res["Baseline_2027_NC_hl"] - df_res["Rupture_2027_hl"]
    df_res["Ajustement_2027_hl"] = df_res["Baseline_2027_NC_hl"] - df_res["PV_Annualise_2026_hl"]
    df_res["Ajustement_2027_%"] = np.where(
        df_res["PV_Annualise_2026_hl"] > 0,
        (df_res["Baseline_2027_NC_hl"] / df_res["PV_Annualise_2026_hl"] - 1.0) * 100.0,
        np.nan,
    )
    df_res["Source_Saisonnalite"] = src_series

    # --- H. Prévisions mensuelles 2027 (avec échange Mars / Avril pour Pâques 2027) ---
    coeff_matrix_2027 = apply_calendar_holiday_shift_2027(coeff_matrix)
    sarr_nc_2027_arr = (df_res["SARR_NC_hl_m"].to_numpy(dtype=float) * growth_factor_2027 * coef_action)[:, None]
    pred_2027_nc_m = sarr_nc_2027_arr * coeff_matrix_2027 if not df_res.empty else np.empty((0, 12))
    pred_2027_rup_m = pred_2027_nc_m * tx_rup_ratio[:, None] if not df_res.empty else np.empty((0, 12))
    pred_2027_net_m = pred_2027_nc_m - pred_2027_rup_m if not df_res.empty else np.empty((0, 12))

    for i, m_lbl in enumerate(MOIS_LBL):
        df_res[f"Prev_2027_{m_lbl}"] = pred_2027_nc_m[:, i] if not df_res.empty else 0.0
        df_res[f"Rup_2027_{m_lbl}"] = pred_2027_rup_m[:, i] if not df_res.empty else 0.0
        df_res[f"Net_2027_{m_lbl}"] = pred_2027_net_m[:, i] if not df_res.empty else 0.0

    # --- I. Répartition hebdomadaire 2027 (Calibrée 2026 : Jour semaine × Intra-mois × Pré-fêtes) ---
    weekly_prof = extract_2026_weekly_profiles(df35)
    week_labels, W_mat, week_meta = build_2027_worked_days_weights(
        holidays_2027_iso,
        dow_weights=weekly_prof["dow_weights"],
        intra_month_weights=weekly_prof["intra_month_weights"],
        apply_preholiday_boost=True,
    )
    week_meta.attrs["profile_info"] = weekly_prof
    pred_2027_nc_w = pred_2027_nc_m @ W_mat if not df_res.empty else np.empty((0, len(week_labels)))
    pred_2027_rup_w = pred_2027_rup_m @ W_mat if not df_res.empty else np.empty((0, len(week_labels)))
    pred_2027_net_w = pred_2027_net_m @ W_mat if not df_res.empty else np.empty((0, len(week_labels)))

    df_w_nc = pd.DataFrame(pred_2027_nc_w, columns=[f"W_NC_{w}" for w in week_labels], index=df_res.index)
    df_w_rup = pd.DataFrame(pred_2027_rup_w, columns=[f"W_Rup_{w}" for w in week_labels], index=df_res.index)
    df_w_net = pd.DataFrame(pred_2027_net_w, columns=[f"W_Net_{w}" for w in week_labels], index=df_res.index)
    df_res = pd.concat([df_res, df_w_nc, df_w_rup, df_w_net], axis=1)

    return (
        df_res,
        d35,
        d36,
        dh,
        d_dec,
        d_dp,
        has_dp,
        nat_coeff_hist,
        sku_coeff_hist_map,
        nat_coeff_2026,
        sku_coeff_2026_map,
        market_growth_info,
        week_labels,
        week_meta,
    )


def tag_sop_action(row: pd.Series) -> str:
    tx_rup = row["Tx_Rupture_%"]
    ecart_pct = row["Ecart_PV_%"]
    ajust_hl = row["Ajustement_2027_hl"]
    if not row["Actif_3M"]:
        return "INACTIF (Purger 2027)"
    if tx_rup >= 5.0:
        return "CRITIQUE OFFRE : Sécuriser capacité/stock + Rehausser PV"
    if pd.notna(ecart_pct) and ecart_pct >= 10.0 and ajust_hl > 0:
        return "SOUS-PRÉVISION : Rehausser PV 2027"
    if pd.notna(ecart_pct) and ecart_pct <= -10.0 and tx_rup < 2.0:
        return "SUR-PRÉVISION : Raboter PV 2027"
    if tx_rup >= 2.0:
        return "TENSION MODÉRÉE : Réintégrer ruptures"
    return "ALIGNÉ : Reconduire SARR"


def style_plotly_readable(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        title=dict(font=dict(color="#FFFFFF", size=16)),
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#FFFFFF", size=12),
        legend=dict(font=dict(color="#FFFFFF", size=12)),
    )
    fig.update_xaxes(
        title_font=dict(color="#FFFFFF", size=12),
        tickfont=dict(color="#E6F2EC", size=11),
    )
    fig.update_yaxes(
        title_font=dict(color="#FFFFFF", size=12),
        tickfont=dict(color="#E6F2EC", size=11),
    )
    return fig


def render_sop_table(df_in: pd.DataFrame, max_rows: int = 500, float_decimals: int | None = None):
    if df_in.empty:
        st.warning("Aucune ligne à afficher avec les filtres sélectionnés.")
        return

    d_disp = df_in.head(max_rows).copy()
    headers_html = "".join(f"<th>{html.escape(str(col))}</th>" for col in d_disp.columns)
    rows_html_list = []

    for _, r in d_disp.iterrows():
        cells = []
        for col in d_disp.columns:
            val = r[col]
            is_num = False
            if pd.isna(val):
                txt = "—"
            elif isinstance(val, (int, np.integer)):
                txt = f"{int(val):,}".replace(",", " ")
                is_num = True
            elif isinstance(val, (float, np.floating)):
                is_num = True
                col_l = str(col).lower()
                if float_decimals is not None:
                    txt = f"{float(val):,.{int(float_decimals)}f}".replace(",", " ")
                elif "%" in col:
                    txt = (
                        f"{float(val):+.2f}%"
                        if ("ecart" in col_l or "ajustement" in col_l or "vs" in col_l)
                        else f"{float(val):.2f}%"
                    )
                elif "contenance" in col_l:
                    txt = f"{float(val):.4f}"
                elif (
                    any(k in col_l for k in ("hl", "pv", "rup", "vtes", "baseline", "demande", "prev_2027", "2026"))
                    or col in MOIS_LBL
                    or re.match(r"^S\d{2}-2027$", str(col))
                ):
                    txt = f"{float(val):,.1f}".replace(",", " ")
                else:
                    txt = f"{float(val):.3f}"
            else:
                txt = str(val)

            cls_attr = ' class="num"' if is_num else ""
            cells.append(f"<td{cls_attr}>{html.escape(txt)}</td>")
        rows_html_list.append("<tr>" + "".join(cells) + "</tr>")

    html_tbl = (
        '<div class="sop-table-wrap">'
        '<table class="sop-grid-table">'
        f"<thead><tr>{headers_html}</tr></thead>"
        f"<tbody>{''.join(rows_html_list)}</tbody>"
        "</table></div>"
    )
    st.markdown(html_tbl, unsafe_allow_html=True)
    if len(df_in) > max_rows:
        st.caption(
            f"Affichage des {max_rows} premières lignes sur {len(df_in)} "
            "(téléchargez le fichier Excel pour obtenir l'intégralité des lignes)."
        )



def build_sop_pptx_report(
    df_view: pd.DataFrame,
    market_growth_info: dict,
    has_dp: bool,
    constraints_rows: list | None = None,
    constraints_comment: str = "",
    active_filters: dict | None = None,
    heijunka_data: dict | None = None,
) -> bytes:
    """Génère un reporting PowerPoint S&OP orienté points clés & Momentum Top/Flop (9 slides)."""
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    C_DARK = RGBColor(38, 38, 38)       # #262626 gris anthracite STAR
    C_DARK2 = RGBColor(38, 38, 38)      # #262626 en-têtes tableaux
    C_TEAL = RGBColor(206, 36, 36)      # #CE2424 rouge STAR principal
    C_MINT = RGBColor(107, 107, 107)    # #6B6B6B gris secondaire
    C_LIME = RGBColor(206, 36, 36)
    C_BG = RGBColor(255, 255, 255)      # #FFFFFF fond blanc STAR
    C_CARD = RGBColor(255, 255, 255)
    C_CARD_SOFT = RGBColor(244, 244, 244)  # #F4F4F4 gris clair STAR
    C_BORDER = RGBColor(217, 217, 217)  # #D9D9D9
    C_TEXT = RGBColor(38, 38, 38)       # #262626
    C_MUTED = RGBColor(107, 107, 107)   # #6B6B6B
    C_SUB_HDR = RGBColor(107, 107, 107)
    C_POS = RGBColor(0, 176, 80)        # #00B050 vert STAR
    C_NEG = RGBColor(206, 36, 36)       # #CE2424 rouge STAR
    C_WARN = RGBColor(192, 0, 0)        # #C00000 rouge foncé
    C_WHITE = RGBColor(255, 255, 255)
    C_ZEBRA = RGBColor(244, 244, 244)   # #F4F4F4

    def _fmt_n(v, dec=0, signed=False):
        if pd.isna(v):
            return "-"
        fmt = f"{{:{'+' if signed else ''},.{dec}f}}"
        return fmt.format(float(v)).replace(",", " ")

    star_logo_path = Path(__file__).resolve().parent / "STAR.png"

    def _add_header(slide, title_txt, subtitle_txt, page_num):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = C_BG

        # Logo STAR en haut à gauche (comme dans le modèle STAR)
        has_star_logo = False
        if star_logo_path.exists():
            try:
                slide.shapes.add_picture(str(star_logo_path), Inches(0.45), Inches(0.10), height=Inches(0.36))
                has_star_logo = True
            except Exception:
                has_star_logo = False

        # Mention haute façon template STAR
        tb_top = slide.shapes.add_textbox(Inches(1.65 if has_star_logo else 0.5), Inches(0.15), Inches(9.0), Inches(0.25))
        tf_top = tb_top.text_frame
        ptop = tf_top.paragraphs[0]
        rtop = ptop.add_run()
        rtop.text = "S&OP  •  PRÉVISIONS DES VENTES 2027"
        rtop.font.name = "Poppins"
        rtop.font.size = Pt(8.5)
        rtop.font.bold = True
        rtop.font.color.rgb = C_TEAL

        tb_site = slide.shapes.add_textbox(Inches(11.0), Inches(0.15), Inches(1.83), Inches(0.25))
        tf_site = tb_site.text_frame
        psite = tf_site.paragraphs[0]
        psite.alignment = PP_ALIGN.RIGHT
        rsite = psite.add_run()
        rsite.text = "www.star.mg"
        rsite.font.name = "Poppins"
        rsite.font.size = Pt(8)
        rsite.font.color.rgb = C_MUTED

        tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.44 if has_star_logo else 0.36), Inches(12.3), Inches(0.42))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        r0 = p0.add_run()
        r0.text = title_txt
        r0.font.name = "Poppins"
        r0.font.size = Pt(20)
        r0.font.bold = True
        r0.font.color.rgb = C_TEAL

        tb2 = slide.shapes.add_textbox(Inches(0.5), Inches(0.76), Inches(12.3), Inches(0.30))
        tf2 = tb2.text_frame
        tf2.word_wrap = True
        p1 = tf2.paragraphs[0]
        r1 = p1.add_run()
        r1.text = subtitle_txt
        r1.font.name = "Poppins"
        r1.font.size = Pt(10)
        r1.font.color.rgb = C_MUTED

        # Pied de page style STAR : trait rouge à gauche + cartouche rouge numéro de page à droite
        f_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(7.24), Inches(1.1), Inches(0.02))
        f_line.fill.solid()
        f_line.fill.fore_color.rgb = C_TEAL
        f_line.line.fill.background()
        f_line.shadow.inherit = False

        f_box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(11.85), Inches(7.14), Inches(1.483), Inches(0.36))
        f_box.fill.solid()
        f_box.fill.fore_color.rgb = C_TEAL
        f_box.line.fill.background()
        f_box.shadow.inherit = False
        pg_tf = f_box.text_frame
        pg_p = pg_tf.paragraphs[0]
        pg_p.alignment = PP_ALIGN.CENTER
        pg_r = pg_p.add_run()
        pg_r.text = f"{page_num}"
        pg_r.font.name = "Poppins"
        pg_r.font.size = Pt(10)
        pg_r.font.bold = True
        pg_r.font.color.rgb = C_WHITE

    def _add_kpi_card(slide, left, top, width, height, label, value, delta_txt="", accent_color=C_TEAL):
        card = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
        card.fill.solid()
        card.fill.fore_color.rgb = C_CARD_SOFT
        card.line.color.rgb = C_BORDER
        card.line.width = Pt(0.75)
        card.shadow.inherit = False

        tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.16), Inches(width - 0.32), Inches(height - 0.28))
        tf = tb.text_frame
        tf.word_wrap = True
        p_lbl = tf.paragraphs[0]
        r_lbl = p_lbl.add_run()
        r_lbl.text = label.upper()
        r_lbl.font.name = "Poppins"
        r_lbl.font.size = Pt(8.5)
        r_lbl.font.bold = True
        r_lbl.font.color.rgb = C_MUTED

        p_val = tf.add_paragraph()
        p_val.space_before = Pt(5)
        r_val = p_val.add_run()
        r_val.text = value
        r_val.font.name = "Poppins"
        r_val.font.size = Pt(20)
        r_val.font.bold = True
        r_val.font.color.rgb = C_TEXT

        if delta_txt:
            p_d = tf.add_paragraph()
            p_d.space_before = Pt(4)
            r_d = p_d.add_run()
            r_d.text = delta_txt
            r_d.font.name = "Poppins"
            r_d.font.size = Pt(9.5)
            r_d.font.color.rgb = accent_color

    def _add_callout_box(slide, left, top, width, height, title, bullets, accent_color=C_DARK2):
        box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
        box.fill.solid()
        box.fill.fore_color.rgb = C_CARD_SOFT
        box.line.color.rgb = C_BORDER
        box.line.width = Pt(0.75)
        box.shadow.inherit = False

        tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        r0 = p0.add_run()
        r0.text = title
        r0.font.name = "Poppins"
        r0.font.size = Pt(11.5)
        r0.font.bold = True
        r0.font.color.rgb = C_DARK

        for b in bullets:
            pb = tf.add_paragraph()
            pb.space_before = Pt(5)
            rb = pb.add_run()
            rb.text = f"• {b}"
            rb.font.name = "Poppins"
            rb.font.size = Pt(10)
            rb.font.color.rgb = C_TEXT

    def _style_table(slide, left, top, width, height, headers, rows_data, col_widths=None, font_size=9.0, right_align_cols=None):
        right_align_cols = set(right_align_cols or [])
        n_rows = max(len(rows_data), 1) + 1
        n_cols = len(headers)
        table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
        tbl = table_shape.table
        if col_widths:
            for i, w in enumerate(col_widths):
                tbl.columns[i].width = Inches(w)

        for j, h in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_DARK2
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if j in right_align_cols else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(h)
            r.font.name = "Poppins"
            r.font.size = Pt(font_size)
            r.font.bold = True
            r.font.color.rgb = C_WHITE

        if not rows_data:
            for j in range(n_cols):
                cell = tbl.cell(1, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_CARD
                p = cell.text_frame.paragraphs[0]
                r = p.add_run()
                r.text = "Aucune donnée" if j == 0 else "-"
                r.font.name = "Poppins"
                r.font.size = Pt(font_size)
                r.font.color.rgb = C_MUTED
            return table_shape

        for i, row_vals in enumerate(rows_data, start=1):
            bg_c = C_CARD if i % 2 == 1 else C_ZEBRA
            for j, val in enumerate(row_vals):
                cell = tbl.cell(i, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg_c
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_top = Inches(0.03)
                cell.margin_bottom = Inches(0.03)
                cell.text_frame.word_wrap = True
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.RIGHT if j in right_align_cols else PP_ALIGN.LEFT
                r = p.add_run()
                s_val = str(val)
                r.text = s_val
                r.font.name = "Poppins"
                r.font.size = Pt(font_size)
                if j in right_align_cols and s_val.startswith("+") and "%" in s_val:
                    r.font.color.rgb = C_POS
                    r.font.bold = True
                elif j in right_align_cols and s_val.startswith("-") and "%" in s_val:
                    r.font.color.rgb = C_NEG
                    r.font.bold = True
                else:
                    r.font.color.rgb = C_TEXT
        return table_shape

    # Agrégats communs sur df_view
    tot_real_26 = float(df_view["Real_2026_hl"].sum()) if not df_view.empty else 0.0
    tot_pv_26 = float(df_view["PV_Annualise_2026_hl"].sum()) if not df_view.empty else 0.0
    tot_rup_26 = float(df_view["Rup_Total_2026_hl"].sum()) if not df_view.empty else 0.0
    tot_dem_nc_26 = float(df_view["Demande_NC_hl"].sum()) if not df_view.empty else 0.0
    tot_sarr_nc = float(df_view["SARR_NC_hl_m"].sum()) if not df_view.empty else 0.0
    tot_base_27 = float(df_view["Baseline_2027_NC_hl"].sum()) if not df_view.empty else 0.0
    tot_prev_net_27 = float(df_view["Prev_2027_Contrainte_hl"].sum()) if not df_view.empty else 0.0
    tot_ajust = float(df_view["Ajustement_2027_hl"].sum()) if not df_view.empty else 0.0
    nb_skus = int(df_view["Article"].nunique()) if not df_view.empty else 0
    nb_ags = int(df_view["nom agence"].nunique()) if not df_view.empty else 0
    tx_rup_global = (tot_rup_26 / tot_dem_nc_26 * 100.0) if tot_dem_nc_26 > 0 else 0.0
    ecart_dp = ((tot_real_26 / tot_pv_26 - 1.0) * 100.0) if (has_dp and tot_pv_26 > 0) else 0.0
    mkt_rate_pct = float(market_growth_info.get("applied_rate", 0.0)) * 100.0

    # --------------------------------------------------------------------------
    # SLIDE 1 : COUVERTURE (Style STAR : Gauche Blanche / Droite Rouge #CE2424)
    # --------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = C_WHITE

    right_panel = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.666), Inches(0), Inches(6.667), Inches(7.5))
    right_panel.fill.solid()
    right_panel.fill.fore_color.rgb = C_TEAL
    right_panel.line.fill.background()
    right_panel.shadow.inherit = False

    cover_logo_ok = False
    if star_logo_path.exists():
        try:
            s1.shapes.add_picture(str(star_logo_path), Inches(0.75), Inches(2.15), width=Inches(3.85))
            cover_logo_ok = True
        except Exception:
            cover_logo_ok = False

    if cover_logo_ok:
        tb_left = s1.shapes.add_textbox(Inches(0.75), Inches(3.95), Inches(5.4), Inches(0.95))
        tf_left = tb_left.text_frame
        tf_left.word_wrap = True
        pl2 = tf_left.paragraphs[0]
        rl2 = pl2.add_run()
        rl2.text = "FIÈREMENT MALAGASY\nDEPUIS 1953"
        rl2.font.name = "Poppins"
        rl2.font.size = Pt(16)
        rl2.font.color.rgb = C_DARK
    else:
        tb_left = s1.shapes.add_textbox(Inches(0.75), Inches(2.5), Inches(5.4), Inches(2.2))
        tf_left = tb_left.text_frame
        tf_left.word_wrap = True
        pl1 = tf_left.paragraphs[0]
        rl1 = pl1.add_run()
        rl1.text = "STAR MADAGASCAR"
        rl1.font.name = "Poppins"
        rl1.font.size = Pt(28)
        rl1.font.bold = True
        rl1.font.color.rgb = C_TEAL

        pl2 = tf_left.add_paragraph()
        pl2.space_before = Pt(8)
        rl2 = pl2.add_run()
        rl2.text = "FIÈREMENT MALAGASY\nDEPUIS 1953"
        rl2.font.name = "Poppins"
        rl2.font.size = Pt(15)
        rl2.font.color.rgb = C_DARK

    l_line = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(4.85), Inches(1.25), Inches(0.04))
    l_line.fill.solid()
    l_line.fill.fore_color.rgb = C_TEAL
    l_line.line.fill.background()
    l_line.shadow.inherit = False

    filter_parts = []
    if active_filters:
        for k_f, v_f in active_filters.items():
            if v_f:
                filter_parts.append(f"{k_f}: {', '.join(map(str, v_f[:3]))}{'…' if len(v_f) > 3 else ''}")
    scope_txt = f"Périmètre : {nb_skus} SKU actifs  |  {nb_ags} agences\nÉdition du {datetime.date.today().strftime('%d/%m/%Y')}"
    if filter_parts:
        scope_txt += f"\nFiltres : {'  •  '.join(filter_parts)}"

    tb_m = s1.shapes.add_textbox(Inches(0.75), Inches(5.85), Inches(5.5), Inches(1.1))
    tf_m = tb_m.text_frame
    tf_m.word_wrap = True
    pm = tf_m.paragraphs[0]
    rm = pm.add_run()
    rm.text = scope_txt
    rm.font.name = "Poppins"
    rm.font.size = Pt(9.5)
    rm.font.color.rgb = C_MUTED

    tb_t = s1.shapes.add_textbox(Inches(7.2), Inches(2.3), Inches(5.5), Inches(2.2))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    rt = pt.add_run()
    rt.text = "DIRECTION\nCOMMERCIALE"
    rt.font.name = "Poppins"
    rt.font.size = Pt(34)
    rt.font.bold = True
    rt.font.color.rgb = C_WHITE

    ps = tf_t.add_paragraph()
    ps.space_before = Pt(14)
    rs = ps.add_run()
    rs.text = "Reporting S&OP — Prévisions des Ventes 2027"
    rs.font.name = "Poppins"
    rs.font.size = Pt(15)
    rs.font.color.rgb = C_WHITE

    tb_dt = s1.shapes.add_textbox(Inches(11.0), Inches(7.05), Inches(2.1), Inches(0.35))
    tf_dt = tb_dt.text_frame
    pdt = tf_dt.paragraphs[0]
    pdt.alignment = PP_ALIGN.RIGHT
    rdt = pdt.add_run()
    rdt.text = datetime.date.today().strftime("%B %Y")
    rdt.font.name = "Poppins"
    rdt.font.size = Pt(9)
    rdt.font.color.rgb = C_WHITE



    # --------------------------------------------------------------------------
    # SLIDE 2 : L'ESSENTIEL EN UN COUP D'ŒIL
    # --------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    _add_header(s2, "L'Essentiel en Un Coup d'Œil — Synthèse Exécutive", "Équilibre global 2026 → 2027 & potentiel récupérable hors ruptures", 2)

    _add_kpi_card(
        s2, 0.5, 1.35, 2.38, 1.45,
        "Réalisé 2026 (hl)",
        _fmt_n(tot_real_26),
        f"{ecart_dp:+.2f}% vs Demand Plan" if (has_dp and tot_pv_26 > 0) else "Périmètre actif",
        C_TEAL,
    )
    _add_kpi_card(
        s2, 3.0, 1.35, 2.38, 1.45,
        "Ruptures 2026 (hl)",
        _fmt_n(tot_rup_26),
        f"{tx_rup_global:.2f}% de la demande brute",
        C_NEG,
    )
    _add_kpi_card(
        s2, 5.5, 1.35, 2.38, 1.45,
        "SARR Non Contraint",
        f"{_fmt_n(tot_sarr_nc)} hl/m",
        "Rythme mensuel désaisonnalisé",
        C_TEAL,
    )
    _add_kpi_card(
        s2, 8.0, 1.35, 2.38, 1.45,
        "Baseline 2027 NC (hl)",
        _fmt_n(tot_base_27),
        f"Croissance marché : {mkt_rate_pct:+.2f}%",
        C_POS,
    )
    _add_kpi_card(
        s2, 10.5, 1.35, 2.33, 1.45,
        "Ajustement 2027 Net",
        f"{_fmt_n(tot_ajust, signed=True)} hl",
        f"Prév. nette : {_fmt_n(tot_prev_net_27)} hl",
        C_POS if tot_ajust >= 0 else C_WARN,
    )

    # Synthèse des 3 messages clés
    ecart_nc_real = tot_base_27 - tot_real_26
    _add_callout_box(
        s2, 0.5, 3.1, 6.0, 3.9,
        "Points majeurs à retenir",
        [
            f"Perte sèche 2026 : {_fmt_n(tot_rup_26)} hl manqués en ruptures ({tx_rup_global:.2f}% de la demande brute non contrainte).",
            f"Potentiel de rebond 2027 : la demande non contrainte projette {_fmt_n(tot_base_27)} hl, soit {_fmt_n(ecart_nc_real, signed=True)} hl vs le réalisé 2026.",
            f"Après intégration des règles S&OP et contraintes, la prévision nette 2027 s'établit à {_fmt_n(tot_prev_net_27)} hl.",
        ],
        C_TEAL,
    )

    # Répartition par Format
    if not df_view.empty and "Format" in df_view.columns:
        df_fmt = (
            df_view.groupby("Format", as_index=False)[["Real_2026_hl", "Rup_Total_2026_hl", "Prev_2027_Contrainte_hl"]]
            .sum()
            .sort_values("Prev_2027_Contrainte_hl", ascending=False)
            .head(8)
        )
        df_fmt["Part_%"] = np.where(tot_prev_net_27 > 0, df_fmt["Prev_2027_Contrainte_hl"] / tot_prev_net_27 * 100.0, 0.0)
        fmt_rows = [
            [
                str(r["Format"])[:22],
                _fmt_n(r["Real_2026_hl"]),
                _fmt_n(r["Rup_Total_2026_hl"]),
                _fmt_n(r["Prev_2027_Contrainte_hl"]),
                f"{r['Part_%']:.1f}%",
            ]
            for _, r in df_fmt.iterrows()
        ]
        _style_table(
            s2, 6.75, 3.1, 6.08, 3.9,
            ["Format", "Réal. 2026", "Ruptures 26", "Prév. 2027", "Poids"],
            fmt_rows,
            col_widths=[1.88, 1.05, 1.05, 1.15, 0.95],
            font_size=9.0,
            right_align_cols={1, 2, 3, 4},
        )

    # --------------------------------------------------------------------------
    # SLIDE 3 : POINTS CRITIQUES 2026 — RUPTURES & ARBITRAGES S&OP
    # --------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    _add_header(s3, "Points Critiques 2026 : Pertes en Ruptures & Arbitrages S&OP", "Top SKU impactés par les ruptures et répartition des décisions d'ajustement", 3)

    if not df_view.empty:
        df_rup_sku = (
            df_view.groupby("Article", as_index=False)[["Real_2026_hl", "Rup_Total_2026_hl", "Demande_NC_hl", "Prev_2027_Contrainte_hl"]]
            .sum()
            .sort_values("Rup_Total_2026_hl", ascending=False)
            .head(10)
        )
        df_rup_sku["Tx_Rup_%"] = np.where(df_rup_sku["Demande_NC_hl"] > 0, df_rup_sku["Rup_Total_2026_hl"] / df_rup_sku["Demande_NC_hl"] * 100.0, 0.0)
        rup_rows = [
            [
                str(r["Article"]),
                _fmt_n(r["Real_2026_hl"]),
                _fmt_n(r["Rup_Total_2026_hl"]),
                f"{r['Tx_Rup_%']:.1f}%",
                _fmt_n(r["Prev_2027_Contrainte_hl"]),
            ]
            for _, r in df_rup_sku.iterrows()
        ]
        _style_table(
            s3, 0.5, 1.3, 7.35, 5.7,
            ["Top 10 SKU (Ruptures 2026)", "Réal. 26", "Ruptures 26", "Tx Rup.", "Prév. 27"],
            rup_rows,
            col_widths=[3.25, 1.05, 1.05, 0.9, 1.1],
            font_size=8.8,
            right_align_cols={1, 2, 3, 4},
        )

        df_act_sum = (
            df_view.groupby("Action_SOP", as_index=False)
            .agg(
                Couples=("Article", "count"),
                Real_26=("Real_2026_hl", "sum"),
                Rup_26=("Rup_Total_2026_hl", "sum"),
                Ajust_27=("Ajustement_2027_hl", "sum"),
            )
            .sort_values("Couples", ascending=False)
        )
        act_rows = [
            [
                str(r["Action_SOP"])[:28],
                str(int(r["Couples"])),
                _fmt_n(r["Rup_26"]),
                _fmt_n(r["Ajust_27"], signed=True),
            ]
            for _, r in df_act_sum.iterrows()
        ]
        _style_table(
            s3, 8.1, 1.3, 4.73, 3.4,
            ["Décision S&OP", "Nb", "Ruptures", "Ajust. 27"],
            act_rows,
            col_widths=[2.13, 0.55, 0.95, 1.1],
            font_size=8.8,
            right_align_cols={1, 2, 3},
        )

        top1_rup_name = str(df_rup_sku.iloc[0]["Article"]) if not df_rup_sku.empty else "-"
        top1_rup_val = float(df_rup_sku.iloc[0]["Rup_Total_2026_hl"]) if not df_rup_sku.empty else 0.0
        top3_rup_share = (df_rup_sku.head(3)["Rup_Total_2026_hl"].sum() / tot_rup_26 * 100.0) if tot_rup_26 > 0 else 0.0
        _add_callout_box(
            s3, 8.1, 4.95, 4.73, 2.05,
            "Priorités de sécurisation",
            [
                f"Les 3 premiers SKU concentrent {top3_rup_share:.1f}% des ruptures totales.",
                f"N°1 critique : {top1_rup_name} ({_fmt_n(top1_rup_val)} hl perdus).",
                "Priorité : sécuriser l'approvisionnement avant les pics T4.",
            ],
            C_NEG,
        )

    # --------------------------------------------------------------------------
    # PRÉPARATION DONNÉES MOMENTUM (SLIDES 4, 5, 6)
    # --------------------------------------------------------------------------
    MOMENTUM_EXCLUDED_SKUS = {"132ANN"}
    df_mom_scope = df_view[~df_view["sku_code"].astype(str).isin(MOMENTUM_EXCLUDED_SKUS)].copy() if not df_view.empty else df_view.copy()
    has_mom = (not df_mom_scope.empty) and ("Momentum_%" in df_mom_scope.columns)
    tot_base_8m = float(df_mom_scope["SARR_Base_8M_hl_m"].sum()) if has_mom else 0.0
    tot_rec_3m = float(df_mom_scope["SARR_Recent_3M_hl_m"].sum()) if has_mom else 0.0
    mom_glob_pct = ((tot_rec_3m / tot_base_8m - 1.0) * 100.0) if tot_base_8m > 0 else 0.0
    nb_accel = int((df_mom_scope["Momentum_%"] >= 3.0).sum()) if has_mom else 0
    nb_decel = int((df_mom_scope["Momentum_%"] <= -3.0).sum()) if has_mom else 0

    # --------------------------------------------------------------------------
    # SLIDE 4 : MOMENTUM GLOBAL (TRAJECTOIRE JAN -> NOV)
    # --------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    _add_header(s4, "Momentum Global : Inflexion de la Demande (Jan → Nov 2026)", "Run Rate désaisonnalisé mensuel hors anomalie 132ANN — SARR Base (Jan–Août) vs Récent (Sep–Nov)", 4)

    _add_kpi_card(s4, 0.5, 1.25, 2.9, 1.25, "Momentum Global", f"{mom_glob_pct:+.2f}%", "Sep–Nov vs Jan–Août", C_POS if mom_glob_pct >= 0 else C_NEG)
    _add_kpi_card(s4, 3.6, 1.25, 2.9, 1.25, "SARR Base (Jan–Août)", f"{_fmt_n(tot_base_8m)} hl/m", "Référence 8 mois", C_TEAL)
    _add_kpi_card(s4, 6.7, 1.25, 2.9, 1.25, "SARR Récent (Sep–Nov)", f"{_fmt_n(tot_rec_3m)} hl/m", f"Écart : {_fmt_n(tot_rec_3m - tot_base_8m, signed=True)} hl/m", C_WARN)
    _add_kpi_card(s4, 9.8, 1.25, 3.03, 1.25, "Couples SKU × Agence", f"{nb_accel} ↑  /  {nb_decel} ↓", "Accélérations (≥+3%) vs Replis (≤-3%)", C_DARK2)

    dem_m_cols = [f"Dem_NC_2026_{m}" for m in MOIS_LBL[:11] if f"Dem_NC_2026_{m}" in df_mom_scope.columns]
    coef_m_cols = [f"Coef_Sais_2026_{m}" for m in MOIS_LBL[:11] if f"Coef_Sais_2026_{m}" in df_mom_scope.columns]
    if has_mom and len(dem_m_cols) == 11 and len(coef_m_cols) == 11:
        wts_sarr = np.maximum(df_mom_scope["SARR_NC_hl_m"].to_numpy(dtype=float), 1e-9)
        sarr_curve = []
        for d_col, c_col in zip(dem_m_cols, coef_m_cols):
            dem_tot_m = float(df_mom_scope[d_col].sum())
            c_arr_m = df_mom_scope[c_col].to_numpy(dtype=float)
            w_c_m = float(np.average(c_arr_m, weights=wts_sarr)) if wts_sarr.sum() > 0 else 1.0
            sarr_curve.append(round(dem_tot_m / w_c_m, 0) if w_c_m > 0 else 0.0)

        chart_data = CategoryChartData()
        chart_data.categories = MOIS_LBL[:11]
        chart_data.add_series("SARR mensuel désaisonnalisé (hl/m)", sarr_curve)
        chart_data.add_series("SARR Base Jan–Août", [round(tot_base_8m, 0)] * 11)
        chart_data.add_series("SARR Récent Sep–Nov", [round(tot_rec_3m, 0)] * 11)

        chart_shape = s4.shapes.add_chart(
            XL_CHART_TYPE.LINE_MARKERS, Inches(0.5), Inches(2.7), Inches(8.6), Inches(4.4), chart_data
        )
        ch = chart_shape.chart
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.font.size = Pt(9)
        val_ax = ch.value_axis
        all_y = sarr_curve + [tot_base_8m, tot_rec_3m]
        if max(all_y) > 0:
            val_ax.minimum_scale = max(0.0, float(min(all_y)) * 0.90)
            val_ax.maximum_scale = float(max(all_y)) * 1.08
        val_ax.tick_labels.font.size = Pt(8.5)
        ch.category_axis.tick_labels.font.size = Pt(9)

    _add_callout_box(
        s4, 9.3, 2.7, 3.53, 4.4,
        "Lecture & Implications S&OP",
        [
            f"Tendance globale : {mom_glob_pct:+.2f}% entre la base Jan–Août et la fin d'année (Sep–Nov).",
            "Une courbe Sep–Nov au-dessus de la base traduit une accélération réelle hors saisonnalité.",
            "Exclusion appliquée sur 132ANN pour éviter toute distorsion statistique.",
            "Les slides suivantes détaillent les Top 10 accélérations et Flop 10 décélérations.",
        ],
        C_TEAL,
    )

    # Calcul Top / Flop SKU & Couples pour Slides 5 et 6
    if has_mom:
        df_mom_sku = (
            df_mom_scope.groupby("Article", as_index=False)[
                ["SARR_Base_8M_hl_m", "SARR_Recent_3M_hl_m", "Real_2026_hl", "Rup_Total_2026_hl", "Demande_NC_hl", "Prev_2027_Contrainte_hl"]
            ]
            .sum()
        )
        df_mom_sku["Momentum_%"] = np.where(
            df_mom_sku["SARR_Base_8M_hl_m"] > 0,
            (df_mom_sku["SARR_Recent_3M_hl_m"] / df_mom_sku["SARR_Base_8M_hl_m"] - 1.0) * 100.0,
            np.nan,
        )
        df_mom_sku["Delta_hl_m"] = df_mom_sku["SARR_Recent_3M_hl_m"] - df_mom_sku["SARR_Base_8M_hl_m"]
        df_mom_sku["Tx_Rup_%"] = np.where(
            df_mom_sku["Demande_NC_hl"] > 0,
            df_mom_sku["Rup_Total_2026_hl"] / df_mom_sku["Demande_NC_hl"] * 100.0,
            0.0,
        )
        df_mom_valid = df_mom_sku[
            df_mom_sku["Momentum_%"].notna() & (df_mom_sku["Real_2026_hl"] >= 500.0) & (df_mom_sku["SARR_Base_8M_hl_m"] >= 50.0)
        ].copy()
        df_mom_pairs_valid = df_mom_scope[
            df_mom_scope["Momentum_%"].notna() & (df_mom_scope["Real_2026_hl"] >= 200.0) & (df_mom_scope["SARR_Base_8M_hl_m"] >= 20.0)
        ].copy()
        df_mom_pairs_valid["Delta_hl_m"] = (
            df_mom_pairs_valid["SARR_Recent_3M_hl_m"] - df_mom_pairs_valid["SARR_Base_8M_hl_m"]
        )
    else:
        df_mom_valid = pd.DataFrame()
        df_mom_pairs_valid = pd.DataFrame()

    # --------------------------------------------------------------------------
    # SLIDE 5 : MOMENTUM DÉTAILLÉ — TOP ACCÉLÉRATIONS (VOLUME)
    # --------------------------------------------------------------------------
    s5_vol = prs.slides.add_slide(blank_layout)
    _add_header(s5_vol, "Momentum Détaillé — TOP Gains en Volume (hl/mois)", "Top 10 SKU (≥ 500 hl) & couples SKU × Agence classés par gain mensuel Sep–Nov vs Jan–Août", 5)

    if not df_mom_valid.empty:
        top_up_vol = df_mom_valid.nlargest(10, "Delta_hl_m").copy()
        top_vol_rows = [
            [
                str(r["Article"]),
                _fmt_n(r["Real_2026_hl"]),
                _fmt_n(r["SARR_Base_8M_hl_m"]),
                _fmt_n(r["SARR_Recent_3M_hl_m"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
                f"{r['Momentum_%']:+.1f}%",
            ]
            for _, r in top_up_vol.iterrows()
        ]
        _style_table(
            s5_vol, 0.5, 1.3, 7.65, 5.7,
            ["Top 10 SKU (Gain Volume)", "Réal. 26", "Base 8M", "Récent 3M", "Gain hl/m", "Momentum"],
            top_vol_rows,
            col_widths=[3.25, 0.88, 0.85, 0.88, 0.90, 0.89],
            font_size=8.6,
            right_align_cols={1, 2, 3, 4, 5},
        )

        top_pairs_up_vol = df_mom_pairs_valid.nlargest(6, "Delta_hl_m") if not df_mom_pairs_valid.empty else pd.DataFrame()
        pair_up_vol_rows = [
            [
                str(r["nom agence"]).replace("Agence ", "")[:14],
                str(r["Article"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
            ]
            for _, r in top_pairs_up_vol.iterrows()
        ]
        _style_table(
            s5_vol, 8.35, 1.3, 4.48, 3.2,
            ["Top Agence", "SKU", "Gain hl/m"],
            pair_up_vol_rows,
            col_widths=[1.35, 2.23, 0.90],
            font_size=8.5,
            right_align_cols={2},
        )

        tot_gain_vol10 = float(top_up_vol["Delta_hl_m"].sum())
        _add_callout_box(
            s5_vol, 8.35, 4.75, 4.48, 2.25,
            "Impact Volume des Tops",
            [
                f"Les 10 plus gros gains ajoutent {_fmt_n(tot_gain_vol10, signed=True)} hl/m (soit ~{_fmt_n(tot_gain_vol10 * 12, signed=True)} hl/an).",
                "Prioriser la disponibilité matières & lignes de conditionnement sur ces références à fort tonnage.",
                "Aligner le transport sur les agences locomotives identifiées.",
            ],
            C_POS,
        )

    # --------------------------------------------------------------------------
    # SLIDE 6 : MOMENTUM DÉTAILLÉ — TOP ACCÉLÉRATIONS (%)
    # --------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    _add_header(s5, "Momentum Détaillé — TOP Accélérations (Relais de Croissance)", "Top 10 SKU (≥ 500 hl) & Top couples SKU × Agence en plus forte dynamique Sep–Nov vs Jan–Août", 6)

    if not df_mom_valid.empty:
        top_up = df_mom_valid.nlargest(10, "Momentum_%").copy()
        top_rows = [
            [
                str(r["Article"]),
                _fmt_n(r["Real_2026_hl"]),
                _fmt_n(r["SARR_Base_8M_hl_m"]),
                _fmt_n(r["SARR_Recent_3M_hl_m"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
                f"{r['Momentum_%']:+.1f}%",
            ]
            for _, r in top_up.iterrows()
        ]
        _style_table(
            s5, 0.5, 1.3, 7.65, 5.7,
            ["Top 10 SKU Accélération", "Réal. 26", "Base 8M", "Récent 3M", "Gain hl/m", "Momentum"],
            top_rows,
            col_widths=[3.25, 0.88, 0.85, 0.88, 0.90, 0.89],
            font_size=8.6,
            right_align_cols={1, 2, 3, 4, 5},
        )

        top_pairs_up = df_mom_pairs_valid.nlargest(6, "Momentum_%") if not df_mom_pairs_valid.empty else pd.DataFrame()
        pair_up_rows = [
            [
                str(r["nom agence"]).replace("Agence ", "")[:14],
                str(r["Article"]),
                f"{r['Momentum_%']:+.1f}%",
            ]
            for _, r in top_pairs_up.iterrows()
        ]
        _style_table(
            s5, 8.35, 1.3, 4.48, 3.2,
            ["Top Agence", "SKU", "Mom."],
            pair_up_rows,
            col_widths=[1.35, 2.28, 0.85],
            font_size=8.5,
            right_align_cols={2},
        )

        tot_gain_top10 = float(top_up["Delta_hl_m"].sum())
        _add_callout_box(
            s5, 8.35, 4.75, 4.48, 2.25,
            "Actions sur les Tops",
            [
                f"Les 10 Tops génèrent {_fmt_n(tot_gain_top10, signed=True)} hl/m additionnels.",
                "Sécuriser les capacités de production et stocks tampons sur T1–T2 2027.",
                "Prioriser l'allocation sur les agences en sur-accélération.",
            ],
            C_POS,
        )

    # --------------------------------------------------------------------------
    # SLIDE 7 : MOMENTUM DÉTAILLÉ — FLOP PERTES EN VOLUME (hl/mois)
    # --------------------------------------------------------------------------
    s6_vol = prs.slides.add_slide(blank_layout)
    _add_header(s6_vol, "Momentum Détaillé — FLOP Pertes en Volume (hl/mois)", "Top 10 SKU (≥ 500 hl) & couples SKU × Agence en plus forte baisse de volume Sep–Nov vs Jan–Août", 7)

    if not df_mom_valid.empty:
        top_dn_vol = df_mom_valid.nsmallest(10, "Delta_hl_m").copy()
        dn_vol_rows = [
            [
                str(r["Article"]),
                _fmt_n(r["SARR_Base_8M_hl_m"]),
                _fmt_n(r["SARR_Recent_3M_hl_m"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
                f"{r['Momentum_%']:+.1f}%",
                f"{r['Tx_Rup_%']:.1f}%",
            ]
            for _, r in top_dn_vol.iterrows()
        ]
        _style_table(
            s6_vol, 0.5, 1.3, 7.65, 5.7,
            ["Flop 10 SKU (Perte Volume)", "Base 8M", "Récent 3M", "Perte hl/m", "Momentum", "Tx Rup.26"],
            dn_vol_rows,
            col_widths=[3.25, 0.84, 0.86, 0.92, 0.90, 0.88],
            font_size=8.6,
            right_align_cols={1, 2, 3, 4, 5},
        )

        top_pairs_dn_vol = df_mom_pairs_valid.nsmallest(6, "Delta_hl_m") if not df_mom_pairs_valid.empty else pd.DataFrame()
        pair_dn_vol_rows = [
            [
                str(r["nom agence"]).replace("Agence ", "")[:14],
                str(r["Article"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
            ]
            for _, r in top_pairs_dn_vol.iterrows()
        ]
        _style_table(
            s6_vol, 8.35, 1.3, 4.48, 3.2,
            ["Flop Agence", "SKU", "Perte hl/m"],
            pair_dn_vol_rows,
            col_widths=[1.35, 2.23, 0.90],
            font_size=8.5,
            right_align_cols={2},
        )

        tot_loss_vol10 = float(top_dn_vol["Delta_hl_m"].sum())
        _add_callout_box(
            s6_vol, 8.35, 4.75, 4.48, 2.25,
            "Impact Volume des Flops",
            [
                f"Les 10 plus fortes pertes pèsent {_fmt_n(tot_loss_vol10, signed=True)} hl/m (soit ~{_fmt_n(tot_loss_vol10 * 12, signed=True)} hl/an).",
                "Priorité absolue : sécuriser ces gros porteurs s'ils présentent un Tx Rup.26 élevé.",
                "Sur les SKU sans rupture, revoir le mix promo et la couverture terrain.",
            ],
            C_NEG,
        )

    # --------------------------------------------------------------------------
    # SLIDE 8 : MOMENTUM DÉTAILLÉ — FLOP DÉCÉLÉRATIONS (%)
    # --------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    _add_header(s6, "Momentum Détaillé — FLOP Décélérations (en %)", "Top 10 SKU (≥ 500 hl) & couples SKU × Agence en plus fort repli (%) Sep–Nov vs Jan–Août", 8)

    if not df_mom_valid.empty:
        top_dn = df_mom_valid.nsmallest(10, "Momentum_%").copy()
        dn_rows = [
            [
                str(r["Article"]),
                _fmt_n(r["SARR_Base_8M_hl_m"]),
                _fmt_n(r["SARR_Recent_3M_hl_m"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
                f"{r['Momentum_%']:+.1f}%",
                f"{r['Tx_Rup_%']:.1f}%",
            ]
            for _, r in top_dn.iterrows()
        ]
        _style_table(
            s6, 0.5, 1.3, 7.65, 5.7,
            ["Flop 10 SKU Décélération", "Base 8M", "Récent 3M", "Perte hl/m", "Momentum", "Tx Rup.26"],
            dn_rows,
            col_widths=[3.25, 0.84, 0.86, 0.92, 0.90, 0.88],
            font_size=8.6,
            right_align_cols={1, 2, 3, 4, 5},
        )

        top_pairs_dn = df_mom_pairs_valid.nsmallest(6, "Momentum_%") if not df_mom_pairs_valid.empty else pd.DataFrame()
        pair_dn_rows = [
            [
                str(r["nom agence"]).replace("Agence ", "")[:14],
                str(r["Article"]),
                f"{r['Momentum_%']:+.1f}%",
            ]
            for _, r in top_pairs_dn.iterrows()
        ]
        _style_table(
            s6, 8.35, 1.3, 4.48, 3.2,
            ["Flop Agence", "SKU", "Mom."],
            pair_dn_rows,
            col_widths=[1.35, 2.28, 0.85],
            font_size=8.5,
            right_align_cols={2},
        )

        tot_loss_flop10 = float(top_dn["Delta_hl_m"].sum())
        _add_callout_box(
            s6, 8.35, 4.75, 4.48, 2.25,
            "Diagnostic & Plans de Relance",
            [
                f"Les 10 Flops pèsent {_fmt_n(tot_loss_flop10, signed=True)} hl/m sur la tendance.",
                "Croiser avec Tx Rup.26 : un taux élevé signale un manque produit plutôt qu'une perte de demande.",
                "Revoir l'animation commerciale et le positionnement prix sur les baisses structurelles.",
            ],
            C_NEG,
        )

    # --------------------------------------------------------------------------
    # SLIDE 9 : ENJEUX TERRITORIAUX — POIDS & DYNAMIQUE DES AGENCES
    # --------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    _add_header(s7, "Enjeux Territoriaux : Poids & Dynamique des Agences", "Classement par part dans le volume global 2027 et évolution 2026 → 2027", 9)

    if not df_view.empty:
        df_ag = (
            df_view.groupby("nom agence", as_index=False)[
                ["Real_2026_hl", "Rup_Total_2026_hl", "Demande_NC_hl", "Prev_2027_Contrainte_hl"]
            ]
            .sum()
            .sort_values("Prev_2027_Contrainte_hl", ascending=False)
        )
        df_ag["Poids_%"] = np.where(tot_prev_net_27 > 0, df_ag["Prev_2027_Contrainte_hl"] / tot_prev_net_27 * 100.0, 0.0)
        df_ag["Croiss_%"] = np.where(df_ag["Real_2026_hl"] > 0, (df_ag["Prev_2027_Contrainte_hl"] / df_ag["Real_2026_hl"] - 1.0) * 100.0, np.nan)
        df_ag["Tx_Rup_%"] = np.where(df_ag["Demande_NC_hl"] > 0, df_ag["Rup_Total_2026_hl"] / df_ag["Demande_NC_hl"] * 100.0, 0.0)

        ag_rows = [
            [
                str(r["nom agence"])[:24],
                f"{r['Poids_%']:.1f}%",
                _fmt_n(r["Real_2026_hl"]),
                _fmt_n(r["Prev_2027_Contrainte_hl"]),
                f"{r['Croiss_%']:+.1f}%" if pd.notna(r["Croiss_%"]) else "-",
                f"{r['Tx_Rup_%']:.1f}%",
            ]
            for _, r in df_ag.head(16).iterrows()
        ]
        _style_table(
            s7, 0.5, 1.28, 7.65, 5.85,
            ["Agence", "Poids 27", "Réal. 2026", "Prév. 2027", "Croiss.", "Tx Rup."],
            ag_rows,
            col_widths=[2.55, 0.9, 1.15, 1.15, 0.95, 0.95],
            font_size=8.2,
            right_align_cols={1, 2, 3, 4, 5},
        )

        top_ag_chart = df_ag.head(10).iloc[::-1]
        cd_ag = CategoryChartData()
        cd_ag.categories = [str(x).replace("Agence ", "")[:18] for x in top_ag_chart["nom agence"]]
        cd_ag.add_series("Poids volume 2027 (%)", [round(float(x), 1) for x in top_ag_chart["Poids_%"]])
        ch_ag = s7.shapes.add_chart(
            XL_CHART_TYPE.BAR_CLUSTERED, Inches(8.35), Inches(1.28), Inches(4.48), Inches(3.85), cd_ag
        ).chart
        ch_ag.has_legend = False
        ch_ag.has_title = True
        ch_ag.chart_title.text_frame.text = "Top 10 Agences — Poids 2027 (%)"
        ch_ag.chart_title.text_frame.paragraphs[0].font.size = Pt(11)
        ch_ag.category_axis.tick_labels.font.size = Pt(8)
        ch_ag.value_axis.tick_labels.font.size = Pt(8)

        top3_ag_w = float(df_ag.head(3)["Poids_%"].sum())
        top1_ag_name = str(df_ag.iloc[0]["nom agence"]) if not df_ag.empty else "-"
        _add_callout_box(
            s7, 8.35, 5.3, 4.48, 1.83,
            "Concentration territoriale",
            [
                f"Les 3 premières agences représentent {top3_ag_w:.1f}% du volume total 2027.",
                f"Leader : {top1_ag_name} ({float(df_ag.iloc[0]['Poids_%']):.1f}%).",
            ],
            C_TEAL,
        )

    # --------------------------------------------------------------------------
    # SLIDE 10 : CARTE MADAGASCAR — MOMENTUM (%) & VOLUMES PAR AGENCE
    # --------------------------------------------------------------------------
    s_map = prs.slides.add_slide(blank_layout)
    _add_header(
        s_map,
        "Carte Madagascar : Momentum (%) & Poids des Volumes par Agence",
        "Taille des bulles = Volume 2027 (hl)  |  Couleur & étiquettes = Momentum (%) Sep–Nov vs Jan–Août (hors 132ANN)",
        10,
    )

    if not df_view.empty:
        df_ag_mom = (
            df_mom_scope.groupby("nom agence", as_index=False)[
                ["SARR_Base_8M_hl_m", "SARR_Recent_3M_hl_m", "Real_2026_hl", "Prev_2027_Contrainte_hl"]
            ]
            .sum()
            if has_mom
            else df_view.groupby("nom agence", as_index=False)[["Real_2026_hl", "Prev_2027_Contrainte_hl"]].sum()
        )
        if has_mom:
            df_ag_mom["Momentum_%"] = np.where(
                df_ag_mom["SARR_Base_8M_hl_m"] > 0,
                (df_ag_mom["SARR_Recent_3M_hl_m"] / df_ag_mom["SARR_Base_8M_hl_m"] - 1.0) * 100.0,
                0.0,
            )
            df_ag_mom["Delta_hl_m"] = df_ag_mom["SARR_Recent_3M_hl_m"] - df_ag_mom["SARR_Base_8M_hl_m"]
        else:
            df_ag_mom["Momentum_%"] = 0.0
            df_ag_mom["Delta_hl_m"] = 0.0

        geo_rec = df_ag_mom["nom agence"].apply(resolve_agency_geo)
        df_ag_mom["Ville"] = geo_rec.apply(lambda g: g["ville"] if g else "")
        df_ag_mom["lat"] = geo_rec.apply(lambda g: g["lat"] if g else np.nan)
        df_ag_mom["lon"] = geo_rec.apply(lambda g: g["lon"] if g else np.nan)
        df_map_ok = df_ag_mom.dropna(subset=["lat", "lon"]).copy()

        if not df_map_ok.empty:
            try:
                import matplotlib
                matplotlib.use("Agg")
                import matplotlib.pyplot as plt
                from matplotlib.colors import LinearSegmentedColormap
                from matplotlib.patches import Polygon

                mdg_poly = [
                    (49.28, -11.95), (49.55, -12.35), (49.95, -12.95), (50.02, -13.45),
                    (50.18, -14.25), (50.28, -14.90), (50.48, -15.35), (50.15, -15.65),
                    (49.75, -15.45), (49.75, -15.95), (49.90, -16.75), (49.72, -17.35),
                    (49.42, -18.15), (49.10, -19.05), (48.80, -19.90), (48.45, -20.75),
                    (48.10, -21.65), (47.85, -22.45), (47.65, -23.35), (47.40, -24.25),
                    (47.00, -25.03), (46.15, -25.25), (45.16, -25.60), (44.35, -25.20),
                    (44.05, -24.55), (43.75, -23.80), (43.62, -23.25), (43.40, -22.25),
                    (43.35, -21.75), (43.95, -20.85), (44.27, -20.29), (44.42, -19.35),
                    (44.02, -18.06), (43.95, -17.35), (44.45, -16.30), (45.25, -15.95),
                    (46.31, -15.72), (46.85, -15.15), (47.65, -14.60), (48.20, -13.85),
                    (48.45, -13.68), (48.85, -13.10), (49.05, -12.40), (49.28, -11.95),
                ]
                fig_mp, ax_mp = plt.subplots(figsize=(6.8, 6.1), dpi=240)
                fig_mp.patch.set_facecolor("#FFFFFF")
                ax_mp.set_facecolor("#FFFFFF")
                ax_mp.add_patch(Polygon(mdg_poly, closed=True, facecolor="#F4F4F4", edgecolor="#6B6B6B", linewidth=1.2, zorder=1))

                max_v = max(float(df_map_ok["Prev_2027_Contrainte_hl"].max()), 1.0)
                sz = 55.0 + 480.0 * (np.maximum(df_map_ok["Prev_2027_Contrainte_hl"], 0.0) / max_v)
                mom_vals = df_map_ok["Momentum_%"].fillna(0.0).to_numpy(dtype=float)
                cmap = LinearSegmentedColormap.from_list("sop_mom", ["#CE2424", "#F59E0B", "#00B050"])
                abs_m = max(5.0, float(np.nanmax(np.abs(mom_vals))))
                sc = ax_mp.scatter(
                    df_map_ok["lon"], df_map_ok["lat"],
                    s=sz, c=mom_vals, cmap=cmap, vmin=-abs_m, vmax=abs_m,
                    edgecolors="#262626", linewidths=0.9, alpha=0.92, zorder=3,
                )
                cbar = fig_mp.colorbar(sc, ax=ax_mp, fraction=0.036, pad=0.02, shrink=0.58)
                cbar.set_label("Momentum (%)", color="#262626", fontsize=8.5)
                cbar.ax.yaxis.set_tick_params(color="#262626", labelsize=7.5)
                plt.setp(cbar.ax.get_yticklabels(), color="#262626")

                # Offsets dédiés par ville pour des étiquettes aérées sans chevauchement
                city_offsets = {
                    "Diego": (14, 6, "left"),
                    "Nosy-Be": (-16, 10, "right"),
                    "Ambanja": (-18, -4, "right"),
                    "Sambava": (16, 0, "left"),
                    "Majunga": (-16, 5, "right"),
                    "Tamatave": (16, 2, "left"),
                    "Andranomahery": (-20, 14, "right"),
                    "Tanjombato": (-20, -12, "right"),
                    "Antsirabe": (18, -6, "left"),
                    "Morondava": (-16, 0, "right"),
                    "Fianarantsoa": (-16, 4, "right"),
                    "Manakara": (15, -2, "left"),
                    "Ihosy": (-16, -6, "right"),
                    "Tuléar": (-14, -4, "right"),
                    "Fort-Dauphin": (15, 0, "left"),
                }
                for _, mr in df_map_ok.iterrows():
                    v_name = str(mr["Ville"])
                    dx, dy, ha = city_offsets.get(v_name, (12, 4, "left"))
                    lbl = f"{v_name} ({mr['Momentum_%']:+.1f}%)"
                    ax_mp.annotate(
                        lbl,
                        (mr["lon"], mr["lat"]),
                        xytext=(dx, dy),
                        textcoords="offset points",
                        fontsize=7.3,
                        color="#262626",
                        fontweight="bold",
                        ha=ha,
                        va="center",
                        arrowprops=dict(arrowstyle="-", color="#6B6B6B", lw=0.65, shrinkA=0, shrinkB=3),
                        zorder=4,
                    )

                ax_mp.set_xlim(40.8, 53.0)
                ax_mp.set_ylim(-26.4, -11.1)
                ax_mp.set_aspect(1.06)
                ax_mp.axis("off")

                img_buf = io.BytesIO()
                fig_mp.savefig(img_buf, format="png", dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
                plt.close(fig_mp)
                img_buf.seek(0)
                s_map.shapes.add_picture(img_buf, Inches(0.45), Inches(1.20), height=Inches(6.0))
            except Exception:
                pass

        df_ag_mom_sorted = df_ag_mom.sort_values("Momentum_%", ascending=False)
        mom_ag_rows = [
            [
                str(r["Ville"] or r["nom agence"]),
                _fmt_n(r["Prev_2027_Contrainte_hl"]),
                _fmt_n(r["Delta_hl_m"], signed=True),
                f"{r['Momentum_%']:+.1f}%",
            ]
            for _, r in df_ag_mom_sorted.head(15).iterrows()
        ]
        _style_table(
            s_map, 7.15, 1.22, 5.70, 4.65,
            ["Agence / Ville", "Prév. 2027 (hl)", "Mom. (hl/m)", "Momentum %"],
            mom_ag_rows,
            col_widths=[1.85, 1.35, 1.25, 1.25],
            font_size=8.2,
            right_align_cols={1, 2, 3},
        )

        best_ag = df_ag_mom_sorted.iloc[0] if not df_ag_mom_sorted.empty else None
        worst_ag = df_ag_mom_sorted.iloc[-1] if not df_ag_mom_sorted.empty else None
        _add_callout_box(
            s_map, 7.15, 6.00, 5.70, 1.20,
            "Lecture territoriale du Momentum",
            [
                f"Plus forte accélération : {best_ag['Ville'] or best_ag['nom agence']} ({best_ag['Momentum_%']:+.1f}%, {_fmt_n(best_ag['Delta_hl_m'], signed=True)} hl/m)." if best_ag is not None else "-",
                f"Zone en retrait : {worst_ag['Ville'] or worst_ag['nom agence']} ({worst_ag['Momentum_%']:+.1f}%, {_fmt_n(worst_ag['Delta_hl_m'], signed=True)} hl/m)." if worst_ag is not None else "-",
            ],
            C_TEAL,
        )

    # --------------------------------------------------------------------------
    # SLIDE 11 : RISQUES OPÉRATIONNELS 2027 — CONTRAINTES (HORS RUPTURES)
    # --------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    _add_header(s8, "Risques Opérationnels 2027 : Contraintes (Hors Ruptures)", "Synthèse des contraintes saisies et impact net sur la prévision 2027", 11)

    c_rows_clean = constraints_rows or []
    tot_imp_c = float(df_view["Autre_Contrainte_hl"].sum()) if (not df_view.empty and "Autre_Contrainte_hl" in df_view.columns) else 0.0

    _add_kpi_card(s8, 0.5, 1.3, 3.8, 1.25, "Contraintes Actives", str(len(c_rows_clean)), "Lignes validées dans l'outil", C_WARN)
    _add_kpi_card(s8, 4.55, 1.3, 4.1, 1.25, "Impact Net sur 2027", f"{_fmt_n(tot_imp_c, 1, signed=True)} hl", "Écart vs Demande Non Contrainte", C_NEG if tot_imp_c < 0 else C_TEAL)
    _add_kpi_card(s8, 8.9, 1.3, 3.93, 1.25, "Prévision 2027 Contrainte", f"{_fmt_n(tot_prev_net_27)} hl", "Base retenue après contraintes", C_DARK2)

    if c_rows_clean:
        c_tbl_rows = [
            [
                str(r.get("Agence", ""))[:18],
                str(r.get("SKU", "")),
                str(r.get("Mois", "")),
                str(r.get("Type contrainte", ""))[:24],
                f"{r.get('Mode', '')}: {float(r.get('Valeur', 0.0)):+.1f}",
                str(r.get("Commentaire", ""))[:28],
            ]
            for r in c_rows_clean[:12]
        ]
        _style_table(
            s8, 0.5, 2.8, 12.33, 3.25,
            ["Agence", "SKU", "Mois", "Type contrainte", "Méthode / Val.", "Commentaire"],
            c_tbl_rows,
            col_widths=[1.8, 2.4, 0.7, 2.43, 1.6, 3.4],
            font_size=8.5,
            right_align_cols={4},
        )
    else:
        _add_callout_box(
            s8, 0.5, 2.8, 12.33, 2.2,
            "Aucune contrainte opérationnelle validée à ce stade",
            [
                "La prévision 2027 affichée reflète actuellement la demande brute ajustée des règles S&OP.",
                "Utilisez l'onglet « Contraintes 2027 (Hors ruptures) » pour simuler puis valider des plafonds industriels, logistiques, tarifaires ou concurrentiels avant le comité.",
            ],
            C_WARN,
        )

    note_c = constraints_comment.strip() if constraints_comment else "Aucun commentaire général saisi sur les contraintes 2027."
    _add_callout_box(
        s8, 0.5, 6.2, 12.33, 0.95,
        "Hypothèses & Commentaires généraux S&OP",
        [note_c[:220]],
        C_DARK2,
    )

    # --------------------------------------------------------------------------
    # SLIDE 12 : MIX SEGMENT (PRÉVISION 2027)
    # --------------------------------------------------------------------------
    s_mix = prs.slides.add_slide(blank_layout)
    _add_header(s_mix, "MIX Segment — Répartition du Volume Global 2027", "Part de chaque segment dans la prévision nette 2027 et évolution vs Réalisé 2026", 12)

    df_ppt_mix = df_view.copy()
    if "Segment" not in df_ppt_mix.columns or "Marque" not in df_ppt_mix.columns:
        _sb_ppt = df_ppt_mix["Article"].apply(classify_segment_brand)
        df_ppt_mix["Segment"] = _sb_ppt.apply(lambda x: x[0])
        df_ppt_mix["Marque"] = _sb_ppt.apply(lambda x: x[1])

    df_ppt_seg = (
        df_ppt_mix.groupby("Segment", as_index=False)[["Real_2026_hl", "Prev_2027_Contrainte_hl"]]
        .sum()
        .sort_values("Prev_2027_Contrainte_hl", ascending=False)
        .reset_index(drop=True)
    )
    _tot_mix_27 = float(df_ppt_seg["Prev_2027_Contrainte_hl"].sum())
    _tot_mix_26 = float(df_ppt_seg["Real_2026_hl"].sum())
    df_ppt_seg["Part_27_%"] = np.where(_tot_mix_27 > 0, df_ppt_seg["Prev_2027_Contrainte_hl"] / _tot_mix_27 * 100.0, 0.0)
    df_ppt_seg["Part_26_%"] = np.where(_tot_mix_26 > 0, df_ppt_seg["Real_2026_hl"] / _tot_mix_26 * 100.0, 0.0)

    df_ppt_brand = (
        df_ppt_mix.groupby(["Segment", "Marque"], as_index=False)[["Prev_2027_Contrainte_hl"]]
        .sum()
        .sort_values("Prev_2027_Contrainte_hl", ascending=False)
        .reset_index(drop=True)
    )
    _seg_tot_ppt = df_ppt_brand.groupby("Segment")["Prev_2027_Contrainte_hl"].transform("sum")
    df_ppt_brand["Poids_Seg_%"] = np.where(_seg_tot_ppt > 0, df_ppt_brand["Prev_2027_Contrainte_hl"] / _seg_tot_ppt * 100.0, 0.0)
    df_ppt_brand["Part_Glob_%"] = np.where(_tot_mix_27 > 0, df_ppt_brand["Prev_2027_Contrainte_hl"] / _tot_mix_27 * 100.0, 0.0)

    if not df_ppt_seg.empty:
        fig_mix_ppt, ax_mix_ppt = plt.subplots(figsize=(5.7, 4.4), dpi=180)
        fig_mix_ppt.patch.set_facecolor("#FFFFFF")
        ax_mix_ppt.set_facecolor("#FFFFFF")
        _seg_plot = df_ppt_seg.sort_values("Part_27_%", ascending=True)
        _cols_seg_ppt = ["#00B050" if i == len(_seg_plot) - 1 else "#CE2424" for i in range(len(_seg_plot))]
        bars_mix = ax_mix_ppt.barh(_seg_plot["Segment"], _seg_plot["Part_27_%"], color=_cols_seg_ppt, height=0.56)
        for _b_m, _p_m, _v_m in zip(bars_mix, _seg_plot["Part_27_%"], _seg_plot["Prev_2027_Contrainte_hl"]):
            ax_mix_ppt.text(
                _b_m.get_width() + 0.8,
                _b_m.get_y() + _b_m.get_height() / 2.0,
                f"{_p_m:.1f}% ({_fmt_n(_v_m)} hl)",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color="#262626",
            )
        ax_mix_ppt.set_xlim(0, max(float(_seg_plot["Part_27_%"].max()) * 1.45, 15.0))
        ax_mix_ppt.set_title("Part des Segments (% du volume 2027)", fontsize=10.5, fontweight="bold", color="#262626", pad=10)
        ax_mix_ppt.spines["top"].set_visible(False)
        ax_mix_ppt.spines["right"].set_visible(False)
        ax_mix_ppt.grid(axis="x", linestyle="--", alpha=0.3)
        fig_mix_ppt.tight_layout()
        buf_mix_ppt = io.BytesIO()
        fig_mix_ppt.savefig(buf_mix_ppt, format="png", dpi=180)
        plt.close(fig_mix_ppt)
        buf_mix_ppt.seek(0)
        s_mix.shapes.add_picture(buf_mix_ppt, Inches(0.45), Inches(1.35), width=Inches(5.65))

    _seg_tbl_rows = [
        [
            str(r["Segment"]),
            _fmt_n(r["Real_2026_hl"]),
            _fmt_n(r["Prev_2027_Contrainte_hl"]),
            f"{r['Part_27_%']:.2f}%",
            f"{(r['Part_27_%'] - r['Part_26_%']):+.2f}%",
        ]
        for _, r in df_ppt_seg.head(8).iterrows()
    ]
    _style_table(
        s_mix, 6.25, 1.35, 6.6, 2.85,
        ["Segment", "Réal 2026", "Prév 2027", "Part 2027", "Δ Part"],
        _seg_tbl_rows,
        [1.45, 1.30, 1.30, 1.25, 1.30],
        font_size=9.0,
        right_align_cols={1, 2, 3, 4},
    )

    if not df_ppt_seg.empty:
        _top_s = df_ppt_seg.iloc[0]
        _top2_pct = float(df_ppt_seg.head(2)["Part_27_%"].sum())
        _add_callout_box(
            s_mix, 6.25, 4.45, 6.6, 2.35,
            "Lecture Mix Segments 2027",
            [
                f"Segment leader : {_top_s['Segment']} ({_top_s['Part_27_%']:.2f}% soit {_fmt_n(_top_s['Prev_2027_Contrainte_hl'])} hl).",
                f"Les 2 premiers segments concentrent {_top2_pct:.1f}% du volume total 2027.",
                f"Volume global projeté : {_fmt_n(_tot_mix_27)} hl sur {len(df_ppt_seg)} segments actifs.",
            ],
            C_TEAL,
        )

    # --------------------------------------------------------------------------
    # SLIDE 13 : MIX MARQUES — POIDS INTRA-SEGMENT & VOLUME GLOBAL
    # --------------------------------------------------------------------------
    s_mix_b = prs.slides.add_slide(blank_layout)
    _add_header(s_mix_b, "MIX Marques — Poids Global & Intra-Segment (2027)", "Classement des marques par volume 2027, poids dans leur segment et part globale", 13)

    _top_b_plot = df_ppt_brand.head(12).sort_values("Part_Glob_%", ascending=True)
    if not _top_b_plot.empty:
        fig_mb_ppt, ax_mb_ppt = plt.subplots(figsize=(5.7, 5.1), dpi=180)
        fig_mb_ppt.patch.set_facecolor("#FFFFFF")
        ax_mb_ppt.set_facecolor("#FFFFFF")
        _cols_mb = ["#00B050" if i == len(_top_b_plot) - 1 else "#262626" for i in range(len(_top_b_plot))]
        bars_mb = ax_mb_ppt.barh(_top_b_plot["Marque"], _top_b_plot["Part_Glob_%"], color=_cols_mb, height=0.62)
        for _b_mb, _p_mb, _v_mb in zip(bars_mb, _top_b_plot["Part_Glob_%"], _top_b_plot["Prev_2027_Contrainte_hl"]):
            ax_mb_ppt.text(
                _b_mb.get_width() + 0.5,
                _b_mb.get_y() + _b_mb.get_height() / 2.0,
                f"{_p_mb:.2f}% ({_fmt_n(_v_mb)} hl)",
                va="center",
                fontsize=7.8,
                fontweight="bold",
                color="#262626",
            )
        ax_mb_ppt.set_xlim(0, max(float(_top_b_plot["Part_Glob_%"].max()) * 1.45, 10.0))
        ax_mb_ppt.set_title("Top 12 Marques — Part du Volume Global 2027 (%)", fontsize=10, fontweight="bold", color="#262626", pad=8)
        ax_mb_ppt.spines["top"].set_visible(False)
        ax_mb_ppt.spines["right"].set_visible(False)
        ax_mb_ppt.grid(axis="x", linestyle="--", alpha=0.3)
        fig_mb_ppt.tight_layout()
        buf_mb_ppt = io.BytesIO()
        fig_mb_ppt.savefig(buf_mb_ppt, format="png", dpi=180)
        plt.close(fig_mb_ppt)
        buf_mb_ppt.seek(0)
        s_mix_b.shapes.add_picture(buf_mb_ppt, Inches(0.45), Inches(1.30), width=Inches(5.65))

    _brand_tbl_rows = [
        [
            str(r["Marque"]),
            str(r["Segment"]),
            _fmt_n(r["Prev_2027_Contrainte_hl"]),
            f"{r['Poids_Seg_%']:.1f}%",
            f"{r['Part_Glob_%']:.2f}%",
        ]
        for _, r in df_ppt_brand.head(14).iterrows()
    ]
    _style_table(
        s_mix_b, 6.25, 1.30, 6.6, 5.50,
        ["Marque", "Segment", "Prév 2027 (hl)", "Poids Seg.", "Part Glob."],
        _brand_tbl_rows,
        [1.55, 1.15, 1.45, 1.20, 1.25],
        font_size=8.5,
        right_align_cols={2, 3, 4},
    )

    # --------------------------------------------------------------------------
    # SLIDE 14 : BESOIN PLANIFIÉ (HEIJUNKA) — KPIs & TRAJECTOIRE TOUS SEGMENTS
    # --------------------------------------------------------------------------
    s_hj = prs.slides.add_slide(blank_layout)
    _add_header(s_hj, "Besoin Planifié (Heijunka) — KPIs & Trajectoire Globale", "Synthèse tous segments : Demande, Stock, Besoin Net, Production Variable & Couverture", 14)

    _hj_syn = heijunka_data.get("synthese") if isinstance(heijunka_data, dict) else None
    _hj_det = heijunka_data.get("detail") if isinstance(heijunka_data, dict) else None
    if _hj_syn is not None and not _hj_syn.empty:
        _tot_dem_hj = float(_hj_syn["Demande_Totale_hl"].sum())
        _tot_stk_hj = float(_hj_syn["Stock_Total_Dispo_hl"].sum())
        _tot_bes_hj = float(_hj_syn["Besoin_Net_Total_hl"].sum())
        _tot_prod_hj = float(_hj_syn["Prod_Totale_Planifiee_hl"].sum())
        _nb_crit_hj = int(_hj_syn["Nb_Semaines_Critiques"].sum())
        _nb_dluo_hj = int(_hj_syn["Nb_Semaines_Risque_DLUO"].sum())

        _couv_init_j = (_tot_stk_hj / (_tot_dem_hj / 365.0)) if _tot_dem_hj > 0 else 0.0
        _nb_sku_tot_hj = len(_hj_syn)
        _nb_sku_crit_hj = int((_hj_syn["Nb_Semaines_Critiques"] > 0).sum())
        _pct_sku_crit = (_nb_sku_crit_hj / _nb_sku_tot_hj * 100.0) if _nb_sku_tot_hj > 0 else 0.0

        # Ligne des 6 KPIs exacts (avec unité dans le titre pour éviter tout retour à la ligne)
        _add_kpi_card(s_hj, 0.45, 1.22, 1.98, 1.05, "Demande 2027 (hl)", f"{_fmt_n(_tot_dem_hj)}", "Tous segments", C_DARK2)
        _add_kpi_card(s_hj, 2.53, 1.22, 1.98, 1.05, "Stock Init. (hl)", f"{_fmt_n(_tot_stk_hj)}", f"Couv. {_couv_init_j:.1f} j", C_TEAL)
        _add_kpi_card(s_hj, 4.61, 1.22, 1.98, 1.05, "Besoin Net (hl)", f"{_fmt_n(_tot_bes_hj)}", "À produire 2027", C_POS)
        _add_kpi_card(s_hj, 6.69, 1.22, 1.98, 1.05, "Prod. Planifiée (hl)", f"{_fmt_n(_tot_prod_hj)}", f"Fenêtre {heijunka_data.get('fenetre', 4)} sem.", C_TEAL)
        _add_kpi_card(s_hj, 8.77, 1.22, 1.98, 1.05, "Semaines Critiques", f"{_nb_crit_hj}", "Couverture faible" if _nb_crit_hj > 0 else "OK", C_NEG if _nb_crit_hj > 0 else C_POS)
        _add_kpi_card(s_hj, 10.85, 1.22, 2.03, 1.05, "Alertes DLUO", f"{_nb_dluo_hj}", "Risque DLUO" if _nb_dluo_hj > 0 else "OK", C_WARN if _nb_dluo_hj > 0 else C_POS)

        if _hj_det is not None and not _hj_det.empty:
            _sem_ord_p = _hj_det["Semaine"].drop_duplicates().tolist()
            _hj_agg = _hj_det.groupby("Semaine", sort=False, as_index=False)[["Demande_Prev_hl", "Prod_Heijunka_hl", "Stock_Fin_hl", "Plafond_DLUO_hl"]].sum()
            _hj_agg["Semaine"] = pd.Categorical(_hj_agg["Semaine"], categories=_sem_ord_p, ordered=True)
            _hj_agg = _hj_agg.sort_values("Semaine")

            _prod_mean_w = float(_hj_agg["Prod_Heijunka_hl"].mean()) if not _hj_agg.empty else 0.0
            _prod_peak_w = float(_hj_agg["Prod_Heijunka_hl"].max()) if not _hj_agg.empty else 0.0
            _ratio_pic = (_prod_peak_w / _prod_mean_w) if _prod_mean_w > 0 else 1.0

            fig_hj_ppt, ax_hj_ppt = plt.subplots(figsize=(8.6, 4.35), dpi=180)
            fig_hj_ppt.patch.set_facecolor("#FFFFFF")
            ax_hj_ppt.set_facecolor("#FFFFFF")
            _x_hj = np.arange(len(_hj_agg))
            ax_hj_ppt.bar(_x_hj, _hj_agg["Demande_Prev_hl"], color="#38BDF8", alpha=0.65, label="Prévision Vente (hl)")
            ax_hj_ppt.plot(_x_hj, _hj_agg["Prod_Heijunka_hl"], color="#00B050", linewidth=2.3, label="Production Variable Heijunka (hl)")
            ax_hj_ppt.plot(_x_hj, _hj_agg["Stock_Fin_hl"], color="#F59E0B", linestyle=":", linewidth=2.0, label="Stock Projeté Fin Semaine (hl)")

            ax_hj_ppt2 = ax_hj_ppt.twinx()
            ax_hj_ppt2.plot(_x_hj, _hj_agg["Plafond_DLUO_hl"], color="#8B5CF6", linestyle="--", linewidth=1.6, label="Plafond DLUO (axe droit)")
            ax_hj_ppt2.set_ylabel("Plafond DLUO (hl)", fontsize=8.5, color="#8B5CF6")
            ax_hj_ppt2.tick_params(axis="y", labelcolor="#8B5CF6", labelsize=8)
            ax_hj_ppt2.spines["top"].set_visible(False)

            _step_tk = max(1, len(_x_hj) // 12)
            ax_hj_ppt.set_xticks(_x_hj[::_step_tk])
            ax_hj_ppt.set_xticklabels(_hj_agg["Semaine"].astype(str).iloc[::_step_tk], rotation=35, fontsize=7.5)
            ax_hj_ppt.set_ylabel("Demande / Prod / Stock (hl)", fontsize=8.5, color="#262626")
            ax_hj_ppt.set_title("Planning Variable Heijunka — Tous les Segments (hl)", fontsize=10.5, fontweight="bold", color="#262626")
            ax_hj_ppt.spines["top"].set_visible(False)
            ax_hj_ppt.grid(axis="y", linestyle="--", alpha=0.3)

            h1, l1 = ax_hj_ppt.get_legend_handles_labels()
            h2, l2 = ax_hj_ppt2.get_legend_handles_labels()
            ax_hj_ppt.legend(h1 + h2, l1 + l2, fontsize=7.5, loc="upper left", ncol=2)

            fig_hj_ppt.tight_layout()
            buf_hj_ppt = io.BytesIO()
            fig_hj_ppt.savefig(buf_hj_ppt, format="png", dpi=180)
            plt.close(fig_hj_ppt)
            buf_hj_ppt.seek(0)
            s_hj.shapes.add_picture(buf_hj_ppt, Inches(0.45), Inches(2.42), width=Inches(8.55))

            _add_callout_box(
                s_hj, 9.15, 2.42, 3.73, 4.45,
                "KPIs S&OP Complémentaires",
                [
                    f"Couverture initiale : {_couv_init_j:.1f} jours de vente globale.",
                    f"SKU en alerte critique : {_nb_sku_crit_hj} / {_nb_sku_tot_hj} ({_pct_sku_crit:.1f}%).",
                    f"Charge hebdo moyenne : {_fmt_n(_prod_mean_w)} hl/sem.",
                    f"Pic hebdo de production : {_fmt_n(_prod_peak_w)} hl (ratio pic/moy : ×{_ratio_pic:.2f}).",
                    f"Taux d'indépendance stock init. : {(_tot_stk_hj / _tot_dem_hj * 100.0 if _tot_dem_hj > 0 else 0.0):.1f}% de la demande 2027.",
                ],
                C_TEAL,
            )

        # ----------------------------------------------------------------------
        # SLIDE 15 : PARETO CRITICITÉ PAR SKU (EN % ET EN VOLUME)
        # ----------------------------------------------------------------------
        s_par = prs.slides.add_slide(blank_layout)
        _add_header(s_par, "Besoin Planifié — Pareto Criticité par SKU (% & Volume)", "Identification des SKU concentrant 80 % du volume exposé en semaines critiques", 15)

        if _hj_det is not None and not _hj_det.empty:
            _df_crit_only = _hj_det[_hj_det["Statut_Couverture"].astype(str).str.contains("CRITIQUE", na=False)].copy()
            if not _df_crit_only.empty:
                _par_sku = (
                    _df_crit_only.groupby(["Article", "DLUO_Mois"], as_index=False)
                    .agg(
                        Nb_Sem_Crit=("Semaine", "count"),
                        Vol_Crit_hl=("Demande_Prev_hl", "sum"),
                    )
                    .sort_values("Vol_Crit_hl", ascending=False)
                    .reset_index(drop=True)
                )
            else:
                _par_sku = (
                    _hj_syn[["Article", "DLUO_Mois", "Nb_Semaines_Critiques", "Besoin_Net_Total_hl"]]
                    .rename(columns={"Nb_Semaines_Critiques": "Nb_Sem_Crit", "Besoin_Net_Total_hl": "Vol_Crit_hl"})
                    .sort_values("Vol_Crit_hl", ascending=False)
                    .reset_index(drop=True)
                )

            _tot_vol_crit = float(_par_sku["Vol_Crit_hl"].sum())
            _par_sku["Part_%"] = np.where(_tot_vol_crit > 0, _par_sku["Vol_Crit_hl"] / _tot_vol_crit * 100.0, 0.0)
            _par_sku["Cumul_%"] = _par_sku["Part_%"].cumsum()

            _par_top12 = _par_sku.head(12).copy()
            fig_par, ax_par1 = plt.subplots(figsize=(6.15, 4.95), dpi=180)
            fig_par.patch.set_facecolor("#FFFFFF")
            ax_par1.set_facecolor("#FFFFFF")
            _x_p = np.arange(len(_par_top12))
            _short_names = [str(a)[:18] for a in _par_top12["Article"]]
            ax_par1.bar(_x_p, _par_top12["Vol_Crit_hl"], color="#CE2424", alpha=0.85, label="Volume critique exposé (hl)")
            ax_par1.set_xticks(_x_p)
            ax_par1.set_xticklabels(_short_names, rotation=40, ha="right", fontsize=7.5)
            ax_par1.set_ylabel("Volume critique (hl)", fontsize=8.5, color="#CE2424")
            ax_par1.tick_params(axis="y", labelcolor="#CE2424", labelsize=8)
            ax_par1.spines["top"].set_visible(False)

            ax_par2 = ax_par1.twinx()
            ax_par2.plot(_x_p, _par_top12["Cumul_%"], color="#262626", marker="o", markersize=4, linewidth=2.0, label="Cumul Pareto (%)")
            ax_par2.axhline(80.0, color="#00B050", linestyle="--", linewidth=1.3, label="Seuil 80%")
            ax_par2.set_ylim(0, 108)
            ax_par2.set_ylabel("Part cumulée (%)", fontsize=8.5, color="#262626")
            ax_par2.tick_params(axis="y", labelsize=8)
            ax_par2.spines["top"].set_visible(False)

            ax_par1.set_title("Pareto Criticité par SKU (Top 12 — Volume & % Cumulé)", fontsize=10, fontweight="bold", color="#262626")
            h_p1, l_p1 = ax_par1.get_legend_handles_labels()
            h_p2, l_p2 = ax_par2.get_legend_handles_labels()
            ax_par1.legend(h_p1 + h_p2, l_p1 + l_p2, fontsize=7.5, loc="center right")

            fig_par.tight_layout()
            buf_par = io.BytesIO()
            fig_par.savefig(buf_par, format="png", dpi=180)
            plt.close(fig_par)
            buf_par.seek(0)
            s_par.shapes.add_picture(buf_par, Inches(0.45), Inches(1.32), width=Inches(6.05))

            _par_rows = [
                [
                    str(r["Article"])[:27],
                    f"{int(r['DLUO_Mois'])}m",
                    str(int(r["Nb_Sem_Crit"])),
                    _fmt_n(r["Vol_Crit_hl"]),
                    f"{r['Part_%']:.1f}%",
                    f"{r['Cumul_%']:.1f}%",
                ]
                for _, r in _par_sku.head(14).iterrows()
            ]
            _style_table(
                s_par, 6.65, 1.32, 6.20, 5.50,
                ["SKU Critique", "DLUO", "Sem.", "Vol. Crit. (hl)", "Part %", "Cumul %"],
                _par_rows,
                [2.30, 0.58, 0.57, 1.15, 0.80, 0.80],
                font_size=8.0,
                right_align_cols={1, 2, 3, 4, 5},
            )
    else:
        _add_callout_box(
            s_hj, 0.5, 2.2, 12.33, 2.4,
            "Aucune donnée hebdomadaire Heijunka disponible",
            [
                "Vérifiez que les prévisions hebdomadaires 2027 sont bien calculées sur le périmètre filtré.",
            ],
            C_WARN,
        )
        s_par = prs.slides.add_slide(blank_layout)
        _add_header(s_par, "Besoin Planifié — Pareto Criticité par SKU (% & Volume)", "Aucune donnée critique disponible sur la sélection", 15)

    # --------------------------------------------------------------------------
    # SLIDE 16 : DÉCISIONS & PLAN D'ACTION S&OP
    # --------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    _add_header(s9, "Décisions Attendues & Plan d'Action S&OP 2027", "Feuille de route opérationnelle issue des analyses Ruptures, Momentum, Agences & Contraintes", 16)

    _add_callout_box(
        s9, 0.5, 1.4, 6.0, 2.6,
        "1. Éradication des Ruptures Critiques",
        [
            f"Récupérer les {_fmt_n(tot_rup_26)} hl perdus en 2026 ({tx_rup_global:.2f}% de la demande).",
            "Rehausser les stocks de sécurité sur les SKU à forte occurrence de rupture.",
            "Aligner les lancements de production avant les pics saisonniers.",
        ],
        C_NEG,
    )
    _add_callout_box(
        s9, 6.8, 1.4, 6.03, 2.6,
        "2. Capitaliser sur les TOP Momentum",
        [
            f"Tendance globale récente : {mom_glob_pct:+.2f}% ({nb_accel} couples en accélération).",
            "Allouer les capacités additionnelles en priorité aux Top 10 SKU porteurs.",
            "Valider la couverture logistique sur les agences locomotives.",
        ],
        C_POS,
    )
    _add_callout_box(
        s9, 0.5, 4.3, 6.0, 2.6,
        "3. Traitement des FLOP Momentum",
        [
            f"Investiquer les {nb_decel} couples en repli (≥ 3% de baisse désaisonnalisée).",
            "Isoler les baisses causées par les ruptures de fin d'année vs baisse commerciale.",
            "Déployer des plans d'activation ciblés ou ajuster les prévisions à la baisse.",
        ],
        C_WARN,
    )
    _add_callout_box(
        s9, 6.8, 4.3, 6.03, 2.6,
        "4. Arbitrages Capacité & Gouvernance",
        [
            f"Valider l'impact net des contraintes ({_fmt_n(tot_imp_c, 1, signed=True)} hl) en séance S&OP.",
            "Arbitrer les réallocations inter-agences selon le poids stratégique 2027.",
            "Suivre mensuellement le Réalisé vs Prévision 2027 et ajuster le SARR.",
        ],
        C_TEAL,
    )

    out_buf = io.BytesIO()
    prs.save(out_buf)
    out_buf.seek(0)
    return out_buf.getvalue()




# ==============================================================================
# 2B. MODULE BESOIN PLANIFIÉ (HEIJUNKA) — PARSEURS DYNAMIQUES & LISSAGE
# ==============================================================================

def extraire_hl_par_col(article_name: str) -> float:
    """Déduit le facteur de conversion (1 col -> X hectolitres) depuis le libellé de l'article."""
    s = str(article_name).lower().replace(",", ".")
    m_cl = re.search(r"(\d+(?:\.\d+)?)\s*cl\b", s)
    if m_cl:
        return float(m_cl.group(1)) / 10000.0
    m_l = re.search(r"(\d+(?:\.\d+)?)\s*l\b", s)
    if m_l:
        return float(m_l.group(1)) / 100.0
    return 0.0


def _open_excel_safe(uploaded_file):
    try:
        return pd.ExcelFile(uploaded_file)
    except ImportError as exc:
        st.error(
            f"Impossible de lire le fichier `{getattr(uploaded_file, 'name', 'Excel')}` : "
            "ajoutez `xlrd>=2.0.1` dans votre fichier `requirements.txt` (ou enregistrez le fichier au format `.xlsx`). "
            f"Détail : {exc}"
        )
        return None


def parse_stock_en_main_file(uploaded_file) -> pd.DataFrame:
    """Parse dynamiquement le fichier de stock en main (feuille 'Export' ou 1ère feuille)."""
    xl = _open_excel_safe(uploaded_file)
    if xl is None:
        return pd.DataFrame(columns=["sku_code", "Article_Stock", "Stock_En_Main_cols", "Stock_En_Main_hl"])
    sheet = "Export" if "Export" in xl.sheet_names else xl.sheet_names[0]
    raw = xl.parse(sheet, header=None)

    header_row_idx = None
    total_col_idx = None
    for r in range(min(15, len(raw))):
        row_vals = [str(v).strip().lower() if pd.notna(v) else "" for v in raw.iloc[r]]
        if "article" in row_vals:
            header_row_idx = r
        for c_idx, val in enumerate(row_vals):
            if val == "total":
                total_col_idx = c_idx

    if header_row_idx is None:
        header_row_idx = 1
    if total_col_idx is None:
        total_col_idx = raw.shape[1] - 1

    art_col_idx = 0
    for c_idx, val in enumerate(raw.iloc[header_row_idx]):
        if pd.notna(val) and str(val).strip().lower() == "article":
            art_col_idx = c_idx
            break

    records = []
    for r in range(header_row_idx + 1, len(raw)):
        art_val = raw.iat[r, art_col_idx]
        if pd.isna(art_val):
            continue
        art_str = str(art_val).strip()
        low = art_str.lower()
        if not art_str or low == "total" or low.startswith("filtres"):
            continue

        qty_cols = pd.to_numeric(raw.iat[r, total_col_idx], errors="coerce")
        qty_cols = float(qty_cols) if pd.notna(qty_cols) else 0.0

        sku_code = art_str.split("-", 1)[0].strip() if "-" in art_str else art_str
        hl_factor = extraire_hl_par_col(art_str)
        qty_hl = qty_cols * hl_factor if hl_factor > 0 else 0.0

        records.append({
            "sku_code": sku_code,
            "Article_Stock": art_str,
            "Stock_En_Main_cols": round(qty_cols, 2),
            "Stock_En_Main_hl": round(qty_hl, 2),
        })

    if not records:
        return pd.DataFrame(columns=["sku_code", "Article_Stock", "Stock_En_Main_cols", "Stock_En_Main_hl"])

    df_res_m = pd.DataFrame(records)
    return df_res_m.groupby("sku_code", as_index=False).agg({
        "Article_Stock": "first",
        "Stock_En_Main_cols": "sum",
        "Stock_En_Main_hl": "sum",
    })


def parse_en_cours_route_file(uploaded_file) -> pd.DataFrame:
    """Parse dynamiquement le fichier des en-cours de route (.xls/.xlsx), sans sous-totaux."""
    xl = _open_excel_safe(uploaded_file)
    if xl is None:
        return pd.DataFrame(columns=["sku_code", "Article_En_Cours", "Stock_En_Cours_cols", "Stock_En_Cours_Route_hl"])
    sheet = "En-cours de route" if "En-cours de route" in xl.sheet_names else xl.sheet_names[0]
    raw = xl.parse(sheet, header=None)

    total_row_idx = None
    total_col_idx = None
    for r in range(min(20, len(raw))):
        for c in range(raw.shape[1]):
            val = raw.iat[r, c]
            if pd.notna(val) and str(val).strip().upper() == "TOTAL":
                total_row_idx = r
                total_col_idx = c
                break
        if total_col_idx is not None:
            break

    if total_row_idx is None:
        total_row_idx = 6
    if total_col_idx is None:
        total_col_idx = raw.shape[1] - 1

    sku_col_idx = 2
    art_col_idx = 3
    for r in range(total_row_idx + 1, min(total_row_idx + 15, len(raw))):
        for c in range(min(6, raw.shape[1] - 1)):
            v_code = raw.iat[r, c]
            v_lib = raw.iat[r, c + 1]
            if pd.notna(v_code) and pd.notna(v_lib):
                s_code = str(v_code).strip()
                s_lib = str(v_lib).strip()
                if re.match(r"^[0-9]{2,4}[A-Z0-9]*$", s_code) and len(s_lib) > 4:
                    sku_col_idx = c
                    art_col_idx = c + 1
                    break
        else:
            continue
        break

    records = []
    for r in range(total_row_idx + 1, len(raw)):
        v_code = raw.iat[r, sku_col_idx]
        v_lib = raw.iat[r, art_col_idx]
        if pd.isna(v_code) or not str(v_code).strip():
            continue
        sku_code = str(v_code).strip()
        art_str = str(v_lib).strip() if pd.notna(v_lib) else ""

        qty_cols = pd.to_numeric(raw.iat[r, total_col_idx], errors="coerce")
        qty_cols = float(qty_cols) if pd.notna(qty_cols) else 0.0

        hl_factor = extraire_hl_par_col(art_str)
        qty_hl = qty_cols * hl_factor if hl_factor > 0 else 0.0

        records.append({
            "sku_code": sku_code,
            "Article_En_Cours": art_str,
            "Stock_En_Cours_cols": round(qty_cols, 2),
            "Stock_En_Cours_Route_hl": round(qty_hl, 2),
        })

    if not records:
        return pd.DataFrame(columns=["sku_code", "Article_En_Cours", "Stock_En_Cours_cols", "Stock_En_Cours_Route_hl"])

    df_res_r = pd.DataFrame(records)
    return df_res_r.groupby("sku_code", as_index=False).agg({
        "Article_En_Cours": "first",
        "Stock_En_Cours_cols": "sum",
        "Stock_En_Cours_Route_hl": "sum",
    })


def inferer_dluo_mois(article_name: str) -> int:
    """
    Déduit la DLUO (durée de vie en mois) selon le conditionnement :
    - Verre (VER) : 12 mois
    - Canettes (CAN) : 12 mois
    - PET 35 cl : 4 mois
    - PET 50 cl : 5 mois
    - PET 150 cl (et autres PET) : 6 mois
    - Fûts (FUT) : 6 mois
    """
    s = str(article_name).upper()
    if re.search(r"\bCAN\b", s):
        return 12
    if re.search(r"\bVER\b", s):
        return 12
    if re.search(r"\bPET\b", s):
        if re.search(r"\b35\s*CL\b", s):
            return 4
        if re.search(r"\b50\s*CL\b", s):
            return 5
        if re.search(r"\b150\s*CL\b", s):
            return 6
        return 6
    if re.search(r"\bFUT\b", s):
        return 6
    return 12


def _calculer_couverture_jours(stock_fin: float, prevs: list[float], idx: int, avg_weekly: float) -> float:
    """Calcule la couverture réelle en jours à partir des prévisions futures."""
    if stock_fin <= 0:
        return 0.0
    rem = float(stock_fin)
    jours = 0.0
    n_sem = len(prevs)
    for k in range(idx + 1, n_sem):
        d = prevs[k]
        if d <= 0:
            jours += 7.0
            continue
        if rem >= d:
            jours += 7.0
            rem -= d
        else:
            jours += 7.0 * (rem / d)
            rem = 0.0
            break
    if rem > 0 and avg_weekly > 0:
        jours += 7.0 * (rem / avg_weekly)
    return round(min(jours, 999.0), 1)


def calculer_heijunka_depuis_sop(
    df_in: pd.DataFrame,
    week_labels: list[str],
    stocks_df: pd.DataFrame,
    col_prefix: str = "W_Net_",
    fenetre_lissage_sem: int = 4,
    ratio_dluo_max: float = 0.75,
    seuil_critique_jours: float = 7.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Calcule un planning de production variable lissé (Heijunka par fenêtre glissante)
    sous contrainte de DLUO par produit, et identifie les semaines critiques de couverture.
    """
    w_cols = [f"{col_prefix}{w}" for w in week_labels if f"{col_prefix}{w}" in df_in.columns]
    if not w_cols:
        return pd.DataFrame(), pd.DataFrame()

    agg_df = df_in.groupby(["sku_code", "Article"], as_index=False)[w_cols].sum()

    stocks_clean = stocks_df.copy()
    stocks_clean["sku_code"] = stocks_clean["sku_code"].astype(str).str.strip()
    agg_df["sku_code"] = agg_df["sku_code"].astype(str).str.strip()

    for col_num in ("Stock_En_Main_hl", "Stock_En_Cours_Route_hl", "Stock_Securite_Jours", "DLUO_Mois"):
        if col_num not in stocks_clean.columns:
            stocks_clean[col_num] = np.nan

    merged = agg_df.merge(
        stocks_clean[["sku_code", "Stock_En_Main_hl", "Stock_En_Cours_Route_hl", "Stock_Securite_Jours", "DLUO_Mois"]],
        on="sku_code",
        how="left",
    )
    for col_num in ("Stock_En_Main_hl", "Stock_En_Cours_Route_hl", "Stock_Securite_Jours"):
        merged[col_num] = pd.to_numeric(merged[col_num], errors="coerce").fillna(0.0)
    merged["DLUO_Mois"] = pd.to_numeric(merged["DLUO_Mois"], errors="coerce")

    n_sem = len(w_cols)
    active_weeks = [c.replace(col_prefix, "") for c in w_cols]
    fenetre = max(1, int(fenetre_lissage_sem))

    lignes_detail = []
    lignes_synthese = []

    for _, row in merged.iterrows():
        sku = row["sku_code"]
        article = row["Article"]
        stk_main = float(row["Stock_En_Main_hl"])
        stk_route = float(row["Stock_En_Cours_Route_hl"])
        stk_init_total = stk_main + stk_route
        ss_jours = float(row["Stock_Securite_Jours"])
        dluo_mois = int(row["DLUO_Mois"]) if pd.notna(row["DLUO_Mois"]) and row["DLUO_Mois"] > 0 else inferer_dluo_mois(article)

        prevs = [max(0.0, float(row[c])) for c in w_cols]
        total_prev = sum(prevs)

        if total_prev <= 0 and stk_init_total <= 0:
            continue

        avg_weekly = total_prev / n_sem if n_sem > 0 else 0.0
        ss_cibles = [round(p * (ss_jours / 7.0), 2) for p in prevs]
        ss_final = ss_cibles[-1] if ss_cibles else 0.0

        # Plafond DLUO : couverture maximale autorisée en semaines et en jours
        horizon_dluo_sem = max(1, int(round(dluo_mois * 4.33 * ratio_dluo_max)))
        dluo_max_jours = round(dluo_mois * 30.4 * ratio_dluo_max, 1)

        stock_max_dluo = []
        for t in range(n_sem):
            if t + 1 < n_sem:
                fut = prevs[t + 1 : min(n_sem, t + 1 + horizon_dluo_sem)]
                manque = max(0, horizon_dluo_sem - len(fut))
                plafond = sum(fut) + manque * avg_weekly
            else:
                plafond = horizon_dluo_sem * (prevs[t] if prevs[t] > 0 else avg_weekly)
            stock_max_dluo.append(round(plafond, 2))

        # Lissage Heijunka variable par fenêtre glissante + respect DLUO
        prod_var = [0.0] * n_sem
        stock_courant = stk_init_total
        for t in range(n_sem):
            h_eff = min(fenetre, horizon_dluo_sem, n_sem - t)
            fin_fen = t + h_eff - 1
            dem_fen = sum(prevs[t : fin_fen + 1])
            besoin_fen = max(0.0, dem_fen + ss_cibles[fin_fen] - stock_courant)
            cadence_req = besoin_fen / h_eff

            # Éviter toute rupture ou passage sous le SS à l'intérieur de la fenêtre
            cumul_p = 0.0
            for k in range(t, fin_fen + 1):
                cumul_p += prevs[k]
                besoin_k = cumul_p + ss_cibles[k] - stock_courant
                if besoin_k > 0:
                    cadence_k = besoin_k / (k - t + 1)
                    if cadence_k > cadence_req:
                        cadence_req = cadence_k

            # Plafonnement strict par la DLUO (ne pas produire ce qui dépasserait la durée de vie)
            prod_max_dluo_t = max(0.0, stock_max_dluo[t] + prevs[t] - stock_courant)
            prod_t = round(min(max(0.0, cadence_req), prod_max_dluo_t), 2)

            prod_var[t] = prod_t
            stock_courant = round(stock_courant + prod_t - prevs[t], 2)

        stk_deb = stk_init_total
        nb_crit = 0
        nb_dluo = 0
        couvs = []

        for idx, sem in enumerate(active_weeks):
            p_sem = prevs[idx]
            prod_sem = prod_var[idx]
            stk_fin = round(stk_deb + prod_sem - p_sem, 2)
            couv_j = _calculer_couverture_jours(stk_fin, prevs, idx, avg_weekly)
            couvs.append(couv_j)

            if stk_fin <= 0 and p_sem > 0:
                statut = "🔴 CRITIQUE (Rupture)"
                nb_crit += 1
            elif couv_j < seuil_critique_jours and total_prev > 0:
                statut = f"🟠 CRITIQUE (< {int(seuil_critique_jours)} j)"
                nb_crit += 1
            elif couv_j > dluo_max_jours and stk_fin > 0:
                statut = "🟣 RISQUE DLUO"
                nb_dluo += 1
            else:
                statut = "🟢 OK"

            lignes_detail.append({
                "sku_code": sku,
                "Article": article,
                "DLUO_Mois": dluo_mois,
                "Semaine": sem,
                "Stock_Debut_Total_hl": round(stk_deb, 2),
                "Demande_Prev_hl": round(p_sem, 2),
                "Prod_Heijunka_hl": prod_sem,
                "Stock_Fin_hl": stk_fin,
                "Stock_Secu_hl": ss_cibles[idx],
                "Plafond_DLUO_hl": stock_max_dluo[idx],
                "Couverture_Jours": couv_j,
                "Statut_Couverture": statut,
            })
            stk_deb = stk_fin

        besoin_net_total = max(0.0, total_prev + ss_final - stk_init_total)
        lignes_synthese.append({
            "sku_code": sku,
            "Article": article,
            "DLUO_Mois": dluo_mois,
            "Stock_En_Main_hl": round(stk_main, 2),
            "Stock_En_Cours_Route_hl": round(stk_route, 2),
            "Stock_Total_Dispo_hl": round(stk_init_total, 2),
            "Demande_Totale_hl": round(total_prev, 2),
            "Besoin_Net_Total_hl": round(besoin_net_total, 2),
            "Prod_Totale_Planifiee_hl": round(sum(prod_var), 2),
            "Prod_Min_Sem_hl": round(min(prod_var), 2) if prod_var else 0.0,
            "Prod_Max_Sem_hl": round(max(prod_var), 2) if prod_var else 0.0,
            "Couverture_Min_Jours": round(min(couvs), 1) if couvs else 0.0,
            "Nb_Semaines_Critiques": nb_crit,
            "Nb_Semaines_Risque_DLUO": nb_dluo,
        })

    return pd.DataFrame(lignes_detail), pd.DataFrame(lignes_synthese)


# ==============================================================================
# 3. INTERFACE STREAMLIT
# ==============================================================================

SEGMENT_BG_FILES = {
    "Alcomix": "Alcomix.png",
    "BG": "BG.png",
    "BIERES": "BIERRE.png",
    "EAUX": "EAUX.png",
    "Energy": "ENERGY.png",
}

BRAND_BG_FILES = {
    "Beaufort": "Logo Beaufort.png",
    "Booster": "Logo Booster.png",
    "Caprice": "Logo caprice.png",
    "Cristal": "Logo Cristal.png",
    "Cristalline": "Logo cristalline.png",
    "Eau vive": "Logo eau vive.png",
    "FOSA": "Logo FOSA.png",
    "FRESH": "Logo Fresh.png",
    "Gold": "Logo Gold.png",
    "Queen": "Logo Queens.png",
    "THB": "Logo THB.png",
    "Tonic": "Logo Tonic.png",
    "World Cola": "Logo World Cola.png",
    "XXL": "Logo XXL.png",
}

@st.cache_data(show_spinner=False)
def _load_rounded_logo_b64(path_str: str, mtime: float) -> tuple[str, float]:
    bg_path = Path(path_str)
    raw = bg_path.read_bytes()
    try:
        from PIL import Image, ImageChops, ImageDraw
        with Image.open(io.BytesIO(raw)) as im:
            im = im.convert("RGBA")
            w, h = im.size
            if w > 0 and h > 0:
                bbox = im.getbbox()
                if bbox:
                    im = im.crop(bbox)
                    w, h = im.size
                aspect = w / max(1, h)
                radius = max(12, int(min(w, h) * 0.16))
                scale = 4
                mask_full = Image.new("L", (w * scale, h * scale), 0)
                draw = ImageDraw.Draw(mask_full)
                draw.rounded_rectangle(
                    [0, 0, w * scale - 1, h * scale - 1],
                    radius=radius * scale,
                    fill=255,
                )
                mask = mask_full.resize((w, h), Image.Resampling.LANCZOS)
                alpha = ImageChops.darker(im.getchannel("A"), mask)
                im.putalpha(alpha)
                buf = io.BytesIO()
                im.save(buf, format="PNG")
                return base64.b64encode(buf.getvalue()).decode("ascii"), aspect
    except Exception:
        pass
    return base64.b64encode(raw).decode("ascii"), 1.0


def _render_dynamic_bg(selected_segments: list | None = None, selected_brands: list | None = None):
    bg_filename = "STAR.png"
    if selected_brands:
        if len(selected_brands) == 1:
            bg_filename = BRAND_BG_FILES.get(str(selected_brands[0]), "STAR.png")
        else:
            bg_filename = "STAR.png"
    elif selected_segments and len(selected_segments) == 1:
        bg_filename = SEGMENT_BG_FILES.get(str(selected_segments[0]), "STAR.png")
    bg_path = Path(__file__).resolve().parent / bg_filename
    if not bg_path.exists():
        bg_path = Path(__file__).resolve().parent / "STAR.png"
    if bg_path.exists():
        bg_b64, bg_aspect = _load_rounded_logo_b64(str(bg_path), bg_path.stat().st_mtime)
        is_wide_banner = bg_aspect >= 2.2
        box_top = "5%" if is_wide_banner else "10%"
        box_height = "90%" if is_wide_banner else "80%"
        box_width = "58%" if is_wide_banner else "50%"
        box_right = "1.5rem" if is_wide_banner else "2.0rem"
        st.markdown(
            f"""
            <style>
                @keyframes heroImgDynamic {{
                    0%, 100% {{
                        transform: translate3d(0, 0px, 0) scale(1);
                        opacity: 0.90;
                    }}
                    50% {{
                        transform: translate3d(-10px, 0px, 0) scale(1.04);
                        opacity: 1.0;
                    }}
                }}
                .sop-hero {{
                    position: relative;
                    overflow: hidden;
                }}
                .sop-hero > * {{
                    position: relative;
                    z-index: 1;
                }}
                .sop-hero::after {{
                    content: "";
                    position: absolute;
                    top: {box_top};
                    right: {box_right};
                    width: {box_width};
                    height: {box_height};
                    transform-origin: right center;
                    background-image: url("data:image/png;base64,{bg_b64}");
                    background-repeat: no-repeat;
                    background-position: right center;
                    background-size: contain;
                    border-radius: 18px;
                    overflow: hidden;
                    pointer-events: none;
                    z-index: 0;
                    filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.45));
                    animation: heroImgDynamic 7s ease-in-out infinite;
                    will-change: transform, opacity;
                }}
            </style>
            """,
            unsafe_allow_html=True,
        )

_render_dynamic_bg(st.session_state.get("filter_segment_top", []), st.session_state.get("filter_marque_top", []))

st.markdown(
    """
    <style>
    @keyframes sopAlertBlink {
        0%, 100% {
            opacity: 1;
            box-shadow: 0 0 0 0 rgba(251, 191, 36, 0.65), 0 6px 18px rgba(220, 38, 38, 0.55);
        }
        50% {
            opacity: 0.68;
            box-shadow: 0 0 18px 4px rgba(251, 191, 36, 0.85), 0 6px 22px rgba(239, 68, 68, 0.8);
        }
    }
    .st-key-btn_sop_alert,
    .st-key-btn_sop_alert > div,
    .st-key-btn_sop_alert [data-testid="stButton"] {
        display: flex !important;
        justify-content: flex-end !important;
        width: 100% !important;
    }
    .st-key-btn_sop_alert button {
        width: auto !important;
        min-width: unset !important;
        margin-left: auto !important;
        background: linear-gradient(135deg, #EF4444 0%, #C81E1E 100%) !important;
        color: #FFFFFF !important;
        border: 2px solid #FBBF24 !important;
        border-radius: 12px !important;
        padding: 0.38rem 0.85rem !important;
        font-weight: 800 !important;
        font-size: 0.86rem !important;
        letter-spacing: 0.04em !important;
        animation: sopAlertBlink 1.2s ease-in-out infinite !important;
        transition: transform 0.16s ease !important;
    }
    .st-key-btn_sop_alert button p {
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }
    .st-key-btn_sop_alert button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 28px rgba(220, 38, 38, 0.58) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
_, _col_alert_top = st.columns([5.0, 1.4])
_alert_btn_slot = _col_alert_top.empty()

st.markdown(
    """
    <div class="sop-hero">
        <div class="sop-eyebrow">● Outil S&OP by Perf_Co ●</div>
        <h1 class="sop-hero-title">PREVISION DES VENTES</h1>
        <p class="sop-hero-sub">
            Méthodologie SARR (Seasonally Adjusted Run Rate)
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("1. Sources de données")
    up_hist = st.file_uploader("1. Historique mensuel (2023–2025)", type=["xlsx"])
    up_2026 = st.file_uploader("2. Réalisé & Prévision 2026 (PV vs real 2026 ou hebdo)", type=["xlsx"])
    up_rup = st.file_uploader("3. Ruptures hebdo 2026 (Jan–Oct)", type=["xlsx"])
    up_dec_pv = st.file_uploader("4. Réalisé Décembre 2026 (PV sem)", type=["xlsx"])
    up_dp_nov_dec = st.file_uploader("5. Vrai Demand Plan Nov & Déc 2026 (hebdo)", type=["xlsx"])
    up_real_mois = st.file_uploader("6. Réalisé mensuel 2026 (optionnel : Réal mois 2026)", type=["xlsx"])

    real_nov_dec_choice = st.radio(
        "Source des réalisés Nov & Déc 2026",
        options=[
            "1 - Fichier 4 (Réalisé contraint PV sem Nov/Déc)",
            "2 - Fichier 5 (Demand Plan réel Nov & Déc 2026)",
        ],
        index=0,
        help="1 : utilise le fichier 4 (+ Nov du fichier 2) comme réalisé et l'écart avec le fichier 5 comme ruptures. "
             "2 : utilise directement le fichier 5 (Demand Plan) comme réalisé Nov & Déc 2026.",
    )
    use_dp_as_real = real_nov_dec_choice.startswith("2")

    st.header("2. Paramètres SARR")
    cutoff_week = st.slider("Semaine d'arrêté 2026 (S49 = fin nov.)", 40, 52, 49)
    excl_2025 = st.checkbox("Exclure 2025 des coefficients saisonniers historiques", value=True)
    coeff_mode = st.radio(
        "Coefficients utilisés pour le moteur SARR",
        options=[
            "2026 (Réalisé Jan–Oct + Demand Plan Nov–Déc)",
            "Historique (2023–2024 / 2023–2025)",
        ],
        index=0,
    )
    apply_mkt_growth = st.checkbox(
        "Appliquer la hausse marché 2027 (évolutions SKU × Agence)",
        value=True,
    )
    min_mkt_growth_pct = st.number_input(
        "Hausse minimale marché 2027 (%)",
        min_value=0.1,
        max_value=20.0,
        value=4.5,
        step=0.5,
    )
    only_active = st.checkbox("Filtrer uniquement les SKU actifs (3 derniers mois)", value=True)
    filter_active_2027_list = st.checkbox(
        "Filtrer sur le portefeuille actif 2027 (69 SKU)",
        value=True,
        help="Conserve uniquement la liste des 69 SKU encore actifs validés pour 2027.",
    )
    calibrate_q1_2027 = st.checkbox(
        "Calibrer T1 2027 (Jan 333 790 / Fév 274 080 / Mar 370 641 hl)",
        value=True,
        help="Aligne proportionnellement la répartition de Janvier, Février et Mars 2027 sur les volumes cibles validés.",
    )
    q1_target_base = "Demande Brute (Non Contrainte)"
    if calibrate_q1_2027:
        q1_target_base = st.radio(
            "Base de calibration T1 2027",
            ["Demande Brute (Non Contrainte)", "Ventes Nettes (Contraintes)"],
            index=0,
            key="radio_q1_target_base",
        )

    with st.expander("Ajustements Actions S&OP 2027", expanded=True):
        apply_sop_actions = st.checkbox(
            "Appliquer les actions S&OP du tableau dans la prévision 2027",
            value=True,
        )
        sop_rehausse_critique = st.number_input(
            "Rehausse CRITIQUE OFFRE (%)", min_value=0.0, max_value=30.0, value=6.0, step=1.0
        )
        sop_rehausse_sous_prev = st.number_input(
            "Rehausse SOUS-PRÉVISION (%)", min_value=0.0, max_value=30.0, value=10.0, step=1.0
        )
        sop_rabot_sur_prev = st.number_input(
            "Rabot SUR-PRÉVISION (%)", min_value=-30.0, max_value=0.0, value=-5.0, step=1.0
        )
        sop_purge_inactive = st.checkbox("Purger les couples INACTIF à 0 hl", value=True)

    st.header("3. Calendrier 2027 (Lun → Sam)")
    with st.expander("✏️ Modifier les jours fériés 2027 (AAAA-MM-JJ)", expanded=False):
        holidays_raw = st.text_area(
            "Jours fériés 2027 (AAAA-MM-JJ)",
            value="\n".join(get_default_holidays_2027()),
            height=140,
            help="Jours travaillés = Lundi à Samedi hors jours fériés listés ici.",
        )
    holidays_2027_iso = parse_holidays_text(holidays_raw)
    render_holidays_comparison_card(holidays_2027_iso)

if not (up_hist and up_2026 and up_rup and up_dec_pv):
    st.info(
        "Chargez les fichiers Excel dans la barre latérale pour lancer le moteur SARR "
        "(1. Historique 2023–2025, 2. Réalisé Jan–Nov 2026, 3. Ruptures Jan–Oct 2026, "
        "4. Réalisé Décembre 2026, et 5. Vrai Demand Plan Nov & Déc 2026)."
    )
    st.stop()

use_2026_sarr = coeff_mode.startswith("2026")
hist_label = "2023–2024" if excl_2025 else "2023–2025"

try:
    (
        df_res,
        d35,
        d36,
        dh,
        d_dec,
        d_dp,
        has_dp,
        nat_coeff_hist,
        sku_coeff_hist_map,
        nat_coeff_2026,
        sku_coeff_2026_map,
        market_growth_info,
        week_labels_2027,
        week_meta_2027,
    ) = load_and_prepare_data(
        up_hist.getvalue(),
        up_2026.getvalue(),
        up_rup.getvalue(),
        up_dec_pv.getvalue(),
        up_dp_nov_dec.getvalue() if up_dp_nov_dec is not None else None,
        bytes_real_mois=up_real_mois.getvalue() if up_real_mois is not None else None,
        holidays_2027_iso=holidays_2027_iso,
        use_dp_as_real_nov_dec=use_dp_as_real,
        cutoff_week=cutoff_week,
        exclude_2025_seasonality=excl_2025,
        use_2026_coeffs_for_sarr=use_2026_sarr,
        apply_market_growth=apply_mkt_growth,
        min_market_growth_pct=float(min_mkt_growth_pct),
        apply_sop_actions=apply_sop_actions,
        sop_rehausse_critique_pct=float(sop_rehausse_critique),
        sop_rehausse_sous_prev_pct=float(sop_rehausse_sous_prev),
        sop_rabot_sur_prev_pct=float(sop_rabot_sur_prev),
        sop_purge_inactive=sop_purge_inactive,
    )
except Exception as exc:
    st.error(f"Erreur lors du chargement des fichiers Excel : {exc}")
    st.stop()
df_res_base = df_res.copy()

if "new_sku_overrides_map" not in st.session_state:
    st.session_state["new_sku_overrides_map"] = dict(DEFAULT_NEW_SKU_VOLUMES_2027)
if "custom_new_products_2027" not in st.session_state:
    st.session_state["custom_new_products_2027"] = []
if "new_sku_apply_enabled" not in st.session_state:
    st.session_state["new_sku_apply_enabled"] = True
if "new_sku_target_mode" not in st.session_state:
    st.session_state["new_sku_target_mode"] = "Baseline 2027 Non Contrainte (Demande brute)"

if st.session_state["new_sku_apply_enabled"]:
    df_res = apply_new_sku_volume_overrides(
        df_res,
        st.session_state["new_sku_overrides_map"],
        st.session_state["new_sku_target_mode"],
        week_labels_2027,
        only_active_scope=only_active,
    )
    df_res = add_custom_new_products_2027(
        df_res,
        st.session_state["custom_new_products_2027"],
        nat_coeff_2026,
        week_labels_2027,
        week_meta_2027,
    )

if "sku_agency_overrides_2027" not in st.session_state:
    st.session_state["sku_agency_overrides_2027"] = {}
if "sku_agency_date_rules_2027" not in st.session_state:
    st.session_state["sku_agency_date_rules_2027"] = []

df_res_before_activation = df_res.copy()

df_res = apply_sku_agency_presence_2027(
    df_res,
    week_labels_2027,
    week_meta=week_meta_2027,
    date_rules=st.session_state["sku_agency_date_rules_2027"],
)

if calibrate_q1_2027:
    df_res = calibrate_q1_2027_targets(
        df_res,
        Q1_2027_TARGETS,
        q1_target_base,
        holidays_2027_iso,
        only_active_scope=only_active,
        filter_active_2027=filter_active_2027_list,
        custom_products=st.session_state["custom_new_products_2027"],
        W_mat_override=week_meta_2027.attrs.get("W_mat"),
        week_labels_override=week_labels_2027,
    )

# Cible spécifique Janvier 2027 : FOSA 50 cl CAN fixé à 515 hl (après calibration Q1)
_fosa_mask = df_res["Article"].astype(str).apply(norm_article_name) == "fosa 50 cl can"
if _fosa_mask.any() and "Prev_2027_Jan" in df_res.columns:
    _fosa_target_jan = 515.0
    _fosa_jan_cur = float(df_res.loc[_fosa_mask, "Prev_2027_Jan"].sum())
    if _fosa_jan_cur > 0:
        _fosa_ratio = _fosa_target_jan / _fosa_jan_cur
        for _pf in ("Prev_2027_", "Rup_2027_", "Net_2027_"):
            _cm = f"{_pf}Jan"
            if _cm in df_res.columns:
                df_res.loc[_fosa_mask, _cm] = df_res.loc[_fosa_mask, _cm].to_numpy(dtype=float) * _fosa_ratio
    else:
        _fosa_ag_base = df_res.loc[_fosa_mask, "Baseline_2027_NC_hl"].to_numpy(dtype=float)
        _fosa_ag_sum = float(_fosa_ag_base.sum())
        _fosa_ag_sh = (_fosa_ag_base / _fosa_ag_sum) if _fosa_ag_sum > 0 else np.full(int(_fosa_mask.sum()), 1.0 / max(int(_fosa_mask.sum()), 1))
        _fosa_new_jan = _fosa_ag_sh * _fosa_target_jan
        _fosa_tx_r = np.where(
            _fosa_ag_base > 0,
            np.clip(df_res.loc[_fosa_mask, "Rupture_2027_hl"].to_numpy(dtype=float) / _fosa_ag_base, 0.0, 0.95),
            0.0,
        )
        df_res.loc[_fosa_mask, "Prev_2027_Jan"] = _fosa_new_jan
        if "Rup_2027_Jan" in df_res.columns:
            df_res.loc[_fosa_mask, "Rup_2027_Jan"] = _fosa_new_jan * _fosa_tx_r
        if "Net_2027_Jan" in df_res.columns:
            df_res.loc[_fosa_mask, "Net_2027_Jan"] = _fosa_new_jan * (1.0 - _fosa_tx_r)
    _fosa_prev_c = [f"Prev_2027_{m}" for m in MOIS_LBL if f"Prev_2027_{m}" in df_res.columns]
    _fosa_rup_c = [f"Rup_2027_{m}" for m in MOIS_LBL if f"Rup_2027_{m}" in df_res.columns]
    _fosa_net_c = [f"Net_2027_{m}" for m in MOIS_LBL if f"Net_2027_{m}" in df_res.columns]
    if _fosa_prev_c:
        df_res.loc[_fosa_mask, "Baseline_2027_NC_hl"] = df_res.loc[_fosa_mask, _fosa_prev_c].sum(axis=1)
        df_res.loc[_fosa_mask, "SARR_NC_hl_m"] = df_res.loc[_fosa_mask, "Baseline_2027_NC_hl"] / 12.0
    if _fosa_rup_c:
        df_res.loc[_fosa_mask, "Rupture_2027_hl"] = df_res.loc[_fosa_mask, _fosa_rup_c].sum(axis=1)
    if _fosa_net_c:
        df_res.loc[_fosa_mask, "Prev_2027_Contrainte_hl"] = df_res.loc[_fosa_mask, _fosa_net_c].sum(axis=1)
    df_res.loc[_fosa_mask, "Ajustement_2027_hl"] = (
        df_res.loc[_fosa_mask, "Baseline_2027_NC_hl"] - df_res.loc[_fosa_mask, "PV_Annualise_2026_hl"]
    )
    df_res.loc[_fosa_mask, "Ajustement_2027_%"] = np.where(
        df_res.loc[_fosa_mask, "PV_Annualise_2026_hl"] > 0,
        (df_res.loc[_fosa_mask, "Baseline_2027_NC_hl"] / df_res.loc[_fosa_mask, "PV_Annualise_2026_hl"] - 1.0) * 100.0,
        np.nan,
    )
    _W_mat_f = week_meta_2027.attrs.get("W_mat")
    if _W_mat_f is not None and len(_fosa_prev_c) == 12 and len(_fosa_net_c) == 12:
        _f_nc_w = df_res.loc[_fosa_mask, _fosa_prev_c].to_numpy(dtype=float) @ _W_mat_f
        _f_net_w = df_res.loc[_fosa_mask, _fosa_net_c].to_numpy(dtype=float) @ _W_mat_f
        for _j, _wl in enumerate(week_labels_2027):
            if f"W_NC_{_wl}" in df_res.columns:
                df_res.loc[_fosa_mask, f"W_NC_{_wl}"] = _f_nc_w[:, _j]
            if f"W_Net_{_wl}" in df_res.columns:
                df_res.loc[_fosa_mask, f"W_Net_{_wl}"] = _f_net_w[:, _j]

df_res_before_constraints = df_res.copy()

if "other_constraints_2027" not in st.session_state:
    st.session_state["other_constraints_2027"] = []
if "simulated_constraints_2027" not in st.session_state:
    st.session_state["simulated_constraints_2027"] = None
if "other_constraints_general_comment" not in st.session_state:
    st.session_state["other_constraints_general_comment"] = ""

if st.session_state["other_constraints_2027"]:
    df_res = apply_other_constraints_2027(
        df_res,
        st.session_state["other_constraints_2027"],
        week_labels_2027,
    )

df_view = df_res[df_res["Actif_3M"]].copy() if only_active else df_res.copy()
if filter_active_2027_list:
    custom_norms = {norm_article_name(x.get("Article", "")) for x in st.session_state["custom_new_products_2027"]}
    df_view = df_view[
        df_view["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM | custom_norms)
    ].copy()
_mask_pres_view = [
    is_sku_agency_active_any_day_2027(a, g)
    for a, g in zip(df_view["Article"], df_view["ag_code"])
]
df_view = df_view[_mask_pres_view].copy()

# Classification Segment & Marque
_seg_brand_view = df_view["Article"].apply(classify_segment_brand)
df_view["Segment"] = _seg_brand_view.apply(lambda x: x[0])
df_view["Marque"] = _seg_brand_view.apply(lambda x: x[1])

df_view["Region_SOP"] = df_view["ag_code"].apply(get_agency_region_sop)

# Filtres transversaux (en cascade Région -> Agence, Segment -> Marque -> SKU)
col_f0, col_f1, col_f2, col_f3 = st.columns(4)
with col_f0:
    _reg_avail = [r for r in REGION_ORDER_SOP if r in set(df_view["Region_SOP"].unique())]
    _reg_extra = sorted(set(df_view["Region_SOP"].unique()) - set(_reg_avail))
    sel_reg = st.multiselect("Filtrer par Région", _reg_avail + _reg_extra, key="filter_region_top")
if sel_reg:
    df_view = df_view[df_view["Region_SOP"].isin(sel_reg)]

with col_f1:
    sel_ag = st.multiselect("Filtrer par Agence", sorted(df_view["nom agence"].unique()))
if sel_ag:
    df_view = df_view[df_view["nom agence"].isin(sel_ag)]

with col_f2:
    sel_seg = st.multiselect("Filtrer par Segment", sorted(df_view["Segment"].unique()), key="filter_segment_top")
if sel_seg:
    df_view = df_view[df_view["Segment"].isin(sel_seg)]

with col_f3:
    sel_marque = st.multiselect("Filtrer par Marque", sorted(df_view["Marque"].unique()), key="filter_marque_top")
if sel_marque:
    df_view = df_view[df_view["Marque"].isin(sel_marque)]
_render_dynamic_bg(sel_seg, sel_marque)

col_f4, col_f5, col_f6 = st.columns(3)
with col_f4:
    sel_sku = st.multiselect("Filtrer par SKU", sorted(df_view["Article"].unique()))
if sel_sku:
    df_view = df_view[df_view["Article"].isin(sel_sku)]

with col_f5:
    sel_fmt = st.multiselect("Filtrer par Format", sorted(df_view["Format"].unique()))
if sel_fmt:
    df_view = df_view[df_view["Format"].isin(sel_fmt)]

with col_f6:
    sel_act = st.multiselect("Filtrer par Décision S&OP", sorted(df_view["Action_SOP"].unique()))
if sel_act:
    df_view = df_view[df_view["Action_SOP"].isin(sel_act)]

# --- Alertes S&OP (respectant les filtres actifs df_view) ---
_df_al_mom_base = df_view[df_view["sku_code"].astype(str) != "132ANN"].copy()
_df_al_mom_base["Momentum_hl_m"] = _df_al_mom_base["SARR_Recent_3M_hl_m"] - _df_al_mom_base["SARR_Base_8M_hl_m"]
_df_al_mom_base = _df_al_mom_base[_df_al_mom_base["SARR_Base_8M_hl_m"] > 0].copy()

_df_al_rup = df_view[df_view["Tx_Rupture_%"] >= 5.0].sort_values(
    ["Tx_Rupture_%", "Rup_Total_2026_hl"], ascending=[False, False]
).copy()


def _filter_momentum_alerts(df_in: pd.DataFrame, min_vol: float, max_vol: float, min_pct: float, max_pct: float) -> pd.DataFrame:
    if df_in.empty:
        return df_in
    vol_active = (min_vol > 0) or (max_vol > 0)
    pct_active = (min_pct > 0) or (max_pct > 0)
    if not vol_active and not pct_active:
        return df_in
    abs_vol = df_in["Momentum_hl_m"].abs()
    abs_pct = df_in["Momentum_%"].abs()
    cond_vol = pd.Series(False, index=df_in.index)
    if vol_active:
        cond_vol = abs_vol >= float(min_vol)
        if max_vol > 0:
            cond_vol = cond_vol & (abs_vol <= float(max_vol))
    cond_pct = pd.Series(False, index=df_in.index)
    if pct_active:
        cond_pct = abs_pct >= float(min_pct)
        if max_pct > 0:
            cond_pct = cond_pct & (abs_pct <= float(max_pct))
    # Fonction OU : les deux filtres fonctionnent de manière indépendante
    return df_in[cond_vol | cond_pct].copy()


_cur_min_vol = float(st.session_state.get("al_min_vol", 0.0))
_cur_max_vol = float(st.session_state.get("al_max_vol", 0.0))
_cur_min_pct = float(st.session_state.get("al_min_pct", 0.0))
_cur_max_pct = float(st.session_state.get("al_max_pct", 0.0))

_df_al_mom_filtered_top = _filter_momentum_alerts(
    _df_al_mom_base, _cur_min_vol, _cur_max_vol, _cur_min_pct, _cur_max_pct
)
_n_al_baisse_top = int((_df_al_mom_filtered_top["Momentum_%"] < 0).sum())
_n_al_hausse_top = int((_df_al_mom_filtered_top["Momentum_%"] > 0).sum())
_n_al_rup = len(_df_al_rup)
_df_al_dates_all = build_sku_agency_date_alerts_df()
_df_al_dates_active = _df_al_dates_all[_df_al_dates_all["_active_alert"]].copy() if not _df_al_dates_all.empty else _df_al_dates_all.copy()
_n_al_dates = len(_df_al_dates_active)
_n_al_tot = _n_al_baisse_top + _n_al_hausse_top + _n_al_rup + _n_al_dates


def _render_alerts_body():
    _f_parts = []
    for _lbl, _vals in [
        ("Région", sel_reg),
        ("Agence", sel_ag),
        ("Segment", sel_seg),
        ("Marque", sel_marque),
        ("SKU", sel_sku),
        ("Format", sel_fmt),
        ("Décision", sel_act),
    ]:
        if _vals:
            _f_parts.append(f"{_lbl} : {', '.join(_vals)}")
    st.caption(
        "Périmètre filtré : " + (" | ".join(_f_parts) if _f_parts else "Toutes agences & tous segments")
    )

    _fc1, _fc2, _fc3, _fc4 = st.columns(4)
    with _fc1:
        _min_vol = st.number_input("Seuil Min Volume |Δ| (hl)", min_value=0.0, step=10.0, value=float(st.session_state.get("al_min_vol", 0.0)), key="al_min_vol")
    with _fc2:
        _max_vol = st.number_input("Seuil Max Volume |Δ| (hl)", min_value=0.0, step=10.0, value=float(st.session_state.get("al_max_vol", 0.0)), key="al_max_vol", help="0 = sans plafond")
    with _fc3:
        _min_pct = st.number_input("Seuil Min |%| (%)", min_value=0.0, step=1.0, value=float(st.session_state.get("al_min_pct", 0.0)), key="al_min_pct")
    with _fc4:
        _max_pct = st.number_input("Seuil Max |%| (%)", min_value=0.0, step=1.0, value=float(st.session_state.get("al_max_pct", 0.0)), key="al_max_pct", help="0 = sans plafond")

    _df_al_mom_f = _filter_momentum_alerts(_df_al_mom_base, _min_vol, _max_vol, _min_pct, _max_pct)
    _df_al_baisse = _df_al_mom_f[_df_al_mom_f["Momentum_%"] < 0].sort_values("Momentum_hl_m", ascending=True)
    _df_al_hausse = _df_al_mom_f[_df_al_mom_f["Momentum_%"] > 0].sort_values("Momentum_hl_m", ascending=False)

    _n_baisse = len(_df_al_baisse)
    _n_hausse = len(_df_al_hausse)

    _ak1, _ak2, _ak3, _ak4 = st.columns(4)
    _ak1.metric("📉 Momentum en baisse (< 0 %)", f"{_n_baisse} couples")
    _ak2.metric("📈 Momentum en hausse (> 0 %)", f"{_n_hausse} couples")
    _ak3.metric("🚨 Ruptures élevées (≥ 5 %)", f"{_n_al_rup} couples")
    _ak4.metric("📅 Désact./Réact. SKU", f"{_n_al_dates} alerte(s)")

    _cols_al_mom = [
        "nom agence", "Article", "Format", "Segment",
        "SARR_Base_8M_hl_m", "SARR_Recent_3M_hl_m", "Momentum_hl_m", "Momentum_%",
        "Real_2026_hl", "Signal_Momentum",
    ]
    _cols_al_rup = [
        "nom agence", "Article", "Format", "Segment",
        "Tx_Rupture_%", "Rup_Total_2026_hl", "Real_2026_hl",
        "Baseline_2027_NC_hl", "Action_SOP",
    ]

    _t_al1, _t_al2, _t_al3, _t_al4 = st.tabs([
        f"📉 Momentum en baisse ({_n_baisse})",
        f"📈 Momentum en hausse ({_n_hausse})",
        f"🚨 Ruptures élevées ≥ 5 % ({_n_al_rup})",
        f"📅 Désact./Réact. SKU ({_n_al_dates})",
    ])
    with _t_al1:
        if _df_al_baisse.empty:
            st.success("Aucun couple SKU × Agence en baisse sur ces seuils.")
        else:
            render_sop_table(_df_al_baisse[_cols_al_mom], max_rows=300)
            _buf_alm = io.BytesIO()
            with pd.ExcelWriter(_buf_alm, engine="openpyxl") as _w_alm:
                _df_al_baisse[_cols_al_mom].to_excel(_w_alm, sheet_name="Alertes_Momentum_Baisse", index=False)
            st.download_button(
                "📥 Télécharger Alertes Momentum Baisse (.xlsx)",
                data=_buf_alm.getvalue(),
                file_name="Alertes_Momentum_Baisse.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_alert_mom_baisse_xlsx",
            )
    with _t_al2:
        if _df_al_hausse.empty:
            st.info("Aucun couple SKU × Agence en hausse sur ces seuils.")
        else:
            render_sop_table(_df_al_hausse[_cols_al_mom], max_rows=300)
            _buf_alh = io.BytesIO()
            with pd.ExcelWriter(_buf_alh, engine="openpyxl") as _w_alh:
                _df_al_hausse[_cols_al_mom].to_excel(_w_alh, sheet_name="Alertes_Momentum_Hausse", index=False)
            st.download_button(
                "📥 Télécharger Alertes Momentum Hausse (.xlsx)",
                data=_buf_alh.getvalue(),
                file_name="Alertes_Momentum_Hausse.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_alert_mom_hausse_xlsx",
            )
    with _t_al3:
        if _df_al_rup.empty:
            st.success("Aucun couple SKU × Agence avec un taux de rupture ≥ 5 % sur le périmètre filtré.")
        else:
            render_sop_table(_df_al_rup[_cols_al_rup], max_rows=300)
            _buf_alr = io.BytesIO()
            with pd.ExcelWriter(_buf_alr, engine="openpyxl") as _w_alr:
                _df_al_rup[_cols_al_rup].to_excel(_w_alr, sheet_name="Alertes_Ruptures_Elevees", index=False)
            st.download_button(
                "📥 Télécharger Alertes Ruptures (.xlsx)",
                data=_buf_alr.getvalue(),
                file_name="Alertes_Ruptures_Elevees.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_alert_rup_xlsx",
            )
    with _t_al4:
        if _df_al_dates_all.empty:
            st.info("Aucune date de désactivation ou réactivation SKU × Agence planifiée.")
        else:
            _cols_al_d = ["SKU", "Agence", "Action", "Date début", "Date fin", "Jours restants", "Statut", "Commentaire"]
            render_sop_table(_df_al_dates_all[_cols_al_d], max_rows=200)


with _alert_btn_slot.container():
    if st.button(f"⚠️ ALERT ({_n_al_tot})", key="btn_sop_alert", use_container_width=False):
        if hasattr(st, "dialog"):
            @st.dialog("🚨 Alertes S&OP — Momentum (Baisse & Hausse) & Ruptures", width="large")
            def _show_sop_alerts_dialog():
                _render_alerts_body()

            _show_sop_alerts_dialog()
        else:
            st.session_state["show_sop_alerts_inline"] = not st.session_state.get("show_sop_alerts_inline", False)

if not hasattr(st, "dialog") and st.session_state.get("show_sop_alerts_inline"):
    with st.expander("🚨 Alertes S&OP — Momentum (Baisse & Hausse) & Ruptures", expanded=True):
        _render_alerts_body()

# KPI Globaux
k1, k2, k3, k4, k5 = st.columns(5)
tot_real_26 = df_view["Real_2026_hl"].sum()
tot_pv_26 = df_view["PV_Annualise_2026_hl"].sum()
tot_rup_26 = df_view["Rup_Total_2026_hl"].sum()
tot_dem_nc_26 = df_view["Demande_NC_hl"].sum()
tot_base27 = df_view["Baseline_2027_NC_hl"].sum()
tot_ajust = df_view["Ajustement_2027_hl"].sum()

k1.metric(
    "Réalisé 2026 (hl)" if has_dp else "Réalisé YTD (hl)",
    f"{tot_real_26:,.0f}".replace(",", " "),
    f"{(tot_real_26 / tot_pv_26 - 1) * 100:+.2f}% vs Demand Plan" if (has_dp and tot_pv_26 > 0) else None,
)
k2.metric(
    "Ruptures 2026 (hl)" if has_dp else "Ruptures (hl)",
    f"{tot_rup_26:,.0f}".replace(",", " "),
    f"{tot_rup_26 / tot_dem_nc_26 * 100:.2f}% de la réalisation" if tot_dem_nc_26 > 0 else None,
)
k3.metric("SARR Non Contraint", f"{df_view['SARR_NC_hl_m'].sum():,.0f} hl/m".replace(",", " "))
k4.metric(
    "Baseline 2027 (hl)",
    f"{tot_base27:,.0f}".replace(",", " "),
    f"Hausse marché : {market_growth_info['applied_rate'] * 100:+.2f}%",
)
k5.metric("Ajustement 2027 net", f"{tot_ajust:+,.0f} hl".replace(",", " "))

# Bouton de génération du reporting PowerPoint S&OP
col_ppt_btn, col_ppt_dl, _ = st.columns([1.4, 1.6, 3.0])
with col_ppt_btn:
    if st.button("📽️ Générer le Reporting PPT (.pptx)", key="btn_gen_sop_pptx"):
        try:
            _active_f = {
                "Agence": sel_ag,
                "Segment": sel_seg,
                "Marque": sel_marque,
                "SKU": sel_sku,
                "Format": sel_fmt,
                "Décision": sel_act,
            }
            _hj_ppt_data = st.session_state.get("heijunka_ppt_payload")
            if _hj_ppt_data is None and not df_view.empty:
                _skus_hj_def = (
                    df_view[["sku_code", "Article"]]
                    .drop_duplicates()
                    .sort_values("Article")
                    .reset_index(drop=True)
                )
                _skus_hj_def["sku_code"] = _skus_hj_def["sku_code"].astype(str).str.strip()
                _skus_hj_def["DLUO_Mois"] = _skus_hj_def["Article"].apply(inferer_dluo_mois)
                _skus_hj_def["Stock_En_Main_hl"] = 0.0
                _skus_hj_def["Stock_En_Cours_Route_hl"] = 0.0
                _skus_hj_def["Stock_Securite_Jours"] = int(st.session_state.get("hj_ss_jours_defaut", 0))
                _det_def, _syn_def = calculer_heijunka_depuis_sop(
                    df_view,
                    _skus_hj_def,
                    fenetre_lissage=int(st.session_state.get("hj_fenetre_lissage", 4)),
                    seuil_critique_jours=int(st.session_state.get("hj_seuil_critique", 7)),
                    col_prefix="W_Net_",
                    ratio_dluo=float(st.session_state.get("hj_ratio_dluo", 75)) / 100.0,
                )
                _hj_ppt_data = {
                    "synthese": _syn_def,
                    "detail": _det_def,
                    "fenetre": int(st.session_state.get("hj_fenetre_lissage", 4)),
                }
            st.session_state["sop_pptx_bytes"] = build_sop_pptx_report(
                df_view=df_view,
                market_growth_info=market_growth_info,
                has_dp=has_dp,
                constraints_rows=st.session_state.get("other_constraints_2027", []),
                constraints_comment=st.session_state.get("other_constraints_general_comment", ""),
                active_filters=_active_f,
                heijunka_data=_hj_ppt_data,
            )
            st.session_state["sop_pptx_name"] = f"Reporting_SOP_2027_{datetime.date.today().strftime('%Y%m%d')}.pptx"
        except ImportError:
            st.error("Le package 'python-pptx' est requis pour générer le PowerPoint. Ajoutez 'python-pptx' dans requirements.txt.")
        except Exception as _e_ppt:
            st.error(f"Erreur lors de la génération du PPT : {_e_ppt}")
with col_ppt_dl:
    if st.session_state.get("sop_pptx_bytes"):
        st.download_button(
            "⬇️ Télécharger le Reporting PPT",
            data=st.session_state["sop_pptx_bytes"],
            file_name=st.session_state.get("sop_pptx_name", "Reporting_SOP_2027.pptx"),
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            key="dl_sop_pptx",
        )

# ==============================================================================
# 4. ONGLETS D'ANALYSE
# ==============================================================================
tab1, tab2, tab_momentum, tab6, tab_activation, tab_contraintes, tab3, tab_heijunka, tab5, tab_mix, tab_budget = st.tabs([
    "📋 Matrice d'ajustement SKU × Agence",
    "🔍 Zoom détaillé SKU par SKU",
    "📈 Momentum",
    "🆕 Nouveaux SKU 2027 (Saisie volumes)",
    "☑️ Activation SKU × Agence 2027",
    "⚠️ Contraintes 2027 (Hors ruptures)",
    "📅 Prévisions 2027 (Mois & Semaines × Agence × SKU)",
    "📦 Besoin plannifié (Heijunka)",
    "🗺️ Carte Madagascar (Agences)",
    "📊 MIX Segment/marque",
    "💰 Budget & Objectif commercial",
])

st.session_state.setdefault("sop_tabs_context", {}).update({
    "filtres_actifs": {
        "Region": sel_reg, "Agence": sel_ag, "Segment": sel_seg, "Marque": sel_marque,
        "SKU": sel_sku, "Format": sel_fmt, "Decision_SOP": sel_act,
    },
    "previsions_mensuelles_2027": {
        m: {
            "Non_Contrainte_hl": round(float(df_view[f"Prev_2027_{m}"].sum()), 1) if not df_view.empty else 0.0,
            "Nette_hl": round(float(df_view[f"Net_2027_{m}"].sum()), 1) if not df_view.empty else 0.0,
        }
        for m in MOIS_LBL
    },
    "calendrier_2027_vs_2026": get_calendar_holidays_comparison(2026, 2027)[
        ["Fete", "Date_2027", "Semaine_2027", "Date_2026", "Semaine_2026", "Glissement_Mois"]
    ].to_dict("records"),
    "contraintes_2027": st.session_state.get("other_constraints_2027", []),
    "nouveaux_sku_2027": {
        "overrides_hl": st.session_state.get("new_sku_overrides_map", {}),
        "produits_ajoutes": st.session_state.get("custom_new_products_2027", []),
    },
})

with tab1:
    st.subheader("Plan d'action par couple SKU × Agence")
    cols_show = [
        "nom agence", "Article", "Format", "Real_2026_hl", "PV_Annualise_2026_hl",
        "Ecart_PV_hl", "Ecart_PV_%", "Rup_Total_2026_hl", "Tx_Rupture_%",
        "SARR_NC_hl_m", "Baseline_2027_NC_hl", "Ajustement_2027_hl", "Ajustement_2027_%", "Action_SOP"
    ]
    render_sop_table(
        df_view[cols_show].sort_values("Ajustement_2027_hl", key=lambda s: s.abs(), ascending=False),
        max_rows=500,
    )

    col_q1, col_q2, col_q3, col_q4 = st.columns(4)
    min_vol_quad = col_q1.number_input("Volume min. affiché (hl)", min_value=0, max_value=5000, value=200, step=50)
    x_zoom_lim = col_q2.slider("Borne max. axe X (±%)", min_value=25, max_value=200, value=75, step=5)
    y_zoom_lim = col_q3.slider("Borne max. axe Y (Taux rupture %)", min_value=10, max_value=100, value=30, step=5)
    y_min_delim = col_q4.slider("Délimitation basse axe Y (%)", min_value=-50, max_value=0, value=-2, step=1)

    df_quad = df_view[
        (df_view["Real_2026_hl"] >= min_vol_quad) & df_view["Ecart_PV_%"].notna()
    ].copy()
    x_min_val = float(max(-x_zoom_lim, df_quad["Ecart_PV_%"].quantile(0.01) - 5)) if not df_quad.empty else -x_zoom_lim
    x_max_val = float(min(x_zoom_lim, df_quad["Ecart_PV_%"].quantile(0.99) + 5)) if not df_quad.empty else x_zoom_lim

    fig_quad = px.scatter(
        df_quad,
        x="Ecart_PV_%",
        y="Tx_Rupture_%",
        size="Real_2026_hl",
        size_max=34,
        color="Action_SOP",
        color_discrete_map=COLOR_MAP_SOP,
        opacity=0.88,
        hover_data={
            "nom agence": True,
            "Article": True,
            "Real_2026_hl": ":.0f",
            "Ecart_PV_%": ":+.1f",
            "Tx_Rupture_%": ":.1f",
            "Ajustement_2027_hl": ":+.0f",
        },
        title="Matrice de diagnostic : Écart Prévision (%) vs Taux de Rupture (%)",
        labels={"Ecart_PV_%": "Écart Réalisé vs Prévision (%)", "Tx_Rupture_%": "Taux de Rupture (%)"},
    )
    fig_quad.update_traces(marker=dict(line=dict(width=1.2, color="#051F20")))
    fig_quad.add_vline(x=0, line_dash="dash", line_color="rgba(168, 190, 180, 0.55)", line_width=1.5)
    fig_quad.add_hline(y=5.0, line_dash="dash", line_color="#FB7185", line_width=1.8)
    fig_quad.add_hline(
        y=float(y_min_delim),
        line_dash="dash",
        line_color="#EF4444",
        line_width=1.8,
        annotation_text=f"Seuil bas ({y_min_delim}%)",
        annotation_position="bottom right",
        annotation_font=dict(color="#FCA5A5", size=11),
    )
    fig_quad.add_hrect(y0=5.0, y1=y_zoom_lim, fillcolor="rgba(251, 113, 133, 0.08)", line_width=0)
    if y_min_delim < 0:
        fig_quad.add_hrect(y0=float(y_min_delim), y1=0.0, fillcolor="rgba(239, 68, 68, 0.06)", line_width=0)

    fig_quad.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(11, 43, 38, 0.55)",
        plot_bgcolor="rgba(5, 31, 32, 0.72)",
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#F4F7F5"),
        height=640,
        margin=dict(t=60, b=180, l=65, r=30),
        xaxis=dict(
            range=[x_min_val, x_max_val],
            zeroline=False,
            ticksuffix="%",
            showgrid=True,
            gridcolor="rgba(142, 182, 155, 0.14)",
        ),
        yaxis=dict(
            range=[float(y_min_delim) - 0.5, y_zoom_lim],
            zeroline=False,
            ticksuffix="%",
            showgrid=True,
            gridcolor="rgba(142, 182, 155, 0.14)",
        ),
        legend=dict(
            title=dict(text="Décision S&OP :", font=dict(color="#6EE7B7")),
            orientation="v",
            yanchor="top",
            y=-0.14,
            xanchor="left",
            x=0.0,
            tracegroupgap=4,
            bgcolor="rgba(5, 31, 32, 0.65)",
            bordercolor="rgba(142, 182, 155, 0.2)",
            borderwidth=1,
        ),
    )
    fig_quad = style_plotly_readable(fig_quad)
    st.plotly_chart(fig_quad, use_container_width=True)

with tab2:
    st.subheader("Diagnostic hebdomadaire et saisonnalité d'un SKU dans une Agence")
    if df_view.empty:
        st.warning("Aucun SKU disponible avec les filtres sélectionnés.")
    else:
        sku_options = ["Tout"] + sorted(df_view["Article"].unique())
        c1, c_reg2, c2 = st.columns(3)
        sku_sel = c1.selectbox("Sélectionner un SKU actif", sku_options)

        if sku_sel == "Tout":
            df_pair_scope = df_view.copy()
        else:
            df_pair_scope = df_view[df_view["Article"] == sku_sel].copy()

        _reg2_avail = [r for r in REGION_ORDER_SOP if r in set(df_pair_scope["Region_SOP"].unique())]
        _reg2_extra = sorted(set(df_pair_scope["Region_SOP"].unique()) - set(_reg2_avail))
        reg_sel_2 = c_reg2.selectbox("Sélectionner une Région", ["Tout"] + _reg2_avail + _reg2_extra, key="tab2_reg_filter")
        if reg_sel_2 != "Tout":
            df_pair_scope = df_pair_scope[df_pair_scope["Region_SOP"] == reg_sel_2]

        ag_options = ["Tout"] + sorted(df_pair_scope["nom agence"].unique())
        ag_sel = c2.selectbox("Sélectionner une Agence", ag_options)
        if ag_sel != "Tout":
            df_pair_scope = df_pair_scope[df_pair_scope["nom agence"] == ag_sel]

        ag_codes_sel = set(df_pair_scope["ag_code"].unique())
        sku_codes_sel = set(df_pair_scope["sku_code"].unique())

        d35_sub = d35[d35["ag_code"].isin(ag_codes_sel) & d35["sku_code"].isin(sku_codes_sel)].copy()
        d35_sub["Real_w"] = d35_sub["Vtes A hecto"]
        w_real_jan_nov = d35_sub.groupby("w_num")[["Real_w", "PV sem"]].sum().reset_index()

        w_real_dec = (
            d_dec[d_dec["ag_code"].isin(ag_codes_sel) & d_dec["sku_code"].isin(sku_codes_sel)]
            .groupby("w_num")[["PV sem"]]
            .sum()
            .reset_index()
        )
        w_real_dec["Real_w"] = w_real_dec["PV sem"]

        w_sales_all = (
            pd.concat([w_real_jan_nov, w_real_dec], ignore_index=True)
            .groupby("w_num", as_index=False)[["Real_w", "PV sem"]]
            .sum()
            .sort_values("w_num")
        )

        if has_dp and not d_dp.empty:
            dp_sub = (
                d_dp[d_dp["ag_code"].isin(ag_codes_sel) & d_dp["sku_code"].isin(sku_codes_sel)]
                .groupby("w_num")["DP_hl"]
                .sum()
                .reset_index()
            )
            w_sales_all = w_sales_all.merge(dp_sub, on="w_num", how="outer").fillna(0.0)
            w_sales_all["PV_plot"] = np.where(w_sales_all["w_num"] >= 45, w_sales_all["DP_hl"], w_sales_all["PV sem"])
            if use_dp_as_real:
                w_sales_all["Real_w"] = np.where(w_sales_all["w_num"] >= 45, w_sales_all["DP_hl"], w_sales_all["Real_w"])
        else:
            w_sales_all["PV_plot"] = w_sales_all["PV sem"]

        w_rup = (
            d36[d36["ag_code"].isin(ag_codes_sel) & d36["sku_code"].isin(sku_codes_sel)]
            .groupby("w_num")["Rup Hl"]
            .sum()
            .reset_index()
        )
        w_merged = w_sales_all.merge(w_rup, on="w_num", how="left").fillna({"Rup Hl": 0.0})
        if has_dp and not use_dp_as_real:
            w_merged["Rup_plot"] = np.where(
                w_merged["w_num"] >= 45,
                np.maximum(0.0, w_merged["PV_plot"] - w_merged["Real_w"]),
                w_merged["Rup Hl"],
            )
        elif has_dp and use_dp_as_real:
            w_merged["Rup_plot"] = np.where(w_merged["w_num"] >= 45, 0.0, w_merged["Rup Hl"])
        else:
            w_merged["Rup_plot"] = w_merged["Rup Hl"]

        real_scope_tot = float(w_merged["Real_w"].sum())
        pv_scope_tot = float(df_pair_scope["SARR_NC_hl_m"].sum() * 12.0)
        ecart_scope_hl = real_scope_tot - pv_scope_tot
        ecart_scope_pct = ((real_scope_tot / pv_scope_tot) - 1.0) * 100.0 if pv_scope_tot > 0 else np.nan

        z_k1, z_k2, z_k3 = st.columns(3)
        z_k1.metric("Réalisé 2026 (hl)", f"{real_scope_tot:,.1f}".replace(",", " "))
        z_k2.metric("Demand Plan / Prév 2026 (hl)", f"{pv_scope_tot:,.1f}".replace(",", " "))
        z_k3.metric(
            "Écart Réalisé vs Prévision",
            f"{ecart_scope_hl:+,.1f} hl".replace(",", " "),
            f"{ecart_scope_pct:+.2f}%" if pd.notna(ecart_scope_pct) else None,
        )

        w_merged["ecart_hl"] = w_merged["Real_w"] - w_merged["PV_plot"]
        w_merged["ecart_pct_str"] = np.where(
            w_merged["PV_plot"] > 0,
            ((w_merged["Real_w"] / w_merged["PV_plot"]) - 1.0) * 100.0,
            np.nan,
        )
        hover_real_custom = [
            f"{eh:+.1f} hl ({ep:+.1f}%)" if pd.notna(ep) else f"{eh:+.1f} hl (—)"
            for eh, ep in zip(w_merged["ecart_hl"], w_merged["ecart_pct_str"])
        ]

        lbl_sku_title = "Tous les SKU" if sku_sel == "Tout" else sku_sel
        lbl_ag_title = "Toutes les Agences" if ag_sel == "Tout" else ag_sel

        fig_w = go.Figure()
        fig_w.add_trace(
            go.Scatter(
                x=w_merged["w_num"],
                y=w_merged["Real_w"],
                mode="lines+markers",
                name="Réalisé 2026 (incl. Nov & Déc)",
                line=dict(color="#6EE7B7", width=2.8),
                marker=dict(size=6, color="#6EE7B7"),
                customdata=hover_real_custom,
                hovertemplate="<b>S%{x}</b><br>Réalisé : %{y:,.1f} hl<br>Écart vs Prév : %{customdata}<extra></extra>",
            )
        )
        fig_w.add_trace(
            go.Scatter(
                x=w_merged["w_num"],
                y=w_merged["PV_plot"],
                mode="lines+markers",
                name="Demand Plan / Prévision (hl)",
                line=dict(color="#BEF264", width=2.2, dash="dot"),
                marker=dict(size=5, color="#BEF264"),
                hovertemplate="<b>S%{x}</b><br>Demand Plan / Prév : %{y:,.1f} hl<extra></extra>",
            )
        )
        fig_w.add_trace(
            go.Bar(
                x=w_merged["w_num"],
                y=w_merged["Rup_plot"],
                name="Ruptures (hl)",
                marker_color="rgba(251, 113, 133, 0.55)",
                hovertemplate="<b>S%{x}</b><br>Ruptures : %{y:,.1f} hl<extra></extra>",
            )
        )

        w_pv_tot = float(w_merged["PV_plot"].sum())
        w_ecart_hl = real_scope_tot - w_pv_tot
        w_ecart_pct = ((real_scope_tot / w_pv_tot) - 1.0) * 100.0 if w_pv_tot > 0 else np.nan
        ecart_badge = (
            f"Écart Réalisé vs Prév : <b>{w_ecart_hl:+,.1f} hl</b> (<b>{w_ecart_pct:+.2f}%</b>)"
            if pd.notna(w_ecart_pct)
            else f"Écart Réalisé vs Prév : <b>{w_ecart_hl:+,.1f} hl</b>"
        ).replace(",", " ")

        fig_w.add_annotation(
            xref="paper",
            yref="paper",
            x=0.01,
            y=0.98,
            xanchor="left",
            yanchor="top",
            text=ecart_badge,
            showarrow=False,
            font=dict(color="#FFFFFF", size=12),
            bgcolor="rgba(11, 43, 38, 0.88)",
            bordercolor="#6EE7B7",
            borderwidth=1,
            borderpad=6,
        )

        fig_w.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(11, 43, 38, 0.55)",
            plot_bgcolor="rgba(5, 31, 32, 0.72)",
            font=dict(family="Plus Jakarta Sans, sans-serif", color="#F4F7F5"),
            height=470,
            margin=dict(t=75, b=50, l=60, r=25),
            title=f"Trajectoire hebdomadaire 2026 (Jan–Déc) — {lbl_sku_title} @ {lbl_ag_title}",
            xaxis=dict(title="Semaine", showgrid=True, gridcolor="rgba(142, 182, 155, 0.14)"),
            yaxis=dict(title="Volume (hl)", showgrid=True, gridcolor="rgba(142, 182, 155, 0.14)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        fig_w = style_plotly_readable(fig_w)
        st.plotly_chart(fig_w, use_container_width=True)

        if sku_sel == "Tout":
            sku_code_label = "National"
            coeffs_hist = nat_coeff_hist
            coeffs_2026 = nat_coeff_2026
        else:
            sku_code_label = sku_sel.split("-")[0].strip()
            coeffs_hist = sku_coeff_hist_map.get(sku_code_label, np.zeros(12))
            coeffs_2026 = sku_coeff_2026_map.get(sku_code_label, nat_coeff_2026)

        has_hist = bool(np.any(coeffs_hist > 0))
        max_coef = float(max(np.max(coeffs_hist) if has_hist else 0.0, np.max(coeffs_2026), 1.0))
        y_max = float(np.ceil((max_coef * 1.18) * 5.0) / 5.0)
        y_dtick = 0.2 if y_max <= 2.4 else 0.5

        fig_c = go.Figure()
        if has_hist:
            fig_c.add_trace(
                go.Bar(
                    x=MOIS_LBL,
                    y=coeffs_hist,
                    name=f"Coef {hist_label} (Historique)",
                    marker_color="#2DD4BF",
                    text=[f"{v:.2f}" for v in coeffs_hist],
                    textposition="outside",
                    textfont=dict(color="#F4F7F5"),
                    cliponaxis=False,
                )
            )
        fig_c.add_trace(
            go.Bar(
                x=MOIS_LBL,
                y=coeffs_2026,
                name="Coef 2026 (Réalisé Jan–Oct + Demand Plan Nov–Déc)",
                marker_color="#BEF264",
                text=[f"{v:.2f}" for v in coeffs_2026],
                textposition="outside",
                textfont=dict(color="#F4F7F5"),
                cliponaxis=False,
            )
        )
        fig_c.add_hline(y=1.0, line_dash="dash", line_color="rgba(168, 190, 180, 0.55)")
        title_c = (
            f"Coefficients saisonniers SARR ({sku_code_label}) — {hist_label} vs 2026"
            if has_hist
            else f"Coefficients saisonniers SARR ({sku_code_label}) — Coef 2026 uniquement (sans historique {hist_label})"
        )
        fig_c.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(11, 43, 38, 0.55)",
            plot_bgcolor="rgba(5, 31, 32, 0.72)",
            font=dict(family="Plus Jakarta Sans, sans-serif", color="#F4F7F5"),
            barmode="group",
            bargap=0.22,
            bargroupgap=0.08,
            height=480,
            margin=dict(t=95, b=50, l=60, r=30),
            title=title_c,
            xaxis_title="Mois",
            yaxis=dict(
                title="Coefficient (base 1,00)",
                range=[0, y_max],
                dtick=y_dtick,
                tickformat=".1f",
                showgrid=True,
                gridcolor="rgba(142, 182, 155, 0.14)",
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
        )
        fig_c = style_plotly_readable(fig_c)
        st.plotly_chart(fig_c, use_container_width=True)

        nb_dec_coef = int(
            st.number_input(
                "Nombre de décimales à afficher (tableau des coefficients)",
                min_value=0,
                max_value=6,
                value=3,
                step=1,
                key="nb_dec_coef_tbl",
            )
        )
        if has_hist:
            df_coef_comp = pd.DataFrame({
                "Mois": MOIS_LBL,
                f"Coef {hist_label}": np.round(coeffs_hist, nb_dec_coef),
                "Coef 2026": np.round(coeffs_2026, nb_dec_coef),
                "Écart (2026 - Hist)": np.round(coeffs_2026 - coeffs_hist, nb_dec_coef),
            })
        else:
            df_coef_comp = pd.DataFrame({
                "Mois": MOIS_LBL,
                f"Coef {hist_label}": np.zeros(12),
                "Coef 2026": np.round(coeffs_2026, nb_dec_coef),
            })
        render_sop_table(
            df_coef_comp.set_index("Mois").T.reset_index().rename(columns={"index": "Indicateur"}),
            float_decimals=nb_dec_coef,
        )

with tab3:
    st.subheader("Prévisions complètes 2027 — Mois & Semaines (Lun → Sam hors fériés)")

    col_27_fr, col_27_f1, col_27_f2, col_27_opt, col_27_view = st.columns([1.4, 1.8, 1.8, 1.8, 1.6])
    with col_27_fr:
        _reg27_avail = [r for r in REGION_ORDER_SOP if r in set(df_view["Region_SOP"].unique())]
        _reg27_extra = sorted(set(df_view["Region_SOP"].unique()) - set(_reg27_avail))
        sel_reg_27 = st.multiselect(
            "Filtrer par Région (2027)",
            _reg27_avail + _reg27_extra,
            key="tab27_reg_filter",
        )
    _df_27_ag_opts = df_view[df_view["Region_SOP"].isin(sel_reg_27)] if sel_reg_27 else df_view
    with col_27_f1:
        sel_ag_27 = st.multiselect(
            "Filtrer par Agence (2027)",
            sorted(_df_27_ag_opts["nom agence"].unique()),
            key="tab27_ag_filter",
        )
    with col_27_f2:
        sel_sku_27 = st.multiselect(
            "Filtrer par SKU (2027)",
            sorted(df_view["Article"].unique()),
            key="tab27_sku_filter",
        )
    with col_27_opt:
        simuler_rup_2027 = st.checkbox(
            "Appliquer les mêmes ruptures qu'en 2026 sur 2027 (scénario contraint)",
            value=True,
            key="tab27_rup_toggle",
        )
    with col_27_view:
        granularite_27 = st.radio(
            "Granularité 2027",
            options=["Par Mois (Jan–Déc)", "Par Semaine (Lun→Sam)"],
            index=0,
            key="tab27_gran",
        )

    df_27 = df_view.copy()
    if sel_reg_27:
        df_27 = df_27[df_27["Region_SOP"].isin(sel_reg_27)]
    if sel_ag_27:
        df_27 = df_27[df_27["nom agence"].isin(sel_ag_27)]
    if sel_sku_27:
        df_27 = df_27[df_27["Article"].isin(sel_sku_27)]

    real_nov_26 = float(df_27["Real_Nov_Sel_hl"].sum())
    real_dec_26 = float(df_27["Real_Dec_Sel_hl"].sum())
    dp_nov_26 = float(df_27["Proj_Nov_2026_NC_hl"].sum())
    dp_dec_26 = float(df_27["Proj_Dec_NC_hl"].sum())
    rup_nov_26 = float(df_27["Rup_Nov_2026_hl"].sum())
    rup_dec_26 = float(df_27["Rup_Dec_2026_hl"].sum())

    yoy_txt = " | ".join(
        f"{d['periode']} : {d['taux'] * 100:+.2f}% ({d['nb_couples']} couples)"
        for d in market_growth_info["yoy_details"]
    )
    tot_worked_days_2027 = int(week_meta_2027["Jours_Travailles"].sum())
    tot_holidays_2027 = int(week_meta_2027["Jours_Feries"].sum())
    st.info(
        f"📈 **Hausse marché 2027 : {market_growth_info['applied_rate'] * 100:+.2f}%** "
        f"({yoy_txt or 'plancher minimal'}) "
        f"| 📦 **Nov 2026 (Réal / DP / Rup) : {real_nov_26:,.0f} / {dp_nov_26:,.0f} / {rup_nov_26:,.0f} hl** — "
        f"**Déc 2026 (Réal / DP / Rup) : {real_dec_26:,.0f} / {dp_dec_26:,.0f} / {rup_dec_26:,.0f} hl** "
        f"| 🗓️ **2027 : {tot_worked_days_2027} j travaillés** (Lun→Sam), **{tot_holidays_2027} j fériés**."
        .replace(",", " ")
    )

    # KPIs 2027 : Prév 2027, Rupture 2027, 2027 vs 2026 (vol et %)
    tot_27_nc = float(df_27["Baseline_2027_NC_hl"].sum())
    tot_27_rup = float(df_27["Rupture_2027_hl"].sum())
    tot_27_net = float(df_27["Prev_2027_Contrainte_hl"].sum())
    tot_26_vol = float(df_27["Vol_2026_hl"].sum())

    prev_27_active = tot_27_net if simuler_rup_2027 else tot_27_nc
    ecart_27_26_vol = prev_27_active - tot_26_vol
    ecart_27_26_pct = ((prev_27_active / tot_26_vol) - 1.0) * 100.0 if tot_26_vol > 0 else np.nan
    tx_rup_27_pct = (tot_27_rup / tot_27_nc) * 100.0 if tot_27_nc > 0 else 0.0

    m27_1, m27_2, m27_3, m27_4 = st.columns(4)
    m27_1.metric(
        "Prév 2027 (hl)" if simuler_rup_2027 else "Prév 2027 NC (hl)",
        f"{prev_27_active:,.0f}".replace(",", " "),
        f"Demande brute NC : {tot_27_nc:,.0f} hl".replace(",", " ") if simuler_rup_2027 else "Hors impact ruptures",
    )
    m27_2.metric(
        "Rupture estimée 2027 (hl)",
        f"{tot_27_rup:,.0f}".replace(",", " "),
        f"{tx_rup_27_pct:.2f}% de la prévision",
    )
    m27_3.metric(
        "2027 vs 2026 (Volume)",
        f"{ecart_27_26_vol:+,.0f} hl".replace(",", " "),
        f"Réalisé 2026 : {tot_26_vol:,.0f} hl".replace(",", " "),
    )
    m27_4.metric(
        "2027 vs 2026 (%)",
        f"{ecart_27_26_pct:+.2f}%" if pd.notna(ecart_27_26_pct) else "—",
        "Net contraint vs Réal 2026" if simuler_rup_2027 else "Demande NC vs Réal 2026",
    )

    if granularite_27.startswith("Par Mois"):
        net_cols = [f"Net_2027_{m}" for m in MOIS_LBL]
        rup_cols = [f"Rup_2027_{m}" for m in MOIS_LBL]
        nc_cols = [f"Prev_2027_{m}" for m in MOIS_LBL]

        if not df_27.empty:
            tot_net_m = df_27[net_cols].sum()
            tot_rup_m = df_27[rup_cols].sum()
            tot_nc_m = df_27[nc_cols].sum()
            y_net_vals = [float(tot_net_m[f"Net_2027_{m}"]) for m in MOIS_LBL]
            y_rup_vals = [float(tot_rup_m[f"Rup_2027_{m}"]) for m in MOIS_LBL]
            y_nc_vals = [float(tot_nc_m[f"Prev_2027_{m}"]) for m in MOIS_LBL]

            fig_2027 = go.Figure()
            fig_2027.add_trace(
                go.Bar(
                    x=MOIS_LBL,
                    y=y_net_vals,
                    name="Demande contrainte 2027 (nette)",
                    marker_color="#6EE7B7",
                    text=[f"{v:,.0f}".replace(",", " ") for v in y_net_vals],
                    textposition="inside",
                    textfont=dict(color="#051F20", size=11),
                )
            )
            fig_2027.add_trace(
                go.Bar(
                    x=MOIS_LBL,
                    y=y_rup_vals,
                    name="Ruptures potentielles 2027 (taux 2026)",
                    marker_color="#FB7185",
                    text=[f"{v:,.0f}".replace(",", " ") if v > 0 else "" for v in y_rup_vals],
                    textposition="inside",
                    textfont=dict(color="#FFFFFF", size=10),
                )
            )
            fig_2027.add_trace(
                go.Scatter(
                    x=MOIS_LBL,
                    y=y_nc_vals,
                    name="Prévision Non Contrainte 2027 (hl)",
                    mode="lines+markers+text",
                    line=dict(color="#BEF264", width=2.8),
                    marker=dict(size=7, color="#BEF264"),
                    text=[f"{v:,.0f}".replace(",", " ") for v in y_nc_vals],
                    textposition="top center",
                    textfont=dict(color="#BEF264", size=11),
                    cliponaxis=False,
                    hovertemplate="<b>%{x}</b><br>Prévision Non Contrainte : %{y:,.0f} hl<extra></extra>",
                )
            )
            max_27 = max(
                max((n + r for n, r in zip(y_net_vals, y_rup_vals)), default=1.0),
                max(y_nc_vals, default=1.0),
            )
            fig_2027.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(11, 43, 38, 0.55)",
                plot_bgcolor="rgba(5, 31, 32, 0.72)",
                font=dict(family="Plus Jakarta Sans, sans-serif", color="#F4F7F5"),
                barmode="stack",
                height=440,
                margin=dict(t=80, b=45, l=65, r=25),
                title="Prévision mensuelle 2027 : Demande contrainte + Ruptures vs Prévision Non Contrainte (hl)",
                xaxis_title="Mois 2027",
                yaxis=dict(
                    title="Volume (hl)",
                    range=[0, max_27 * 1.18 if max_27 > 0 else 10],
                    showgrid=True,
                    gridcolor="rgba(142, 182, 155, 0.14)",
                ),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            fig_2027 = style_plotly_readable(fig_2027)
            st.plotly_chart(fig_2027, use_container_width=True)

        def _build_prev_2027_month_sheet(df_src: pd.DataFrame, m_cols_src: list[str], use_net: bool) -> pd.DataFrame:
            rename_m = {col: m for col, m in zip(m_cols_src, MOIS_LBL)}
            d_out = df_src[
                ["nom agence", "Article", "Format", "Segment", "SARR_NC_hl_m", "Tx_Rupture_%"]
                + m_cols_src
                + ["Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl", "Vol_2026_hl"]
            ].copy()
            d_out.insert(
                3,
                "Contenance_hl",
                d_out["Article"].apply(lambda a: round(extraire_hl_par_col(a), 6)),
            )
            ret_col = d_out["Prev_2027_Contrainte_hl"] if use_net else d_out["Baseline_2027_NC_hl"]
            d_out["2027_vs_2026_hl"] = ret_col - d_out["Vol_2026_hl"]
            d_out["2027_vs_2026_%"] = np.where(
                d_out["Vol_2026_hl"] > 0,
                (ret_col / d_out["Vol_2026_hl"] - 1.0) * 100.0,
                np.nan,
            )
            d_out = d_out.rename(
                columns={
                    **rename_m,
                    "Baseline_2027_NC_hl": "Total_2027_NC_hl",
                    "Prev_2027_Contrainte_hl": "Total_2027_Net_hl",
                }
            ).sort_values("Total_2027_Net_hl" if use_net else "Total_2027_NC_hl", ascending=False)
            return d_out

        def _extract_fut_budget_2027() -> tuple[pd.DataFrame, str | None]:
            fut_cols = ["nom agence", "Article", "Format", "Contenance_hl", "Segment", "Marque"] + MOIS_LBL + ["Total_Budget_FUT_hl"]
            up_bud = st.session_state.get("up_budget_2027")
            if up_bud is None:
                return pd.DataFrame(columns=fut_cols), "Aucun fichier Budget chargé dans l'onglet « Budget & Objectif commercial 2027 » : la feuille FUT_Budget_2027 est exportée vide."
            try:
                raw_b = pd.read_excel(io.BytesIO(up_bud.getvalue()))
                raw_b.columns = [str(c).strip() for c in raw_b.columns]
                mcols_b = [str(i) for i in range(1, 13)]
                missing_b = [c for c in ["Article", "Agence"] + mcols_b if c not in raw_b.columns]
                if missing_b:
                    return pd.DataFrame(columns=fut_cols), "Colonnes manquantes dans le fichier Budget : " + ", ".join(missing_b)

                def _ag_code_b(v) -> str:
                    s = str(v).strip().split("-")[0].strip()
                    return s.zfill(2) if s.isdigit() else s

                def _norm_label_b(v) -> str:
                    s = str(v).strip()
                    return " ".join((s.split("-", 1)[1] if "-" in s else s).split()).lower()

                db = raw_b.dropna(subset=["Article", "Agence"]).copy()
                db = db[db["Article"].astype(str).str.strip().str.lower() != "total"]
                for c in mcols_b:
                    db[c] = pd.to_numeric(db[c], errors="coerce").fillna(0.0)
                db["ag_code"] = db["Agence"].map(_ag_code_b)
                db["art_norm"] = db["Article"].astype(str).apply(lambda s: " ".join(s.split()).lower())
                db["Article"] = db["Article"].astype(str).str.strip()

                db = db.groupby(["ag_code", "art_norm"], as_index=False).agg(
                    {"Article": "first", **{c: "sum" for c in mcols_b}}
                )
                db = db.rename(columns=dict(zip(mcols_b, MOIS_LBL)))

                # Garder uniquement les lignes FUT / FÛT
                db["Format"] = db["Article"].apply(classify_format)
                is_fut = db["Article"].astype(str).str.upper().str.replace("Û", "U", regex=False).str.contains("FUT", na=False) | (db["Format"] == "FÛT")
                db = db[is_fut].copy()
                if db.empty:
                    return pd.DataFrame(columns=fut_cols), None

                ag_name_lookup = {}
                if not df_res.empty and {"ag_code", "nom agence"}.issubset(df_res.columns):
                    ag_name_lookup = dict(zip(df_res["ag_code"].map(_ag_code_b), df_res["nom agence"]))
                db["nom agence"] = db["ag_code"].map(ag_name_lookup).fillna(db["ag_code"])
                sb_fut = db["Article"].apply(classify_segment_brand)
                db["Segment"] = sb_fut.apply(lambda x: x[0])
                db["Marque"] = sb_fut.apply(lambda x: x[1])
                db["Contenance_hl"] = db["Article"].apply(lambda a: round(extraire_hl_par_col(a), 6))
                db["Region_SOP"] = db["ag_code"].apply(get_agency_region_sop)

                # Appliquer les filtres actifs (en-tête + onglet Prévisions 2027)
                if sel_reg:
                    db = db[db["Region_SOP"].isin(sel_reg)]
                if sel_reg_27:
                    db = db[db["Region_SOP"].isin(sel_reg_27)]
                if sel_ag:
                    _ags = set(sel_ag)
                    _agc = {_ag_code_b(v) for v in _ags}
                    db = db[db["nom agence"].isin(_ags) | db["ag_code"].isin(_agc)]
                if sel_ag_27:
                    _ags27 = set(sel_ag_27)
                    _agc27 = {_ag_code_b(v) for v in _ags27}
                    db = db[db["nom agence"].isin(_ags27) | db["ag_code"].isin(_agc27)]
                if sel_seg:
                    db = db[db["Segment"].isin(sel_seg)]
                if sel_marque:
                    db = db[db["Marque"].isin(sel_marque)]
                if sel_fmt:
                    db = db[db["Format"].isin(sel_fmt)]
                if sel_sku:
                    _sk_norm = {_norm_label_b(v) for v in sel_sku}
                    db = db[db["Article"].isin(sel_sku) | db["Article"].map(_norm_label_b).isin(_sk_norm)]
                if sel_sku_27:
                    _sk27_norm = {_norm_label_b(v) for v in sel_sku_27}
                    db = db[db["Article"].isin(sel_sku_27) | db["Article"].map(_norm_label_b).isin(_sk27_norm)]

                db["Total_Budget_FUT_hl"] = db[MOIS_LBL].sum(axis=1)
                return db[fut_cols].sort_values("Total_Budget_FUT_hl", ascending=False).reset_index(drop=True), None
            except Exception as exc_fut:
                return pd.DataFrame(columns=fut_cols), f"Impossible de lire les données FUT du fichier Budget : {exc_fut}"

        df_2027_contraint = _build_prev_2027_month_sheet(df_27, net_cols, use_net=True)
        df_2027_non_contraint = _build_prev_2027_month_sheet(df_27, nc_cols, use_net=False)
        df_2027_disp = df_2027_contraint if simuler_rup_2027 else df_2027_non_contraint
        df_fut_budget_2027, fut_budget_note = _extract_fut_budget_2027()

        render_sop_table(df_2027_disp, max_rows=500)
        if fut_budget_note:
            st.caption(f"ℹ️ {fut_budget_note}")

        AGENCY_MAGASIN_MAP_2027 = {
            "00": "S1",
            "01": "B1",
            "03": "V1",
            "04": "F1",
            "05": "I1",
            "06": "P1",
            "07": "D1",
            "08": "K1",
            "09": "C1",
            "11": "A1",
            "12": "E1",
            "18": "Q1",
            "19": "H1",
            "21": "J1",
            "23": "M1",
            "24": "R1",
        }

        JOURS_FERIES_MG_2027 = {
            datetime.date(2027, 1, 1): "Jour de l'An",
            datetime.date(2027, 3, 28): "Pâques",
            datetime.date(2027, 3, 29): "Martyrs 1947 / Lundi de Pâques",
            datetime.date(2027, 5, 1): "Fête du Travail",
            datetime.date(2027, 5, 6): "Ascension",
            datetime.date(2027, 5, 16): "Pentecôte",
            datetime.date(2027, 5, 17): "Lundi de Pentecôte",
            datetime.date(2027, 6, 26): "Fête nationale de l'Indépendance",
            datetime.date(2027, 8, 15): "Assomption",
            datetime.date(2027, 11, 1): "Toussaint",
            datetime.date(2027, 12, 25): "Noël",
        }

        def _get_ag_code_2d(ag_val) -> str:
            s = str(ag_val or "").strip()
            m_ag = re.match(r"^(\d{1,2})", s)
            if m_ag:
                return m_ag.group(1).zfill(2)
            return s

        def _get_magasin_code_2027(ag_val) -> str:
            return AGENCY_MAGASIN_MAP_2027.get(_get_ag_code_2d(ag_val), "")

        FUT_ERP_CODE_MAP_2027 = {
            "thb pilsener 20l fut": "110F",
            "thb pilsener 30l fut": "150F",
            "gold blanche 20l fut": "151F",
            "gold 8 20l fut": "172F",
            "thb blanche 20l export fut": "110TBLF",
            "caprice bonbon anglais 20l fut": "110CBBF",
            "caprice orange 20l fut": "110CORF",
            "world cola 20l fut": "110WORF",
        }
        _FUT_ERP_VALID_CODES_2027 = set(FUT_ERP_CODE_MAP_2027.values())

        def _norm_fut_key(val: str) -> str:
            s = str(val or "").strip().lower()
            s = s.replace("û", "u").replace("é", "e").replace("è", "e").replace("ê", "e")
            s = re.sub(r"\s+", " ", s)
            return s

        def _format_sku_code_erp(article_val: str) -> str:
            s = str(article_val or "").strip()
            if not s:
                return ""
            s_no_prefix = s.split("-", 1)[1].strip() if "-" in s else s
            lbl_norm = _norm_fut_key(s_no_prefix)
            lbl_full = _norm_fut_key(s)
            if lbl_norm in FUT_ERP_CODE_MAP_2027:
                return FUT_ERP_CODE_MAP_2027[lbl_norm]
            if lbl_full in FUT_ERP_CODE_MAP_2027:
                return FUT_ERP_CODE_MAP_2027[lbl_full]
            is_fut = ("FUT" in s.upper().replace("Û", "U")) or (classify_format(s) == "FÛT")
            if is_fut:
                for k_name, v_code in FUT_ERP_CODE_MAP_2027.items():
                    # Correspondance souple si suffixe/ordre légèrement différent (ex: sans "fut")
                    k_core = re.sub(r"\bfut\b", "", k_name).strip()
                    l_core = re.sub(r"\bfut\b", "", lbl_norm).strip()
                    if k_core and l_core and (k_core == l_core or k_core in l_core or l_core in k_core):
                        return v_code
                base_fut = s.split("-", 1)[0].strip().upper() if "-" in s else s.upper()
                base_fut = re.sub(r"\s+", "", base_fut)
                if base_fut in _FUT_ERP_VALID_CODES_2027:
                    return base_fut
                if (base_fut + "F") in _FUT_ERP_VALID_CODES_2027:
                    return base_fut + "F"
                return base_fut if base_fut.endswith("F") else (base_fut + "F")
            base = s.split("-", 1)[0].strip().upper() if "-" in s else s.upper()
            base = re.sub(r"\s+", "", base)
            if not base:
                return ""
            explicit_non_fut_map = {
                "282WOB": "282WOBB",
                "222WOB": "222WOBB",
                "161XLB": "161XLBB",
                "222WOR": "222WORB",
                "282WOR": "282WORB",
                "161": "161B",
            }
            if base in explicit_non_fut_map:
                return explicit_non_fut_map[base]
            # Règle ERP alignée sur PV S45-S48 V2 : suffixe 'B' systématique pour les articles non-FUT
            return base if base.endswith("B") else (base + "B")

        _MAGS_SPEC_161_222_282 = {"V1", "Q1", "H1", "J1"}

        def _apply_mag_sku_rule_erp(code_erp: str, mag: str) -> str:
            """Applique la règle magasin : 161B / 222WORB / 282WORB uniquement dans V1, Q1, H1, J1 ;
            161XLBB / 222WOBB / 282WOBB dans tous les autres magasins."""
            if not code_erp:
                return ""
            c = str(code_erp).strip().upper()
            m = str(mag or "").strip().upper()
            if m in _MAGS_SPEC_161_222_282:
                if c in ("161XLB", "161XLBB"):
                    return "161B"
                if c in ("222WOB", "222WOBB"):
                    return "222WORB"
                if c in ("282WOB", "282WOBB"):
                    return "282WORB"
                return c
            else:
                if c == "161B":
                    return "161XLBB"
                if c == "222WORB":
                    return "222WOBB"
                if c == "282WORB":
                    return "282WOBB"
                if c == "161XLB":
                    return "161XLBB"
                if c == "222WOB":
                    return "222WOBB"
                if c == "282WOB":
                    return "282WOBB"
                return c

        def _get_working_days_2027_by_month() -> dict[int, list[tuple[datetime.date, float]]]:
            """Retourne par mois la liste (date, poids_normalise) alignée sur la répartition hebdomadaire calibrée 2026."""
            prof_info = week_meta_2027.attrs.get("profile_info") if "week_meta_2027" in globals() or "week_meta_2027" in locals() else None
            d_w = (prof_info or {}).get("dow_weights", DEFAULT_DOW_WEIGHTS_2026)
            b_w = (prof_info or {}).get("intra_month_weights", DEFAULT_INTRA_MONTH_WEIGHTS_2026)
            easter_2027 = compute_easter_date(2027)
            nat_2027 = datetime.date(2027, 6, 26)
            raw_days: dict[int, list[tuple[datetime.date, float]]] = {m: [] for m in range(1, 13)}
            d_cur = datetime.date(2027, 1, 1)
            d_end = datetime.date(2027, 12, 31)
            while d_cur <= d_end:
                if d_cur.weekday() != 6 and d_cur not in JOURS_FERIES_MG_2027:
                    boost = 1.0
                    if 1 <= (easter_2027 - d_cur).days <= 6:
                        boost = 1.25
                    elif 1 <= (nat_2027 - d_cur).days <= 6:
                        boost = 1.20
                    score = float(d_w.get(d_cur.weekday(), 1.0)) * float(b_w.get(_intra_month_bucket(d_cur.day), 1.0)) * boost
                    raw_days[d_cur.month].append((d_cur, score))
                d_cur += datetime.timedelta(days=1)
            # Poids calibré par semaine, puis réparti de manière CONSTANTE sur les jours ouvrés de chaque semaine
            out_days: dict[int, list[tuple[datetime.date, float]]] = {}
            for m, lst in raw_days.items():
                tot_s = sum(s for _, s in lst)
                wk_scores: dict[tuple[int, int], float] = {}
                wk_counts: dict[tuple[int, int], int] = {}
                for d, s in lst:
                    iy, iw, _ = d.isocalendar()
                    k = (iy, iw)
                    wk_scores[k] = wk_scores.get(k, 0.0) + s
                    wk_counts[k] = wk_counts.get(k, 0) + 1
                if tot_s > 0:
                    out_days[m] = [
                        (d, (wk_scores[(d.isocalendar()[0], d.isocalendar()[1])] / wk_counts[(d.isocalendar()[0], d.isocalendar()[1])]) / tot_s)
                        for d, _ in lst
                    ]
                else:
                    n = len(lst)
                    out_days[m] = [(d, (1.0 / n) if n > 0 else 0.0) for d, _ in lst]
            return out_days

        def _build_sql_daily_2027_df(
            df_month_src: pd.DataFrame,
            date_start: datetime.date | None = None,
            date_end: datetime.date | None = None,
        ) -> pd.DataFrame:
            sql_cols = ["PREFIX", "AG", "ANN", "MOIS", "MAG", "DATE", "CODE", "COLS", "SQL"]
            if df_month_src.empty:
                return pd.DataFrame(columns=sql_cols)
            working_days = _get_working_days_2027_by_month()
            prefix_val = "INSERT INTO STR_S_PREVISIONS_VENTES_S VALUES ('A','"
            records = []
            for m_idx, m_lbl in enumerate(MOIS_LBL, start=1):
                if m_lbl not in df_month_src.columns:
                    continue
                days_m = working_days[m_idx]
                if not days_m:
                    continue
                days_m_filt = [
                    (d.strftime("%d/%m/%y"), w_d) for d, w_d in days_m
                    if (date_start is None or d >= date_start) and (date_end is None or d <= date_end)
                ]
                if not days_m_filt:
                    continue
                mois_str = str(m_idx)
                for row in df_month_src[["nom agence", "Article", "Contenance_hl", m_lbl]].itertuples(index=False):
                    ag_raw, art_raw, hl_unit, vol_hl = row
                    if hl_unit is None or pd.isna(hl_unit) or float(hl_unit) <= 0:
                        continue
                    if vol_hl is None or pd.isna(vol_hl) or float(vol_hl) <= 0:
                        continue
                    vol_cols_m = float(vol_hl) / float(hl_unit)
                    ag2 = _get_ag_code_2d(ag_raw)
                    mag = AGENCY_MAGASIN_MAP_2027.get(ag2, "")
                    code_erp = _format_sku_code_erp(art_raw)
                    code_erp = _apply_mag_sku_rule_erp(code_erp, mag)
                    if not code_erp:
                        continue
                    for d_s, w_d in days_m_filt:
                        cols_jour = int(round(vol_cols_m * w_d))
                        if cols_jour > 0:
                            records.append((prefix_val, ag2, "2027", mois_str, mag, d_s, code_erp, cols_jour))
            if not records:
                return pd.DataFrame(columns=sql_cols)
            # Agrégation de sécurité pour éviter tout doublon après remapping SKU/magasin
            agg_cols_list = ["PREFIX", "AG", "ANN", "MOIS", "MAG", "DATE", "CODE", "COLS"]
            df_agg = (
                pd.DataFrame(records, columns=agg_cols_list)
                .groupby(["PREFIX", "AG", "ANN", "MOIS", "MAG", "DATE", "CODE"], as_index=False, sort=False)["COLS"]
                .sum()
            )
            df_agg["SQL"] = (
                "INSERT INTO STR_S_PREVISIONS_VENTES_S VALUES ('A','"
                + df_agg["AG"].astype(str) + "','"
                + df_agg["ANN"].astype(str) + "','"
                + df_agg["MOIS"].astype(str) + "','"
                + df_agg["MAG"].astype(str) + "','"
                + df_agg["DATE"].astype(str) + "','"
                + df_agg["CODE"].astype(str) + "','"
                + df_agg["COLS"].astype(int).astype(str) + "');"
            )
            return df_agg[sql_cols]

        _sql_cols_need = ["nom agence", "Article", "Contenance_hl"] + [m for m in MOIS_LBL if m in df_2027_non_contraint.columns]
        _df_nc_no_fut = df_2027_non_contraint.copy()
        if not _df_nc_no_fut.empty and "Article" in _df_nc_no_fut.columns:
            _is_fut_nc = _df_nc_no_fut["Article"].astype(str).str.upper().str.replace("Û", "U", regex=False).str.contains("FUT", na=False)
            if "Format" in _df_nc_no_fut.columns:
                _is_fut_nc = _is_fut_nc | (_df_nc_no_fut["Format"].astype(str) == "FÛT")
            _df_nc_no_fut = _df_nc_no_fut[~_is_fut_nc].copy()
        _parts_sql_src = []
        if not _df_nc_no_fut.empty:
            _parts_sql_src.append(_df_nc_no_fut[_sql_cols_need])
        if not df_fut_budget_2027.empty:
            _fut_cols_need = [c for c in _sql_cols_need if c in df_fut_budget_2027.columns]
            _parts_sql_src.append(df_fut_budget_2027[_fut_cols_need])
        df_sql_src_2027 = pd.concat(_parts_sql_src, ignore_index=True) if _parts_sql_src else pd.DataFrame(columns=_sql_cols_need)

        # ==================================================================
        # BLOC 1 : CLASSEUR COMPLET 2027 (.xlsx)
        # ==================================================================
        df_sql_daily_full_2027 = _build_sql_daily_2027_df(df_sql_src_2027)

        st.markdown(
            "<div style='margin:14px 0 6px 0; border-top:1px solid rgba(110,255,155,0.22); padding-top:10px;'>"
            "<span style='font-size:0.95rem; font-weight:700; color:#d8ffe5;'>📊 Tableau complet 2027</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        _tab27_cache_key = (
            len(df_2027_contraint),
            len(df_2027_non_contraint),
            len(df_sql_daily_full_2027),
            int(df_sql_daily_full_2027["COLS"].sum()) if not df_sql_daily_full_2027.empty else 0,
        )
        if st.session_state.get("_tab27_xlsx_key") != _tab27_cache_key:
            st.session_state.pop("_tab27_xlsx_bytes", None)
        _c_b1_gen, _c_b1_dl = st.columns([0.45, 0.55])
        with _c_b1_gen:
            if st.button("⚙️ Préparer le classeur complet 2027 (.xlsx)", key="btn_gen_tab27_xlsx"):
                with st.spinner("Génération du classeur 2027 en cours..."):
                    _buf_27 = io.BytesIO()
                    with pd.ExcelWriter(_buf_27, engine="openpyxl") as writer_27:
                        df_2027_contraint.to_excel(writer_27, sheet_name="Prev_2027_Contrainte", index=False)
                        df_2027_non_contraint.to_excel(writer_27, sheet_name="Prev_2027_Non_Contrainte", index=False)
                        df_fut_budget_2027.to_excel(writer_27, sheet_name="FUT_Budget_2027", index=False)
                        df_sql_daily_full_2027.to_excel(writer_27, sheet_name="STR_S_PREVISIONS_VENTES_S", index=False)
                    st.session_state["_tab27_xlsx_bytes"] = _buf_27.getvalue()
                    st.session_state["_tab27_xlsx_key"] = _tab27_cache_key
        with _c_b1_dl:
            if "_tab27_xlsx_bytes" in st.session_state:
                st.download_button(
                    label="📥 Télécharger le classeur complet Prévisions 2027 (.xlsx)",
                    data=st.session_state["_tab27_xlsx_bytes"],
                    file_name="Previsions_2027_Mois_Agence_SKU.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="dl_tab27_xlsx",
                )

        _NOM_MOIS_TEMPLATE_ROWS = [('sku', '167B', 'Queen s 33 cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '103VERB', 'Queen s 65 cl VER', 0.0065, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Queen s', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '128B', 'THB Fresh 33 cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '105FREB', 'FRESH 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '127B', 'THB Fresh 65 cl VER', 0.0065, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'THB Fresh', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '105B', 'THB Pilsener 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '102B', 'THB Pilsener 33 cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '186B', 'THB Pilsener 50 cl CAN', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '184B', 'THB Pilsener 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '101B', 'THB Pilsener 65 cl VER', 0.0065, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '102SPEB', 'THB Speciale Noël 33 cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '110F', 'THB Pilsener 20L FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '150F', 'THB Pilsener 30L FUT', 0.3, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '110EXPF', 'THB Pilsener 20L Export FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '150EXPF', 'THB Pilsener 30L Export FUT', 0.3, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'THB Pilsener', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sub', '', 'THB', 0.0, 'E97132', 'E97132', 'E97132', 'FFFFFF', False), ('sku', '252B', 'Gold Blonde 50 cl CAN', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '158B', 'Gold Blonde 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '130B', 'Gold Blonde 65 cl VER', 0.0065, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Gold Standard', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '153B', 'Gold Blanche 33cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '280B', 'Gold Blanche 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '260B', 'Gold Blanche 50 cl CAN', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '151F', 'Gold Blanche 20L FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '129ROSB', 'Gold Rosee 33cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Gold Blanche', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '173B', 'Gold 8 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '173CANB', 'Gold 8 50 cl CAN', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '172F', 'Gold 8 20L FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Gold 8', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sub', '', 'Total Gold', 0.0, 'E97132', 'E97132', 'E97132', 'FFFFFF', False), ('sku', '264B', 'Beaufort 33CL VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '264CANB', 'Beaufort 50 CL CAN', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '105BFTB', 'Beaufort 33 CL CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Beaufort', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '110TBLF', 'THB Blanche 20L export FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '268AMSB', 'GOLD AMIGO', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '184TH8E', 'THB 8% 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Divers', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sub', '', 'BIERES', 0.0, '0B1E31', '0B1E31', '0B1E31', 'FFFFFF', False), ('sku', '114BBAB', 'Caprice Bonbon Anglais 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '139BBAB', 'Caprice Bonbon Anglais 50 cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '111BBAB', 'Caprice Bonbon Anglais 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '132BBAB', 'Caprice Bonbon Anglais 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '105BBAB', 'Caprice Bonbon Anglais 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '168BBAB', 'Caprice Bonbon Anglais 35 cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '110CBBF', 'Caprice Bonbon Anglais 20L FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Caprice BBA', 0.0, 'D86ECC', 'D86ECC', 'D86ECC', '000000', False), ('sku', '114GREB', 'Caprice Grenadine 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '139GREB', 'Caprice Grenadine 50 cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '105GREB', 'Caprice Grenadine 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '168GREB', 'Caprice Grenadine 35 cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '132GREB', 'Caprice Grenadine 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '111GREB', 'Caprice Grenadine 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Caprice GRE', 0.0, 'D86ECC', 'D86ECC', 'D86ECC', '000000', False), ('sku', '122B', 'Caprice Orange 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '136B', 'Caprice Orange 50 cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '105ORAB', 'Caprice Orange 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '169B', 'Caprice Orange 35 cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '131B', 'Caprice Orange 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '135B', 'Caprice Orange 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '110CORF', 'Caprice Orange 20l FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Caprice ORA', 0.0, 'D86ECC', 'D86ECC', 'D86ECC', '000000', False), ('sku', '114CITB', 'Caprice Citron 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '139CITB', 'Caprice Citron 50 cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '111CITB', 'Caprice Citron 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '132CITB', 'Caprice Citron 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Caprice CIT', 0.0, 'D86ECC', 'D86ECC', 'D86ECC', '000000', False), ('sku', '114ANNB', 'Caprice Ananas 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '139ANNB', 'Caprice Ananas 50 cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '111ANNB', 'Caprice Ananas 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '132ANNB', 'Caprice Ananas 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Caprice ANN', 0.0, 'D86ECC', 'D86ECC', 'D86ECC', '000000', False), ('sub', '', 'Caprice', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '113B', 'Tonic 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '168TONB', 'Tonic 35 cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '212TONB', 'Tonic 125cl PET', 0.0125, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '123B', 'Tonic 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Tonic', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '274COLB', 'D Jino Cola 35cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '212COLB', 'D Jino Cola 125cl PET', 0.0125, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'DJINO COLA', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '274COKB', 'D Jino Tropical 35cl PET', 0.0035, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sku', '212COKB', 'D Jino tropical 125cl PET', 0.0125, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sub', '', 'DJINO TROPICAL', 0.0, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sku', '274LIMB', 'D Jino Limonady 35cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'BFBFBF', '000000', False), ('sku', '212LIMB', 'D Jino Limonady 125cl PET', 0.0125, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sub', '', 'DJINO LIMONADY', 0.0, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sku', '274CITB', 'D Jino Citron 35cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'BFBFBF', '000000', False), ('sku', '212CITB', 'D Jino Citron 125cl PET', 0.0125, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sub', '', 'DJINO CITRON', 0.0, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sub', '', "D'jino", 0.0, 'D9D9D9', 'D9D9D9', 'BFBFBF', '000000', False), ('sku', '282YOUB', 'Youzou 30 cl VER', 0.003, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sku', '225YOUB', 'Youzou 50cl PET', 0.005, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sku', '222YOUB', 'Youzou 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'BFBFBF', '000000', False), ('sku', '212YOUB', 'Youzou 125cl PET', 0.0125, 'FFFFFF', 'BFBFBF', 'D9D9D9', '000000', False), ('sku', '284YOUB', 'Youzou 150 cl PET', 0.015, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sub', '', 'Youzou', 0.0, 'FFFFFF', 'FFFFFF', 'FFFFFF', '000000', False), ('sku', '282WOBB', 'World Cola 30cl VER', 0.003, 'D9D9D9', 'CAEEFB', 'D9D9D9', '000000', False), ('sku', '211WORB', 'World Cola 35cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '273WORB', 'World Cola 50cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '222WOBB', 'World Cola 100cl VER', 0.01, 'D9D9D9', 'CAEEFB', 'D9D9D9', '000000', False), ('sku', '105WORB', 'World Cola 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '284WORB', 'World Cola 150cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '110WORF', 'Word Cola 2l FUT', 0.2, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'WORD COLA', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '161XLBB', 'XXL 30cl VER', 0.003, 'D9D9D9', 'CAEEFB', 'D9D9D9', '000000', False), ('sku', '170B', 'XXL 35cl PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '236FOSB', 'FOSA 50 cl CAN', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '105XXLB', 'XXL 33 cl CAN', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'XXL', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sub', '', '2-BG', 0.0, '0B1E31', '0B1E31', '0B1E31', 'FFFFFF', False), ('sku', '190B', 'Cristalline 100 cl PET', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '285CRIB', 'Cristalline 50 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '189B', 'Cristalline 200 cl PET', 0.02, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Cristalline', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '193B', 'Eau vive 50 cl PET', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '193EVVB', 'Eau vive 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '192B', 'Eau vive 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', '3-Eau vive', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sku', '107B', 'Cristal 30 cl VER', 0.003, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '273CRIB', 'Cristal 50 cl VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '104B', 'Cristal 100 cl VER', 0.01, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '133B', 'Cristal 150 cl PET', 0.015, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', '2-Cristal', 0.0, '3B7D23', '3B7D23', '3B7D23', 'FFFFFF', False), ('sub', '', '3-EAUX', 0.0, '0B1E31', '0B1E31', '0B1E31', 'FFFFFF', False), ('sku', '269VORB', 'Booster Tornado 50CL VER VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '269APPB', 'Booster Appel-Mix 50CL VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '269EXOB', 'Booster Exotique 50CL VER', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '102RACB', 'Racine 33cl VER', 0.0033, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '267TORB', 'Booster Tornado 35CL PET', 0.0035, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sku', '199FREB', "Bota'Fresh", 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', 'Alcomix', 0.0, '0B1E31', '0B1E31', '0B1E31', 'FFFFFF', False), ('sku', '400VALB', 'Valmont 50cl', 0.005, 'D9D9D9', 'D9D9D9', 'D9D9D9', '000000', False), ('sub', '', '7-VIN', 0.0, '0B1E31', '0B1E31', '0B1E31', 'FFFFFF', False), ('grand', '', 'Grand Total PV 2027', 0.0, '002060', '002060', '002060', 'FFFFFF', True)]

        # ==================================================================
        # BLOC 2 : EXPORT JOURNALIER (STR_S_PREVISIONS_VENTES_S)
        # ==================================================================
        st.markdown(
            "<div style='margin:16px 0 8px 0; border-top:1px solid rgba(110,255,155,0.28); padding-top:12px;'>"
            "<span style='font-size:1.0rem; font-weight:700; color:#9effbe;'>📅 Export journalier</span>"
            "<span style='font-size:0.82rem; color:#9bb8a5; margin-left:8px;'>(colis par jour ouvré — table STR_S_PREVISIONS_VENTES_S)</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        col_d_start_27, col_d_end_27, col_dl_txt, col_dl_xlsx_jour = st.columns([0.9, 0.9, 1.1, 1.1])
        with col_d_start_27:
            _dt_start_27 = st.date_input(
                "Date début",
                value=datetime.date(2027, 1, 1),
                min_value=datetime.date(2027, 1, 1),
                max_value=datetime.date(2027, 12, 31),
                key="txt_daily_date_start_2027",
            )
        with col_d_end_27:
            _dt_end_27 = st.date_input(
                "Date fin",
                value=datetime.date(2027, 12, 31),
                min_value=datetime.date(2027, 1, 1),
                max_value=datetime.date(2027, 12, 31),
                key="txt_daily_date_end_2027",
            )
        if _dt_start_27 > _dt_end_27:
            st.warning("⚠️ La date de début est postérieure à la date de fin : aucun jour sélectionné pour l'export journalier.")

        if _dt_start_27 == datetime.date(2027, 1, 1) and _dt_end_27 == datetime.date(2027, 12, 31):
            df_sql_daily_2027 = df_sql_daily_full_2027
            _fn_txt_jour_27 = "PV_2027_Journalier_COLS.txt"
        else:
            df_sql_daily_2027 = _build_sql_daily_2027_df(
                df_sql_src_2027, date_start=_dt_start_27, date_end=_dt_end_27
            )
            _fn_txt_jour_27 = (
                f"PV_2027_Journalier_COLS_{_dt_start_27.strftime('%Y%m%d')}_{_dt_end_27.strftime('%Y%m%d')}.txt"
            )

        txt_sql_daily_2027 = (
            "\r\n".join(df_sql_daily_2027["SQL"].tolist()) + "\r\n"
            if not df_sql_daily_2027.empty
            else ""
        )
        with col_dl_txt:
            st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
            st.download_button(
                label="📥 Télécharger TXT journalier (.txt)",
                data=txt_sql_daily_2027.encode("utf-8"),
                file_name=_fn_txt_jour_27,
                mime="text/plain",
                key="dl_tab27_txt",
                use_container_width=True,
            )
        _fn_xlsx_jour_27 = (
            "PV_2027_Journalier.xlsx"
            if (_dt_start_27 == datetime.date(2027, 1, 1) and _dt_end_27 == datetime.date(2027, 12, 31))
            else f"PV_2027_Journalier_{_dt_start_27.strftime('%Y%m%d')}_{_dt_end_27.strftime('%Y%m%d')}.xlsx"
        )
        _jour_xlsx_slot = col_dl_xlsx_jour.empty()
        st.caption(
            f"**{len(df_sql_daily_2027):,}** lignes sur **{_dt_start_27.strftime('%d/%m/%Y')} → {_dt_end_27.strftime('%d/%m/%Y')}** "
            f"— poids hebdomadaire calibré 2026 (jour constant au sein de chaque semaine), dimanches et fériés 2027 exclus "
            f"(base : **Prévisions Non Contraintes + FUT Budget onglet 03**) "
            f"| `.xlsx` : onglets par semaine affichée + `Segments_Marques` + `TXT`."
        )

        # Sélecteur compact Semaine ISO vs Semaine normale (1er jour 2027 = S1)
        _wk_mode_27 = st.radio(
            "Numérotation des semaines",
            options=["Semaine ISO", "Semaine normale"],
            index=1,
            horizontal=True,
            key="radio_wk_mode_jour_2027",
        )

        # Tableau récapitulatif par semaine (Volume en hl) sur la période filtrée
        if not df_sql_daily_2027.empty and not df_sql_src_2027.empty:
            _hl_unit_by_mag_code = {}
            for _row_hl in df_sql_src_2027[["nom agence", "Article", "Contenance_hl"]].itertuples(index=False):
                _ag_r, _art_r, _hl_u = _row_hl
                if _hl_u is None or pd.isna(_hl_u) or float(_hl_u) <= 0:
                    continue
                _ag2_r = _get_ag_code_2d(_ag_r)
                _mag_r = AGENCY_MAGASIN_MAP_2027.get(_ag2_r, "")
                _code_r = _apply_mag_sku_rule_erp(_format_sku_code_erp(_art_r), _mag_r)
                if _code_r:
                    _hl_unit_by_mag_code[(_mag_r, _code_r)] = float(_hl_u)
                    _hl_unit_by_mag_code.setdefault(("", _code_r), float(_hl_u))

            _df_wk = df_sql_daily_2027[["DATE", "MAG", "CODE", "COLS"]].copy()
            _dt_parsed = pd.to_datetime(_df_wk["DATE"], format="%d/%m/%y", errors="coerce")
            _iso_cal = _dt_parsed.dt.isocalendar()
            _iy_raw = _iso_cal["year"].astype(int)
            _iw_raw = _iso_cal["week"].astype(int)
            if _wk_mode_27 == "Semaine normale":
                _df_wk["_iso_y"] = np.where(_iy_raw < 2027, 2027, _iy_raw)
                _df_wk["_iso_w"] = np.where(_iy_raw < 2027, 1, np.where(_iy_raw == 2027, _iw_raw + 1, _iw_raw))
            else:
                _df_wk["_iso_y"] = _iy_raw
                _df_wk["_iso_w"] = _iw_raw
            _df_wk["_hl_u"] = [
                _hl_unit_by_mag_code.get((m, c), _hl_unit_by_mag_code.get(("", c), 0.0))
                for m, c in zip(_df_wk["MAG"], _df_wk["CODE"])
            ]
            _df_wk["Volume (hl)"] = _df_wk["COLS"].astype(float) * _df_wk["_hl_u"]

            _df_wk_agg = (
                _df_wk.groupby(["_iso_y", "_iso_w"], as_index=False)["Volume (hl)"]
                .sum()
                .sort_values(["_iso_y", "_iso_w"])
            )
            _df_wk_agg["Semaine"] = [
                f"S{w} ({y})" if y != 2027 else f"S{w}"
                for y, w in zip(_df_wk_agg["_iso_y"], _df_wk_agg["_iso_w"])
            ]
            _tot_hl_wk = float(_df_wk_agg["Volume (hl)"].sum())
            _df_wk_show = _df_wk_agg[["Semaine", "Volume (hl)"]].copy()
            _df_wk_show["Poids (%)"] = (
                (_df_wk_show["Volume (hl)"] / _tot_hl_wk * 100.0).round(2)
                if _tot_hl_wk > 0
                else 0.0
            )
            _df_wk_show["Volume (hl)"] = _df_wk_show["Volume (hl)"].round(2)
            _df_wk_show = pd.concat(
                [
                    _df_wk_show,
                    pd.DataFrame([{
                        "Semaine": "TOTAL",
                        "Volume (hl)": round(_tot_hl_wk, 2),
                        "Poids (%)": 100.0 if _tot_hl_wk > 0 else 0.0,
                    }]),
                ],
                ignore_index=True,
            )
            # Mapping SKU -> (Segment, Marque, Format, Type, Emballage) pour le tableau Segment et la feuille Excel Segments_Marques
            _sku_meta_map = {}
            def _parse_fmt_type_emb(art_lbl: str):
                s_u = str(art_lbl or "").upper().replace("Û", "U")
                emb = classify_format(art_lbl)
                if "VER" in emb.upper():
                    emb_s, typ_s = "VER", "Consigné"
                elif "FUT" in emb.upper() or "FÛT" in emb.upper():
                    emb_s, typ_s = "FÛT", "Consigné"
                elif "PET" in emb.upper():
                    emb_s, typ_s = "PET", "One-way"
                elif "CAN" in emb.upper():
                    emb_s, typ_s = "CAN", "One-way"
                else:
                    emb_s, typ_s = emb, "Autre"
                m_l = re.search(r"(\d+(?:[.,]\d+)?)\s*CL", s_u)
                if m_l:
                    fmt_s = f"{m_l.group(1).replace(',', '.')} cl"
                else:
                    m_ll = re.search(r"(\d+(?:[.,]\d+)?)\s*L\b", s_u)
                    fmt_s = f"{m_ll.group(1).replace(',', '.')} L" if m_ll else "Standard"
                return fmt_s, typ_s, emb_s

            for _row_m in df_sql_src_2027[["nom agence", "Article"]].drop_duplicates().itertuples(index=False):
                _ag_m, _art_m = _row_m
                _ag2_m = _get_ag_code_2d(_ag_m)
                _mag_m = AGENCY_MAGASIN_MAP_2027.get(_ag2_m, "")
                _code_m = _apply_mag_sku_rule_erp(_format_sku_code_erp(_art_m), _mag_m)
                if _code_m:
                    _seg_m, _br_m = classify_segment_brand(_art_m)
                    _fmt_m, _typ_m, _emb_m = _parse_fmt_type_emb(_art_m)
                    _meta_t = (_seg_m, _br_m, _fmt_m, _typ_m, _emb_m)
                    _sku_meta_map[(_mag_m, _code_m)] = _meta_t
                    _sku_meta_map.setdefault(("", _code_m), _meta_t)

            _df_seg_calc = _df_wk[["MAG", "CODE", "Volume (hl)"]].copy()
            _df_seg_calc["Segment"] = [
                _sku_meta_map.get((m, c), _sku_meta_map.get(("", c), ("Autre", "Autre", "Standard", "Autre", "Autre")))[0]
                for m, c in zip(_df_seg_calc["MAG"], _df_seg_calc["CODE"])
            ]
            _df_seg_agg = (
                _df_seg_calc.groupby("Segment", as_index=False)["Volume (hl)"]
                .sum()
                .sort_values("Volume (hl)", ascending=False)
                .reset_index(drop=True)
            )
            _tot_hl_seg = float(_df_seg_agg["Volume (hl)"].sum())
            _df_seg_agg["Mix (%)"] = (
                (_df_seg_agg["Volume (hl)"] / _tot_hl_seg * 100.0).round(2)
                if _tot_hl_seg > 0
                else 0.0
            )
            _df_seg_agg["Volume (hl)"] = _df_seg_agg["Volume (hl)"].round(2)
            _df_seg_show = pd.concat(
                [
                    _df_seg_agg,
                    pd.DataFrame([{
                        "Segment": "TOTAL",
                        "Volume (hl)": round(_tot_hl_seg, 2),
                        "Mix (%)": 100.0 if _tot_hl_seg > 0 else 0.0,
                    }]),
                ],
                ignore_index=True,
            )

            _col_wk_tbl, _col_seg_tbl, _ = st.columns([0.33, 0.34, 0.33])
            with _col_wk_tbl:
                st.dataframe(
                    _df_wk_show,
                    use_container_width=True,
                    hide_index=True,
                    height=min(35 * len(_df_wk_show) + 38, 320),
                    column_config={
                        "Semaine": st.column_config.TextColumn("Semaine", width="small"),
                        "Volume (hl)": st.column_config.NumberColumn("Volume (hl)", format="%.2f", width="small"),
                        "Poids (%)": st.column_config.NumberColumn("Poids (%)", format="%.2f %%", width="small"),
                    },
                )
            with _col_seg_tbl:
                st.dataframe(
                    _df_seg_show,
                    use_container_width=True,
                    hide_index=True,
                    height=min(35 * len(_df_seg_show) + 38, 320),
                    column_config={
                        "Segment": st.column_config.TextColumn("Segment", width="small"),
                        "Volume (hl)": st.column_config.NumberColumn("Volume (hl)", format="%.2f", width="small"),
                        "Mix (%)": st.column_config.NumberColumn("Mix (%)", format="%.2f %%", width="small"),
                    },
                )

        # Export Excel journalier (même style que Export mensuel : 1 onglet par semaine affichée + onglet TXT)
        def _build_prev_journalier_semaines_xlsx(
            df_month_src: pd.DataFrame,
            df_sql_d: pd.DataFrame,
            hl_unit_map: dict,
            wk_mode: str = "Semaine normale",
        ) -> bytes:
            import openpyxl
            from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            _AG_ORDER_WK = [
                ("00", "S1"), ("01", "B1"), ("04", "F1"), ("05", "I1"),
                ("06", "P1"), ("07", "D1"), ("08", "K1"), ("09", "C1"),
                ("11", "A1"), ("12", "E1"), ("03", "V1"), ("18", "Q1"),
                ("19", "H1"), ("21", "J1"), ("23", "M1"), ("24", "R1"),
            ]
            wb_out = openpyxl.Workbook()
            ag_codes_list = [a for a, _ in _AG_ORDER_WK]

            thin_side = Side(style="thin", color="BFBFBF")
            border_thin = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

            fill_cache = {}
            def _fill(hex_c: str):
                h = (hex_c or "FFFFFF").lstrip("#").upper()
                if h not in fill_cache:
                    fill_cache[h] = PatternFill(start_color=h, end_color=h, fill_type="solid")
                return fill_cache[h]

            font_cache = {}
            def _font(hex_c: str = "000000", bold: bool = False, size: int = 9):
                k = ((hex_c or "000000").lstrip("#").upper(), bold, size)
                if k not in font_cache:
                    font_cache[k] = Font(name="Calibri", size=size, bold=bold, color=k[0])
                return font_cache[k]

            align_left = Alignment(horizontal="left", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            align_center = Alignment(horizontal="center", vertical="center")

            fill_red = _fill("FF0000")
            fill_peach = _fill("FBE2D5")
            fill_grey = _fill("D9D9D9")
            font_white_b = _font("FFFFFF", bold=True, size=9)
            font_black_b = _font("000000", bold=True, size=9)

            _tpl_alias = {"161B": "161XLBB", "222WORB": "222WOBB", "282WORB": "282WOBB"}
            _MAJOR_SEGMENTS = {"BIERES", "2-BG", "3-EAUX", "Alcomix", "7-VIN"}
            _MID_GROUPS = {"THB", "Total Gold", "Caprice"}

            def _zero_vec():
                return [0.0] * 16

            def _add_vec(dst, src_v):
                for _i in range(16):
                    dst[_i] += src_v[_i]

            _tpl_rows_ref = _NOM_MOIS_TEMPLATE_ROWS
            if df_sql_d.empty:
                ws_empty = wb_out.active
                ws_empty.title = "S1"
                ws_txt = wb_out.create_sheet(title="TXT")
                headers_txt = [None, "AG", None, "ANN", None, "MOIS", None, "MAG", None, "DATE", None, "CODE", None, "COLS", None]
                for c_i, h_v in enumerate(headers_txt, start=1):
                    if h_v is not None:
                        ch = ws_txt.cell(1, c_i, h_v)
                        ch.fill = _fill("FFFF00")
                        ch.font = font_black_b
                        ch.alignment = align_center
                buf_e = io.BytesIO()
                wb_out.save(buf_e)
                return buf_e.getvalue()

            # Prépare les semaines à partir des lignes journalières filtrées (exactement les mêmes que le tableau Semaine)
            df_w = df_sql_d[["AG", "ANN", "MOIS", "MAG", "DATE", "CODE", "COLS"]].copy()
            dt_p = pd.to_datetime(df_w["DATE"], format="%d/%m/%y", errors="coerce")
            iso_c = dt_p.dt.isocalendar()
            _iy_r = iso_c["year"].astype(int)
            _iw_r = iso_c["week"].astype(int)
            if wk_mode == "Semaine normale":
                df_w["_iso_y"] = np.where(_iy_r < 2027, 2027, _iy_r)
                df_w["_iso_w"] = np.where(_iy_r < 2027, 1, np.where(_iy_r == 2027, _iw_r + 1, _iw_r))
            else:
                df_w["_iso_y"] = _iy_r
                df_w["_iso_w"] = _iw_r
            df_w["_hl_u"] = [
                hl_unit_map.get((m, c), hl_unit_map.get(("", c), 0.0))
                for m, c in zip(df_w["MAG"], df_w["CODE"])
            ]
            df_w["_cols_f"] = df_w["COLS"].astype(float)
            df_w["_hl_f"] = df_w["_cols_f"] * df_w["_hl_u"]
            df_w["_code_key"] = [_tpl_alias.get(c, c) for c in df_w["CODE"].astype(str)]

            # SKUs actifs sur la période / année 2027
            active_skus = set(df_w["_code_key"].unique())
            tpl_sku_codes = {row[1] for row in _tpl_rows_ref if row[0] == "sku"}

            # Extra SKUs éventuels absents du template
            extra_skus = {}
            if not df_month_src.empty:
                for _art_r, _hl_r in df_month_src[["Article", "Contenance_hl"]].drop_duplicates().itertuples(index=False):
                    if _hl_r is None or pd.isna(_hl_r) or float(_hl_r) <= 0:
                        continue
                    _ce = _tpl_alias.get(_format_sku_code_erp(_art_r), _format_sku_code_erp(_art_r))
                    if _ce in active_skus and _ce not in tpl_sku_codes and _ce not in extra_skus:
                        _s = str(_art_r or "").strip()
                        extra_skus[_ce] = (_s.split("-", 1)[1].strip() if "-" in _s else _s, float(_hl_r))

            # Agrégation par (iso_y, iso_w, code_key, ag2)
            df_agg_wk = (
                df_w.groupby(["_iso_y", "_iso_w", "_code_key", "AG"], as_index=False)[["_cols_f", "_hl_f"]]
                .sum()
            )
            weeks_ordered = (
                df_w[["_iso_y", "_iso_w"]]
                .drop_duplicates()
                .sort_values(["_iso_y", "_iso_w"])
                .itertuples(index=False, name=None)
            )
            weeks_ordered = list(weeks_ordered)
            # Date de début de chaque semaine affichée (pour l'en-tête PV)
            wk_min_date = df_w.assign(_dt=dt_p).groupby(["_iso_y", "_iso_w"])["_dt"].min().to_dict()
            # Dict rapide (y, w) -> ({(code_key, ag2): cols}, {(code_key, ag2): hl}, tot_c, tot_h)
            wk_data = {}
            for row_a in df_agg_wk.itertuples(index=False):
                yk, wk_n, ck, ag2_v, cf, hf = row_a
                bucket = wk_data.setdefault((yk, wk_n), [{}, {}, 0.0, 0.0])
                ag_k = str(ag2_v).zfill(2)
                bucket[0][(ck, ag_k)] = bucket[0].get((ck, ag_k), 0.0) + float(cf)
                bucket[1][(ck, ag_k)] = bucket[1].get((ck, ag_k), 0.0) + float(hf)
                bucket[2] += float(cf)
                bucket[3] += float(hf)

            for idx_w, (iso_y, iso_w) in enumerate(weeks_ordered):
                sheet_title = f"S{iso_w}" if iso_y == 2027 else f"S{iso_w}_{iso_y}"
                sheet_title = sheet_title[:31]
                ws_w = wb_out.active if idx_w == 0 else wb_out.create_sheet(title=sheet_title)
                ws_w.title = sheet_title

                vals_cols, vals_hl, tot_cols_w, tot_hl_w = wk_data.get((iso_y, iso_w), [{}, {}, 0.0, 0.0])
                pv_lbl = f"PV_{iso_w:02d}"
                dt_wk_start = wk_min_date.get((iso_y, iso_w))
                dt_wk_str = dt_wk_start.strftime("%d/%m/%Y") if pd.notna(dt_wk_start) else ""

                # En-têtes Lignes 1 à 3 (même style que Export mensuel)
                ws_w.cell(1, 1, "PV").fill = fill_peach
                ws_w.cell(1, 1).font = font_black_b
                ws_w.cell(1, 1).alignment = align_center
                ws_w.cell(1, 2, dt_wk_str).fill = fill_peach
                ws_w.cell(1, 2).font = font_black_b
                ws_w.cell(1, 2).alignment = align_center

                ws_w.cell(1, 21, "PV").fill = fill_peach
                ws_w.cell(1, 21).font = font_black_b
                ws_w.cell(1, 21).alignment = align_center
                ws_w.cell(1, 22, tot_hl_w).fill = fill_peach
                ws_w.cell(1, 22).font = font_black_b
                ws_w.cell(1, 22).number_format = "#,##0"
                ws_w.cell(1, 22).alignment = align_right

                ws_w.cell(2, 1, "COLS").fill = fill_red
                ws_w.cell(2, 1).font = font_white_b
                ws_w.cell(2, 1).alignment = align_center
                ws_w.cell(2, 2, pv_lbl).fill = fill_red
                ws_w.cell(2, 2).font = font_white_b
                ws_w.cell(2, 2).alignment = align_center

                ws_w.cell(2, 21, "HECTO").fill = fill_red
                ws_w.cell(2, 21).font = font_white_b
                ws_w.cell(2, 21).alignment = align_center
                ws_w.cell(2, 22, pv_lbl).fill = fill_red
                ws_w.cell(2, 22).font = font_white_b
                ws_w.cell(2, 22).alignment = align_center

                ws_w.cell(3, 1, int(iso_y)).fill = fill_red
                ws_w.cell(3, 1).font = font_white_b
                ws_w.cell(3, 1).alignment = align_center
                ws_w.cell(3, 2, int(iso_w)).fill = fill_red
                ws_w.cell(3, 2).font = font_white_b
                ws_w.cell(3, 2).alignment = align_center
                ws_w.cell(3, 19, "total").font = font_black_b
                ws_w.cell(3, 19).alignment = align_center

                ws_w.cell(3, 21, int(iso_y)).fill = fill_red
                ws_w.cell(3, 21).font = font_white_b
                ws_w.cell(3, 21).alignment = align_center
                ws_w.cell(3, 22, int(iso_w)).fill = fill_red
                ws_w.cell(3, 22).font = font_white_b
                ws_w.cell(3, 22).alignment = align_center
                ws_w.cell(3, 39, "total").font = font_black_b
                ws_w.cell(3, 39).alignment = align_center

                for i_ag, (ag_c, mag_c) in enumerate(_AG_ORDER_WK):
                    for base_c in (3 + i_ag, 23 + i_ag):
                        c_r1 = ws_w.cell(1, base_c, ag_c)
                        c_r1.fill = fill_red
                        c_r1.font = font_white_b
                        c_r1.alignment = align_center
                        c_r2 = ws_w.cell(2, base_c, mag_c)
                        c_r2.fill = fill_peach
                        c_r2.font = font_black_b
                        c_r2.alignment = align_center
                        c_r3 = ws_w.cell(3, base_c, int(ag_c) if base_c < 20 else ag_c)
                        c_r3.fill = fill_peach
                        c_r3.font = font_black_b
                        c_r3.alignment = align_center

                brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
                mid_c, mid_h, mid_cnt = _zero_vec(), _zero_vec(), 0
                seg_c, seg_h, seg_cnt = _zero_vec(), _zero_vec(), 0
                grand_c, grand_h = _zero_vec(), _zero_vec()
                cur_row = 4

                def _write_sum_row_w(r_idx, lbl_txt, vec_c, vec_h, fill_a, fill_b, fill_c, font_c):
                    ws_w.cell(r_idx, 1, None).fill = _fill(fill_a)
                    ws_w.cell(r_idx, 1).border = border_thin
                    cb = ws_w.cell(r_idx, 2, lbl_txt)
                    cb.fill = _fill(fill_b)
                    cb.font = _font(font_c, bold=True)
                    cb.alignment = align_left
                    cb.border = border_thin
                    ws_w.cell(r_idx, 21, "").fill = _fill(fill_a)
                    ws_w.cell(r_idx, 21).border = border_thin
                    cb2 = ws_w.cell(r_idx, 22, lbl_txt)
                    cb2.fill = _fill(fill_b)
                    cb2.font = _font(font_c, bold=True)
                    cb2.alignment = align_left
                    cb2.border = border_thin
                    f_obj = _fill(fill_c)
                    fn_obj = _font(font_c, bold=True)
                    for i_ag in range(16):
                        cc = ws_w.cell(r_idx, 3 + i_ag, float(vec_c[i_ag]))
                        cc.fill = f_obj; cc.font = fn_obj; cc.number_format = "#,##0"; cc.alignment = align_right; cc.border = border_thin
                        ch = ws_w.cell(r_idx, 23 + i_ag, float(vec_h[i_ag]))
                        ch.fill = f_obj; ch.font = fn_obj; ch.number_format = "#,##0"; ch.alignment = align_right; ch.border = border_thin
                    ct1 = ws_w.cell(r_idx, 19, float(sum(vec_c)))
                    ct1.fill = f_obj; ct1.font = fn_obj; ct1.number_format = "#,##0"; ct1.alignment = align_right; ct1.border = border_thin
                    ct2 = ws_w.cell(r_idx, 39, float(sum(vec_h)))
                    ct2.fill = f_obj; ct2.font = fn_obj; ct2.number_format = "#,##0"; ct2.alignment = align_right; ct2.border = border_thin

                for spec in _tpl_rows_ref:
                    rtype, code_erp, lbl, hl_u, fa, fb, fc, fnt_c, b_flag = spec
                    if rtype == "sku":
                        if code_erp not in active_skus:
                            continue
                        ws_w.cell(cur_row, 1, code_erp).fill = _fill(fa)
                        ws_w.cell(cur_row, 1).font = _font(fnt_c, bold=b_flag)
                        ws_w.cell(cur_row, 1).border = border_thin
                        cb = ws_w.cell(cur_row, 2, lbl)
                        cb.fill = _fill(fb); cb.font = _font(fnt_c, bold=b_flag); cb.alignment = align_left; cb.border = border_thin
                        cf = ws_w.cell(cur_row, 20, hl_u)
                        cf.number_format = "0.0000"; cf.alignment = align_right; cf.font = _font("000000", bold=False)
                        ws_w.cell(cur_row, 21, code_erp).fill = _fill(fa)
                        ws_w.cell(cur_row, 21).font = _font(fnt_c, bold=b_flag)
                        ws_w.cell(cur_row, 21).border = border_thin
                        cb2 = ws_w.cell(cur_row, 22, lbl)
                        cb2.fill = _fill(fb); cb2.font = _font(fnt_c, bold=b_flag); cb2.alignment = align_left; cb2.border = border_thin
                        f_obj = _fill(fc); fn_obj = _font(fnt_c, bold=b_flag)
                        row_vc, row_vh = _zero_vec(), _zero_vec()
                        for i_ag, ag_c in enumerate(ag_codes_list):
                            vc = float(vals_cols.get((code_erp, ag_c), 0.0))
                            vh = float(vals_hl.get((code_erp, ag_c), 0.0))
                            row_vc[i_ag] = vc; row_vh[i_ag] = vh
                            cc = ws_w.cell(cur_row, 3 + i_ag, vc)
                            cc.fill = f_obj; cc.font = fn_obj; cc.number_format = "#,##0"; cc.alignment = align_right; cc.border = border_thin
                            ch = ws_w.cell(cur_row, 23 + i_ag, vh)
                            ch.fill = f_obj; ch.font = fn_obj; ch.number_format = "#,##0"; ch.alignment = align_right; ch.border = border_thin
                        ct1 = ws_w.cell(cur_row, 19, float(sum(row_vc)))
                        ct1.fill = f_obj; ct1.font = _font(fnt_c, bold=True); ct1.number_format = "#,##0"; ct1.alignment = align_right; ct1.border = border_thin
                        ct2 = ws_w.cell(cur_row, 39, float(sum(row_vh)))
                        ct2.fill = f_obj; ct2.font = _font(fnt_c, bold=True); ct2.number_format = "#,##0"; ct2.alignment = align_right; ct2.border = border_thin
                        _add_vec(brand_c, row_vc); _add_vec(brand_h, row_vh); brand_cnt += 1
                        _add_vec(mid_c, row_vc);   _add_vec(mid_h, row_vh);   mid_cnt += 1
                        _add_vec(seg_c, row_vc);   _add_vec(seg_h, row_vh);   seg_cnt += 1
                        _add_vec(grand_c, row_vc); _add_vec(grand_h, row_vh)
                        cur_row += 1
                    elif rtype == "sub":
                        if lbl in _MAJOR_SEGMENTS:
                            if seg_cnt > 0:
                                _write_sum_row_w(cur_row, lbl, seg_c, seg_h, fa, fb, fc, fnt_c)
                                cur_row += 1
                            seg_c, seg_h, seg_cnt = _zero_vec(), _zero_vec(), 0
                            mid_c, mid_h, mid_cnt = _zero_vec(), _zero_vec(), 0
                            brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
                        elif lbl in _MID_GROUPS:
                            if mid_cnt > 0:
                                _write_sum_row_w(cur_row, lbl, mid_c, mid_h, fa, fb, fc, fnt_c)
                                cur_row += 1
                            mid_c, mid_h, mid_cnt = _zero_vec(), _zero_vec(), 0
                            brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
                        else:
                            if brand_cnt > 0:
                                _write_sum_row_w(cur_row, lbl, brand_c, brand_h, fa, fb, fc, fnt_c)
                                cur_row += 1
                            brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
                    elif rtype == "grand":
                        for ex_code in sorted(extra_skus.keys()):
                            ex_lbl, ex_hl = extra_skus[ex_code]
                            ws_w.cell(cur_row, 1, ex_code).fill = fill_grey; ws_w.cell(cur_row, 1).border = border_thin
                            ws_w.cell(cur_row, 2, ex_lbl).fill = fill_grey; ws_w.cell(cur_row, 2).border = border_thin
                            ws_w.cell(cur_row, 20, ex_hl).number_format = "0.0000"
                            ws_w.cell(cur_row, 21, ex_code).fill = fill_grey; ws_w.cell(cur_row, 21).border = border_thin
                            ws_w.cell(cur_row, 22, ex_lbl).fill = fill_grey; ws_w.cell(cur_row, 22).border = border_thin
                            row_vc, row_vh = _zero_vec(), _zero_vec()
                            for i_ag, ag_c in enumerate(ag_codes_list):
                                vc = float(vals_cols.get((ex_code, ag_c), 0.0))
                                vh = float(vals_hl.get((ex_code, ag_c), 0.0))
                                row_vc[i_ag] = vc; row_vh[i_ag] = vh
                                cc = ws_w.cell(cur_row, 3 + i_ag, vc)
                                cc.fill = fill_grey; cc.number_format = "#,##0"; cc.alignment = align_right; cc.border = border_thin
                                ch = ws_w.cell(cur_row, 23 + i_ag, vh)
                                ch.fill = fill_grey; ch.number_format = "#,##0"; ch.alignment = align_right; ch.border = border_thin
                            ct1 = ws_w.cell(cur_row, 19, float(sum(row_vc)))
                            ct1.fill = fill_grey; ct1.font = _font("000000", bold=True); ct1.number_format = "#,##0"; ct1.alignment = align_right; ct1.border = border_thin
                            ct2 = ws_w.cell(cur_row, 39, float(sum(row_vh)))
                            ct2.fill = fill_grey; ct2.font = _font("000000", bold=True); ct2.number_format = "#,##0"; ct2.alignment = align_right; ct2.border = border_thin
                            _add_vec(grand_c, row_vc); _add_vec(grand_h, row_vh)
                            cur_row += 1
                        _write_sum_row_w(cur_row, f"Grand Total {sheet_title}", grand_c, grand_h, fa, fb, fc, fnt_c)
                        cur_row += 1

                ws_w.column_dimensions["A"].width = 12
                ws_w.column_dimensions["B"].width = 33
                ws_w.column_dimensions["S"].width = 13
                ws_w.column_dimensions["T"].width = 8
                ws_w.column_dimensions["U"].width = 12
                ws_w.column_dimensions["V"].width = 33
                ws_w.column_dimensions["AM"].width = 13
                for i_ag in range(16):
                    ws_w.column_dimensions[get_column_letter(3 + i_ag)].width = 11
                    ws_w.column_dimensions[get_column_letter(23 + i_ag)].width = 10
                ws_w.freeze_panes = "C4"

            # Onglet Segments_Marques (Segment, Marque, Code Article, SKU, Format, Type, Emballage, Volume cols, Volume hl, Mix %)
            ws_sm = wb_out.create_sheet(title="Segments_Marques")
            _sm_headers = ["Segment", "Marque", "Code Article", "SKU", "Format", "Type", "Emballage", "Volume (cols)", "Volume (hl)", "Mix (%)"]
            _sm_fill_hdr = _fill("0B2B26")
            _sm_fill_alt = _fill("F2F7F5")
            _sm_fill_tot = _fill("002060")
            for _ci, _hv in enumerate(_sm_headers, start=1):
                _ch = ws_sm.cell(1, _ci, _hv)
                _ch.fill = _sm_fill_hdr
                _ch.font = font_white_b
                _ch.alignment = align_center if _ci >= 5 else align_left
                _ch.border = border_thin

            # Libellé canonique unique par Code Article (évite les doublons WOBB/WORB et XLBB/161B)
            _CANONICAL_SM_LABELS = {
                "222WOBB": ("BG", "World Cola", "World Cola 100cl WOCO VER", "100 cl", "Consigné", "VER"),
                "222WORB": ("BG", "World Cola", "World Cola 100cl VER", "100 cl", "Consigné", "VER"),
                "282WOBB": ("BG", "World Cola", "World Cola 30cl WOCO VER", "30 cl", "Consigné", "VER"),
                "282WORB": ("BG", "World Cola", "World Cola 30cl VER", "30 cl", "Consigné", "VER"),
                "161XLBB": ("BG", "XXL", "XXL 30cl BOB VER", "30 cl", "Consigné", "VER"),
                "161B": ("BG", "XXL", "XXL 30cl VER", "30 cl", "Consigné", "VER"),
            }
            _meta_lookup_sm = dict(_CANONICAL_SM_LABELS)
            if not df_month_src.empty:
                for _ag_sm, _art_sm in df_month_src[["nom agence", "Article"]].drop_duplicates().itertuples(index=False):
                    _ag2_sm = _get_ag_code_2d(_ag_sm)
                    _mag_sm = AGENCY_MAGASIN_MAP_2027.get(_ag2_sm, "")
                    _code_sm = _apply_mag_sku_rule_erp(_format_sku_code_erp(_art_sm), _mag_sm)
                    if _code_sm and _code_sm not in _meta_lookup_sm:
                        _sg_sm, _br_sm = classify_segment_brand(_art_sm)
                        _art_str = str(_art_sm or "").strip()
                        _sku_lbl = _art_str.split("-", 1)[1].strip() if "-" in _art_str else _art_str
                        _s_u = _art_str.upper().replace("Û", "U")
                        _emb_raw = classify_format(_art_sm)
                        if "VER" in _emb_raw.upper():
                            _emb_s, _typ_s = "VER", "Consigné"
                        elif "FUT" in _emb_raw.upper() or "FÛT" in _emb_raw.upper():
                            _emb_s, _typ_s = "FÛT", "Consigné"
                        elif "PET" in _emb_raw.upper():
                            _emb_s, _typ_s = "PET", "One-way"
                        elif "CAN" in _emb_raw.upper():
                            _emb_s, _typ_s = "CAN", "One-way"
                        else:
                            _emb_s, _typ_s = _emb_raw, "Autre"
                        _m_cl = re.search(r"(\d+(?:[.,]\d+)?)\s*CL", _s_u)
                        if _m_cl:
                            _fmt_s = f"{_m_cl.group(1).replace(',', '.')} cl"
                        else:
                            _m_l = re.search(r"(\d+(?:[.,]\d+)?)\s*L\b", _s_u)
                            _fmt_s = f"{_m_l.group(1).replace(',', '.')} L" if _m_l else "Standard"
                        _meta_lookup_sm[_code_sm] = (_sg_sm, _br_sm, _sku_lbl, _fmt_s, _typ_s, _emb_s)

            _sm_rows = []
            for _m_v, _c_v, _cf_v, _hf_v in df_w[["MAG", "CODE", "_cols_f", "_hl_f"]].itertuples(index=False):
                _c_str = str(_c_v)
                _mt = _meta_lookup_sm.get(_c_str, ("Autre", "Autre", _c_str, "Standard", "Autre", "Autre"))
                _sm_rows.append((_mt[0], _mt[1], _c_str, _mt[2], _mt[3], _mt[4], _mt[5], float(_cf_v), float(_hf_v)))
            if _sm_rows:
                _df_sm = (
                    pd.DataFrame(_sm_rows, columns=["Segment", "Marque", "Code Article", "SKU", "Format", "Type", "Emballage", "Volume (cols)", "Volume (hl)"])
                    .groupby(["Segment", "Marque", "Code Article", "SKU", "Format", "Type", "Emballage"], as_index=False)[["Volume (cols)", "Volume (hl)"]]
                    .sum()
                    .sort_values(["Segment", "Marque", "Volume (hl)"], ascending=[True, True, False])
                    .reset_index(drop=True)
                )
                _tot_cols_sm = float(_df_sm["Volume (cols)"].sum())
                _tot_hl_sm = float(_df_sm["Volume (hl)"].sum())
                for _ri, _rec in enumerate(_df_sm.itertuples(index=False), start=2):
                    _sg_v, _br_v, _cd_v, _sk_v, _fm_v, _ty_v, _em_v, _vc_v, _vh_v = _rec
                    _mix_v = (_vh_v / _tot_hl_sm) if _tot_hl_sm > 0 else 0.0
                    _vals = [_sg_v, _br_v, _cd_v, _sk_v, _fm_v, _ty_v, _em_v, round(_vc_v, 0), round(_vh_v, 2), _mix_v]
                    _rf = _sm_fill_alt if (_ri % 2 == 1) else _fill("FFFFFF")
                    for _ci, _val in enumerate(_vals, start=1):
                        _cell = ws_sm.cell(_ri, _ci, _val)
                        _cell.fill = _rf
                        _cell.font = _font("000000", bold=False, size=9)
                        _cell.border = border_thin
                        if _ci == 8:
                            _cell.number_format = "#,##0"
                            _cell.alignment = align_right
                        elif _ci == 9:
                            _cell.number_format = "#,##0.00"
                            _cell.alignment = align_right
                        elif _ci == 10:
                            _cell.number_format = "0.00%"
                            _cell.alignment = align_right
                        elif _ci in (5, 6, 7):
                            _cell.alignment = align_center
                        else:
                            _cell.alignment = align_left
                _tr = len(_df_sm) + 2
                _tot_vals = ["TOTAL", "", "", "", "", "", "", round(_tot_cols_sm, 0), round(_tot_hl_sm, 2), 1.0 if _tot_hl_sm > 0 else 0.0]
                for _ci, _val in enumerate(_tot_vals, start=1):
                    _cell = ws_sm.cell(_tr, _ci, _val)
                    _cell.fill = _sm_fill_tot
                    _cell.font = font_white_b
                    _cell.border = border_thin
                    if _ci == 8:
                        _cell.number_format = "#,##0"
                        _cell.alignment = align_right
                    elif _ci == 9:
                        _cell.number_format = "#,##0.00"
                        _cell.alignment = align_right
                    elif _ci == 10:
                        _cell.number_format = "0.00%"
                        _cell.alignment = align_right
                    else:
                        _cell.alignment = align_left

            for _ci, _w_c in enumerate([16, 18, 14, 34, 12, 13, 12, 15, 15, 11], start=1):
                ws_sm.column_dimensions[get_column_letter(_ci)].width = _w_c
            ws_sm.freeze_panes = "A2"

            # Onglet TXT (INSERT INTO STR_S_PREVISIONS_VENTES_S VALUES (...))
            ws_txt = wb_out.create_sheet(title="TXT")
            headers_txt = [None, "AG", None, "ANN", None, "MOIS", None, "MAG", None, "DATE", None, "CODE", None, "COLS", None]
            for c_i, h_v in enumerate(headers_txt, start=1):
                if h_v is not None:
                    c_h = ws_txt.cell(1, c_i, h_v)
                    c_h.fill = _fill("FFFF00")
                    c_h.font = font_black_b
                    c_h.alignment = align_center
            prefix_d = "INSERT INTO STR_S_PREVISIONS_VENTES_S VALUES ('A','"
            for ag_v, ann_v, mois_v, mag_v, date_v, code_v, cols_v in df_sql_d[
                ["AG", "ANN", "MOIS", "MAG", "DATE", "CODE", "COLS"]
            ].itertuples(index=False):
                ws_txt.append([
                    prefix_d,
                    str(ag_v),
                    "','",
                    int(ann_v),
                    "','",
                    int(mois_v),
                    "','",
                    str(mag_v),
                    "','",
                    str(date_v),
                    "','",
                    str(code_v),
                    "','",
                    int(cols_v),
                    "');",
                ])

            buf_out = io.BytesIO()
            wb_out.save(buf_out)
            buf_out.seek(0)
            return buf_out.getvalue()

        _wk_cache_key = (
            _dt_start_27.isoformat(),
            _dt_end_27.isoformat(),
            _wk_mode_27,
            len(df_sql_daily_2027),
            int(df_sql_daily_2027["COLS"].sum()) if not df_sql_daily_2027.empty else 0,
        )
        if st.session_state.get("_jour_xlsx_cache_key") != _wk_cache_key:
            st.session_state.pop("_jour_xlsx_cache_bytes", None)
        with _jour_xlsx_slot.container():
            st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
            if "_jour_xlsx_cache_bytes" not in st.session_state:
                if st.button("⚙️ Préparer Excel journalier (.xlsx)", key="btn_gen_tab27_xlsx_jour", use_container_width=True):
                    with st.spinner("Génération de l'Excel journalier (semaines + TXT) en cours..."):
                        st.session_state["_jour_xlsx_cache_bytes"] = _build_prev_journalier_semaines_xlsx(
                            df_sql_src_2027,
                            df_sql_daily_2027,
                            _hl_unit_by_mag_code if not df_sql_daily_2027.empty else {},
                            wk_mode=_wk_mode_27,
                        )
                        st.session_state["_jour_xlsx_cache_key"] = _wk_cache_key
                        st.rerun()
            else:
                st.download_button(
                    label="📥 Télécharger Excel journalier (.xlsx)",
                    data=st.session_state["_jour_xlsx_cache_bytes"],
                    file_name=_fn_xlsx_jour_27,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="dl_tab27_xlsx_jour",
                    use_container_width=True,
                )

        # ==================================================================
        # BLOC 3 : EXPORT MENSUEL (STR_S_PREVISIONS_VENTES)
        # ==================================================================
        TABLE_MOIS_SQL_2027 = "STR_S_PREVISIONS_VENTES"
        _AG_ORDER_NOM_MOIS = [
            ("00", "S1"), ("01", "B1"), ("04", "F1"), ("05", "I1"),
            ("06", "P1"), ("07", "D1"), ("08", "K1"), ("09", "C1"),
            ("11", "A1"), ("12", "E1"), ("03", "V1"), ("18", "Q1"),
            ("19", "H1"), ("21", "J1"), ("23", "M1"), ("24", "R1"),
        ]

        def _fmt_hectos_sql(v: float) -> str:
            s = f"{float(v):.2f}"
            if "." in s:
                s = s.rstrip("0").rstrip(".")
            return s or "0"

        def _build_sql_monthly_2027_df(df_month_src: pd.DataFrame, mois_num_filter: int | None = None) -> pd.DataFrame:
            """Génère la version mensuelle TXT (Agence/Année/Mois/Magasin/Code article/Cols/Hectos, sans titres)."""
            sql_m_cols = ["AG", "ANN", "MOIS", "MAG", "CODE", "COLS", "HECTOS", "HECTOS_STR", "SQL"]
            if df_month_src.empty:
                return pd.DataFrame(columns=sql_m_cols)
            records_m = []
            for m_idx, m_lbl in enumerate(MOIS_LBL, start=1):
                if mois_num_filter is not None and m_idx != mois_num_filter:
                    continue
                if m_lbl not in df_month_src.columns:
                    continue
                mois_str = str(m_idx)
                for row in df_month_src[["nom agence", "Article", "Contenance_hl", m_lbl]].itertuples(index=False):
                    ag_raw, art_raw, hl_unit, vol_hl = row
                    if hl_unit is None or pd.isna(hl_unit) or float(hl_unit) <= 0:
                        continue
                    if vol_hl is None or pd.isna(vol_hl) or float(vol_hl) <= 0:
                        continue
                    vol_hl_f = float(vol_hl)
                    vol_cols_m = int(round(vol_hl_f / float(hl_unit)))
                    if vol_cols_m <= 0:
                        continue
                    ag2 = _get_ag_code_2d(ag_raw)
                    mag = AGENCY_MAGASIN_MAP_2027.get(ag2, "")
                    code_erp = _format_sku_code_erp(art_raw)
                    code_erp = _apply_mag_sku_rule_erp(code_erp, mag)
                    if not code_erp:
                        continue
                    records_m.append((ag2, "2027", mois_str, mag, code_erp, vol_cols_m, vol_hl_f))
            if not records_m:
                return pd.DataFrame(columns=sql_m_cols)
            df_m = (
                pd.DataFrame(records_m, columns=["AG", "ANN", "MOIS", "MAG", "CODE", "COLS", "HECTOS"])
                .groupby(["AG", "ANN", "MOIS", "MAG", "CODE"], as_index=False, sort=False)[["COLS", "HECTOS"]]
                .sum()
            )
            df_m["COLS"] = df_m["COLS"].round(0).astype(int)
            df_m["HECTOS"] = df_m["HECTOS"].round(2)
            df_m["HECTOS_STR"] = df_m["HECTOS"].map(_fmt_hectos_sql)
            df_m["SQL"] = (
                f"INSERT INTO {TABLE_MOIS_SQL_2027} VALUES ('A','"
                + df_m["AG"].astype(str) + "','"
                + df_m["ANN"].astype(str) + "','"
                + df_m["MOIS"].astype(str) + "','"
                + df_m["MAG"].astype(str) + "','"
                + df_m["CODE"].astype(str) + "','"
                + df_m["COLS"].astype(str) + "','"
                + df_m["HECTOS_STR"].astype(str) + "');"
            )
            return df_m[sql_m_cols]

        _NOM_MOIS_FULL_FR = [
            "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
        ]

        def _build_prev_nom_mois_xlsx(
            df_month_src: pd.DataFrame,
            df_sql_m: pd.DataFrame,
            mois_num_filter: int | None = None,
        ) -> bytes:
            """Construit l'extract Excel mensuel fidèle à 'Prév Nom Mois.xlsx' (couleurs, ordre exact, nom d'onglet dynamique)."""
            import openpyxl
            from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            wb_out = openpyxl.Workbook()
            ws_nm = wb_out.active
            ws_nm.title = _NOM_MOIS_FULL_FR[mois_num_filter - 1] if mois_num_filter is not None else "2027"

            months_to_write = [mois_num_filter] if mois_num_filter is not None else list(range(1, 13))
            ag_codes_list = [a for a, _ in _AG_ORDER_NOM_MOIS]
            mag_codes_list = [m for _, m in _AG_ORDER_NOM_MOIS]

            thin_side = Side(style="thin", color="BFBFBF")
            border_thin = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

            fill_cache = {}
            def _fill(hex_c: str):
                h = (hex_c or "FFFFFF").lstrip("#").upper()
                if h not in fill_cache:
                    fill_cache[h] = PatternFill(start_color=h, end_color=h, fill_type="solid")
                return fill_cache[h]

            font_cache = {}
            def _font(hex_c: str = "000000", bold: bool = False, size: int = 9):
                k = ((hex_c or "000000").lstrip("#").upper(), bold, size)
                if k not in font_cache:
                    font_cache[k] = Font(name="Calibri", size=size, bold=bold, color=k[0])
                return font_cache[k]

            align_left = Alignment(horizontal="left", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            align_center = Alignment(horizontal="center", vertical="center")

            fill_red = _fill("FF0000")
            fill_peach = _fill("FBE2D5")
            fill_grey = _fill("D9D9D9")
            font_white_b = _font("FFFFFF", bold=True, size=9)
            font_black_b = _font("000000", bold=True, size=9)

            # Regroupement des données pour le(s) mois sélectionné(s)
            # Pour '2027' (Tous les mois), on cumule les 12 mois dans un seul tableau propre (fidèle au modèle)
            # Pour un mois unique, on affiche ce mois exact.
            vals_cols = {}   # (code_erp, ag2) -> float
            vals_hl = {}     # (code_erp, ag2) -> float
            extra_skus = {}  # code_erp -> (art_lbl, hl_u)
            tot_cols_all = 0.0
            tot_hl_all = 0.0

            tpl_sku_codes = {row[1] for row in _NOM_MOIS_TEMPLATE_ROWS if row[0] == "sku"}
            # Alias pour matcher les variantes 161B/222WORB/282WORB dans les lignes du template
            _tpl_alias = {"161B": "161XLBB", "222WORB": "222WOBB", "282WORB": "282WOBB"}

            # Identifie les SKU actifs sur l'ensemble de l'année 2027 (exclut les SKU disparus/inactifs en 2027)
            active_2027_skus = set()
            for _m_all in MOIS_LBL:
                if _m_all not in df_month_src.columns:
                    continue
                for _r_all in df_month_src[["nom agence", "Article", "Contenance_hl", _m_all]].itertuples(index=False):
                    _ag_a, _art_a, _hlu_a, _vhl_a = _r_all
                    if _hlu_a is None or pd.isna(_hlu_a) or float(_hlu_a) <= 0:
                        continue
                    if _vhl_a is None or pd.isna(_vhl_a) or float(_vhl_a) <= 0:
                        continue
                    _ag2_a = _get_ag_code_2d(_ag_a)
                    _mag_a = AGENCY_MAGASIN_MAP_2027.get(_ag2_a, "")
                    _ce_a = _apply_mag_sku_rule_erp(_format_sku_code_erp(_art_a), _mag_a)
                    active_2027_skus.add(_tpl_alias.get(_ce_a, _ce_a))

            for m_idx in months_to_write:
                m_lbl = MOIS_LBL[m_idx - 1]
                if m_lbl not in df_month_src.columns:
                    continue
                for row in df_month_src[["nom agence", "Article", "Contenance_hl", m_lbl]].itertuples(index=False):
                    ag_raw, art_raw, hl_unit, vol_hl = row
                    if hl_unit is None or pd.isna(hl_unit) or float(hl_unit) <= 0:
                        continue
                    if vol_hl is None or pd.isna(vol_hl) or float(vol_hl) <= 0:
                        continue
                    hl_u = float(hl_unit)
                    v_hl = float(vol_hl)
                    v_cols = v_hl / hl_u
                    ag2 = _get_ag_code_2d(ag_raw)
                    mag = AGENCY_MAGASIN_MAP_2027.get(ag2, "")
                    code_erp = _apply_mag_sku_rule_erp(_format_sku_code_erp(art_raw), mag)
                    # Regroupe sur le code de ligne du template (ex: 161B -> 161XLBB dans le tableau consolidé)
                    code_key = _tpl_alias.get(code_erp, code_erp)
                    vals_cols[(code_key, ag2)] = vals_cols.get((code_key, ag2), 0.0) + v_cols
                    vals_hl[(code_key, ag2)] = vals_hl.get((code_key, ag2), 0.0) + v_hl
                    tot_cols_all += v_cols
                    tot_hl_all += v_hl
                    if code_key not in tpl_sku_codes and code_key not in extra_skus:
                        art_str = str(art_raw or "").strip()
                        art_lbl = art_str.split("-", 1)[1].strip() if "-" in art_str else art_str
                        extra_skus[code_key] = (art_lbl, hl_u)

            pv_lbl = f"PV_{mois_num_filter:02d}" if mois_num_filter is not None else "PV_2027"
            mois_hdr_val = mois_num_filter if mois_num_filter is not None else "ALL"

            # --- En-têtes Lignes 1 à 3 (fidèles à 'Prév Nom Mois.xlsx') ---
            ws_nm.cell(1, 1, "PV").fill = fill_peach
            ws_nm.cell(1, 1).font = font_black_b
            ws_nm.cell(1, 1).alignment = align_center
            ws_nm.cell(1, 2, tot_cols_all).fill = fill_peach
            ws_nm.cell(1, 2).font = font_black_b
            ws_nm.cell(1, 2).number_format = "#,##0"
            ws_nm.cell(1, 2).alignment = align_right

            ws_nm.cell(1, 21, "PV").fill = fill_peach
            ws_nm.cell(1, 21).font = font_black_b
            ws_nm.cell(1, 21).alignment = align_center
            ws_nm.cell(1, 22, tot_hl_all).fill = fill_peach
            ws_nm.cell(1, 22).font = font_black_b
            ws_nm.cell(1, 22).number_format = "#,##0"
            ws_nm.cell(1, 22).alignment = align_right

            ws_nm.cell(2, 1, "COLS").fill = fill_red
            ws_nm.cell(2, 1).font = font_white_b
            ws_nm.cell(2, 1).alignment = align_center
            ws_nm.cell(2, 2, pv_lbl).fill = fill_red
            ws_nm.cell(2, 2).font = font_white_b
            ws_nm.cell(2, 2).alignment = align_center

            ws_nm.cell(2, 21, "HECTO").fill = fill_red
            ws_nm.cell(2, 21).font = font_white_b
            ws_nm.cell(2, 21).alignment = align_center
            ws_nm.cell(2, 22, pv_lbl).fill = fill_red
            ws_nm.cell(2, 22).font = font_white_b
            ws_nm.cell(2, 22).alignment = align_center

            ws_nm.cell(3, 1, 2027).fill = fill_red
            ws_nm.cell(3, 1).font = font_white_b
            ws_nm.cell(3, 1).alignment = align_center
            ws_nm.cell(3, 2, mois_hdr_val).fill = fill_red
            ws_nm.cell(3, 2).font = font_white_b
            ws_nm.cell(3, 2).alignment = align_center
            ws_nm.cell(3, 19, "total").font = font_black_b
            ws_nm.cell(3, 19).alignment = align_center

            ws_nm.cell(3, 21, 2027).fill = fill_red
            ws_nm.cell(3, 21).font = font_white_b
            ws_nm.cell(3, 21).alignment = align_center
            ws_nm.cell(3, 22, mois_hdr_val).fill = fill_red
            ws_nm.cell(3, 22).font = font_white_b
            ws_nm.cell(3, 22).alignment = align_center
            ws_nm.cell(3, 39, "total").font = font_black_b
            ws_nm.cell(3, 39).alignment = align_center

            for i_ag, (ag_c, mag_c) in enumerate(_AG_ORDER_NOM_MOIS):
                for base_c in (3 + i_ag, 23 + i_ag):
                    c_r1 = ws_nm.cell(1, base_c, ag_c)
                    c_r1.fill = fill_red
                    c_r1.font = font_white_b
                    c_r1.alignment = align_center
                    c_r2 = ws_nm.cell(2, base_c, mag_c)
                    c_r2.fill = fill_peach
                    c_r2.font = font_black_b
                    c_r2.alignment = align_center
                    c_r3 = ws_nm.cell(3, base_c, int(ag_c) if base_c < 20 else ag_c)
                    c_r3.fill = fill_peach
                    c_r3.font = font_black_b
                    c_r3.alignment = align_center

            # --- Corps : ordre exact + couleurs exactes + valeurs calculées (visibles partout, 0 cellule vide) ---
            _MAJOR_SEGMENTS = {"BIERES", "2-BG", "3-EAUX", "Alcomix", "7-VIN"}
            _MID_GROUPS = {"THB", "Total Gold", "Caprice"}

            def _zero_vec():
                return [0.0] * 16

            def _add_vec(dst, src_v):
                for _i in range(16):
                    dst[_i] += src_v[_i]

            brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
            mid_c, mid_h, mid_cnt = _zero_vec(), _zero_vec(), 0
            seg_c, seg_h, seg_cnt = _zero_vec(), _zero_vec(), 0
            grand_c, grand_h = _zero_vec(), _zero_vec()
            cur_row = 4

            def _write_sum_row(r_idx, lbl_txt, vec_c, vec_h, fill_a, fill_b, fill_c, font_c, bold_flag):
                ws_nm.cell(r_idx, 1, None).fill = _fill(fill_a)
                ws_nm.cell(r_idx, 1).border = border_thin
                cb = ws_nm.cell(r_idx, 2, lbl_txt)
                cb.fill = _fill(fill_b)
                cb.font = _font(font_c, bold=True)
                cb.alignment = align_left
                cb.border = border_thin

                ws_nm.cell(r_idx, 21, "").fill = _fill(fill_a)
                ws_nm.cell(r_idx, 21).border = border_thin
                cb2 = ws_nm.cell(r_idx, 22, lbl_txt)
                cb2.fill = _fill(fill_b)
                cb2.font = _font(font_c, bold=True)
                cb2.alignment = align_left
                cb2.border = border_thin

                f_obj = _fill(fill_c)
                fn_obj = _font(font_c, bold=True)
                for i_ag in range(16):
                    cc = ws_nm.cell(r_idx, 3 + i_ag, float(vec_c[i_ag]))
                    cc.fill = f_obj
                    cc.font = fn_obj
                    cc.number_format = "#,##0"
                    cc.alignment = align_right
                    cc.border = border_thin

                    ch = ws_nm.cell(r_idx, 23 + i_ag, float(vec_h[i_ag]))
                    ch.fill = f_obj
                    ch.font = fn_obj
                    ch.number_format = "#,##0"
                    ch.alignment = align_right
                    ch.border = border_thin

                c_tot_c = ws_nm.cell(r_idx, 19, float(sum(vec_c)))
                c_tot_c.fill = f_obj
                c_tot_c.font = fn_obj
                c_tot_c.number_format = "#,##0"
                c_tot_c.alignment = align_right
                c_tot_c.border = border_thin

                c_tot_h = ws_nm.cell(r_idx, 39, float(sum(vec_h)))
                c_tot_h.fill = f_obj
                c_tot_h.font = fn_obj
                c_tot_h.number_format = "#,##0"
                c_tot_h.alignment = align_right
                c_tot_h.border = border_thin

            for spec in _NOM_MOIS_TEMPLATE_ROWS:
                rtype, code_erp, lbl, hl_u, fa, fb, fc, fnt_c, b_flag = spec
                if rtype == "sku":
                    # Exclut les SKU qui n'existent plus en 2027
                    if code_erp not in active_2027_skus:
                        continue
                    ws_nm.cell(cur_row, 1, code_erp).fill = _fill(fa)
                    ws_nm.cell(cur_row, 1).font = _font(fnt_c, bold=b_flag)
                    ws_nm.cell(cur_row, 1).border = border_thin
                    cb = ws_nm.cell(cur_row, 2, lbl)
                    cb.fill = _fill(fb)
                    cb.font = _font(fnt_c, bold=b_flag)
                    cb.alignment = align_left
                    cb.border = border_thin

                    cf = ws_nm.cell(cur_row, 20, hl_u)
                    cf.number_format = "0.0000"
                    cf.alignment = align_right
                    cf.font = _font("000000", bold=False)

                    ws_nm.cell(cur_row, 21, code_erp).fill = _fill(fa)
                    ws_nm.cell(cur_row, 21).font = _font(fnt_c, bold=b_flag)
                    ws_nm.cell(cur_row, 21).border = border_thin
                    cb2 = ws_nm.cell(cur_row, 22, lbl)
                    cb2.fill = _fill(fb)
                    cb2.font = _font(fnt_c, bold=b_flag)
                    cb2.alignment = align_left
                    cb2.border = border_thin

                    f_obj = _fill(fc)
                    fn_obj = _font(fnt_c, bold=b_flag)
                    row_vc = _zero_vec()
                    row_vh = _zero_vec()
                    for i_ag, ag_c in enumerate(ag_codes_list):
                        vc = float(vals_cols.get((code_erp, ag_c), 0.0))
                        vh = float(vals_hl.get((code_erp, ag_c), 0.0))
                        row_vc[i_ag] = vc
                        row_vh[i_ag] = vh
                        cc = ws_nm.cell(cur_row, 3 + i_ag, vc)
                        cc.fill = f_obj
                        cc.font = fn_obj
                        cc.number_format = "#,##0"
                        cc.alignment = align_right
                        cc.border = border_thin

                        ch = ws_nm.cell(cur_row, 23 + i_ag, vh)
                        ch.fill = f_obj
                        ch.font = fn_obj
                        ch.number_format = "#,##0"
                        ch.alignment = align_right
                        ch.border = border_thin

                    ct1 = ws_nm.cell(cur_row, 19, float(sum(row_vc)))
                    ct1.fill = f_obj
                    ct1.font = _font(fnt_c, bold=True)
                    ct1.number_format = "#,##0"
                    ct1.alignment = align_right
                    ct1.border = border_thin

                    ct2 = ws_nm.cell(cur_row, 39, float(sum(row_vh)))
                    ct2.fill = f_obj
                    ct2.font = _font(fnt_c, bold=True)
                    ct2.number_format = "#,##0"
                    ct2.alignment = align_right
                    ct2.border = border_thin

                    _add_vec(brand_c, row_vc); _add_vec(brand_h, row_vh); brand_cnt += 1
                    _add_vec(mid_c, row_vc);   _add_vec(mid_h, row_vh);   mid_cnt += 1
                    _add_vec(seg_c, row_vc);   _add_vec(seg_h, row_vh);   seg_cnt += 1
                    _add_vec(grand_c, row_vc); _add_vec(grand_h, row_vh)
                    cur_row += 1

                elif rtype == "sub":
                    if lbl in _MAJOR_SEGMENTS:
                        if seg_cnt > 0:
                            _write_sum_row(cur_row, lbl, seg_c, seg_h, fa, fb, fc, fnt_c, True)
                            cur_row += 1
                        seg_c, seg_h, seg_cnt = _zero_vec(), _zero_vec(), 0
                        mid_c, mid_h, mid_cnt = _zero_vec(), _zero_vec(), 0
                        brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
                    elif lbl in _MID_GROUPS:
                        if mid_cnt > 0:
                            _write_sum_row(cur_row, lbl, mid_c, mid_h, fa, fb, fc, fnt_c, True)
                            cur_row += 1
                        mid_c, mid_h, mid_cnt = _zero_vec(), _zero_vec(), 0
                        brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0
                    else:
                        if brand_cnt > 0:
                            _write_sum_row(cur_row, lbl, brand_c, brand_h, fa, fb, fc, fnt_c, True)
                            cur_row += 1
                        brand_c, brand_h, brand_cnt = _zero_vec(), _zero_vec(), 0

                elif rtype == "grand":
                    for ex_code in sorted(extra_skus.keys()):
                        ex_lbl, ex_hl = extra_skus[ex_code]
                        ws_nm.cell(cur_row, 1, ex_code).fill = fill_grey
                        ws_nm.cell(cur_row, 1).border = border_thin
                        ws_nm.cell(cur_row, 2, ex_lbl).fill = fill_grey
                        ws_nm.cell(cur_row, 2).border = border_thin
                        ws_nm.cell(cur_row, 20, ex_hl).number_format = "0.0000"
                        ws_nm.cell(cur_row, 21, ex_code).fill = fill_grey
                        ws_nm.cell(cur_row, 21).border = border_thin
                        ws_nm.cell(cur_row, 22, ex_lbl).fill = fill_grey
                        ws_nm.cell(cur_row, 22).border = border_thin
                        row_vc = _zero_vec()
                        row_vh = _zero_vec()
                        for i_ag, ag_c in enumerate(ag_codes_list):
                            vc = float(vals_cols.get((ex_code, ag_c), 0.0))
                            vh = float(vals_hl.get((ex_code, ag_c), 0.0))
                            row_vc[i_ag] = vc
                            row_vh[i_ag] = vh
                            cc = ws_nm.cell(cur_row, 3 + i_ag, vc)
                            cc.fill = fill_grey
                            cc.number_format = "#,##0"
                            cc.alignment = align_right
                            cc.border = border_thin
                            ch = ws_nm.cell(cur_row, 23 + i_ag, vh)
                            ch.fill = fill_grey
                            ch.number_format = "#,##0"
                            ch.alignment = align_right
                            ch.border = border_thin
                        ct1 = ws_nm.cell(cur_row, 19, float(sum(row_vc)))
                        ct1.fill = fill_grey
                        ct1.font = _font("000000", bold=True)
                        ct1.number_format = "#,##0"
                        ct1.alignment = align_right
                        ct1.border = border_thin
                        ct2 = ws_nm.cell(cur_row, 39, float(sum(row_vh)))
                        ct2.fill = fill_grey
                        ct2.font = _font("000000", bold=True)
                        ct2.number_format = "#,##0"
                        ct2.alignment = align_right
                        ct2.border = border_thin
                        _add_vec(grand_c, row_vc); _add_vec(grand_h, row_vh)
                        cur_row += 1
                    _write_sum_row(cur_row, lbl, grand_c, grand_h, fa, fb, fc, fnt_c, True)
                    cur_row += 1

            # Largeurs de colonnes lisibles
            ws_nm.column_dimensions["A"].width = 12
            ws_nm.column_dimensions["B"].width = 33
            ws_nm.column_dimensions["S"].width = 13
            ws_nm.column_dimensions["T"].width = 8
            ws_nm.column_dimensions["U"].width = 12
            ws_nm.column_dimensions["V"].width = 33
            ws_nm.column_dimensions["AM"].width = 13
            for i_ag in range(16):
                ws_nm.column_dimensions[get_column_letter(3 + i_ag)].width = 11
                ws_nm.column_dimensions[get_column_letter(23 + i_ag)].width = 10
            ws_nm.freeze_panes = "C4"

            # Onglet TXT (colonnes A..O identiques à 'Prév Nom Mois.xlsx')
            ws_txt = wb_out.create_sheet(title="TXT")
            headers_txt = [None, "AG", None, "ANN", None, "MOIS", None, "MAG", None, "CODE", None, "COLS", None, "HECTOS", None]
            for c_i, h_v in enumerate(headers_txt, start=1):
                if h_v is not None:
                    c_h = ws_txt.cell(1, c_i, h_v)
                    c_h.fill = _fill("FFFF00")
                    c_h.font = font_black_b
                    c_h.alignment = align_center
            if not df_sql_m.empty:
                prefix_m = f"INSERT INTO {TABLE_MOIS_SQL_2027} VALUES ('A','"
                for r_i, rec in enumerate(
                    df_sql_m[["AG", "ANN", "MOIS", "MAG", "CODE", "COLS", "HECTOS_STR"]].itertuples(index=False),
                    start=2,
                ):
                    ag_v, ann_v, mois_v, mag_v, code_v, cols_v, hecto_s = rec
                    ws_txt.cell(r_i, 1, prefix_m)
                    ws_txt.cell(r_i, 2, str(ag_v))
                    ws_txt.cell(r_i, 3, "','")
                    ws_txt.cell(r_i, 4, int(ann_v))
                    ws_txt.cell(r_i, 5, "','")
                    ws_txt.cell(r_i, 6, int(mois_v))
                    ws_txt.cell(r_i, 7, "','")
                    ws_txt.cell(r_i, 8, str(mag_v))
                    ws_txt.cell(r_i, 9, "','")
                    ws_txt.cell(r_i, 10, str(code_v))
                    ws_txt.cell(r_i, 11, "','")
                    ws_txt.cell(r_i, 12, int(cols_v))
                    ws_txt.cell(r_i, 13, "','")
                    ws_txt.cell(r_i, 14, str(hecto_s))
                    ws_txt.cell(r_i, 15, "');")

            buf_out = io.BytesIO()
            wb_out.save(buf_out)
            buf_out.seek(0)
            return buf_out.getvalue()

        st.markdown(
            "<div style='margin:18px 0 8px 0; border-top:1px solid rgba(110,255,155,0.28); padding-top:12px;'>"
            "<span style='font-size:1.0rem; font-weight:700; color:#9effbe;'>📆 Export mensuel</span>"
            f"<span style='font-size:0.82rem; color:#9bb8a5; margin-left:8px;'>(Agence / Année / Mois / Magasin / Code / Cols / Hectos — table {TABLE_MOIS_SQL_2027})</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        _mois_options_txt = ["Tous les mois"] + [f"{idx:02d} - {lbl}" for idx, lbl in enumerate(MOIS_LBL, start=1)]
        col_flt_mois_txt, col_dl_txt_mois, col_dl_xlsx_mois = st.columns([1, 1.1, 1.1])
        with col_flt_mois_txt:
            _sel_mois_txt = st.selectbox(
                "Mois à exporter",
                options=_mois_options_txt,
                index=0,
                key="flt_mois_txt_2027",
            )
        _mois_num_sel = None if _sel_mois_txt == "Tous les mois" else int(_sel_mois_txt.split(" - ", 1)[0])
        df_sql_monthly_2027 = _build_sql_monthly_2027_df(df_sql_src_2027, mois_num_filter=_mois_num_sel)
        txt_sql_monthly_2027 = (
            "\r\n".join(df_sql_monthly_2027["SQL"].tolist()) + "\r\n"
            if not df_sql_monthly_2027.empty
            else ""
        )
        _fn_txt_mois = (
            "PV_2027_Mensuel_COLS_HECTOS.txt"
            if _mois_num_sel is None
            else f"PV_2027_M{_mois_num_sel:02d}_COLS_HECTOS.txt"
        )
        _fn_xlsx_mois = (
            "Prev_2027.xlsx"
            if _mois_num_sel is None
            else f"Prev_2027_M{_mois_num_sel:02d}.xlsx"
        )
        _mois_xlsx_key = (
            _mois_num_sel,
            len(df_sql_monthly_2027),
            int(df_sql_monthly_2027["COLS"].sum()) if not df_sql_monthly_2027.empty else 0,
        )
        if st.session_state.get("_mois_xlsx_cache_key") != _mois_xlsx_key:
            st.session_state.pop("_mois_xlsx_cache_bytes", None)
        with col_dl_txt_mois:
            st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
            st.download_button(
                label=f"📥 TXT mensuel ({_sel_mois_txt})",
                data=txt_sql_monthly_2027.encode("utf-8"),
                file_name=_fn_txt_mois,
                mime="text/plain",
                key="dl_tab27_txt_mois",
                use_container_width=True,
            )
        with col_dl_xlsx_mois:
            st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
            if "_mois_xlsx_cache_bytes" not in st.session_state:
                if st.button(
                    f"⚙️ Préparer Excel mensuel ({_sel_mois_txt})",
                    key="btn_gen_tab27_xlsx_mois",
                    use_container_width=True,
                ):
                    with st.spinner(f"Génération de l'Excel mensuel ({_sel_mois_txt}) en cours..."):
                        st.session_state["_mois_xlsx_cache_bytes"] = _build_prev_nom_mois_xlsx(
                            df_sql_src_2027, df_sql_monthly_2027, mois_num_filter=_mois_num_sel
                        )
                        st.session_state["_mois_xlsx_cache_key"] = _mois_xlsx_key
                        st.rerun()
            else:
                st.download_button(
                    label=f"📥 Excel mensuel ({_sel_mois_txt})",
                    data=st.session_state["_mois_xlsx_cache_bytes"],
                    file_name=_fn_xlsx_mois,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="dl_tab27_xlsx_mois",
                    use_container_width=True,
                )
        st.caption(
            f"**{len(df_sql_monthly_2027):,}** lignes pour **{_sel_mois_txt}** "
            f"— `.txt` sans ligne d'en-tête | `.xlsx` avec onglets `Nom du mois` (ou `2027` si tous les mois) et `TXT` conformes au modèle."
        )
    else:
        w_net_cols = [f"W_Net_{w}" for w in week_labels_2027]
        w_rup_cols = [f"W_Rup_{w}" for w in week_labels_2027]
        w_nc_cols = [f"W_NC_{w}" for w in week_labels_2027]

        if not df_27.empty:
            tot_net_w = df_27[w_net_cols].sum()
            tot_rup_w = df_27[w_rup_cols].sum()
            y_net_w = [float(tot_net_w[f"W_Net_{w}"]) for w in week_labels_2027]
            y_rup_w = [float(tot_rup_w[f"W_Rup_{w}"]) for w in week_labels_2027]

            ag_codes_27 = set(df_27["ag_code"].unique())
            sku_codes_27 = set(df_27["sku_code"].unique())

            if has_dp and use_dp_as_real:
                d35_27 = d35[
                    d35["ag_code"].isin(ag_codes_27) & d35["sku_code"].isin(sku_codes_27) & (d35["w_num"] <= 44)
                ].copy()
                r_jan_oct = d35_27.groupby("w_num", as_index=False)["Vtes A hecto"].sum().rename(
                    columns={"Vtes A hecto": "Real_26_w"}
                )
                r_dp_w = (
                    d_dp[d_dp["ag_code"].isin(ag_codes_27) & d_dp["sku_code"].isin(sku_codes_27)]
                    .groupby("w_num", as_index=False)["DP_hl"]
                    .sum()
                    .rename(columns={"DP_hl": "Real_26_w"})
                )
                real_2026_by_w = (
                    pd.concat([r_jan_oct, r_dp_w], ignore_index=True)
                    .groupby("w_num", as_index=False)["Real_26_w"]
                    .sum()
                )
            else:
                d35_27 = d35[d35["ag_code"].isin(ag_codes_27) & d35["sku_code"].isin(sku_codes_27)].copy()
                d35_27["Real_26_w"] = d35_27["Vtes A hecto"]
                r_jan_nov = d35_27.groupby("w_num", as_index=False)["Real_26_w"].sum()
                d_dec_27 = d_dec[d_dec["ag_code"].isin(ag_codes_27) & d_dec["sku_code"].isin(sku_codes_27)].copy()
                r_dec = d_dec_27.groupby("w_num", as_index=False)["PV sem"].sum().rename(columns={"PV sem": "Real_26_w"})
                real_2026_by_w = (
                    pd.concat([r_jan_nov, r_dec], ignore_index=True)
                    .groupby("w_num", as_index=False)["Real_26_w"]
                    .sum()
                )

            real_2026_by_w["week_label"] = real_2026_by_w["w_num"].apply(lambda w: f"S{int(w):02d}-2027")
            df_real_26_align = (
                pd.DataFrame({"week_label": week_labels_2027})
                .merge(real_2026_by_w[["week_label", "Real_26_w"]], on="week_label", how="left")
            )

            _mois_noms_27 = [
                "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
            ]
            _sel_mois_w = st.multiselect(
                "Filtrer le graphe par mois (pour voir les semaines du mois)",
                _mois_noms_27,
                key="filter_2027_week_months",
            )
            if _sel_mois_w:
                _sel_m_nums = {_mois_noms_27.index(m) + 1 for m in _sel_mois_w}
                _keep_idx = []
                for _idx, _row_wm in week_meta_2027.reset_index(drop=True).iterrows():
                    _d0, _d1 = _row_wm["Debut"], _row_wm["Fin"]
                    _cur = _d0
                    _hit = False
                    while _cur <= _d1:
                        if _cur.year == 2027 and _cur.month in _sel_m_nums:
                            _hit = True
                            break
                        _cur += datetime.timedelta(days=1)
                    if _hit:
                        _keep_idx.append(_idx)
            else:
                _keep_idx = list(range(len(week_labels_2027)))

            _w_labels_plot = [week_labels_2027[i] for i in _keep_idx]
            _y_net_plot = [y_net_w[i] for i in _keep_idx]
            _y_rup_plot = [y_rup_w[i] for i in _keep_idx]
            _meta_plot = week_meta_2027.reset_index(drop=True).iloc[_keep_idx].copy()
            _meta_plot["Deb_str"] = _meta_plot["Debut"].apply(lambda d: d.strftime("%d/%m"))
            _meta_plot["Fin_str"] = _meta_plot["Fin"].apply(lambda d: d.strftime("%d/%m"))
            _df_real_plot = df_real_26_align[df_real_26_align["week_label"].isin(_w_labels_plot)].copy()

            fig_2027_w = go.Figure()
            fig_2027_w.add_trace(
                go.Bar(
                    x=_w_labels_plot,
                    y=_y_net_plot,
                    name="Ventes prévues 2027 (nettes)",
                    marker_color="#6EE7B7",
                    customdata=_meta_plot[["Jours_Travailles", "Jours_Feries", "Deb_str", "Fin_str"]].to_numpy(),
                    hovertemplate=(
                        "<b>%{x}</b> (%{customdata[2]} → %{customdata[3]})<br>"
                        "Ventes nettes 2027 : %{y:,.1f} hl<br>"
                        "Jours travaillés : %{customdata[0]} (Fériés : %{customdata[1]})"
                        "<extra></extra>"
                    ),
                )
            )
            fig_2027_w.add_trace(
                go.Bar(
                    x=_w_labels_plot,
                    y=_y_rup_plot,
                    name="Ruptures potentielles 2027",
                    marker_color="#FB7185",
                    hovertemplate="<b>%{x}</b><br>Ruptures est. 2027 : %{y:,.1f} hl<extra></extra>",
                )
            )
            fig_2027_w.add_trace(
                go.Scatter(
                    x=_df_real_plot["week_label"],
                    y=_df_real_plot["Real_26_w"],
                    name="Réalisé 2026 (hl)",
                    mode="lines+markers",
                    line=dict(color="#F59E0B", width=2.5),
                    marker=dict(size=5, color="#F59E0B"),
                    connectgaps=False,
                    hovertemplate="<b>%{x}</b><br>Réalisé 2026 : %{y:,.1f} hl<extra></extra>",
                )
            )
            max_27_bars = max((n + r for n, r in zip(_y_net_plot, _y_rup_plot)), default=1.0)
            max_26_real = (
                float(_df_real_plot["Real_26_w"].max())
                if _df_real_plot["Real_26_w"].notna().any()
                else 0.0
            )
            max_27_w = max(max_27_bars, max_26_real, 1.0)
            _w_title_suffix = f" — {', '.join(_sel_mois_w)}" if _sel_mois_w else ""
            fig_2027_w.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(11, 43, 38, 0.55)",
                plot_bgcolor="rgba(5, 31, 32, 0.72)",
                font=dict(family="Plus Jakarta Sans, sans-serif", color="#F4F7F5"),
                barmode="stack",
                height=440,
                margin=dict(t=80, b=65, l=65, r=25),
                title=f"Répartition hebdomadaire 2027 (calibrée 2026 : jour semaine × intra-mois × pré-fêtes) vs Réalisé 2026{_w_title_suffix}",
                xaxis=dict(title="Semaine 2027", tickangle=-45),
                yaxis=dict(
                    title="Volume (hl)",
                    range=[0, max_27_w * 1.15 if max_27_w > 0 else 10],
                    showgrid=True,
                    gridcolor="rgba(142, 182, 155, 0.14)",
                ),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            fig_2027_w = style_plotly_readable(fig_2027_w)
            st.plotly_chart(fig_2027_w, use_container_width=True)
            prof_info = week_meta_2027.attrs.get("profile_info")
            if prof_info:
                dw = prof_info["dow_weights"]
                iw = prof_info["intra_month_weights"]
                with st.expander(f"📐 Paramètres de répartition hebdomadaire 2027 ({prof_info['source']})", expanded=False):
                    st.caption(
                        f"**Profil Jour (base 1.00)** : Lun `{dw.get(0, 1):.2f}` · Mar `{dw.get(1, 1):.2f}` · "
                        f"Mer `{dw.get(2, 1):.2f}` · Jeu `{dw.get(3, 1):.2f}` · Ven `{dw.get(4, 1):.2f}` · Sam `{dw.get(5, 1):.2f}` | "
                        f"**Intra-Mois** : J01–07 `{iw.get(0, 1):.2f}` · J08–15 `{iw.get(1, 1):.2f}` · "
                        f"J16–23 `{iw.get(2, 1):.2f}` · J24–31 `{iw.get(3, 1):.2f}` | "
                        f"**Pics pré-fêtes 2027** : S12 (Pâques 28 mars, ×1.25) · S25 (Fête Nationale 26 juin, ×1.20)."
                    )

        active_w_cols = w_net_cols if simuler_rup_2027 else w_nc_cols
        rename_w_2027 = {col: w for col, w in zip(active_w_cols, week_labels_2027)}

        df_2027_w_disp = df_27[
            ["nom agence", "Article", "Format", "Segment", "Tx_Rupture_%"]
            + active_w_cols
            + ["Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl", "Vol_2026_hl"]
        ].copy()
        df_2027_w_disp.insert(
            3,
            "Contenance_hl",
            df_2027_w_disp["Article"].apply(lambda a: round(extraire_hl_par_col(a), 6)),
        )

        df_2027_w_disp = df_2027_w_disp.rename(
            columns={
                **rename_w_2027,
                "Baseline_2027_NC_hl": "Total_2027_NC_hl",
                "Prev_2027_Contrainte_hl": "Total_2027_Net_hl",
            }
        ).sort_values("Total_2027_Net_hl" if simuler_rup_2027 else "Total_2027_NC_hl", ascending=False)

        render_sop_table(df_2027_w_disp, max_rows=300)

        buf_2027_w = io.BytesIO()
        with pd.ExcelWriter(buf_2027_w, engine="openpyxl") as writer_27w:
            df_2027_w_disp.to_excel(writer_27w, sheet_name="Previsions_2027_Hebdo", index=False)
            week_meta_2027.to_excel(writer_27w, sheet_name="Calendrier_Jours_Travailles", index=False)
        st.download_button(
            label="📥 Télécharger ce tableau Prévisions 2027 Hebdomadaires (.xlsx)",
            data=buf_2027_w.getvalue(),
            file_name="Previsions_2027_Semaines_Agence_SKU.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_tab27_w_xlsx",
        )

with tab5:
    st.subheader("Carte des Agences — Volumes 2026 vs Prévisions 2027 & Hausse (%)")

    if df_view.empty:
        st.info("Aucune donnée disponible pour la sélection actuelle.")
    else:
        col_m_opt1, col_m_opt2 = st.columns([2.2, 1.2])
        with col_m_opt1:
            mode_vol_2027 = st.radio(
                "Base de volume 2027 affichée sur la carte",
                ["Prévision 2027 Net (Contrainte)", "Prévision 2027 Non Contrainte (Demande brute)"],
                horizontal=True,
                key="map_mode_vol_2027",
            )
        with col_m_opt2:
            show_map_labels = st.checkbox(
                "Afficher les étiquettes sur la carte",
                value=True,
                key="map_show_labels",
            )

        is_net_mode = mode_vol_2027.startswith("Prévision 2027 Net")
        col_2027_target = "Prev_2027_Contrainte_hl" if is_net_mode else "Baseline_2027_NC_hl"

        df_ag_map = (
            df_view.groupby("nom agence", as_index=False)[
                ["Real_2026_hl", "SARR_NC_hl_m", "Baseline_2027_NC_hl", "Prev_2027_Contrainte_hl", "Rup_Total_2026_hl", "Demande_NC_hl"]
            ]
            .sum()
        )
        df_ag_map["DP_Prv_2026_hl"] = df_ag_map["SARR_NC_hl_m"] * 12.0
        df_ag_map["Vol_2026_ref_hl"] = df_ag_map["Real_2026_hl"] if is_net_mode else df_ag_map["DP_Prv_2026_hl"]
        df_ag_map["Vol_2027_hl"] = df_ag_map[col_2027_target]
        df_ag_map["Hausse_hl"] = df_ag_map["Vol_2027_hl"] - df_ag_map["Vol_2026_ref_hl"]
        df_ag_map["Hausse_%"] = np.where(
            df_ag_map["Vol_2026_ref_hl"] > 0,
            (df_ag_map["Vol_2027_hl"] / df_ag_map["Vol_2026_ref_hl"] - 1.0) * 100.0,
            np.nan,
        )
        df_ag_map["Tx_Rupture_2026_%"] = np.where(
            df_ag_map["Demande_NC_hl"] > 0,
            df_ag_map["Rup_Total_2026_hl"] / df_ag_map["Demande_NC_hl"] * 100.0,
            0.0,
        )
        tot_2027_map = df_ag_map["Vol_2027_hl"].sum()
        tot_2026_map = df_ag_map["Vol_2026_ref_hl"].sum()
        df_ag_map["Part_2026_%"] = np.where(
            tot_2026_map > 0,
            df_ag_map["Vol_2026_ref_hl"] / tot_2026_map * 100.0,
            0.0,
        )
        df_ag_map["Part_2027_%"] = np.where(
            tot_2027_map > 0,
            df_ag_map["Vol_2027_hl"] / tot_2027_map * 100.0,
            0.0,
        )

        geo_records = df_ag_map["nom agence"].apply(resolve_agency_geo)
        df_ag_map["Ville"] = geo_records.apply(lambda g: g["ville"] if g else "Non géolocalisée")
        df_ag_map["Region"] = geo_records.apply(lambda g: g["region"] if g else "-")
        df_ag_map["lat"] = geo_records.apply(lambda g: g["lat"] if g else np.nan)
        df_ag_map["lon"] = geo_records.apply(lambda g: g["lon"] if g else np.nan)
        df_ag_map["textpos"] = geo_records.apply(lambda g: g.get("textpos", "top right") if g else "top right")

        df_geo_ok = df_ag_map.dropna(subset=["lat", "lon"]).copy()
        df_geo_missing = df_ag_map[df_ag_map["lat"].isna()]

        mk1, mk2, mk3, mk4 = st.columns(4)
        mk1.metric("Agences cartographiées", f"{len(df_geo_ok)} / {len(df_ag_map)}")
        lbl_2026_map = "Volume 2026 total (hl)" if is_net_mode else "Demand Plan / Prév 2026 (hl)"
        mk2.metric(lbl_2026_map, f"{tot_2026_map:,.0f}".replace(",", " "))
        mk3.metric("Prévision 2027 totale (hl)", f"{tot_2027_map:,.0f}".replace(",", " "))
        glob_growth = (tot_2027_map / tot_2026_map - 1.0) * 100.0 if tot_2026_map > 0 else 0.0
        mk4.metric(
            "Hausse globale 2027 vs 2026",
            f"{glob_growth:+.2f}%",
            f"{tot_2027_map - tot_2026_map:+,.0f} hl".replace(",", " "),
        )

        if not df_geo_missing.empty:
            st.warning(
                "Agences sans coordonnées GPS : "
                + ", ".join(df_geo_missing["nom agence"].tolist())
            )

        if not df_geo_ok.empty:
            max_v27 = max(float(df_geo_ok["Vol_2027_hl"].max()), 1.0)
            sizes = 14.0 + 36.0 * np.sqrt(np.maximum(df_geo_ok["Vol_2027_hl"], 0.0) / max_v27)
            growth_vals = df_geo_ok["Hausse_%"].fillna(0.0)

            def _fmt_vol_k(v):
                if v >= 1000:
                    return f"{v / 1000.0:.1f}k"
                return f"{v:.0f}"

            text_labels = [
                (
                    f"<b>{v}</b> ({part:.1f}%)<br>26: {_fmt_vol_k(v26)} → 27: {_fmt_vol_k(v27)} ({g:+.1f}%)"
                    if pd.notna(g)
                    else f"<b>{v}</b> ({part:.1f}%)<br>26: {_fmt_vol_k(v26)} → 27: {_fmt_vol_k(v27)}"
                )
                for v, v26, v27, g, part in zip(
                    df_geo_ok["Ville"],
                    df_geo_ok["Vol_2026_ref_hl"],
                    df_geo_ok["Vol_2027_hl"],
                    df_geo_ok["Hausse_%"],
                    df_geo_ok["Part_2027_%"],
                )
            ]
            lbl_hover_26 = "Réalisé 2026" if is_net_mode else "Demand Plan / Prév 2026"
            hover_texts = [
                (
                    f"<b>{ag}</b><br>"
                    f"Ville / Région : {ville} ({reg})<br>"
                    f"{lbl_hover_26} : {v26:,.0f} hl (Poids 2026 : {part26:.1f}%)<br>"
                    f"Prévision 2027 : {v27:,.0f} hl (Poids 2027 : {part:.1f}%)<br>"
                    f"Hausse : {hl_diff:+,.0f} hl ({pct_diff:+.2f}%)<br>"
                    f"Rupture 2026 : {rup:.2f}%"
                ).replace(",", " ")
                for ag, ville, reg, v26, v27, hl_diff, pct_diff, part26, part, rup in zip(
                    df_geo_ok["nom agence"],
                    df_geo_ok["Ville"],
                    df_geo_ok["Region"],
                    df_geo_ok["Vol_2026_ref_hl"],
                    df_geo_ok["Vol_2027_hl"],
                    df_geo_ok["Hausse_hl"],
                    df_geo_ok["Hausse_%"].fillna(0.0),
                    df_geo_ok["Part_2026_%"],
                    df_geo_ok["Part_2027_%"],
                    df_geo_ok["Tx_Rupture_2026_%"],
                )
            ]

            fig_mdg = go.Figure(
                go.Scattergeo(
                    lat=df_geo_ok["lat"],
                    lon=df_geo_ok["lon"],
                    mode="markers+text" if show_map_labels else "markers",
                    text=text_labels if show_map_labels else None,
                    textposition=df_geo_ok["textpos"].tolist() if show_map_labels else None,
                    textfont=dict(size=12, color="#FFFFFF"),
                    hovertext=hover_texts,
                    hoverinfo="text",
                    marker=dict(
                        size=sizes,
                        color=growth_vals,
                        colorscale=[
                            [0.0, "#FB7185"],
                            [0.35, "#FBBF24"],
                            [0.65, "#6EE7B7"],
                            [1.0, "#BEF264"],
                        ],
                        cmin=min(-5.0, float(growth_vals.min())),
                        cmax=max(15.0, float(growth_vals.max())),
                        colorbar=dict(
                            title=dict(text="Hausse (%)", font=dict(color="#E6F2EC")),
                            ticksuffix="%",
                            tickfont=dict(color="#E6F2EC"),
                        ),
                        line=dict(width=1.5, color="#051F20"),
                        opacity=0.92,
                    ),
                )
            )
            fig_mdg.update_geos(
                resolution=50,
                scope="africa",
                showcoastlines=True,
                coastlinecolor="#6EE7B7",
                coastlinewidth=1.3,
                showland=True,
                landcolor="#0E3833",
                showocean=True,
                oceancolor="#051F20",
                showcountries=True,
                countrycolor="#8EB69B",
                lataxis_range=[-26.3, -11.2],
                lonaxis_range=[40.8, 53.6],
                bgcolor="#051F20",
            )
            fig_mdg.update_layout(
                title="Implantation des agences à Madagascar (taille = Volume 2027, couleur = Hausse %)",
                height=820,
                margin=dict(l=10, r=10, t=50, b=10),
                paper_bgcolor="#051F20",
                plot_bgcolor="#051F20",
                font=dict(color="#FFFFFF"),
            )
            st.plotly_chart(fig_mdg, use_container_width=True)

with tab6:
    st.subheader("Saisie des volumes 2027 — Nouveaux SKU & Nouveaux Produits")
    st.session_state.setdefault("new_sku_apply_enabled", True)
    st.session_state.setdefault("new_sku_target_mode", "Baseline 2027 Non Contrainte (Demande brute)")
    st.session_state.setdefault("new_sku_overrides_map", dict(DEFAULT_NEW_SKU_VOLUMES_2027))
    st.session_state.setdefault("custom_new_products_2027", [])

    col_ns1, col_ns2, col_ns3 = st.columns([1.4, 1.8, 0.8])
    with col_ns1:
        apply_ns_chk = st.checkbox(
            "Appliquer ces volumes saisis aux prévisions 2027",
            value=bool(st.session_state.get("new_sku_apply_enabled", True)),
            key="chk_apply_new_sku_2027",
        )
    with col_ns2:
        mode_ns_target = st.radio(
            "Cible des volumes saisis",
            ["Baseline 2027 Non Contrainte (Demande brute)", "Prévision 2027 Net (Contrainte)"],
            index=0 if str(st.session_state.get("new_sku_target_mode", "Baseline")).startswith("Baseline") else 1,
            horizontal=True,
            key="radio_new_sku_target_mode",
        )
    with col_ns3:
        if st.button("↺ Réinitialiser défauts", key="btn_reset_new_skus"):
            st.session_state["new_sku_overrides_map"] = dict(DEFAULT_NEW_SKU_VOLUMES_2027)
            st.session_state["custom_new_products_2027"] = []
            st.session_state["new_sku_apply_enabled"] = True
            st.rerun()

    if (
        apply_ns_chk != st.session_state["new_sku_apply_enabled"]
        or mode_ns_target != st.session_state["new_sku_target_mode"]
    ):
        st.session_state["new_sku_apply_enabled"] = apply_ns_chk
        st.session_state["new_sku_target_mode"] = mode_ns_target
        st.rerun()

    hist_codes_ok = get_hist_zero_sku_codes(dh)
    df_ns_scope = df_res_base[df_res_base["Actif_3M"]].copy() if only_active else df_res_base.copy()
    if filter_active_2027_list:
        df_ns_scope = df_ns_scope[
            df_ns_scope["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM)
        ].copy()

    df_ns_agg = (
        df_ns_scope.groupby(["sku_code", "Article", "Format"], as_index=False)[
            ["Real_2026_hl", "Baseline_2027_NC_hl", "Prev_2027_Contrainte_hl"]
        ]
        .sum()
    )
    df_ns_agg["art_norm"] = df_ns_agg["Article"].astype(str).apply(norm_article_name)
    df_ns_agg["Sans_Histo_Pre_2026"] = ~df_ns_agg["sku_code"].isin(hist_codes_ok)
    df_ns_agg["Est_Defaut_Liste"] = df_ns_agg["art_norm"].isin(DEFAULT_NEW_SKU_VOLUMES_2027.keys())
    df_ns_list = df_ns_agg[df_ns_agg["Sans_Histo_Pre_2026"] | df_ns_agg["Est_Defaut_Liste"]].copy()

    base_col_ref = (
        "Baseline_2027_NC_hl"
        if st.session_state["new_sku_target_mode"].startswith("Baseline")
        else "Prev_2027_Contrainte_hl"
    )
    df_ns_list["Volume_Saisi_2027_hl"] = [
        round(
            float(
                st.session_state["new_sku_overrides_map"].get(
                    an,
                    DEFAULT_NEW_SKU_VOLUMES_2027.get(an, ref_v),
                )
            ),
            1,
        )
        for an, ref_v in zip(df_ns_list["art_norm"], df_ns_list[base_col_ref])
    ]
    df_ns_list["Ecart_vs_2026_%"] = np.where(
        df_ns_list["Real_2026_hl"] > 0,
        (df_ns_list["Volume_Saisi_2027_hl"] / df_ns_list["Real_2026_hl"] - 1.0) * 100.0,
        np.nan,
    )
    df_ns_list = df_ns_list.sort_values(
        ["Est_Defaut_Liste", "Volume_Saisi_2027_hl"],
        ascending=[False, False],
    ).reset_index(drop=True)

    df_editor_in = df_ns_list[
        ["Article", "Format", "Real_2026_hl", "Volume_Saisi_2027_hl", "Ecart_vs_2026_%"]
    ].copy()

    # Ajouter les nouveaux produits personnalisés saisis par l'utilisateur
    custom_rows = []
    for item in st.session_state["custom_new_products_2027"]:
        art_c = str(item.get("Article", "")).strip()
        if not art_c:
            continue
        fmt_c = str(item.get("Format", "")).strip() or classify_format(art_c)
        vol_c = round(float(item.get("Volume_2027_hl", 0.0) or 0.0), 1)
        custom_rows.append({
            "Article": art_c,
            "Format": fmt_c,
            "Real_2026_hl": 0.0,
            "Volume_Saisi_2027_hl": vol_c,
            "Ecart_vs_2026_%": np.nan,
        })
    if custom_rows:
        df_editor_in = pd.concat([df_editor_in, pd.DataFrame(custom_rows)], ignore_index=True)

    nk1, nk2, nk3 = st.columns(3)
    nk1.metric("Nouveaux SKU / Produits", f"{len(df_editor_in)}")
    nk2.metric("Réalisé 2026 cumulé (hl)", f"{df_editor_in['Real_2026_hl'].sum():,.1f}".replace(",", " "))
    nk3.metric("Volume saisi 2027 (hl)", f"{df_editor_in['Volume_Saisi_2027_hl'].sum():,.1f}".replace(",", " "))

    st.caption(
        "Modifiez un volume existant ou cliquez sur `+` en bas du tableau pour saisir un nouveau produit 2027 et son volume."
    )

    fmt_options = sorted(
        set(df_res_base["Format"].dropna().astype(str).unique()).union(
            {"VER (Verre consigné)", "PET", "CAN (Canette)", "FUT", "Autre"}
        )
    )
    edited_ns = st.data_editor(
        df_editor_in,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        disabled=["Real_2026_hl", "Ecart_vs_2026_%"],
        column_config={
            "Article": st.column_config.TextColumn("Article", required=True),
            "Format": st.column_config.SelectboxColumn("Format", options=fmt_options, default="CAN (Canette)"),
            "Real_2026_hl": st.column_config.NumberColumn("Réalisé 2026 (hl)", format="%.1f", default=0.0),
            "Volume_Saisi_2027_hl": st.column_config.NumberColumn(
                "Volume 2027 à retenir (hl)",
                min_value=0.0,
                step=10.0,
                format="%.1f",
                default=0.0,
            ),
            "Ecart_vs_2026_%": st.column_config.NumberColumn("Écart vs 2026 (%)", format="%+.2f%%"),
        },
        key="editor_new_skus_2027",
    )

    base_existing_norms = set(df_ns_list["art_norm"].tolist())
    new_map_updated = dict(st.session_state["new_sku_overrides_map"])
    new_custom_list = []
    changed = False

    for _, row_ed in edited_ns.iterrows():
        art_val = str(row_ed.get("Article", "") or "").strip()
        if not art_val or art_val.lower() == "nan":
            continue
        an = norm_article_name(art_val)
        vol_raw = row_ed.get("Volume_Saisi_2027_hl", 0.0)
        v_new = round(float(vol_raw), 1) if pd.notna(vol_raw) else 0.0
        fmt_ed = str(row_ed.get("Format", "") or "").strip() or classify_format(art_val)

        if an in base_existing_norms:
            v_old = new_map_updated.get(an)
            ref_auto = float(df_ns_list.loc[df_ns_list["art_norm"] == an, base_col_ref].iloc[0])
            if v_old is None:
                if an in DEFAULT_NEW_SKU_VOLUMES_2027 or abs(v_new - ref_auto) > 0.15:
                    new_map_updated[an] = v_new
                    changed = True
            elif abs(v_new - float(v_old)) > 1e-2:
                new_map_updated[an] = v_new
                changed = True
        else:
            new_custom_list.append({
                "Article": art_val,
                "Format": fmt_ed,
                "Volume_2027_hl": v_new,
            })

    if new_custom_list != st.session_state["custom_new_products_2027"]:
        changed = True

    if changed:
        st.session_state["new_sku_overrides_map"] = new_map_updated
        st.session_state["custom_new_products_2027"] = new_custom_list
        st.rerun()

with tab_activation:
    st.subheader("Activation / Désactivation des SKU par Agence (2027)")
    st.caption(
        "Cochez une case pour activer le SKU dans l'agence en 2027, ou décochez-la pour le désactiver "
        "(volumes 2027 mis à 0 hl et couple exclu de la vue). Cliquez sur « ✅ Appliquer la sélection » pour enregistrer."
    )

    _df_act_scope = df_res_base[df_res_base["Actif_3M"]].copy() if only_active else df_res_base.copy()
    if filter_active_2027_list:
        _custom_norms_act = {
            norm_article_name(x.get("Article", ""))
            for x in st.session_state.get("custom_new_products_2027", [])
        }
        _df_act_scope = _df_act_scope[
            _df_act_scope["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM | _custom_norms_act)
        ].copy()

    # Inclure aussi les éventuels nouveaux produits personnalisés saisis
    _sku_list_act = sorted(_df_act_scope["Article"].dropna().astype(str).unique().tolist())
    for _cp in st.session_state.get("custom_new_products_2027", []):
        _cp_name = str(_cp.get("Article", "") or "").strip()
        if _cp_name and _cp_name not in _sku_list_act:
            _sku_list_act.append(_cp_name)
    _sku_list_act = sorted(set(_sku_list_act))

    _ag_df_act = (
        df_res_base[["ag_code", "nom agence"]]
        .dropna()
        .drop_duplicates()
        .copy()
    )
    _ag_df_act["ag2"] = _ag_df_act["ag_code"].astype(str).str.extract(r"^(\d{2})")[0].fillna(_ag_df_act["ag_code"].astype(str))
    _ag_df_act = _ag_df_act.sort_values(["ag2", "nom agence"]).drop_duplicates("ag2")
    _ag_pairs_act = list(zip(_ag_df_act["ag2"].tolist(), _ag_df_act["nom agence"].astype(str).tolist()))

    if not _sku_list_act or not _ag_pairs_act:
        st.info("Aucun SKU ou aucune agence disponible pour construire la matrice.")
    else:
        _today_act = datetime.date.today()
        _overrides_act = st.session_state.get("sku_agency_overrides_2027", {})
        _rules_for_mat = st.session_state.get("sku_agency_date_rules_2027", [])
        _mat_ver = st.session_state.setdefault("activation_mat_ver", 0)
        _mat_rows = []
        _nb_active_cells = 0
        _nb_date_overridden = 0
        _nb_total_cells = len(_sku_list_act) * len(_ag_pairs_act)
        for _art in _sku_list_act:
            _row = {"SKU": _art}
            for _ag2, _ag_name in _ag_pairs_act:
                _base_val = bool(is_sku_present_in_agency_2027(_art, _ag2))
                _val = bool(is_sku_agency_active_on_date_2027(_art, _ag2, ref_date=_today_act, date_rules=_rules_for_mat))
                if _val != _base_val:
                    _nb_date_overridden += 1
                _row[_ag_name] = _val
                if _val:
                    _nb_active_cells += 1
            _mat_rows.append(_row)
        _df_mat_act = pd.DataFrame(_mat_rows)
        if _nb_date_overridden > 0:
            st.info(
                f"🔄 **{_nb_date_overridden} cellule(s)** ajustée(s) automatiquement dans la matrice "
                f"selon les intervalles de dates en cours au **{_today_act.strftime('%d/%m/%Y')}**."
            )

        _ak_m1, _ak_m2, _ak_m3, _ak_m4 = st.columns(4)
        _ak_m1.metric("SKU", f"{len(_sku_list_act)}")
        _ak_m2.metric("Agences", f"{len(_ag_pairs_act)}")
        _ak_m3.metric("Couples actifs", f"{_nb_active_cells} / {_nb_total_cells}")
        _ak_m4.metric("Modifications manuelles", f"{len(_overrides_act)}")

        _col_cfg_act = {
            "SKU": st.column_config.TextColumn("SKU", disabled=True, width="large"),
        }
        for _ag2, _ag_name in _ag_pairs_act:
            _col_cfg_act[_ag_name] = st.column_config.CheckboxColumn(
                label=_ag2,
                help=_ag_name,
                default=True,
                width="small",
            )

        with st.form("form_sku_agency_activation_2027", clear_on_submit=False):
            _edited_mat = st.data_editor(
                _df_mat_act,
                use_container_width=True,
                hide_index=True,
                disabled=["SKU"],
                column_config=_col_cfg_act,
                height=560,
                key=f"editor_sku_agency_activation_2027_{_mat_ver}",
            )
            _bc_act1, _bc_act2, _ = st.columns([1.2, 1.3, 3.0])
            _btn_apply_act = _bc_act1.form_submit_button("✅ Appliquer la sélection", type="primary")
            _btn_reset_act = _bc_act2.form_submit_button("↺ Réinitialiser règles par défaut")

        if _btn_apply_act:
            _new_ov = dict(st.session_state.get("sku_agency_overrides_2027", {}))
            for _, _er in _edited_mat.iterrows():
                _art = str(_er["SKU"])
                _anorm = norm_article_name(_art)
                for _ag2, _ag_name in _ag_pairs_act:
                    _checked = bool(_er[_ag_name])
                    _displayed_v = bool(is_sku_agency_active_on_date_2027(_art, _ag2, ref_date=_today_act, date_rules=_rules_for_mat))
                    if _checked == _displayed_v:
                        continue
                    _default_v = bool(is_sku_present_in_agency_2027(_art, _ag2, use_overrides=False))
                    if _checked != _default_v:
                        _new_ov[(_anorm, _ag2)] = _checked
                    else:
                        _new_ov.pop((_anorm, _ag2), None)
            st.session_state["sku_agency_overrides_2027"] = _new_ov
            st.session_state["activation_mat_ver"] = _mat_ver + 1
            st.rerun()

        if _btn_reset_act:
            st.session_state["sku_agency_overrides_2027"] = {}
            st.session_state["activation_mat_ver"] = _mat_ver + 1
            st.rerun()

        _buf_act = io.BytesIO()
        with pd.ExcelWriter(_buf_act, engine="openpyxl") as _w_act:
            _df_mat_act.to_excel(_w_act, sheet_name="Activation_SKU_Agence_2027", index=False)
        st.download_button(
            "📥 Télécharger la matrice Activation SKU × Agence (.xlsx)",
            data=_buf_act.getvalue(),
            file_name="Activation_SKU_Agence_2027.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_activation_sku_ag_xlsx",
        )

        st.markdown("---")
        st.markdown("#### 📅 Intervalles de dates (Désactivation / Réactivation 2026–2027)")
        st.caption(
            "Définissez une période précise (**Date début** → **Date fin**, à partir de 2026) pour désactiver temporairement "
            "un SKU actif ou réactiver un SKU désactivé dans une agence (ou toutes les agences). "
            "Les modifications sont prises en compte dans tous les onglets de l'outil (prorata exact des jours actifs sur 2027)."
        )

        _date_rules_cur = st.session_state.get("sku_agency_date_rules_2027", [])
        if _date_rules_cur:
            _df_dr_init = pd.DataFrame([
                {
                    "Supprimer": False,
                    "SKU": r.get("SKU", _sku_list_act[0]),
                    "Agence": r.get("Agence", "Toutes les agences"),
                    "Action": r.get("Action", "Désactiver"),
                    "Date début": (
                        datetime.date.fromisoformat(r["Date_debut"][:10])
                        if isinstance(r.get("Date_debut"), str)
                        else r.get("Date_debut", datetime.date(2027, 1, 1))
                    ),
                    "Date fin": (
                        datetime.date.fromisoformat(r["Date_fin"][:10])
                        if isinstance(r.get("Date_fin"), str)
                        else r.get("Date_fin", datetime.date(2027, 12, 31))
                    ),
                    "Commentaire": str(r.get("Commentaire", "") or ""),
                }
                for r in _date_rules_cur
            ])
        else:
            _df_dr_init = pd.DataFrame(
                columns=["Supprimer", "SKU", "Agence", "Action", "Date début", "Date fin", "Commentaire"]
            )

        _sku_opts_dr = ["Tous les SKU"] + _sku_list_act
        _ag_opts_dr = ["Toutes les agences"] + [n for _, n in _ag_pairs_act]

        with st.expander("➕ Ajout rapide (sélection multiple régions / agences)", expanded=True):
            _qa1, _qa_r, _qa2, _qa3 = st.columns([1.8, 1.3, 2.0, 1.0])
            _qa_sku = _qa1.selectbox("SKU", options=_sku_opts_dr, index=1 if len(_sku_opts_dr) > 1 else 0, key="qa_dr_sku")
            _qa_reg_opts = ["Toutes les régions"] + REGION_ORDER_SOP
            _qa_regs = _qa_r.multiselect(
                "Régions",
                options=_qa_reg_opts,
                default=["Toutes les régions"],
                key="qa_dr_regs",
            )
            _ag_names_all = [n for _, n in _ag_pairs_act]
            if _qa_regs and "Toutes les régions" not in _qa_regs:
                _ag_names_filt = [n for n in _ag_names_all if get_agency_region_sop(n) in _qa_regs]
            else:
                _ag_names_filt = _ag_names_all
            _qa_ag_opts_cur = ["Toutes les agences"] + _ag_names_filt
            _qa_ags = _qa2.multiselect(
                "Agences (sélection multiple)",
                options=_qa_ag_opts_cur,
                default=["Toutes les agences"],
                help="Sélectionnez une ou plusieurs agences. Si « Toutes les agences » est choisi avec une ou plusieurs régions, toutes les agences de ces régions sont ciblées.",
                key="qa_dr_ags",
            )
            _qa_act = _qa3.selectbox("Action", options=["Désactiver", "Réactiver"], key="qa_dr_act")
            _qa4, _qa5, _qa6, _qa7 = st.columns([1.2, 1.2, 2.0, 1.1])
            _qa_d0 = _qa4.date_input(
                "Date début",
                value=datetime.date.today(),
                min_value=datetime.date(2026, 1, 1),
                max_value=datetime.date(2027, 12, 31),
                format="DD/MM/YYYY",
                key="qa_dr_d0",
            )
            _qa_d1 = _qa5.date_input(
                "Date fin",
                value=datetime.date(2027, 12, 31),
                min_value=datetime.date(2026, 1, 1),
                max_value=datetime.date(2027, 12, 31),
                format="DD/MM/YYYY",
                key="qa_dr_d1",
            )
            _qa_com = _qa6.text_input("Commentaire", value="", key="qa_dr_com")
            _qa7.markdown("<div style='height:1.75rem;'></div>", unsafe_allow_html=True)
            if _qa7.button("➕ Ajouter", type="primary", use_container_width=True, key="qa_dr_add_btn"):
                _d0_s, _d1_s = (_qa_d0, _qa_d1) if _qa_d1 >= _qa_d0 else (_qa_d1, _qa_d0)
                if not _qa_ags or "Toutes les agences" in _qa_ags:
                    if _qa_regs and "Toutes les régions" not in _qa_regs:
                        _target_ags = list(dict.fromkeys(_ag_names_filt))
                    else:
                        _target_ags = ["Toutes les agences"]
                else:
                    _target_ags = list(dict.fromkeys(_qa_ags))
                _cur_list_add = list(st.session_state.get("sku_agency_date_rules_2027", []))
                for _ag_one in _target_ags:
                    _cur_list_add.append({
                        "SKU": _qa_sku,
                        "Agence": _ag_one,
                        "Action": _qa_act,
                        "Date_debut": _d0_s.isoformat(),
                        "Date_fin": _d1_s.isoformat(),
                        "Commentaire": _qa_com.strip(),
                    })
                st.session_state["sku_agency_date_rules_2027"] = _cur_list_add
                st.session_state["activation_mat_ver"] = _mat_ver + 1
                st.rerun()

        with st.form("form_sku_agency_date_rules_2027", clear_on_submit=False):
            _edited_dr = st.data_editor(
                _df_dr_init,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                column_config={
                    "Supprimer": st.column_config.CheckboxColumn("Supprimer", default=False, width="small"),
                    "SKU": st.column_config.SelectboxColumn("SKU", options=_sku_opts_dr, default=_sku_list_act[0], required=True),
                    "Agence": st.column_config.SelectboxColumn("Agence", options=_ag_opts_dr, default="Toutes les agences", required=True),
                    "Action": st.column_config.SelectboxColumn("Action", options=["Désactiver", "Réactiver"], default="Désactiver", required=True),
                    "Date début": st.column_config.DateColumn(
                        "Date début",
                        min_value=datetime.date(2026, 1, 1),
                        max_value=datetime.date(2027, 12, 31),
                        default=datetime.date(2027, 1, 1),
                        format="DD/MM/YYYY",
                        required=True,
                    ),
                    "Date fin": st.column_config.DateColumn(
                        "Date fin",
                        min_value=datetime.date(2026, 1, 1),
                        max_value=datetime.date(2027, 12, 31),
                        default=datetime.date(2027, 12, 31),
                        format="DD/MM/YYYY",
                        required=True,
                    ),
                    "Commentaire": st.column_config.TextColumn("Commentaire", width="large", default=""),
                },
                key="editor_sku_agency_date_rules_2027",
            )
            _bdr1, _bdr2, _ = st.columns([1.3, 1.3, 3.0])
            _btn_apply_dr = _bdr1.form_submit_button("✅ Appliquer les intervalles", type="primary")
            _btn_del_dr = _bdr2.form_submit_button("🗑️ Supprimer la sélection")

        def _extract_date_rules(_df_in, exclude_checked: bool = False):
            _out = []
            for _, _rr in _df_in.iterrows():
                if exclude_checked and bool(_rr.get("Supprimer", False)):
                    continue
                _s_v = str(_rr.get("SKU", "") or "").strip()
                _a_v = str(_rr.get("Agence", "") or "").strip()
                _act_v = str(_rr.get("Action", "Désactiver") or "Désactiver").strip()
                _d0 = _rr.get("Date début")
                _d1 = _rr.get("Date fin")
                if not _s_v or not _a_v or pd.isna(_d0) or pd.isna(_d1):
                    continue
                if isinstance(_d0, pd.Timestamp):
                    _d0 = _d0.date()
                if isinstance(_d1, pd.Timestamp):
                    _d1 = _d1.date()
                if _d1 < _d0:
                    _d0, _d1 = _d1, _d0
                _out.append({
                    "SKU": _s_v,
                    "Agence": _a_v,
                    "Action": _act_v,
                    "Date_debut": _d0.isoformat() if isinstance(_d0, datetime.date) else str(_d0)[:10],
                    "Date_fin": _d1.isoformat() if isinstance(_d1, datetime.date) else str(_d1)[:10],
                    "Commentaire": str(_rr.get("Commentaire", "") or "").strip(),
                })
            return _out

        if _btn_apply_dr:
            st.session_state["sku_agency_date_rules_2027"] = _extract_date_rules(_edited_dr)
            st.session_state["activation_mat_ver"] = _mat_ver + 1
            st.rerun()

        if _btn_del_dr:
            _nb_chk_dr = int(_edited_dr["Supprimer"].fillna(False).astype(bool).sum()) if "Supprimer" in _edited_dr.columns else 0
            if _nb_chk_dr == 0:
                st.warning("Cochez au moins une ligne dans la colonne « Supprimer » avant de supprimer.")
            else:
                st.session_state["sku_agency_date_rules_2027"] = _extract_date_rules(_edited_dr, exclude_checked=True)
                st.session_state["activation_mat_ver"] = _mat_ver + 1
                st.rerun()

        _df_al_tab_act = build_sku_agency_date_alerts_df(_date_rules_cur)
        if not _df_al_tab_act.empty:
            _df_act_on = _df_al_tab_act[_df_al_tab_act["_active_alert"]]
            if not _df_act_on.empty:
                _nb_imm = int(_df_act_on["Statut"].str.contains("En cours|Imminent", na=False).sum())
                if _nb_imm > 0:
                    st.error(
                        f"🚨 **{len(_df_act_on)} alerte(s) Désactivation / Réactivation** "
                        f"(dont **{_nb_imm}** en cours ou ≤ 7 jours) par rapport au **{datetime.date.today().strftime('%d/%m/%Y')}**."
                    )
                else:
                    st.warning(
                        f"⏳ **{len(_df_act_on)} échéance(s) Désactivation / Réactivation** planifiée(s) "
                        f"par rapport au **{datetime.date.today().strftime('%d/%m/%Y')}**."
                    )
            _cols_al_act = ["SKU", "Agence", "Action", "Date début", "Date fin", "Jours restants", "Statut", "Commentaire"]
            render_sop_table(_df_al_tab_act[_cols_al_act], max_rows=100)

        st.markdown("---")
        st.markdown("#### 📊 Récapitulatif d'impact : Activation / Désactivation (Avant vs Après)")
        st.caption(
            "Comparaison directe entre le périmètre par défaut (avant vos modifications manuelles et intervalles de dates) "
            "et le périmètre actif actuel sur la prévision globale, le planning Heijunka, le MIX segment, le budget et les paramètres associés."
        )

        # Calcul Avant (règles par défaut uniquement, avec le même calibrage T1 et mêmes contraintes)
        _df_imp_bef = apply_sku_agency_presence_2027(
            df_res_before_activation,
            week_labels_2027,
            week_meta=week_meta_2027,
            date_rules=[],
            use_overrides=False,
        )
        if calibrate_q1_2027:
            _df_imp_bef = calibrate_q1_2027_targets(
                _df_imp_bef,
                Q1_2027_TARGETS,
                q1_target_base,
                holidays_2027_iso,
                only_active_scope=only_active,
                filter_active_2027=filter_active_2027_list,
                custom_products=st.session_state["custom_new_products_2027"],
                W_mat_override=week_meta_2027.attrs.get("W_mat"),
                week_labels_override=week_labels_2027,
            )
        if st.session_state.get("other_constraints_2027"):
            _df_imp_bef = apply_other_constraints_2027(
                _df_imp_bef,
                st.session_state["other_constraints_2027"],
                week_labels_2027,
            )
        _df_imp_aft = df_res.copy()
        if only_active:
            _df_imp_bef = _df_imp_bef[_df_imp_bef["Actif_3M"]].copy()
            _df_imp_aft = _df_imp_aft[_df_imp_aft["Actif_3M"]].copy()
        if filter_active_2027_list:
            _cn_imp = {
                norm_article_name(x.get("Article", ""))
                for x in st.session_state.get("custom_new_products_2027", [])
            }
            _df_imp_bef = _df_imp_bef[
                _df_imp_bef["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM | _cn_imp)
            ].copy()
            _df_imp_aft = _df_imp_aft[
                _df_imp_aft["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM | _cn_imp)
            ].copy()

        # Alignement des couples actifs
        _df_imp_bef_act = _df_imp_bef[
            [is_sku_present_in_agency_2027(a, g, use_overrides=False) for a, g in zip(_df_imp_bef["Article"], _df_imp_bef["ag_code"])]
        ].copy()
        _df_imp_aft_act = _df_imp_aft[
            [is_sku_agency_active_any_day_2027(a, g) for a, g in zip(_df_imp_aft["Article"], _df_imp_aft["ag_code"])]
        ].copy()

        def _imp_row(domaine, indicateur, v_bef, v_aft, unit=""):
            if v_bef is None or v_aft is None:
                return {
                    "Domaine": domaine,
                    "Indicateur": indicateur,
                    "Avant (défaut)": "—",
                    "Après (sélection)": "—",
                    "Écart": "—",
                    "Écart (%)": "—",
                }
            diff_v = v_aft - v_bef
            pct_s = f"{(diff_v / v_bef * 100.0):+.2f}%" if abs(v_bef) > 1e-9 else "—"
            if unit == "%":
                b_s, a_s, d_s = f"{v_bef:.2f}%", f"{v_aft:.2f}%", f"{diff_v:+.2f} pts"
            elif unit == "int":
                b_s, a_s, d_s = f"{int(round(v_bef)):,}".replace(",", " "), f"{int(round(v_aft)):,}".replace(",", " "), f"{int(round(diff_v)):+,}".replace(",", " ")
            else:
                b_s = f"{v_bef:,.1f} {unit}".replace(",", " ").strip()
                a_s = f"{v_aft:,.1f} {unit}".replace(",", " ").strip()
                d_s = f"{diff_v:+,.1f} {unit}".replace(",", " ").strip()
            return {
                "Domaine": domaine,
                "Indicateur": indicateur,
                "Avant (défaut)": b_s,
                "Après (sélection)": a_s,
                "Écart": d_s,
                "Écart (%)": pct_s,
            }

        _nc_bef = float(_df_imp_bef_act["Baseline_2027_NC_hl"].sum()) if not _df_imp_bef_act.empty else 0.0
        _nc_aft = float(_df_imp_aft_act["Baseline_2027_NC_hl"].sum()) if not _df_imp_aft_act.empty else 0.0
        _net_bef = float(_df_imp_bef_act["Prev_2027_Contrainte_hl"].sum()) if not _df_imp_bef_act.empty else 0.0
        _net_aft = float(_df_imp_aft_act["Prev_2027_Contrainte_hl"].sum()) if not _df_imp_aft_act.empty else 0.0
        _rup_bef = float(_df_imp_bef_act["Rupture_2027_hl"].sum()) if not _df_imp_bef_act.empty else 0.0
        _rup_aft = float(_df_imp_aft_act["Rupture_2027_hl"].sum()) if not _df_imp_aft_act.empty else 0.0
        _sarr_bef = float(_df_imp_bef_act["SARR_NC_hl_m"].sum()) if not _df_imp_bef_act.empty else 0.0
        _sarr_aft = float(_df_imp_aft_act["SARR_NC_hl_m"].sum()) if not _df_imp_aft_act.empty else 0.0
        _txr_bef = (_rup_bef / _nc_bef * 100.0) if _nc_bef > 0 else 0.0
        _txr_aft = (_rup_aft / _nc_aft * 100.0) if _nc_aft > 0 else 0.0

        _w_net_cols_imp = [f"W_Net_{w}" for w in week_labels_2027 if f"W_Net_{w}" in _df_imp_aft_act.columns]
        _hj_dem_bef = float(_df_imp_bef_act[_w_net_cols_imp].to_numpy(dtype=float).sum()) if (_w_net_cols_imp and not _df_imp_bef_act.empty) else 0.0
        _hj_dem_aft = float(_df_imp_aft_act[_w_net_cols_imp].to_numpy(dtype=float).sum()) if (_w_net_cols_imp and not _df_imp_aft_act.empty) else 0.0
        _hj_stk_init = 0.0
        _hj_ctx = st.session_state.get("sop_tabs_context", {}).get("heijunka")
        if isinstance(_hj_ctx, dict) and _hj_ctx.get("stock_initial_hl") is not None:
            _hj_stk_init = float(_hj_ctx["stock_initial_hl"])
        _hj_bes_bef = max(0.0, _hj_dem_bef - _hj_stk_init)
        _hj_bes_aft = max(0.0, _hj_dem_aft - _hj_stk_init)

        _imp_rows = [
            _imp_row("Prévision de vente", "Demande brute NC 2027", _nc_bef, _nc_aft, "hl"),
            _imp_row("Prévision de vente", "Prévision nette 2027 (contrainte)", _net_bef, _net_aft, "hl"),
            _imp_row("Prévision de vente", "Ruptures estimées 2027", _rup_bef, _rup_aft, "hl"),
            _imp_row("Prévision de vente", "Taux de rupture global", _txr_bef, _txr_aft, "%"),
            _imp_row("Prévision de vente", "SARR Non Contraint (rythme mensuel)", _sarr_bef, _sarr_aft, "hl/m"),
            _imp_row("Portefeuille actif", "Couples SKU × Agence actifs", len(_df_imp_bef_act), len(_df_imp_aft_act), "int"),
            _imp_row("Portefeuille actif", "SKU distincts actifs", _df_imp_bef_act["Article"].nunique() if not _df_imp_bef_act.empty else 0, _df_imp_aft_act["Article"].nunique() if not _df_imp_aft_act.empty else 0, "int"),
            _imp_row("Portefeuille actif", "Agences actives", _df_imp_bef_act["nom agence"].nunique() if not _df_imp_bef_act.empty else 0, _df_imp_aft_act["nom agence"].nunique() if not _df_imp_aft_act.empty else 0, "int"),
            _imp_row("Planning Heijunka", "Demande hebdo totale (W_Net)", _hj_dem_bef, _hj_dem_aft, "hl"),
            _imp_row("Planning Heijunka", "Besoin net à produire (hors stock init.)", _hj_bes_bef, _hj_bes_aft, "hl"),
        ]

        # Budget & Objectif (lecture directe du fichier chargé même avant l'exécution de tab_budget)
        _up_bud_imp = st.session_state.get("up_budget_2027")
        _bo_ctx_imp = st.session_state.get("sop_tabs_context", {}).get("budget_objectif_2027")
        _bud_tot_imp = None
        _base_is_net_imp = str(st.session_state.get("radio_budget_base", "Prévision nette")).startswith("Prévision nette")
        _obj_imp = float(np.nansum([np.nan if v is None else float(v) for v in st.session_state.get("obj_vals", [])]))

        if _up_bud_imp is not None:
            try:
                _df_bud_imp = bo_parse_budget(_up_bud_imp.getvalue())
                _m_cols_bi = [f"B_{m}" for m in MOIS_LBL]
                _bud_tot_imp = float(_df_bud_imp[_m_cols_bi].to_numpy(dtype=float).sum())
            except Exception:
                _bud_tot_imp = None
        if _bud_tot_imp is None and isinstance(_bo_ctx_imp, dict) and _bo_ctx_imp.get("fichier_budget_charge") and _bo_ctx_imp.get("budget_2027_total_hl") is not None:
            _bud_tot_imp = float(_bo_ctx_imp["budget_2027_total_hl"])
            _base_is_net_imp = str(_bo_ctx_imp.get("base_prevision", "")).startswith("Prévision nette")
            if _obj_imp <= 0 and _bo_ctx_imp.get("objectif_commercial_2027_hl", 0) > 0:
                _obj_imp = float(_bo_ctx_imp["objectif_commercial_2027_hl"])

        if _bud_tot_imp is not None:
            _prev_for_bud_bef = _net_bef if _base_is_net_imp else _nc_bef
            _prev_for_bud_aft = _net_aft if _base_is_net_imp else _nc_aft
            _imp_rows.append(_imp_row("Budget 2027", "Budget annuel total", _bud_tot_imp, _bud_tot_imp, "hl"))
            _imp_rows.append(_imp_row("Budget 2027", "Écart Prévision − Budget", _prev_for_bud_bef - _bud_tot_imp, _prev_for_bud_aft - _bud_tot_imp, "hl"))
            if _obj_imp > 0:
                _imp_rows.append(_imp_row("Objectif commercial", "Écart Objectif − Prévision", _obj_imp - _prev_for_bud_bef, _obj_imp - _prev_for_bud_aft, "hl"))
        else:
            _imp_rows.append({
                "Domaine": "Budget 2027",
                "Indicateur": "Budget annuel / écart Prévision − Budget",
                "Avant (défaut)": "Non chargé",
                "Après (sélection)": "Non chargé",
                "Écart": "Chargez le fichier Budget",
                "Écart (%)": "—",
            })

        _df_imp_tbl = pd.DataFrame(_imp_rows)
        render_sop_table(_df_imp_tbl, max_rows=50)

        # Impact sur le MIX global par Segment
        _df_imp_bef_act["_Seg_imp"] = _df_imp_bef_act["Article"].apply(lambda x: classify_segment_brand(x)[0])
        _df_imp_aft_act["_Seg_imp"] = _df_imp_aft_act["Article"].apply(lambda x: classify_segment_brand(x)[0])
        _mix_bef = _df_imp_bef_act.groupby("_Seg_imp")["Prev_2027_Contrainte_hl"].sum()
        _mix_aft = _df_imp_aft_act.groupby("_Seg_imp")["Prev_2027_Contrainte_hl"].sum()
        _all_segs_imp = sorted(set(_mix_bef.index).union(set(_mix_aft.index)))
        if _all_segs_imp:
            _mix_rows_imp = []
            for _sg in _all_segs_imp:
                _vb = float(_mix_bef.get(_sg, 0.0))
                _va = float(_mix_aft.get(_sg, 0.0))
                _pb = (_vb / _net_bef * 100.0) if _net_bef > 0 else 0.0
                _pa = (_va / _net_aft * 100.0) if _net_aft > 0 else 0.0
                _mix_rows_imp.append({
                    "Segment": _sg,
                    "Volume Avant (hl)": round(_vb, 1),
                    "Volume Après (hl)": round(_va, 1),
                    "Impact Volume (hl)": round(_va - _vb, 1),
                    "MIX Avant (%)": round(_pb, 2),
                    "MIX Après (%)": round(_pa, 2),
                    "Δ MIX (pts)": round(_pa - _pb, 2),
                })
            st.markdown("**Impact sur le MIX global par Segment (Prévision nette 2027)**")
            render_sop_table(pd.DataFrame(_mix_rows_imp), max_rows=30)

        st.session_state.setdefault("sop_tabs_context", {})["activation_sku_agence_2027"] = {
            "nb_sku": len(_sku_list_act),
            "nb_agences": len(_ag_pairs_act),
            "couples_actifs": _nb_active_cells,
            "couples_total": _nb_total_cells,
            "modifications_manuelles": len(_overrides_act),
            "regles_dates": _date_rules_cur,
            "impact_recap": _imp_rows,
        }

with tab_contraintes:
    st.subheader("Contraintes 2027 hors ruptures (SKU × Mois × Agence)")
    st.caption(
        "Ajoutez ici les contraintes opérationnelles, industrielles, logistiques ou commerciales "
        "autres que les ruptures 2026, cliquez sur « 🔍 Simuler l'impact » pour prévisualiser l'effet "
        "sur le SKU, l'agence et le mois concerné, puis cliquez sur « ✅ Valider les contraintes »."
    )

    ag_options = ["Toutes les agences"] + sorted(df_res_before_constraints["nom agence"].dropna().astype(str).unique().tolist())
    sku_options = ["Tous les SKU"] + sorted(df_res_before_constraints["Article"].dropna().astype(str).unique().tolist())
    mois_options = ["Tous les mois"] + MOIS_LBL
    type_contrainte_options = [
        "capacité industrielle",
        "capacité logistique",
        "changement tariffaire",
        "evennement macro economique/socio economique",
        "meteo",
        "action concurante",
    ]
    mode_options = ["Ajustement (%)", "Ajustement (hl)", "Plafond max (hl)"]

    active_source_list = (
        st.session_state["simulated_constraints_2027"]
        if st.session_state["simulated_constraints_2027"] is not None
        else st.session_state["other_constraints_2027"]
    )
    if active_source_list:
        df_c_init = pd.DataFrame(active_source_list)
        if "Type contrainte" not in df_c_init.columns:
            df_c_init["Type contrainte"] = type_contrainte_options[0]
        df_c_init["Supprimer"] = False
        df_c_init = df_c_init[
            ["Supprimer", "Agence", "SKU", "Mois", "Type contrainte", "Mode", "Valeur", "Commentaire"]
        ]
    else:
        df_c_init = pd.DataFrame(
            columns=["Supprimer", "Agence", "SKU", "Mois", "Type contrainte", "Mode", "Valeur", "Commentaire"]
        )

    if st.session_state["other_constraints_2027"]:
        tot_imp_c = float(df_res["Autre_Contrainte_hl"].sum()) if "Autre_Contrainte_hl" in df_res.columns else 0.0
        ck1, ck2 = st.columns(2)
        ck1.metric("Contraintes validées actives", f"{len(st.session_state['other_constraints_2027'])}")
        ck2.metric("Impact net validé sur Prévision 2027", f"{tot_imp_c:+,.1f} hl".replace(",", " "))

    with st.form("form_contraintes_2027", clear_on_submit=False):
        edited_constraints = st.data_editor(
            df_c_init,
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic",
            column_config={
                "Supprimer": st.column_config.CheckboxColumn(
                    "Supprimer",
                    help="Cochez les contraintes à supprimer",
                    default=False,
                    width="small",
                ),
                "Agence": st.column_config.SelectboxColumn(
                    "Agence", options=ag_options, default="Toutes les agences", required=True
                ),
                "SKU": st.column_config.SelectboxColumn(
                    "SKU", options=sku_options, default="Tous les SKU", required=True
                ),
                "Mois": st.column_config.SelectboxColumn(
                    "Mois", options=mois_options, default="Jan", required=True
                ),
                "Type contrainte": st.column_config.SelectboxColumn(
                    "Type contrainte",
                    options=type_contrainte_options,
                    default="capacité industrielle",
                    required=True,
                ),
                "Mode": st.column_config.SelectboxColumn(
                    "Méthode (% / hl)", options=mode_options, default="Ajustement (%)", required=True
                ),
                "Valeur": st.column_config.NumberColumn(
                    "Valeur (% ou hl)", step=1.0, format="%.1f", default=0.0, required=True
                ),
                "Commentaire": st.column_config.TextColumn(
                    "Commentaire", width="large", default=""
                ),
            },
            key="editor_other_constraints_2027",
        )

        gen_comment = st.text_area(
            "Commentaires généraux sur les contraintes 2027",
            value=st.session_state["other_constraints_general_comment"],
            height=90,
            placeholder="Ex. Hypothèses capacité usine, contraintes logistiques régionales, arbitrages S&OP...",
            key="txt_general_constraints_comment",
        )

        col_btn_c0, col_btn_c1, col_btn_c2 = st.columns([1.1, 1.1, 1.0])
        with col_btn_c0:
            simulate_constraints = st.form_submit_button("🔍 Simuler l'impact")
        with col_btn_c1:
            submit_constraints = st.form_submit_button("✅ Valider les contraintes", type="primary")
        with col_btn_c2:
            delete_selected_constraints = st.form_submit_button("🗑️ Supprimer la sélection")

    def _extract_clean_constraints(df_ed, exclude_checked: bool = False):
        rows = []
        for _, cr in df_ed.iterrows():
            if exclude_checked and bool(cr.get("Supprimer", False)):
                continue
            ag_v = str(cr.get("Agence", "") or "").strip()
            sku_v = str(cr.get("SKU", "") or "").strip()
            mois_v = str(cr.get("Mois", "") or "").strip()
            type_c_v = str(cr.get("Type contrainte", "") or "").strip() or type_contrainte_options[0]
            mode_v = str(cr.get("Mode", "") or "").strip()
            val_raw = cr.get("Valeur", 0.0)
            com_v = str(cr.get("Commentaire", "") or "").strip()
            if not ag_v or not sku_v or not mois_v or not mode_v:
                continue
            val_f = float(val_raw) if pd.notna(val_raw) else 0.0
            rows.append({
                "Agence": ag_v,
                "SKU": sku_v,
                "Mois": mois_v,
                "Type contrainte": type_c_v,
                "Mode": mode_v,
                "Valeur": val_f,
                "Commentaire": com_v,
            })
        return rows

    if simulate_constraints:
        st.session_state["simulated_constraints_2027"] = _extract_clean_constraints(edited_constraints)
        st.session_state["other_constraints_general_comment"] = gen_comment
        st.rerun()

    if submit_constraints:
        clean_rows = _extract_clean_constraints(edited_constraints)
        st.session_state["other_constraints_2027"] = clean_rows
        st.session_state["simulated_constraints_2027"] = None
        st.session_state["other_constraints_general_comment"] = gen_comment
        st.success(f"{len(clean_rows)} contrainte(s) validée(s) et appliquée(s) aux prévisions 2027.")
        st.rerun()

    if delete_selected_constraints:
        nb_checked = int(edited_constraints["Supprimer"].fillna(False).astype(bool).sum()) if "Supprimer" in edited_constraints.columns else 0
        if nb_checked == 0:
            st.warning("Cochez au moins une contrainte dans la colonne « Supprimer » avant de cliquer sur « 🗑️ Supprimer la sélection ».")
        else:
            remaining_rows = _extract_clean_constraints(edited_constraints, exclude_checked=True)
            st.session_state["other_constraints_2027"] = remaining_rows
            st.session_state["simulated_constraints_2027"] = None
            st.session_state["other_constraints_general_comment"] = gen_comment if remaining_rows else ""
            st.rerun()

    # --- Panneau de simulation avant validation ---
    sim_list = st.session_state["simulated_constraints_2027"]
    if sim_list is not None:
        st.markdown("### 🔍 Aperçu de la simulation (non encore validée)")
        if not sim_list:
            st.info("Aucune ligne à simuler. Ajoutez au moins une contrainte puis cliquez sur « 🔍 Simuler l'impact ».")
        else:
            df_sim_after = apply_other_constraints_2027(
                df_res_before_constraints,
                sim_list,
                week_labels_2027,
            )
            sim_detail_rows = []
            for item in sim_list:
                ag = item["Agence"]
                sku = item["SKU"]
                mois = item["Mois"]
                type_c = item["Type contrainte"]
                com = item["Commentaire"]

                mask_it = pd.Series(True, index=df_res_before_constraints.index)
                if ag != "Toutes les agences":
                    mask_it = mask_it & (df_res_before_constraints["nom agence"].astype(str) == ag)
                if sku != "Tous les SKU":
                    mask_it = mask_it & (df_res_before_constraints["Article"].astype(str) == sku)

                target_ms = MOIS_LBL if mois == "Tous les mois" else ([mois] if mois in MOIS_LBL else [])
                for m_lbl in target_ms:
                    col_n = f"Net_2027_{m_lbl}"
                    v_bef = float(df_res_before_constraints.loc[mask_it, col_n].sum()) if col_n in df_res_before_constraints.columns else 0.0
                    v_aft = float(df_sim_after.loc[mask_it, col_n].sum()) if col_n in df_sim_after.columns else 0.0
                    diff_v = v_aft - v_bef
                    diff_pct = (diff_v / v_bef * 100.0) if v_bef > 0 else 0.0
                    sim_detail_rows.append({
                        "Agence": ag,
                        "SKU": sku,
                        "Mois": m_lbl,
                        "Type contrainte": type_c,
                        "Avant_Contrainte_hl": v_bef,
                        "Simule_Apres_hl": v_aft,
                        "Impact_hl": diff_v,
                        "Impact_%": diff_pct,
                        "Commentaire": com,
                    })

            df_sim_det = pd.DataFrame(sim_detail_rows)
            if not df_sim_det.empty:
                tot_bef_sim = float(df_sim_det["Avant_Contrainte_hl"].sum())
                tot_aft_sim = float(df_sim_det["Simule_Apres_hl"].sum())
                tot_diff_sim = tot_aft_sim - tot_bef_sim
                tot_pct_sim = (tot_diff_sim / tot_bef_sim * 100.0) if tot_bef_sim > 0 else 0.0

                sk1, sk2, sk3, sk4 = st.columns(4)
                sk1.metric("Volume périmètre Avant (hl)", f"{tot_bef_sim:,.1f}".replace(",", " "))
                sk2.metric("Volume périmètre Simulé (hl)", f"{tot_aft_sim:,.1f}".replace(",", " "))
                sk3.metric("Impact simulé (hl)", f"{tot_diff_sim:+,.1f} hl".replace(",", " "))
                sk4.metric("Impact simulé (%)", f"{tot_pct_sim:+.2f}%")

                render_sop_table(df_sim_det, max_rows=200)

                df_sim_m = (
                    df_sim_det.groupby("Mois", sort=False)[["Avant_Contrainte_hl", "Simule_Apres_hl"]]
                    .sum()
                    .reset_index()
                )
                fig_sim = go.Figure()
                fig_sim.add_trace(
                    go.Bar(
                        x=df_sim_m["Mois"],
                        y=df_sim_m["Avant_Contrainte_hl"],
                        name="Avant contrainte (hl)",
                        marker_color="#14B8A6",
                    )
                )
                fig_sim.add_trace(
                    go.Bar(
                        x=df_sim_m["Mois"],
                        y=df_sim_m["Simule_Apres_hl"],
                        name="Simulé après contrainte (hl)",
                        marker_color="#FBBF24",
                    )
                )
                fig_sim.update_layout(
                    barmode="group",
                    title="Simulation de l'impact par mois concerné (Avant vs Simulé)",
                    xaxis_title="Mois",
                    yaxis_title="Volume (hl)",
                    height=350,
                )
                fig_sim = style_plotly_readable(fig_sim)
                st.plotly_chart(fig_sim, use_container_width=True)


with tab_momentum:
    st.subheader("Analyse du Momentum S&OP (Accélération / Décélération désaisonnalisée)")

    with st.expander("📘 Définition & Méthode de calcul du Momentum", expanded=False):
        st.markdown(
            """
            **Définition :** Le **Momentum** mesure la dynamique récente réelle d'un produit ou d'une agence
            **indépendamment de la saisonnalité et des ruptures** — c'est-à-dire si la demande sous-jacente
            *accélère* ou *ralentit* en fin d'année par rapport au rythme de début d'année.

            **Méthode de calcul :**
            1. **Demande Non Contrainte mensuelle (Jan–Nov 2026)** : `Demande_NC(m) = Réalisé(m) + Ruptures(m)`
            2. **Run Rate Désaisonnalisé mensuel (`SARR_m`)** : `SARR(m) = Demande_NC(m) / Coef_Saisonnier(m)`
            3. **SARR Base (Jan–Août 2026)** : `Sum(Demande_NC Jan–Août) / Sum(Coefs Jan–Août)`
            4. **SARR Récent (Sep–Nov 2026)** : `Sum(Demande_NC Sep–Nov) / Sum(Coefs Sep–Nov)`
            5. **Momentum (%)** : `(SARR_Récent / SARR_Base - 1) × 100`
            """
        )

    MOMENTUM_EXCLUDED_SKUS = {"132ANN"}
    df_mom_scope = df_view[~df_view["sku_code"].astype(str).isin(MOMENTUM_EXCLUDED_SKUS)].copy()

    if df_mom_scope.empty or "Momentum_%" not in df_mom_scope.columns:
        st.info("Aucune donnée de Momentum disponible pour la sélection actuelle.")
    else:
        st.caption("Périmètre Momentum : hors anomalie `132ANN-Caprice Ananas 150 cl PET`.")
        tot_base_8m = float(df_mom_scope["SARR_Base_8M_hl_m"].sum())
        tot_rec_3m = float(df_mom_scope["SARR_Recent_3M_hl_m"].sum())
        glob_mom_pct = ((tot_rec_3m / tot_base_8m) - 1.0) * 100.0 if tot_base_8m > 0 else 0.0
        nb_accel = int((df_mom_scope["Momentum_%"] >= 3.0).sum())
        nb_decel = int((df_mom_scope["Momentum_%"] <= -3.0).sum())

        mk_m1, mk_m2, mk_m3, mk_m4 = st.columns(4)
        mk_m1.metric("Momentum global pondéré", f"{glob_mom_pct:+.2f}%")
        mk_m2.metric("SARR Base (Jan–Août)", f"{tot_base_8m:,.0f} hl/m".replace(",", " "))
        mk_m3.metric("SARR Récent (Sep–Nov)", f"{tot_rec_3m:,.0f} hl/m".replace(",", " "))
        mk_m4.metric("Couples Accél. / Ralent.", f"{nb_accel} 🚀  /  {nb_decel} 🔻")

        # Graphique 1 : Trajectoire mensuelle SARR désaisonnalisé (Jan -> Nov 2026)
        dem_m_cols = [f"Dem_NC_2026_{m}" for m in MOIS_LBL[:11] if f"Dem_NC_2026_{m}" in df_view.columns]
        coef_m_cols = [f"Coef_Sais_2026_{m}" for m in MOIS_LBL[:11] if f"Coef_Sais_2026_{m}" in df_view.columns]
        if len(dem_m_cols) == 11 and len(coef_m_cols) == 11:
            wts_sarr = np.maximum(df_mom_scope["SARR_NC_hl_m"].to_numpy(dtype=float), 1e-9)
            sarr_curve = []
            for d_col, c_col in zip(dem_m_cols, coef_m_cols):
                dem_tot_m = float(df_mom_scope[d_col].sum())
                c_arr_m = df_mom_scope[c_col].to_numpy(dtype=float)
                w_c_m = float(np.average(c_arr_m, weights=wts_sarr)) if wts_sarr.sum() > 0 else 1.0
                sarr_curve.append(dem_tot_m / w_c_m if w_c_m > 0 else 0.0)

            mois_x = MOIS_LBL[:11]
            all_y = sarr_curve + [tot_base_8m, tot_rec_3m]
            y_min = max(0.0, min(all_y) * 0.92)
            y_max = max(all_y) * 1.08 if max(all_y) > 0 else 1.0

            fig_mom_tr = go.Figure()
            fig_mom_tr.add_trace(
                go.Scatter(
                    x=mois_x,
                    y=sarr_curve,
                    mode="lines+markers+text",
                    name="Run Rate désaisonnalisé mensuel (Demande NC / Coef pondéré)",
                    line=dict(color="#6EE7B7", width=3),
                    marker=dict(size=9, color="#BEF264"),
                    text=[f"{v/1000:.1f}k" for v in sarr_curve],
                    textposition="top center",
                )
            )
            fig_mom_tr.add_trace(
                go.Scatter(
                    x=mois_x,
                    y=[tot_base_8m] * len(mois_x),
                    mode="lines",
                    name=f"SARR Base Jan–Août ({tot_base_8m:,.0f} hl/m)".replace(",", " "),
                    line=dict(color="#14B8A6", width=2, dash="dash"),
                )
            )
            fig_mom_tr.add_trace(
                go.Scatter(
                    x=mois_x,
                    y=[tot_rec_3m] * len(mois_x),
                    mode="lines",
                    name=f"SARR Récent Sep–Nov ({tot_rec_3m:,.0f} hl/m | {glob_mom_pct:+.2f}%)".replace(",", " "),
                    line=dict(color="#FBBF24", width=2.5, dash="dot"),
                )
            )
            fig_mom_tr.update_layout(
                title="Trajectoire du Run Rate Désaisonnalisé 2026 (Janvier → Novembre)",
                xaxis_title="Mois 2026",
                yaxis_title="Run Rate désaisonnalisé (hl/mois)",
                yaxis=dict(range=[y_min, y_max], tickformat=",.0f"),
                legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="right", x=1),
                height=420,
            )
            fig_mom_tr = style_plotly_readable(fig_mom_tr)
            st.plotly_chart(fig_mom_tr, use_container_width=True)
            st.caption(
                "Lecture : la courbe verte montre le rythme mensuel corrigé de la saisonnalité et des ruptures. "
                "Lorsque les points de fin d'année (Sep–Nov, ligne jaune) se situent au-dessus de la base (Jan–Août, ligne turquoise), "
                "le marché accélère réellement."
            )

        # Graphique 2 : Top SKU Accélérations vs Ralentissements
        df_mom_sku = (
            df_mom_scope.groupby("Article", as_index=False)[
                ["SARR_Base_8M_hl_m", "SARR_Recent_3M_hl_m", "Real_2026_hl", "Prev_2027_Contrainte_hl"]
            ]
            .sum()
        )
        df_mom_sku["Momentum_%"] = np.where(
            df_mom_sku["SARR_Base_8M_hl_m"] > 0,
            (df_mom_sku["SARR_Recent_3M_hl_m"] / df_mom_sku["SARR_Base_8M_hl_m"] - 1.0) * 100.0,
            np.nan,
        )
        df_mom_valid = df_mom_sku[
            df_mom_sku["Momentum_%"].notna() & (df_mom_sku["Real_2026_hl"] >= 500.0) & (df_mom_sku["SARR_Base_8M_hl_m"] >= 50.0)
        ].copy()

        if not df_mom_valid.empty:
            top_up = df_mom_valid.nlargest(10, "Momentum_%")
            top_dn = df_mom_valid.nsmallest(10, "Momentum_%")
            df_bar_mom = pd.concat([top_dn, top_up]).drop_duplicates("Article").sort_values("Momentum_%")
            fig_mom_bar = go.Figure(
                go.Bar(
                    y=df_bar_mom["Article"],
                    x=df_bar_mom["Momentum_%"],
                    orientation="h",
                    marker_color=["#6EE7B7" if v >= 0 else "#FB7185" for v in df_bar_mom["Momentum_%"]],
                    text=[f"{v:+.1f}%" for v in df_bar_mom["Momentum_%"]],
                    textposition="outside",
                )
            )
            fig_mom_bar.update_layout(
                title="Top SKU en Accélération vs Ralentissement (SKU ≥ 500 hl en 2026)",
                xaxis_title="Momentum (%)",
                yaxis_title="SKU",
                height=520,
            )
            fig_mom_bar = style_plotly_readable(fig_mom_bar)
            st.plotly_chart(fig_mom_bar, use_container_width=True)

        # Tableau détaillé Momentum SKU x Agence
        sel_sig_m = st.multiselect(
            "Filtrer par Signal Momentum",
            sorted(df_mom_scope["Signal_Momentum"].dropna().unique().tolist()),
            key="filter_sig_momentum",
        )
        df_mom_tbl = df_mom_scope.copy()
        df_mom_tbl["Momentum_hl_m"] = df_mom_tbl["SARR_Recent_3M_hl_m"] - df_mom_tbl["SARR_Base_8M_hl_m"]
        if sel_sig_m:
            df_mom_tbl = df_mom_tbl[df_mom_tbl["Signal_Momentum"].isin(sel_sig_m)]

        cols_mom_show = [
            "nom agence", "Article", "Format",
            "SARR_Base_8M_hl_m", "SARR_Recent_3M_hl_m", "Momentum_hl_m", "Momentum_%",
            "Real_2026_hl", "Prev_2027_Contrainte_hl", "Signal_Momentum",
        ]
        df_mom_disp = df_mom_tbl[cols_mom_show].sort_values(
            "Momentum_hl_m", ascending=False, na_position="last"
        )
        render_sop_table(df_mom_disp, max_rows=300)

        buf_mom = io.BytesIO()
        with pd.ExcelWriter(buf_mom, engine="openpyxl") as writer_m:
            df_mom_disp.to_excel(writer_m, sheet_name="Momentum_SKU_Agence", index=False)
        st.download_button(
            label="📥 Télécharger l'analyse Momentum (.xlsx)",
            data=buf_mom.getvalue(),
            file_name="Analyse_Momentum_SOP_2026.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_momentum_xlsx",
        )


with tab_heijunka:
    st.subheader("📦 Besoin plannifié (Heijunka) — Variable sous contrainte DLUO")
    if df_view.empty:
        st.info("Aucune donnée S&OP chargée pour calculer le besoin Heijunka.")
    else:
        c_hj1, c_hj2, c_hj3, c_hj4 = st.columns([2, 1, 1, 1])
        with c_hj1:
            source_dem_hj = st.radio(
                "Base de prévision hebdomadaire 2027",
                options=["Demande Contrainte (W_Net_)", "Demande Non Contrainte (W_NC_)"],
                index=0,
                horizontal=True,
                key="hj_source_demande",
            )
        with c_hj2:
            fenetre_hj = st.slider(
                "Fenêtre lissage (sem.)",
                min_value=1,
                max_value=12,
                value=4,
                step=1,
                help="Nombre de semaines sur lequel la production s'adapte à la saisonnalité (quantités variables).",
                key="hj_fenetre_lissage",
            )
        with c_hj3:
            seuil_crit_hj = st.number_input(
                "Seuil critique (jours)",
                min_value=1,
                max_value=30,
                value=7,
                step=1,
                help="Alerte couverture critique si le stock projeté passe sous ce nombre de jours.",
                key="hj_seuil_critique",
            )
        with c_hj4:
            ss_jours_def_hj = st.number_input(
                "Stock sécurité (jours)",
                min_value=0,
                max_value=60,
                value=0,
                step=1,
                key="hj_ss_jours_defaut",
            )

        ratio_dluo_pct = st.slider(
            "Plafond de couverture autorisé (% de la DLUO)",
            min_value=50,
            max_value=100,
            value=75,
            step=5,
            help="Limite le stock projeté à ce % de la durée de vie (ex: 75% de 4 mois = ~3 mois max en entrepôt).",
            key="hj_ratio_dluo",
        )

        col_pref_hj = "W_Net_" if "W_Net_" in source_dem_hj else "W_NC_"

        skus_hj = (
            df_view[["sku_code", "Article"]]
            .drop_duplicates()
            .sort_values("Article")
            .reset_index(drop=True)
        )
        skus_hj["sku_code"] = skus_hj["sku_code"].astype(str).str.strip()

        with st.expander("📥 Importer Stock en Main, En-cours de Route & DLUO par SKU", expanded=True):
            up_hj1, up_hj2 = st.columns(2)
            with up_hj1:
                up_main_hj = st.file_uploader(
                    "1. Fichier Stock en Main (ex: data.xlsx — feuille Export)",
                    type=["xlsx", "xls"],
                    key="up_heijunka_stock_main",
                )
            with up_hj2:
                up_route_hj = st.file_uploader(
                    "2. Fichier En-cours de Route (ex: Situation_des_jours_de_couvertures.xls)",
                    type=["xls", "xlsx"],
                    key="up_heijunka_stock_route",
                )

            base_stk_hj = skus_hj.copy()
            base_stk_hj["DLUO_Mois"] = base_stk_hj["Article"].apply(inferer_dluo_mois)
            base_stk_hj["Stock_En_Main_hl"] = 0.0
            base_stk_hj["Stock_En_Cours_Route_hl"] = 0.0
            base_stk_hj["Stock_Securite_Jours"] = int(ss_jours_def_hj)

            if up_main_hj is not None:
                df_main_hj = parse_stock_en_main_file(up_main_hj)
                base_stk_hj = base_stk_hj.drop(columns=["Stock_En_Main_hl"]).merge(
                    df_main_hj[["sku_code", "Stock_En_Main_hl"]], on="sku_code", how="left"
                )
                base_stk_hj["Stock_En_Main_hl"] = base_stk_hj["Stock_En_Main_hl"].fillna(0.0)

            if up_route_hj is not None:
                df_route_hj = parse_en_cours_route_file(up_route_hj)
                base_stk_hj = base_stk_hj.drop(columns=["Stock_En_Cours_Route_hl"]).merge(
                    df_route_hj[["sku_code", "Stock_En_Cours_Route_hl"]], on="sku_code", how="left"
                )
                base_stk_hj["Stock_En_Cours_Route_hl"] = base_stk_hj["Stock_En_Cours_Route_hl"].fillna(0.0)

            edited_stocks_hj = st.data_editor(
                base_stk_hj,
                use_container_width=True,
                hide_index=True,
                disabled=["sku_code", "Article"],
                key="editor_heijunka_stk_dyn",
            )

        detail_hj_df, synthese_hj_df = calculer_heijunka_depuis_sop(
            df_view,
            week_labels_2027,
            edited_stocks_hj,
            col_prefix=col_pref_hj,
            fenetre_lissage_sem=int(fenetre_hj),
            ratio_dluo_max=float(ratio_dluo_pct) / 100.0,
            seuil_critique_jours=float(seuil_crit_hj),
        )

        if detail_hj_df.empty:
            st.warning("Aucune colonne hebdomadaire (W_Net_ / W_NC_) trouvée pour le calcul Heijunka.")
        else:
            st.session_state["heijunka_ppt_payload"] = {
                "synthese": synthese_hj_df,
                "detail": detail_hj_df,
                "fenetre": fenetre_hj,
                "seuil_crit": seuil_crit_hj,
                "ratio_dluo": ratio_dluo_pct,
            }
            nb_crit_total = int(synthese_hj_df["Nb_Semaines_Critiques"].sum())
            nb_dluo_total = int(synthese_hj_df["Nb_Semaines_Risque_DLUO"].sum())

            hk1, hk2, hk3, hk4, hk5, hk6 = st.columns(6)
            hk1.metric("Demande Totale 2027", f"{synthese_hj_df['Demande_Totale_hl'].sum():,.0f} hl".replace(",", " "))
            hk2.metric("Stock Total Init.", f"{synthese_hj_df['Stock_Total_Dispo_hl'].sum():,.0f} hl".replace(",", " "))
            hk3.metric("Besoin Net Prod.", f"{synthese_hj_df['Besoin_Net_Total_hl'].sum():,.0f} hl".replace(",", " "))
            hk4.metric("Prod. Planifiée", f"{synthese_hj_df['Prod_Totale_Planifiee_hl'].sum():,.0f} hl".replace(",", " "))
            hk5.metric("Semaines Critiques", f"{nb_crit_total}", delta="Couverture faible" if nb_crit_total > 0 else "OK", delta_color="inverse")
            hk6.metric("Alertes DLUO", f"{nb_dluo_total}", delta="Surstock > DLUO" if nb_dluo_total > 0 else "OK", delta_color="inverse")
            st.session_state.setdefault("sop_tabs_context", {})["heijunka"] = {
                "demande_totale_hl": round(float(synthese_hj_df["Demande_Totale_hl"].sum()), 1),
                "stock_initial_hl": round(float(synthese_hj_df["Stock_Total_Dispo_hl"].sum()), 1),
                "besoin_net_prod_hl": round(float(synthese_hj_df["Besoin_Net_Total_hl"].sum()), 1),
                "prod_planifiee_hl": round(float(synthese_hj_df["Prod_Totale_Planifiee_hl"].sum()), 1),
                "nb_semaines_critiques": int(nb_crit_total),
                "nb_alertes_dluo": int(nb_dluo_total),
                "synthese_sku_top15": synthese_hj_df.head(15).to_dict("records"),
            }

            crit_df = detail_hj_df[detail_hj_df["Statut_Couverture"] != "🟢 OK"].copy()
            if not crit_df.empty:
                st.warning(
                    f"⚠️ **{len(crit_df)} semaine(s)-SKU en alerte** détectée(s) "
                    f"({nb_crit_total} en couverture critique < {int(seuil_crit_hj)} j / rupture, {nb_dluo_total} en risque DLUO)."
                )
                with st.expander("🚨 Voir les semaines critiques en couverture & alertes DLUO", expanded=True):
                    render_sop_table(
                        crit_df.sort_values(["Couverture_Jours", "Demande_Prev_hl"], ascending=[True, False]),
                        max_rows=300,
                    )
            else:
                st.success("✅ Aucune semaine critique en couverture ni de dépassement DLUO sur l'horizon.")

            sku_opts_hj = synthese_hj_df["Article"].tolist()
            col_hj_sel1, col_hj_sel2 = st.columns([3.6, 1.0])
            with col_hj_sel2:
                st.markdown("<div style='height:1.75rem;'></div>", unsafe_allow_html=True)
                sel_all_hj = st.checkbox("Sélectionner tout", value=False, key="heijunka_sku_all")
            with col_hj_sel1:
                sku_sel_hj_list = st.multiselect(
                    "Visualiser la trajectoire Heijunka variable & couverture (SKU)",
                    options=sku_opts_hj,
                    default=[sku_opts_hj[0]] if sku_opts_hj else [],
                    disabled=sel_all_hj,
                    key="heijunka_sku_sel_multi",
                )

            active_skus_hj = sku_opts_hj if (sel_all_hj or not sku_sel_hj_list) else sku_sel_hj_list
            sub_hj_raw = detail_hj_df[detail_hj_df["Article"].isin(active_skus_hj)].copy()
            if len(active_skus_hj) == 1:
                sub_hj = sub_hj_raw.copy()
                dluo_sku_sel = int(sub_hj["DLUO_Mois"].iloc[0]) if not sub_hj.empty else 12
                plafond_lbl_hj = f"Plafond Stock DLUO ({dluo_sku_sel} mois × {ratio_dluo_pct}%)"
                title_hj = f"Planning Variable Heijunka (DLUO {dluo_sku_sel} mois) — {active_skus_hj[0]}"
            else:
                sem_order_hj = detail_hj_df["Semaine"].drop_duplicates().tolist()
                sub_hj = (
                    sub_hj_raw.groupby("Semaine", sort=False, as_index=False)[
                        ["Demande_Prev_hl", "Prod_Heijunka_hl", "Stock_Fin_hl", "Plafond_DLUO_hl"]
                    ]
                    .sum()
                )
                sub_hj["Semaine"] = pd.Categorical(sub_hj["Semaine"], categories=sem_order_hj, ordered=True)
                sub_hj = sub_hj.sort_values("Semaine").reset_index(drop=True)
                sub_hj["Semaine"] = sub_hj["Semaine"].astype(str)
                crit_sems_set = set(
                    sub_hj_raw.loc[
                        sub_hj_raw["Statut_Couverture"].str.contains("CRITIQUE", na=False), "Semaine"
                    ].tolist()
                )
                sub_hj["Statut_Couverture"] = np.where(
                    sub_hj["Semaine"].isin(crit_sems_set), "CRITIQUE", "OK"
                )
                plafond_lbl_hj = f"Plafond Stock DLUO cumulé (× {ratio_dluo_pct}%)"
                scope_lbl_hj = (
                    f"Tous les SKU ({len(active_skus_hj)})"
                    if (sel_all_hj or len(active_skus_hj) == len(sku_opts_hj))
                    else f"{len(active_skus_hj)} SKU sélectionnés"
                )
                title_hj = f"Planning Variable Heijunka — {scope_lbl_hj}"

            zoom_hj_axis = st.checkbox(
                "Zoomer sur Production & Stock (Plafond DLUO sur axe secondaire à droite)",
                value=True,
                key="hj_zoom_dual_axis",
            )

            fig_hj = go.Figure()
            fig_hj.add_trace(go.Bar(
                x=sub_hj["Semaine"], y=sub_hj["Demande_Prev_hl"],
                name="Prévision Vente (hl)", marker_color="#38BDF8", opacity=0.72,
            ))
            fig_hj.add_trace(go.Scatter(
                x=sub_hj["Semaine"], y=sub_hj["Prod_Heijunka_hl"],
                name="Production Variable Heijunka (hl)", mode="lines+markers",
                line=dict(color="#BEF264", width=3),
            ))
            fig_hj.add_trace(go.Scatter(
                x=sub_hj["Semaine"], y=sub_hj["Stock_Fin_hl"],
                name="Stock Projeté Fin Semaine (hl)", mode="lines",
                line=dict(color="#6EE7B7", width=2.4, dash="dot"),
            ))
            fig_hj.add_trace(go.Scatter(
                x=sub_hj["Semaine"], y=sub_hj["Plafond_DLUO_hl"],
                name=plafond_lbl_hj, mode="lines",
                line=dict(color="#A78BFA", width=1.8, dash="dash"),
                yaxis="y2" if zoom_hj_axis else "y",
            ))

            sub_crit = sub_hj[sub_hj["Statut_Couverture"].str.contains("CRITIQUE", na=False)]
            if not sub_crit.empty:
                fig_hj.add_trace(go.Scatter(
                    x=sub_crit["Semaine"],
                    y=sub_crit["Stock_Fin_hl"],
                    name="Semaine Critique Couverture",
                    mode="markers",
                    marker=dict(color="#EF4444", size=9, opacity=0.88, symbol="diamond", line=dict(color="#FFFFFF", width=1.2)),
                ))
                for sem_c in sub_crit["Semaine"].tolist():
                    fig_hj.add_vrect(
                        x0=sem_c, x1=sem_c,
                        fillcolor="rgba(239, 68, 68, 0.14)", line_width=0,
                    )

            layout_hj_kwargs = dict(
                template="plotly_dark",
                paper_bgcolor="rgba(11, 43, 38, 0.55)",
                plot_bgcolor="rgba(5, 31, 32, 0.72)",
                title=title_hj,
                xaxis_title="Semaine 2027",
                yaxis_title="Volume Demande / Production / Stock (hl)",
                barmode="group",
                height=500,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            if zoom_hj_axis:
                layout_hj_kwargs["yaxis2"] = dict(
                    title="Plafond Stock DLUO (hl)",
                    overlaying="y",
                    side="right",
                    showgrid=False,
                    rangemode="tozero",
                )
            fig_hj.update_layout(**layout_hj_kwargs)
            fig_hj = style_plotly_readable(fig_hj)
            st.plotly_chart(fig_hj, use_container_width=True)

            st.markdown("#### Synthèse Besoin Net, DLUO & Semaines Critiques par SKU")
            render_sop_table(
                synthese_hj_df.sort_values(["Nb_Semaines_Critiques", "Besoin_Net_Total_hl"], ascending=[False, False]),
                max_rows=300,
            )

            st.markdown("#### Planning Hebdomadaire Détaillé (Variable & Couverture)")
            render_sop_table(detail_hj_df, max_rows=500)

            buf_hj = io.BytesIO()
            with pd.ExcelWriter(buf_hj, engine="openpyxl") as writer_hj:
                synthese_hj_df.to_excel(writer_hj, sheet_name="Synthese_Heijunka", index=False)
                detail_hj_df.to_excel(writer_hj, sheet_name="Planning_Hebdo_Heijunka", index=False)
                crit_df.to_excel(writer_hj, sheet_name="Semaines_Critiques", index=False)
            st.download_button(
                label="📥 Télécharger le Besoin Planifié Heijunka (.xlsx)",
                data=buf_hj.getvalue(),
                file_name="Besoin_Planifie_Heijunka_2027.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_heijunka_xlsx",
            )

with tab_mix:
    st.subheader("MIX Segment & Marque — Part des segments et poids des marques")

    if df_view.empty:
        st.info("Aucune donnée disponible pour la sélection actuelle.")
    else:
        mode_mix = st.radio(
            "Base de volume 2027 pour le calcul du MIX",
            ["Prévision 2027 Net (Contrainte)", "Prévision 2027 Non Contrainte (Demande brute)"],
            horizontal=True,
            key="mix_mode_vol_2027",
        )
        is_mix_net = mode_mix.startswith("Prévision 2027 Net")
        col_mix_2027 = "Prev_2027_Contrainte_hl" if is_mix_net else "Baseline_2027_NC_hl"

        df_mix_base = df_view.copy()
        df_mix_base["_Vol_2026_ref_hl"] = (
            df_mix_base["Real_2026_hl"] if is_mix_net else (df_mix_base["SARR_NC_hl_m"] * 12.0)
        )
        df_mix_base["_Vol_2027_ref_hl"] = df_mix_base[col_mix_2027]

        # 1) Agrégation par Segment
        df_mix_seg = (
            df_mix_base.groupby("Segment", as_index=False)
            .agg(
                Nb_SKU=("Article", "nunique"),
                Vol_2026_hl=("_Vol_2026_ref_hl", "sum"),
                Prev_2027_hl=("_Vol_2027_ref_hl", "sum"),
            )
            .sort_values("Prev_2027_hl", ascending=False)
            .reset_index(drop=True)
        )
        tot_2026_mix = float(df_mix_seg["Vol_2026_hl"].sum())
        tot_2027_mix = float(df_mix_seg["Prev_2027_hl"].sum())

        df_mix_seg["Part_2026_%"] = np.where(
            tot_2026_mix > 0, df_mix_seg["Vol_2026_hl"] / tot_2026_mix * 100.0, 0.0
        )
        df_mix_seg["Part_Global_2027_%"] = np.where(
            tot_2027_mix > 0, df_mix_seg["Prev_2027_hl"] / tot_2027_mix * 100.0, 0.0
        )
        df_mix_seg["Ecart_Part_%"] = df_mix_seg["Part_Global_2027_%"] - df_mix_seg["Part_2026_%"]

        # 2) Agrégation par Segment × Marque
        df_mix_brand = (
            df_mix_base.groupby(["Segment", "Marque"], as_index=False)
            .agg(
                Nb_SKU=("Article", "nunique"),
                Vol_2026_hl=("_Vol_2026_ref_hl", "sum"),
                Prev_2027_hl=("_Vol_2027_ref_hl", "sum"),
            )
        )
        seg_tot_2026 = df_mix_brand.groupby("Segment")["Vol_2026_hl"].transform("sum")
        seg_tot_2027 = df_mix_brand.groupby("Segment")["Prev_2027_hl"].transform("sum")

        df_mix_brand["Poids_Segment_2026_%"] = np.where(
            seg_tot_2026 > 0, df_mix_brand["Vol_2026_hl"] / seg_tot_2026 * 100.0, 0.0
        )
        df_mix_brand["Poids_Segment_2027_%"] = np.where(
            seg_tot_2027 > 0, df_mix_brand["Prev_2027_hl"] / seg_tot_2027 * 100.0, 0.0
        )
        df_mix_brand["Ecart_Poids_%"] = (
            df_mix_brand["Poids_Segment_2027_%"] - df_mix_brand["Poids_Segment_2026_%"]
        )
        df_mix_brand["Part_Global_2027_%"] = np.where(
            tot_2027_mix > 0, df_mix_brand["Prev_2027_hl"] / tot_2027_mix * 100.0, 0.0
        )
        seg_order_map = {s: idx for idx, s in enumerate(df_mix_seg["Segment"].tolist())}
        df_mix_brand["_seg_ord"] = df_mix_brand["Segment"].map(seg_order_map).fillna(999)
        df_mix_brand = (
            df_mix_brand.sort_values(["_seg_ord", "Poids_Segment_2027_%"], ascending=[True, False])
            .drop(columns=["_seg_ord"])
            .reset_index(drop=True)
        )

        # KPIs synthétiques
        km1, km2, km3, km4 = st.columns(4)
        km1.metric("Segments actifs", f"{len(df_mix_seg)}")
        km2.metric("Marques actives", f"{df_mix_brand['Marque'].nunique()}")
        st.session_state.setdefault("sop_tabs_context", {})["mix_segment_marque"] = {
            "segments": df_mix_seg.to_dict("records"),
            "marques_top20": df_mix_brand.drop(columns=["_seg_ord"], errors="ignore").head(20).to_dict("records"),
        }
        km3.metric("Prévision 2027 globale (hl)", f"{tot_2027_mix:,.0f}".replace(",", " "))
        if not df_mix_seg.empty:
            top_seg_row = df_mix_seg.iloc[0]
            km4.metric(
                "Segment leader",
                str(top_seg_row["Segment"]),
                f"{top_seg_row['Part_Global_2027_%']:.2f}% du volume global",
            )
        else:
            km4.metric("Segment leader", "—")

        # --- SECTION 1 : Part en % des Segments par rapport au volume global ---
        st.markdown("#### 1. Part des Segments par rapport au volume (Prévision globale 2027)")
        col_seg_chart, col_seg_tbl = st.columns([1.05, 1.25])
        with col_seg_chart:
            seg_palette = ["#6EE7B7", "#14B8A6", "#38BDF8", "#F59E0B", "#A78BFA", "#F472B6"]
            pull_vals = [
                0.08 if pct < 2.0 else (0.04 if pct < 5.0 else 0.0)
                for pct in df_mix_seg["Part_Global_2027_%"]
            ]
            fig_seg_pie = go.Figure(
                data=[
                    go.Pie(
                        labels=df_mix_seg["Segment"],
                        values=df_mix_seg["Prev_2027_hl"],
                        hole=0.50,
                        rotation=45,
                        pull=pull_vals,
                        texttemplate="%{label}<br>%{percent:.2%}",
                        textposition="outside",
                        automargin=True,
                        marker=dict(
                            colors=seg_palette[: len(df_mix_seg)],
                            line=dict(color="#051F20", width=2),
                        ),
                        hovertemplate=(
                            "<b>%{label}</b><br>"
                            "Prévision 2027 : %{value:,.0f} hl<br>"
                            "Part globale : %{percent:.2%}<extra></extra>"
                        ),
                    )
                ]
            )
            fig_seg_pie.update_layout(
                title="Répartition du volume global 2027 par Segment (%)",
                height=470,
                margin=dict(t=85, b=45, l=40, r=40),
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            )
            fig_seg_pie = style_plotly_readable(fig_seg_pie)
            st.plotly_chart(fig_seg_pie, use_container_width=True)

        with col_seg_tbl:
            st.markdown("**Tableau — Poids des Segments dans la prévision globale**")
            render_sop_table(df_mix_seg, max_rows=50)

        # --- SECTION 2 : Poids des Marques & SKU rattachés ---
        st.markdown("#### 2. Poids des Marques & Détail par SKU")
        seg_list_ordered = df_mix_seg["Segment"].tolist()
        brand_list_ordered = df_mix_brand.sort_values("Prev_2027_hl", ascending=False)["Marque"].unique().tolist()
        seg_palette = ["#6EE7B7", "#14B8A6", "#38BDF8", "#F59E0B", "#A78BFA", "#F472B6"]
        seg_color_map = {s: seg_palette[i % len(seg_palette)] for i, s in enumerate(seg_list_ordered)}

        def _get_brand_logo_b64_mix(brand_label: str) -> str | None:
            fname = BRAND_BG_FILES.get(str(brand_label))
            if not fname:
                return None
            fpath = Path(__file__).resolve().parent / fname
            if not fpath.exists():
                return None
            b64_str, _ = _load_rounded_logo_b64(str(fpath), fpath.stat().st_mtime)
            return b64_str

        col_mix_opt1, col_mix_opt2, col_mix_opt3 = st.columns([1.2, 1.3, 1.3])
        with col_mix_opt1:
            vue_mix_mode = st.radio(
                "Niveau d'affichage",
                ["Par Marque", "Voir par SKU"],
                horizontal=True,
                key="mix_view_level",
            )
        with col_mix_opt2:
            seg_focus_mix = st.selectbox(
                "Filtrer par Segment",
                ["Tous les segments"] + seg_list_ordered,
                key="mix_focus_segment_tbl",
            )
        with col_mix_opt3:
            _brands_for_seg = (
                brand_list_ordered
                if seg_focus_mix == "Tous les segments"
                else df_mix_brand[df_mix_brand["Segment"] == seg_focus_mix]["Marque"].unique().tolist()
            )
            brand_focus_mix = st.selectbox(
                "Filtrer par Marque (SKU rattachés)",
                ["Toutes les marques"] + _brands_for_seg,
                key="mix_focus_brand_tbl",
            )

        is_all_segments = seg_focus_mix == "Tous les segments"
        is_all_brands = brand_focus_mix == "Toutes les marques"
        is_sku_view = (vue_mix_mode == "Voir par SKU") or (not is_all_brands)

        # Préparation du MIX par SKU
        df_mix_sku = (
            df_mix_base.groupby(["Segment", "Marque", "Article", "Format"], as_index=False)
            .agg(
                Vol_2026_hl=("_Vol_2026_ref_hl", "sum"),
                Prev_2027_hl=("_Vol_2027_ref_hl", "sum"),
            )
        )
        _brand_tot_27 = df_mix_sku.groupby("Marque")["Prev_2027_hl"].transform("sum")
        _seg_tot_27_sku = df_mix_sku.groupby("Segment")["Prev_2027_hl"].transform("sum")
        df_mix_sku["Poids_Marque_2027_%"] = np.where(_brand_tot_27 > 0, df_mix_sku["Prev_2027_hl"] / _brand_tot_27 * 100.0, 0.0)
        df_mix_sku["Poids_Segment_2027_%"] = np.where(_seg_tot_27_sku > 0, df_mix_sku["Prev_2027_hl"] / _seg_tot_27_sku * 100.0, 0.0)
        df_mix_sku["Part_Global_2027_%"] = np.where(tot_2027_mix > 0, df_mix_sku["Prev_2027_hl"] / tot_2027_mix * 100.0, 0.0)

        if not is_sku_view:
            metric_col_mix = "Part_Global_2027_%" if is_all_segments else "Poids_Segment_2027_%"
            df_mix_disp_tbl = (
                df_mix_brand.sort_values("Part_Global_2027_%", ascending=False).copy()
                if is_all_segments
                else df_mix_brand[df_mix_brand["Segment"] == seg_focus_mix].copy()
            )
            df_plot_mix = df_mix_disp_tbl[df_mix_disp_tbl[metric_col_mix] > 0].copy()
            df_plot_mix["_y_label"] = df_plot_mix["Segment"] + " — " + df_plot_mix["Marque"]
            df_plot_mix = df_plot_mix.sort_values(metric_col_mix, ascending=True).reset_index(drop=True)

            fig_brand_bar = go.Figure()
            for seg_name in seg_list_ordered:
                sub_s = df_plot_mix[df_plot_mix["Segment"] == seg_name]
                if sub_s.empty:
                    continue
                fig_brand_bar.add_trace(
                    go.Bar(
                        name=seg_name,
                        orientation="h",
                        y=sub_s["_y_label"],
                        x=sub_s[metric_col_mix],
                        text=[
                            f"{p_val:.2f}% ({vol:,.0f} hl)".replace(",", " ")
                            for p_val, vol in zip(sub_s[metric_col_mix], sub_s["Prev_2027_hl"])
                        ],
                        textposition="outside",
                        cliponaxis=False,
                        marker_color=seg_color_map.get(seg_name, "#6EE7B7"),
                        customdata=np.stack(
                            [sub_s["Prev_2027_hl"], sub_s["Part_Global_2027_%"], sub_s["Poids_Segment_2027_%"], sub_s["Segment"], sub_s["Marque"]],
                            axis=-1,
                        ),
                        hovertemplate=(
                            "<b>%{customdata[3]} — %{customdata[4]}</b><br>"
                            "Part globale 2027 : %{customdata[1]:.2f}%<br>"
                            "Poids dans le segment 2027 : %{customdata[2]:.2f}%<br>"
                            "Prévision 2027 : %{customdata[0]:,.0f} hl<extra></extra>"
                        ),
                    )
                )

            for _, r_b in df_plot_mix.iterrows():
                b64_logo = _get_brand_logo_b64_mix(r_b["Marque"])
                if b64_logo:
                    fig_brand_bar.add_layout_image(
                        dict(
                            source=f"data:image/png;base64,{b64_logo}",
                            xref="paper", yref="y",
                            x=-0.008, y=r_b["_y_label"],
                            sizex=0.052, sizey=0.80,
                            xanchor="right", yanchor="middle", layer="above",
                        )
                    )

            max_pos_pct = float(df_plot_mix[metric_col_mix].max()) if not df_plot_mix.empty else 100.0
            x_label_base = "Part du volume global (%)" if is_all_segments else f"Poids dans le segment {seg_focus_mix} (%)"
            chart_title_mix = (
                "Poids (%) de chaque Marque par rapport au volume global 2027"
                if is_all_segments
                else f"Poids (%) des Marques dans le segment {seg_focus_mix} (2027)"
            )
            fig_brand_bar.update_layout(
                barmode="overlay",
                title=chart_title_mix,
                xaxis=dict(type="linear", range=[0, max(max_pos_pct * 1.25, 10.0)], ticksuffix="%", title=x_label_base),
                yaxis=dict(title="", showticklabels=False, ticklen=0, categoryorder="array", categoryarray=df_plot_mix["_y_label"].tolist()),
                height=max(420, 48 * len(df_plot_mix) + 120),
                margin=dict(l=85, r=140, t=75, b=55),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            fig_brand_bar = style_plotly_readable(fig_brand_bar)
            st.plotly_chart(fig_brand_bar, use_container_width=True)
            st.markdown("**Tableau détaillé — Poids des Marques par Segment**")
        else:
            # Vue par SKU (tous les SKU ou SKU rattachés à la marque sélectionnée)
            df_mix_disp_tbl = df_mix_sku.copy()
            if not is_all_segments:
                df_mix_disp_tbl = df_mix_disp_tbl[df_mix_disp_tbl["Segment"] == seg_focus_mix]
            if not is_all_brands:
                df_mix_disp_tbl = df_mix_disp_tbl[df_mix_disp_tbl["Marque"] == brand_focus_mix]

            if not is_all_brands:
                metric_col_sku = "Poids_Marque_2027_%"
                x_label_sku = f"Poids dans la marque {brand_focus_mix} (%)"
                chart_title_sku = f"SKU rattachés à la marque {brand_focus_mix} — Poids (%) et Volume 2027"
            elif not is_all_segments:
                metric_col_sku = "Poids_Segment_2027_%"
                x_label_sku = f"Poids dans le segment {seg_focus_mix} (%)"
                chart_title_sku = f"Tous les SKU du segment {seg_focus_mix} — Poids (%)"
            else:
                metric_col_sku = "Part_Global_2027_%"
                x_label_sku = "Part du volume global (%)"
                chart_title_sku = "Tous les SKU — Part du volume global 2027 (%)"

            df_mix_disp_tbl = df_mix_disp_tbl.sort_values(metric_col_sku, ascending=False).reset_index(drop=True)
            df_plot_sku = df_mix_disp_tbl[df_mix_disp_tbl[metric_col_sku] > 0].sort_values(metric_col_sku, ascending=True).reset_index(drop=True)

            fig_sku_bar = go.Figure()
            for seg_name in seg_list_ordered:
                sub_s = df_plot_sku[df_plot_sku["Segment"] == seg_name]
                if sub_s.empty:
                    continue
                fig_sku_bar.add_trace(
                    go.Bar(
                        name=seg_name,
                        orientation="h",
                        y=sub_s["Article"],
                        x=sub_s[metric_col_sku],
                        text=[
                            f"{p_val:.2f}% ({vol:,.0f} hl)".replace(",", " ")
                            for p_val, vol in zip(sub_s[metric_col_sku], sub_s["Prev_2027_hl"])
                        ],
                        textposition="outside",
                        cliponaxis=False,
                        marker_color=seg_color_map.get(seg_name, "#6EE7B7"),
                        customdata=np.stack(
                            [sub_s["Prev_2027_hl"], sub_s["Poids_Marque_2027_%"], sub_s["Poids_Segment_2027_%"], sub_s["Part_Global_2027_%"], sub_s["Marque"]],
                            axis=-1,
                        ),
                        hovertemplate=(
                            "<b>%{y}</b> (Marque : %{customdata[4]})<br>"
                            "Poids dans la marque : %{customdata[1]:.2f}%<br>"
                            "Poids dans le segment : %{customdata[2]:.2f}%<br>"
                            "Part globale : %{customdata[3]:.2f}%<br>"
                            "Prévision 2027 : %{customdata[0]:,.0f} hl<extra></extra>"
                        ),
                    )
                )

            max_sku_pct = float(df_plot_sku[metric_col_sku].max()) if not df_plot_sku.empty else 100.0
            fig_sku_bar.update_layout(
                barmode="overlay",
                title=chart_title_sku,
                xaxis=dict(type="linear", range=[0, max(max_sku_pct * 1.28, 10.0)], ticksuffix="%", title=x_label_sku),
                yaxis=dict(title="", automargin=True, categoryorder="array", categoryarray=df_plot_sku["Article"].tolist()),
                height=max(440, 28 * len(df_plot_sku) + 130),
                margin=dict(l=220, r=140, t=75, b=55),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            fig_sku_bar = style_plotly_readable(fig_sku_bar)
            st.plotly_chart(fig_sku_bar, use_container_width=True)
            st.markdown(f"**Tableau détaillé — {len(df_mix_disp_tbl)} SKU**")

        # Tableau détaillé avec logo à côté de chaque nom de marque
        headers_mix_html = "".join(f"<th>{html.escape(str(c))}</th>" for c in df_mix_disp_tbl.columns)
        rows_mix_html = []
        for _, r_m in df_mix_disp_tbl.head(300).iterrows():
            cells_m = []
            for col_m in df_mix_disp_tbl.columns:
                val_m = r_m[col_m]
                if col_m == "Marque":
                    b64_m = _get_brand_logo_b64_mix(str(val_m))
                    logo_tag = (
                        f'<img src="data:image/png;base64,{b64_m}" '
                        'style="width:24px;height:24px;object-fit:contain;border-radius:6px;'
                        'vertical-align:middle;margin-right:8px;background:rgba(255,255,255,0.06);" />'
                        if b64_m
                        else ""
                    )
                    cells_m.append(f"<td>{logo_tag}{html.escape(str(val_m))}</td>")
                elif pd.isna(val_m):
                    cells_m.append("<td>—</td>")
                elif isinstance(val_m, (int, np.integer)):
                    cells_m.append(f'<td class="num">{int(val_m):,}</td>'.replace(",", " "))
                elif isinstance(val_m, (float, np.floating)):
                    col_ml = str(col_m).lower()
                    if "%" in col_m:
                        txt_m = (
                            f"{float(val_m):+.2f}%"
                            if ("ecart" in col_ml or "ajustement" in col_ml or "vs" in col_ml)
                            else f"{float(val_m):.2f}%"
                        )
                    else:
                        txt_m = f"{float(val_m):,.1f}".replace(",", " ")
                    cells_m.append(f'<td class="num">{html.escape(txt_m)}</td>')
                else:
                    cells_m.append(f"<td>{html.escape(str(val_m))}</td>")
            rows_mix_html.append("<tr>" + "".join(cells_m) + "</tr>")

        st.markdown(
            '<div class="sop-table-wrap"><table class="sop-grid-table">'
            f"<thead><tr>{headers_mix_html}</tr></thead>"
            f"<tbody>{''.join(rows_mix_html)}</tbody>"
            "</table></div>",
            unsafe_allow_html=True,
        )

        buf_mix = io.BytesIO()
        with pd.ExcelWriter(buf_mix, engine="openpyxl") as writer_mix:
            df_mix_seg.to_excel(writer_mix, sheet_name="MIX_Segments", index=False)
            df_mix_brand.to_excel(writer_mix, sheet_name="MIX_Marques_par_Segment", index=False)
            df_mix_sku.sort_values(["Segment", "Marque", "Prev_2027_hl"], ascending=[True, True, False]).to_excel(
                writer_mix, sheet_name="MIX_SKU_par_Marque", index=False
            )
        st.download_button(
            label="📥 Télécharger MIX Segment, Marque & SKU (.xlsx)",
            data=buf_mix.getvalue(),
            file_name="MIX_Segment_Marque_SKU_2027.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_mix_seg_marque_xlsx",
        )

# ==============================================================================
# 5. ONGLET « BUDGET & OBJECTIF COMMERCIAL » (ajout)
# ==============================================================================
BO_BASES = {
    "Prévision nette (contrainte)": "Net_2027_",
    "Prévision non contrainte (demande brute)": "Prev_2027_",
}


def _bo_ag_code(v) -> str:
    s = str(v).strip().split("-")[0].strip()
    return s.zfill(2) if s.isdigit() else s


def _bo_art_budget(v) -> str:  # le budget n'a pas de code article : on ne coupe pas sur « - »
    return " ".join(str(v).split()).lower()


def _bo_art_app(v) -> str:  # « CODE-Libellé » -> « libellé »
    s = str(v).strip()
    return " ".join((s.split("-", 1)[1] if "-" in s else s).split()).lower()


@st.cache_data(show_spinner=False)
def bo_parse_budget(content: bytes) -> pd.DataFrame:
    raw = pd.read_excel(io.BytesIO(content))
    raw.columns = [str(c).strip() for c in raw.columns]
    mcols = [str(i) for i in range(1, 13)]
    missing = [c for c in ["Article", "Agence"] + mcols if c not in raw.columns]
    if missing:
        raise ValueError("Colonnes manquantes : " + ", ".join(missing))
    d = raw.dropna(subset=["Article", "Agence"]).copy()
    d = d[d["Article"].astype(str).str.strip().str.lower() != "total"]
    for c in mcols:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0.0)
    d["ag_code"] = d["Agence"].map(_bo_ag_code)
    d["art_norm"] = d["Article"].map(_bo_art_budget)
    d["Article_budget"] = d["Article"].astype(str).str.strip()
    out = d.groupby(["ag_code", "art_norm"], as_index=False).agg(
        {"Article_budget": "first", **{c: "sum" for c in mcols}}
    )
    return out.rename(columns=dict(zip(mcols, [f"B_{m}" for m in MOIS_LBL])))


def bo_compute_budget_view(df_all, mask, budget, obj, prefix):
    """Calcule budget, prévision et objectif réparti par ligne (SKU × agence) et par mois.

    df_all : portefeuille complet (clé de répartition), mask : lignes visibles après filtres,
    budget : sortie de bo_parse_budget (ou None), obj : 12 objectifs mensuels (NaN = non saisi).
    """
    P = df_all[[f"{prefix}{m}" for m in MOIS_LBL]].to_numpy(float)
    tot = P.sum(axis=0)
    weights = np.divide(P, tot, out=np.zeros_like(P), where=tot > 0)
    A = weights * np.nan_to_num(np.asarray(obj, float))[None, :]  # objectif réparti par le poids

    B = np.zeros_like(P)
    hors = pd.DataFrame()
    if budget is not None:
        keys = pd.MultiIndex.from_arrays(
            [df_all["ag_code"].map(_bo_ag_code), df_all["Article"].map(_bo_art_app)]
        )
        bi = budget.set_index(["ag_code", "art_norm"])
        B = bi[[f"B_{m}" for m in MOIS_LBL]].reindex(keys).fillna(0.0).to_numpy(float)
        B[keys.duplicated()] = 0.0  # évite de compter deux fois un budget
        hors = bi[~bi.index.isin(keys)].reset_index()
    return {"P": P, "A": A, "B": B, "tot": tot, "mask": np.asarray(mask), "hors": hors}


def _bo_pct(a, b):
    return np.where(b > 0, (a / np.where(b > 0, b, 1) - 1.0) * 100.0, np.nan)


def _bo_filter_hors(hors_df, ag_name_map, active_filters=None):
    if hors_df is None or hors_df.empty:
        return pd.DataFrame()
    h = hors_df.copy()
    ag_map = ag_name_map or {}
    h["nom agence"] = h["ag_code"].map(ag_map).fillna(h["ag_code"])
    h["Article"] = h["Article_budget"].astype(str)
    sb_h = h["Article"].apply(classify_segment_brand)
    h["Segment"] = sb_h.apply(lambda x: x[0])
    h["Marque"] = sb_h.apply(lambda x: x[1])
    h["Format"] = h["Article"].apply(classify_format)
    flt = active_filters or {}
    if flt.get("sel_act"):
        return h.iloc[0:0].copy()
    if flt.get("sel_reg"):
        h["Region_SOP"] = h["ag_code"].apply(get_agency_region_sop)
        h = h[h["Region_SOP"].isin(flt["sel_reg"])]
    if flt.get("sel_ag"):
        sel_ag_vals = set(flt["sel_ag"])
        sel_ag_codes = {_bo_ag_code(v) for v in sel_ag_vals}
        h = h[h["nom agence"].isin(sel_ag_vals) | h["ag_code"].isin(sel_ag_codes)]
    if flt.get("sel_seg"):
        h = h[h["Segment"].isin(flt["sel_seg"])]
    if flt.get("sel_marque"):
        h = h[h["Marque"].isin(flt["sel_marque"])]
    if flt.get("sel_sku"):
        h = h[h["Article"].isin(flt["sel_sku"])]
    if flt.get("sel_fmt"):
        h = h[h["Format"].isin(flt["sel_fmt"])]
    return h.reset_index(drop=True)


def bo_render_budget_tab(df_all, df_view, table_fn, style_fn, ag_name_map=None, active_filters=None):
    st.subheader("Budget & Objectif commercial 2027")
    if df_all.empty:
        st.info("Aucune donnée de prévision disponible.")
        return

    c_up, c_base = st.columns([1.6, 1.4])
    with c_up:
        up = st.file_uploader("Fichier Budget (Excel : Article, Agence, colonnes 1 à 12)",
                              type=["xlsx"], key="up_budget_2027")
    with c_base:
        base_lbl = st.radio("Base de la prévision (clé de répartition et comparaison)",
                            list(BO_BASES), key="radio_budget_base")
    prefix = BO_BASES[base_lbl]

    budget = None
    if up is not None:
        try:
            budget = bo_parse_budget(up.getvalue())
        except Exception as exc:
            st.error(f"Lecture du budget impossible : {exc}")

    # --- Saisie des objectifs mensuels ---
    st.session_state.setdefault("obj_vals", [None] * 12)
    st.session_state.setdefault("obj_ver", 0)
    _mask_filt_bo = df_all.index.isin(df_view.index)
    p_tot = df_all.loc[_mask_filt_bo, [f"{prefix}{m}" for m in MOIS_LBL]].sum().to_numpy(float)
    b_tot = None
    if budget is not None:
        _res_tot = bo_compute_budget_view(df_all, _mask_filt_bo, budget,
                                          [np.nan] * 12, prefix)
        _hors_tot_filt = _bo_filter_hors(_res_tot["hors"], ag_name_map, active_filters)
        _hors_tot_m = (_hors_tot_filt[[f"B_{m}" for m in MOIS_LBL]].to_numpy(float).sum(axis=0)
                       if len(_hors_tot_filt) else np.zeros(12, float))
        b_tot = _res_tot["B"][_mask_filt_bo].sum(axis=0) + _hors_tot_m

    st.markdown(
        """<style>
        .bo-obj-hdr {
            text-align: center; font-size: 15px; font-weight: 700; color: #8EB69B;
            padding: 8px 4px; border-bottom: 1px solid rgba(142, 182, 155, 0.35);
            background: rgba(11, 43, 38, 0.65);
        }
        .bo-obj-cell {
            text-align: center; font-size: 15px; font-weight: 600; color: #E6F4EE;
            padding: 8px 4px; line-height: 2.0;
        }
        .bo-obj-wrap [data-testid="stNumberInput"] input {
            text-align: center !important;
            font-size: 15px !important;
            font-weight: 600 !important;
        }
        </style>""",
        unsafe_allow_html=True,
    )
    c_ed, c_help = st.columns([2.1, 1.1])
    obj_inputs = []
    with c_ed:
        st.markdown('<div class="bo-obj-wrap">', unsafe_allow_html=True)
        h_cols = st.columns([0.75, 1.15, 1.15, 1.55])
        for hc, h_lbl in zip(h_cols, ["Mois", "Prévision (hl)", "Budget (hl)", "Objectif commercial (hl)"]):
            hc.markdown(f'<div class="bo-obj-hdr">{h_lbl}</div>', unsafe_allow_html=True)
        _ver = st.session_state["obj_ver"]
        for i, m_lbl in enumerate(MOIS_LBL):
            rc = st.columns([0.75, 1.15, 1.15, 1.55])
            p_str = f"{float(p_tot[i]):,.1f}".replace(",", " ")
            b_str = f"{float(b_tot[i]):,.1f}".replace(",", " ") if b_tot is not None else "—"
            rc[0].markdown(f'<div class="bo-obj-cell">{m_lbl}</div>', unsafe_allow_html=True)
            rc[1].markdown(f'<div class="bo-obj-cell">{p_str}</div>', unsafe_allow_html=True)
            rc[2].markdown(f'<div class="bo-obj-cell">{b_str}</div>', unsafe_allow_html=True)
            cur_v = st.session_state["obj_vals"][i]
            val_in = rc[3].number_input(
                f"Objectif {m_lbl}",
                min_value=0.0,
                step=100.0,
                value=float(cur_v) if cur_v is not None else None,
                format="%.1f",
                placeholder="Saisir...",
                label_visibility="collapsed",
                key=f"bo_obj_in_{i}_{_ver}",
            )
            obj_inputs.append(val_in)
        st.markdown("</div>", unsafe_allow_html=True)
    with c_help:
        st.caption(
            "Saisissez l'objectif national de chaque mois. Il est réparti sur chaque couple "
            "SKU × agence selon son **poids dans la prévision du mois** (base choisie), calculé "
            "sur tout le portefeuille : les filtres affichent donc la part correspondante."
        )
        b1, b2, b3 = st.columns(3)
        new_vals = None
        if b1.button("Pré-remplir : prévision", key="obj_fill_prev"):
            new_vals = [round(float(v), 1) for v in p_tot]
        if b2.button("Pré-remplir : budget", key="obj_fill_bud", disabled=b_tot is None):
            new_vals = [round(float(v), 1) for v in b_tot]
        if b3.button("Effacer", key="obj_clear"):
            new_vals = [None] * 12
        if new_vals is not None:
            st.session_state["obj_vals"] = new_vals
            st.session_state["obj_ver"] += 1
            st.rerun()
        obj = np.array([np.nan if v is None else float(v) for v in obj_inputs], dtype=float)
        st.metric("Objectif annuel saisi (national)", f"{np.nansum(obj):,.0f} hl".replace(",", " "))

    entered = ~np.isnan(obj)
    res = bo_compute_budget_view(df_all, df_all.index.isin(df_view.index), budget, obj, prefix)
    if (entered & (obj > 0) & (res["tot"] <= 0)).any():
        st.warning("Certains mois ont un objectif mais aucune prévision à répartir : objectif non réparti.")

    m_ = res["mask"]
    m_cols_b = [f"B_{m}" for m in MOIS_LBL]
    hors_all = res["hors"]
    hors_filt = _bo_filter_hors(hors_all, ag_name_map, active_filters)
    hors_mat = hors_filt[m_cols_b].to_numpy(float) if len(hors_filt) else np.zeros((0, 12), float)
    prev_m = res["P"][m_].sum(axis=0)
    bud_m = res["B"][m_].sum(axis=0) + hors_mat.sum(axis=0)
    obj_m = np.where(entered, res["A"][m_].sum(axis=0), np.nan)
    has_b = budget is not None

    # --- KPI ---
    prev_y, obj_y = float(prev_m.sum()), float(np.nansum(obj_m))
    bud_y = float(bud_m.sum())
    k = st.columns(4)
    k[0].metric("Prévision 2027 (hl)", f"{prev_y:,.0f}".replace(",", " "))
    k[1].metric("Budget 2027 (hl)", f"{bud_y:,.0f}".replace(",", " ") if has_b else "—")
    k[2].metric("Objectif commercial (hl)", f"{obj_y:,.0f}".replace(",", " "))
    if has_b and bud_y > 0:
        k[3].metric("Prévision vs Budget", f"{prev_y - bud_y:+,.0f} hl".replace(",", " "),
                    f"{(prev_y / bud_y - 1) * 100:+.2f}%")
    else:
        k[3].metric("Prévision vs Budget", "—")

    # --- Graphique combiné ---
    alert = (bud_m - prev_m > 0.5) if has_b else np.zeros(12, dtype=bool)  # mois où Budget > Prévision
    _fmt = lambda v: "" if pd.isna(v) else f"{v:,.0f}".replace(",", " ")
    top = float(np.nanmax(np.concatenate([bud_m, prev_m, np.nan_to_num(obj_m)]))) or 1.0
    fig = go.Figure()
    if has_b:
        fig.add_trace(go.Bar(x=MOIS_LBL, y=bud_m, name="Budget", marker_color="#14B8A6",
                             text=[_fmt(v) for v in bud_m], textposition="inside", insidetextanchor="end",
                             textangle=-90, textfont=dict(size=10, color="#051F20"), cliponaxis=False,
                             hovertemplate="<b>%{x}</b><br>Budget : %{y:,.0f} hl<extra></extra>"))
    fig.add_trace(go.Bar(x=MOIS_LBL, y=prev_m, name=f"Prévision ({'nette' if prefix == 'Net_2027_' else 'non contrainte'})",
                         marker_color="#6EE7B7",
                         text=[_fmt(v) for v in prev_m], textposition="inside", insidetextanchor="end",
                         textangle=-90, textfont=dict(size=10, color="#051F20"), cliponaxis=False,
                         hovertemplate="<b>%{x}</b><br>Prévision : %{y:,.0f} hl<extra></extra>"))
    fig.add_trace(go.Scatter(x=MOIS_LBL, y=obj_m, name="Objectif commercial", mode="lines+markers",
                             line=dict(color="#FBBF24", width=3), marker=dict(size=9),
                             text=[_fmt(v) for v in obj_m], textposition="top center",
                             textfont=dict(size=11, color="#FBBF24"), cliponaxis=False,
                             connectgaps=False,
                             hovertemplate="<b>%{x}</b><br>Objectif : %{y:,.0f} hl<extra></extra>"))
    for i in np.where(alert)[0]:  # bandeau rouge sur les mois en alerte
        fig.add_vrect(x0=i - 0.5, x1=i + 0.5, fillcolor="rgba(251, 113, 133, 0.14)", line_width=0, layer="below")
    if alert.any():
        _ia = np.where(alert)[0]
        _txt = [f"<b>{prev_m[i] - bud_m[i]:+,.0f} hl<br>{(prev_m[i] / bud_m[i] - 1) * 100:+.1f}%</b>".replace(",", " ")
                for i in _ia]
        fig.add_trace(go.Scatter(
            x=[MOIS_LBL[i] for i in _ia], y=[top * 1.08] * len(_ia),
            mode="markers+text", name="Alerte : Budget > Prévision (écart Prév − Budget)",
            marker=dict(symbol="triangle-down", size=14, color="#FB7185", line=dict(width=1, color="#FFFFFF")),
            text=_txt, textposition="top center", textfont=dict(size=12, color="#FB7185"), cliponaxis=False,
            customdata=np.column_stack([prev_m[_ia] - bud_m[_ia], (prev_m[_ia] / bud_m[_ia] - 1) * 100]),
            hovertemplate=("<b>%{x}</b><br>Budget supérieur à la prévision"
                           "<br>Écart : %{customdata[0]:+,.0f} hl (%{customdata[1]:+.1f}%)<extra></extra>")))
    fig.update_layout(
        template="plotly_dark", barmode="group", height=470,
        paper_bgcolor="rgba(11, 43, 38, 0.55)", plot_bgcolor="rgba(5, 31, 32, 0.72)",
        title="Objectif commercial vs Prévision vs Budget 2027 (hl)",
        yaxis=dict(title="Volume (hl)", tickformat=",.0f", gridcolor="rgba(142, 182, 155, 0.14)", range=[0, top * 1.38]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=80, b=45, l=65, r=25),
    )
    st.plotly_chart(style_fn(fig), use_container_width=True)

    if alert.any():
        det_al = " ; ".join(
            f"**{MOIS_LBL[i]}** ({prev_m[i] - bud_m[i]:+,.0f} hl, {(prev_m[i] / bud_m[i] - 1) * 100:+.1f}%)"
            for i in np.where(alert)[0]
        )
        st.warning((f"⚠️ **Budget supérieur à la prévision sur {int(alert.sum())} mois** "
                    f"(écart Prévision − Budget) : {det_al}. "
                    f"Manque cumulé sur ces mois : {float((bud_m - prev_m)[alert].sum()):,.0f} hl.").replace(",", " "))
    elif has_b:
        st.success("✅ La prévision couvre le budget sur tous les mois.")

    # --- Tableau mensuel ---
    nb = np.where(entered, obj_m, np.nan)
    df_m = pd.DataFrame({
        "Mois": MOIS_LBL,
        "Budget (hl)": bud_m if has_b else np.nan,
        "Prévision (hl)": prev_m,
        "Objectif (hl)": nb,
    })
    df_m["Ecart Prév vs Budget (hl)"] = df_m["Prévision (hl)"] - df_m["Budget (hl)"]
    df_m["Ecart Prév vs Budget %"] = _bo_pct(df_m["Prévision (hl)"], df_m["Budget (hl)"].fillna(0))
    df_m["Ecart Obj vs Budget (hl)"] = df_m["Objectif (hl)"] - df_m["Budget (hl)"]
    df_m["Ecart Obj vs Budget %"] = _bo_pct(df_m["Objectif (hl)"], df_m["Budget (hl)"].fillna(0))
    df_m["Ecart Obj vs Prév (hl)"] = df_m["Objectif (hl)"] - df_m["Prévision (hl)"]
    df_m["Ecart Obj vs Prév %"] = _bo_pct(df_m["Objectif (hl)"], df_m["Prévision (hl)"])
    df_m["Alerte"] = np.where(alert, "⚠️ Budget > Prév", "")
    tot_row = {"Mois": "TOTAL", "Budget (hl)": bud_y if has_b else np.nan,
               "Prévision (hl)": prev_y, "Objectif (hl)": obj_y if entered.any() else np.nan}
    # Les écarts du total ne portent que sur les mois avec objectif saisi
    pe, be = float(prev_m[entered].sum()), float(bud_m[entered].sum())
    tot_row["Ecart Prév vs Budget (hl)"] = prev_y - bud_y if has_b else np.nan
    tot_row["Ecart Prév vs Budget %"] = float(_bo_pct(np.array([prev_y]), np.array([bud_y]))[0]) if has_b else np.nan
    tot_row["Ecart Obj vs Budget (hl)"] = obj_y - be if (has_b and entered.any()) else np.nan
    tot_row["Ecart Obj vs Budget %"] = float(_bo_pct(np.array([obj_y]), np.array([be]))[0]) if (has_b and entered.any()) else np.nan
    tot_row["Ecart Obj vs Prév (hl)"] = obj_y - pe if entered.any() else np.nan
    tot_row["Ecart Obj vs Prév %"] = float(_bo_pct(np.array([obj_y]), np.array([pe]))[0]) if entered.any() else np.nan
    tot_row["Alerte"] = f"⚠️ {int(alert.sum())} mois" if alert.any() else ""
    df_m = pd.concat([df_m, pd.DataFrame([tot_row])], ignore_index=True)
    table_fn(df_m, max_rows=20)
    if entered.any() and not entered.all():
        st.caption("Les écarts du TOTAL « Objectif » ne portent que sur les mois où un objectif est saisi.")

    # --- Détail SKU × Agence (inclut les SKU du budget absents de la prévision) ---
    det = df_all.loc[m_, ["nom agence", "Article", "Segment", "Marque", "Format"]].copy()
    det["Budget_2027_hl"] = res["B"][m_].sum(axis=1)
    det["Prevision_2027_hl"] = res["P"][m_].sum(axis=1)
    det["Objectif_2027_hl"] = res["A"][m_].sum(axis=1)
    if len(hors_filt):
        det_hors = hors_filt[["nom agence", "Article", "Segment", "Marque", "Format"]].copy()
        det_hors["Budget_2027_hl"] = hors_mat.sum(axis=1)
        det_hors["Prevision_2027_hl"] = 0.0
        det_hors["Objectif_2027_hl"] = 0.0
        det = pd.concat([det, det_hors], ignore_index=True)
    det["Ecart_Prev_vs_Budget_%"] = _bo_pct(det["Prevision_2027_hl"], det["Budget_2027_hl"])
    det["Ecart_Obj_vs_Prev_%"] = _bo_pct(det["Objectif_2027_hl"], det["Prevision_2027_hl"])
    det = det.sort_values(["Objectif_2027_hl", "Budget_2027_hl"], ascending=[False, False])
    st.markdown("#### Détail par couple SKU × Agence")
    table_fn(det, max_rows=300)

    # --- Rapprochement du budget ---
    if has_b:
        tot_file = float(budget[m_cols_b].to_numpy().sum())
        tot_hors = float(hors_all[m_cols_b].to_numpy().sum()) if len(hors_all) else 0.0
        with st.expander((f"Rapprochement du budget : {tot_hors:,.0f} hl sur {tot_file:,.0f} hl "
                          "hors périmètre de la prévision (inclus dans le graphe et les tableaux)").replace(",", " ")):
            st.caption("Ces lignes (SKU × agence présents dans le fichier Budget mais absents de la prévision) "
                       "sont désormais intégrées au total Budget dans le graphique, le tableau mensuel, "
                       "le détail SKU × Agence (prévision = 0 hl) et l'export Excel.")
            if len(hors_all):
                _hors_disp = hors_all.assign(Budget_total_hl=hors_all[m_cols_b].sum(axis=1))
                table_fn(_hors_disp[["ag_code", "Article_budget", "Budget_total_hl"]]
                         .sort_values("Budget_total_hl", ascending=False), max_rows=100)

    st.session_state.setdefault("sop_tabs_context", {})["budget_objectif_2027"] = {
        "fichier_budget_charge": bool(has_b),
        "base_prevision": base_lbl,
        "budget_2027_total_hl": round(float(bud_y), 1) if has_b else None,
        "budget_fichier_complet_hl": round(float(tot_file), 1) if has_b else None,
        "budget_hors_perimetre_prev_hl": round(float(tot_hors), 1) if has_b else 0.0,
        "prevision_2027_hl": round(float(prev_y), 1),
        "objectif_commercial_2027_hl": round(float(obj_y), 1),
        "ecart_prev_vs_budget_hl": round(float(prev_y - bud_y), 1) if has_b else None,
        "ecart_prev_vs_budget_pct": round(float((prev_y / bud_y - 1) * 100), 2) if (has_b and bud_y > 0) else None,
        "synthese_mensuelle": df_m.to_dict("records"),
        "top20_sku_agence": det.head(20).to_dict("records"),
    }

    # --- Export ---
    buf = io.BytesIO()
    det_m = df_all.loc[m_, ["nom agence", "Article"]].copy()
    for lbl, arr in (("Budget", res["B"]), ("Prevision", res["P"]), ("Objectif", res["A"])):
        for i, mo in enumerate(MOIS_LBL):
            det_m[f"{lbl}_{mo}"] = arr[m_][:, i]
    if len(hors_filt):
        det_m_hors = hors_filt[["nom agence", "Article"]].copy()
        for i, mo in enumerate(MOIS_LBL):
            det_m_hors[f"Budget_{mo}"] = hors_mat[:, i]
            det_m_hors[f"Prevision_{mo}"] = 0.0
            det_m_hors[f"Objectif_{mo}"] = 0.0
        det_m = pd.concat([det_m, det_m_hors], ignore_index=True)
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df_m.to_excel(w, sheet_name="Synthese_mensuelle", index=False)
        det.to_excel(w, sheet_name="Detail_annuel", index=False)
        det_m.to_excel(w, sheet_name="Detail_mensuel", index=False)
    st.download_button("📥 Télécharger Budget / Prévision / Objectif (.xlsx)", data=buf.getvalue(),
                       file_name="Budget_Prevision_Objectif_2027.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       key="dl_budget_obj_xlsx")


with tab_budget:
    # Portefeuille complet avant les filtres de l'écran (clé de répartition) : mêmes règles que df_view
    _bo_all = df_res[df_res["Actif_3M"]].copy() if only_active else df_res.copy()
    if filter_active_2027_list:
        _bo_custom = {norm_article_name(x.get("Article", "")) for x in st.session_state["custom_new_products_2027"]}
        _bo_all = _bo_all[
            _bo_all["Article"].astype(str).apply(norm_article_name).isin(ACTIVE_SKUS_2027_NORM | _bo_custom)
        ].copy()
    _bo_all = _bo_all[
        [
            is_sku_agency_active_any_day_2027(a, g)
            for a, g in zip(_bo_all["Article"], _bo_all["ag_code"])
        ]
    ].copy()
    _bo_sb = _bo_all["Article"].apply(classify_segment_brand)
    _bo_all["Segment"] = _bo_sb.apply(lambda x: x[0])
    _bo_all["Marque"] = _bo_sb.apply(lambda x: x[1])
    _bo_ag_map = (
        df_res[["ag_code", "nom agence"]]
        .drop_duplicates()
        .assign(ag_code=lambda d: d["ag_code"].map(_bo_ag_code))
        .drop_duplicates("ag_code")
        .set_index("ag_code")["nom agence"]
        .to_dict()
    )
    _bo_filters = {
        "sel_reg": sel_reg,
        "sel_ag": sel_ag,
        "sel_seg": sel_seg,
        "sel_marque": sel_marque,
        "sel_sku": sel_sku,
        "sel_fmt": sel_fmt,
        "sel_act": sel_act,
    }
    bo_render_budget_tab(
        _bo_all, df_view, render_sop_table, style_plotly_readable,
        ag_name_map=_bo_ag_map, active_filters=_bo_filters,
    )

# Widget flottant de discussion instantanée en bas à droite : Chargé S&OP 😎
try:
    import inspect as _inspect
    from chatbot_sop_cloud import render_chatbot
    _bot_sig = _inspect.signature(render_chatbot)
    _tabs_ctx = st.session_state.get("sop_tabs_context", {})
    if "tabs_context" in _bot_sig.parameters:
        render_chatbot(df_view, tabs_context=_tabs_ctx)
    else:
        render_chatbot(df_view)
except Exception as exc:
    st.error(f"Impossible de charger le Chargé S&OP : {exc}")
