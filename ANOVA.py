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
    page_title="S&OP Boissons — Analyse SARR SKU × Agence",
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


def norm_article_name(article: str) -> str:
    s = str(article).strip()
    return (s.split("-", 1)[1] if "-" in s else s).strip().lower()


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

        for _, ag_r in ag_ref.iterrows():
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
    "Mar": 346482.0,
}


def calibrate_q1_2027_targets(
    df_in: pd.DataFrame,
    targets: dict[str, float],
    target_base: str,
    holidays_iso: tuple[str, ...],
    only_active_scope: bool = True,
    filter_active_2027: bool = True,
    custom_products: list[dict] | None = None,
) -> pd.DataFrame:
    if df_in.empty or not targets:
        return df_in
    df_out = df_in.copy()

    mask_scope = df_out["Actif_3M"].copy() if only_active_scope else pd.Series(True, index=df_out.index)
    if filter_active_2027:
        custom_norms = {norm_article_name(x.get("Article", "")) for x in (custom_products or [])}
        mask_scope = mask_scope & df_out["Article"].astype(str).apply(norm_article_name).isin(
            ACTIVE_SKUS_2027_NORM | custom_norms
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


def build_2027_worked_days_weights(holidays_iso: tuple[str, ...]):
    """
    Répartit chaque mois 2027 sur les semaines 2027 au prorata des jours travaillés :
    Lundi -> Samedi (weekday < 6), hors jours fériés.
    """
    holidays_set = {datetime.date.fromisoformat(s) for s in holidays_iso}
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
        rows.append({
            "date": dt,
            "month": dt.month,
            "week_order": week_order,
            "week_label": week_label,
            "is_worked": is_worked,
            "is_holiday": is_holiday,
        })
        dt += datetime.timedelta(days=1)

    cal = pd.DataFrame(rows)
    wm = cal.groupby(["week_order", "week_label", "month"], as_index=False)["is_worked"].sum()
    m_tot = cal.groupby("month", as_index=False)["is_worked"].sum().rename(columns={"is_worked": "month_worked"})
    wm = wm.merge(m_tot, on="month")
    wm["weight"] = np.where(wm["month_worked"] > 0, wm["is_worked"] / wm["month_worked"], 0.0)

    week_meta = (
        cal.groupby(["week_order", "week_label"], as_index=False)
        .agg(
            Debut=("date", "min"),
            Fin=("date", "max"),
            Jours_Travailles=("is_worked", "sum"),
            Jours_Feries=("is_holiday", "sum"),
        )
        .sort_values("week_order")
    )

    week_labels = week_meta["week_label"].tolist()
    pivot_w = wm.pivot(index="month", columns="week_label", values="weight").fillna(0.0)
    pivot_w = pivot_w.reindex(index=range(1, 13), columns=week_labels, fill_value=0.0)
    W_mat = pivot_w.to_numpy(dtype=float)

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

    # --- H. Prévisions mensuelles 2027 ---
    sarr_nc_2027_arr = (df_res["SARR_NC_hl_m"].to_numpy(dtype=float) * growth_factor_2027 * coef_action)[:, None]
    pred_2027_nc_m = sarr_nc_2027_arr * coeff_matrix if not df_res.empty else np.empty((0, 12))
    pred_2027_rup_m = pred_2027_nc_m * tx_rup_ratio[:, None] if not df_res.empty else np.empty((0, 12))
    pred_2027_net_m = pred_2027_nc_m - pred_2027_rup_m if not df_res.empty else np.empty((0, 12))

    for i, m_lbl in enumerate(MOIS_LBL):
        df_res[f"Prev_2027_{m_lbl}"] = pred_2027_nc_m[:, i] if not df_res.empty else 0.0
        df_res[f"Rup_2027_{m_lbl}"] = pred_2027_rup_m[:, i] if not df_res.empty else 0.0
        df_res[f"Net_2027_{m_lbl}"] = pred_2027_net_m[:, i] if not df_res.empty else 0.0

    # --- I. Répartition hebdomadaire 2027 (Jours travaillés Lun->Sam hors fériés) ---
    week_labels, W_mat, week_meta = build_2027_worked_days_weights(holidays_2027_iso)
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


# ==============================================================================
# 3. INTERFACE STREAMLIT
# ==============================================================================

_fosa_bg_path = Path(__file__).resolve().parent / "FOSA_.png"
if _fosa_bg_path.exists():
    _fosa_bg_b64 = base64.b64encode(_fosa_bg_path.read_bytes()).decode("ascii")
    st.markdown(
        f"""
        <style>
            @keyframes fosaBgFloat {{
                0%, 100% {{
                    transform: translate3d(0, 0px, 0) scale(1);
                    opacity: 0.13;
                }}
                50% {{
                    transform: translate3d(0, -14px, 0) scale(1.025);
                    opacity: 0.17;
                }}
            }}
            .stApp {{
                position: relative;
            }}
            .stApp::before {{
                content: "";
                position: fixed;
                inset: 0;
                background-image: url("data:image/png;base64,{_fosa_bg_b64}");
                background-repeat: no-repeat;
                background-position: center 54%;
                background-size: min(36vw, 420px) auto;
                opacity: 0.14;
                filter: drop-shadow(0 0 36px rgba(190, 242, 100, 0.18));
                pointer-events: none;
                z-index: 0;
                animation: fosaBgFloat 14s ease-in-out infinite;
                will-change: transform, opacity;
            }}
            [data-testid="stAppViewContainer"] > .main,
            .stApp > header {{
                position: relative;
                z-index: 1;
            }}
            [data-testid="stSidebar"] {{
                position: relative;
                z-index: 2;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="sop-hero">
        <div class="sop-eyebrow">● Outil S&OP</div>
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
        "Calibrer T1 2027 (Jan 333 790 / Fév 274 080 / Mar 346 482 hl)",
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
    holidays_raw = st.text_area(
        "Jours fériés 2027 (AAAA-MM-JJ)",
        value="\n".join(get_default_holidays_2027()),
        height=140,
        help="Jours travaillés = Lundi à Samedi hors jours fériés listés ici.",
    )
    holidays_2027_iso = parse_holidays_text(holidays_raw)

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

if calibrate_q1_2027:
    df_res = calibrate_q1_2027_targets(
        df_res,
        Q1_2027_TARGETS,
        q1_target_base,
        holidays_2027_iso,
        only_active_scope=only_active,
        filter_active_2027=filter_active_2027_list,
        custom_products=st.session_state["custom_new_products_2027"],
    )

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

# Filtres transversaux
col_f1, col_f2, col_f3, col_f4 = st.columns(4)
with col_f1:
    sel_ag = st.multiselect("Filtrer par Agence", sorted(df_view["nom agence"].unique()))
with col_f2:
    sel_sku = st.multiselect("Filtrer par SKU", sorted(df_view["Article"].unique()))
with col_f3:
    sel_fmt = st.multiselect("Filtrer par Format", sorted(df_view["Format"].unique()))
with col_f4:
    sel_act = st.multiselect("Filtrer par Décision S&OP", sorted(df_view["Action_SOP"].unique()))

if sel_ag:
    df_view = df_view[df_view["nom agence"].isin(sel_ag)]
if sel_sku:
    df_view = df_view[df_view["Article"].isin(sel_sku)]
if sel_fmt:
    df_view = df_view[df_view["Format"].isin(sel_fmt)]
if sel_act:
    df_view = df_view[df_view["Action_SOP"].isin(sel_act)]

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

# ==============================================================================
# 4. ONGLETS D'ANALYSE
# ==============================================================================
tab1, tab2, tab_momentum, tab6, tab_contraintes, tab3, tab5 = st.tabs([
    "📋 Matrice d'ajustement SKU × Agence",
    "🔍 Zoom détaillé SKU par SKU",
    "📈 Momentum",
    "🆕 Nouveaux SKU 2027 (Saisie volumes)",
    "⚠️ Contraintes 2027 (Hors ruptures)",
    "📅 Prévisions 2027 (Mois & Semaines × Agence × SKU)",
    "🗺️ Carte Madagascar (Agences)",
])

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
        c1, c2 = st.columns(2)
        sku_sel = c1.selectbox("Sélectionner un SKU actif", sku_options)

        if sku_sel == "Tout":
            ag_options = ["Tout"] + sorted(df_view["nom agence"].unique())
            df_pair_scope = df_view
        else:
            ag_options = ["Tout"] + sorted(df_view[df_view["Article"] == sku_sel]["nom agence"].unique())
            df_pair_scope = df_view[df_view["Article"] == sku_sel]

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

    col_27_f1, col_27_f2, col_27_opt, col_27_view = st.columns([2, 2, 2, 1.8])
    with col_27_f1:
        sel_ag_27 = st.multiselect(
            "Filtrer par Agence (2027)",
            sorted(df_view["nom agence"].unique()),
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

        active_m_cols = net_cols if simuler_rup_2027 else nc_cols
        rename_2027 = {col: m for col, m in zip(active_m_cols, MOIS_LBL)}

        df_2027_disp = df_27[
            ["nom agence", "Article", "Format", "SARR_NC_hl_m", "Tx_Rupture_%"]
            + active_m_cols
            + ["Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl", "Vol_2026_hl"]
        ].copy()

        df_2027_disp["Prev_2027_Retenue_hl"] = (
            df_2027_disp["Prev_2027_Contrainte_hl"] if simuler_rup_2027 else df_2027_disp["Baseline_2027_NC_hl"]
        )
        df_2027_disp["2027_vs_2026_hl"] = df_2027_disp["Prev_2027_Retenue_hl"] - df_2027_disp["Vol_2026_hl"]
        df_2027_disp["2027_vs_2026_%"] = np.where(
            df_2027_disp["Vol_2026_hl"] > 0,
            (df_2027_disp["Prev_2027_Retenue_hl"] / df_2027_disp["Vol_2026_hl"] - 1.0) * 100.0,
            np.nan,
        )
        df_2027_disp.drop(columns=["Prev_2027_Retenue_hl"], inplace=True)

        df_2027_disp = df_2027_disp.rename(
            columns={
                **rename_2027,
                "Baseline_2027_NC_hl": "Total_2027_NC_hl",
                "Prev_2027_Contrainte_hl": "Total_2027_Net_hl",
            }
        ).sort_values("Total_2027_Net_hl" if simuler_rup_2027 else "Total_2027_NC_hl", ascending=False)

        render_sop_table(df_2027_disp, max_rows=500)

        buf_2027 = io.BytesIO()
        with pd.ExcelWriter(buf_2027, engine="openpyxl") as writer_27:
            df_2027_disp.to_excel(writer_27, sheet_name="Previsions_2027_Mois", index=False)
        st.download_button(
            label="📥 Télécharger ce tableau Prévisions 2027 Mensuelles (.xlsx)",
            data=buf_2027.getvalue(),
            file_name="Previsions_2027_Mois_Agence_SKU.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_tab27_xlsx",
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

            fig_2027_w = go.Figure()
            fig_2027_w.add_trace(
                go.Bar(
                    x=week_labels_2027,
                    y=y_net_w,
                    name="Ventes prévues 2027 (nettes)",
                    marker_color="#6EE7B7",
                    customdata=week_meta_2027[["Jours_Travailles", "Jours_Feries"]].to_numpy(),
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        "Ventes nettes 2027 : %{y:,.1f} hl<br>"
                        "Jours travaillés : %{customdata[0]} (Fériés : %{customdata[1]})"
                        "<extra></extra>"
                    ),
                )
            )
            fig_2027_w.add_trace(
                go.Bar(
                    x=week_labels_2027,
                    y=y_rup_w,
                    name="Ruptures potentielles 2027",
                    marker_color="#FB7185",
                    hovertemplate="<b>%{x}</b><br>Ruptures est. 2027 : %{y:,.1f} hl<extra></extra>",
                )
            )
            fig_2027_w.add_trace(
                go.Scatter(
                    x=df_real_26_align["week_label"],
                    y=df_real_26_align["Real_26_w"],
                    name="Réalisé 2026 (hl)",
                    mode="lines+markers",
                    line=dict(color="#F59E0B", width=2.5),
                    marker=dict(size=5, color="#F59E0B"),
                    connectgaps=False,
                    hovertemplate="<b>%{x}</b><br>Réalisé 2026 : %{y:,.1f} hl<extra></extra>",
                )
            )
            max_27_bars = max((n + r for n, r in zip(y_net_w, y_rup_w)), default=1.0)
            max_26_real = (
                float(df_real_26_align["Real_26_w"].max())
                if df_real_26_align["Real_26_w"].notna().any()
                else 0.0
            )
            max_27_w = max(max_27_bars, max_26_real, 1.0)
            fig_2027_w.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(11, 43, 38, 0.55)",
                plot_bgcolor="rgba(5, 31, 32, 0.72)",
                font=dict(family="Plus Jakarta Sans, sans-serif", color="#F4F7F5"),
                barmode="stack",
                height=440,
                margin=dict(t=80, b=65, l=65, r=25),
                title="Répartition hebdomadaire 2027 (prorata jours travaillés Lun→Sam hors fériés) vs Réalisé 2026",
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

        active_w_cols = w_net_cols if simuler_rup_2027 else w_nc_cols
        rename_w_2027 = {col: w for col, w in zip(active_w_cols, week_labels_2027)}

        df_2027_w_disp = df_27[
            ["nom agence", "Article", "Format", "Tx_Rupture_%"]
            + active_w_cols
            + ["Baseline_2027_NC_hl", "Rupture_2027_hl", "Prev_2027_Contrainte_hl", "Vol_2026_hl"]
        ].copy()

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

    col_ns1, col_ns2, col_ns3 = st.columns([1.4, 1.8, 0.8])
    with col_ns1:
        apply_ns_chk = st.checkbox(
            "Appliquer ces volumes saisis aux prévisions 2027",
            value=st.session_state["new_sku_apply_enabled"],
            key="chk_apply_new_sku_2027",
        )
    with col_ns2:
        mode_ns_target = st.radio(
            "Cible des volumes saisis",
            ["Baseline 2027 Non Contrainte (Demande brute)", "Prévision 2027 Net (Contrainte)"],
            index=0 if st.session_state["new_sku_target_mode"].startswith("Baseline") else 1,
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
        df_c_init = df_c_init[
            ["Agence", "SKU", "Mois", "Type contrainte", "Mode", "Valeur", "Commentaire"]
        ]
    else:
        df_c_init = pd.DataFrame(
            columns=["Agence", "SKU", "Mois", "Type contrainte", "Mode", "Valeur", "Commentaire"]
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
            reset_constraints = st.form_submit_button("🗑️ Effacer toutes les contraintes")

    def _extract_clean_constraints(df_ed):
        rows = []
        for _, cr in df_ed.iterrows():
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

    if reset_constraints:
        st.session_state["other_constraints_2027"] = []
        st.session_state["simulated_constraints_2027"] = None
        st.session_state["other_constraints_general_comment"] = ""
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
        if sel_sig_m:
            df_mom_tbl = df_mom_tbl[df_mom_tbl["Signal_Momentum"].isin(sel_sig_m)]

        cols_mom_show = [
            "nom agence", "Article", "Format",
            "SARR_Base_8M_hl_m", "SARR_Recent_3M_hl_m", "Momentum_%",
            "Real_2026_hl", "Prev_2027_Contrainte_hl", "Signal_Momentum",
        ]
        df_mom_disp = df_mom_tbl[cols_mom_show].sort_values(
            "Momentum_%", ascending=False, na_position="last"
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
