import datetime
import html
import io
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
            --accent-mint: #6EE7B7;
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
            padding: 1.6rem 2rem;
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
    return d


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


def compute_2026_coefficients(d35: pd.DataFrame, d_dec: pd.DataFrame):
    """
    Calcule les coefficients saisonniers 2026 à partir :
    - des réalisés 2026 Jan–Oct ('Vtes A hecto' dans d35, ventilés par mois au prorata calendaire 2026)
    - des vraies prévisions Novembre 2026 ('PV sem' dans d35 pour le mois 11)
    - des vraies prévisions Décembre 2026 ('PV sem' dans d_dec pour le mois 12).
    """
    w_weights = build_2026_jan_nov_week_weights()

    sku_w = d35.groupby(["sku_code", "w_num"])[["Vtes A hecto", "PV sem"]].sum().reset_index()
    sku_m = sku_w.merge(w_weights, on="w_num", how="inner")
    sku_m["vol_m"] = np.where(
        sku_m["month"] <= 10,
        sku_m["Vtes A hecto"] * sku_m["weight"],
        sku_m["PV sem"] * sku_m["weight"],
    )
    real_sku_m = sku_m.groupby(["sku_code",
