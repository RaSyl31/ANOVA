import io
import os
import re
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import streamlit as st

st.set_page_config(
    page_title="Analyse SARR & Variance des Écarts",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Palette inspirée du tableau de bord
BANNER_BLUE = "#2563EB"
SKY_BLUE = "#60A5FA"
CORAL_ORANGE = "#F59E0B"
EMERALD = "#22C55E"
ALERT_RED = "#EF4444"
INDIGO_DARK = "#3B49DF"
NAVY_TEXT = "#0F172A"
SLATE_TEXT = "#334155"
GRID_COLOR = "#E2E8F0"
PANEL_BG = "#F8FAFC"

plt.rcParams.update({
    "font.sans-serif": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.facecolor": "#FFFFFF",
    "figure.facecolor": "#FFFFFF",
    "xtick.color": SLATE_TEXT,
    "ytick.color": SLATE_TEXT,
    "text.color": NAVY_TEXT,
})

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            max-width: 97%;
        }
        .section-banner {
            background: linear-gradient(90deg, #1D4ED8 0%, #2563EB 100%);
            color: #FFFFFF;
            font-weight: 700;
            font-size: 0.98rem;
            padding: 0.48rem 0.95rem;
            border-radius: 6px;
            margin: 0.95rem 0 0.7rem 0;
            letter-spacing: 0.01em;
            box-shadow: 0 2px 6px rgba(37, 99, 235, 0.16);
        }
        .conclusion-box {
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-left: 5px solid #1D4ED8;
            border-radius: 8px;
            padding: 0.85rem 1.05rem;
            margin: 0.6rem 0 0.9rem 0;
            color: #0F172A;
            font-size: 0.9rem;
        }
        .filter-group-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-top: 0.7rem;
            margin-bottom: 0.25rem;
            padding-bottom: 0.15rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .filter-group-label {
            font-size: 0.86rem;
            font-weight: 700;
            color: #1E3A8A;
        }
        .filter-group-count {
            font-size: 0.76rem;
            font-weight: 700;
            color: #1D4ED8;
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            padding: 0.05rem 0.42rem;
            border-radius: 999px;
        }
        .filter-summary {
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-left: 4px solid #2563EB;
            color: #1E3A8A;
            border-radius: 6px;
            padding: 0.55rem 0.75rem;
            font-size: 0.8rem;
            margin-top: 0.75rem;
            margin-bottom: 0.5rem;
        }
        .apercu-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.88rem;
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            overflow: hidden;
            margin-bottom: 1rem;
        }
        .apercu-table th {
            background: #F8FAFC;
            color: #334155;
            font-weight: 600;
            text-align: left;
            padding: 0.55rem 0.75rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .apercu-table td {
            padding: 0.5rem 0.75rem;
            border-bottom: 1px solid #F1F5F9;
            color: #0F172A;
        }
        .apercu-table tr:last-child td {
            border-bottom: none;
        }
        .sig-up {
            color: #2E8B6E;
            font-size: 1rem;
            font-weight: 700;
        }
        .sig-flat {
            color: #D9A426;
            font-size: 1.05rem;
            font-weight: 700;
            letter-spacing: -1px;
        }
        .sig-down {
            color: #D9381E;
            font-size: 1rem;
            font-weight: 700;
        }
        h1 {
            color: #0F172A !important;
            font-weight: 700 !important;
            border-bottom: 2px solid #2563EB;
            padding-bottom: 0.35rem;
            margin-bottom: 0.75rem !important;
        }
        h2, h3 {
            color: #1E3A8A !important;
            font-weight: 600 !important;
        }
        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-top: 4px solid #2563EB;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
        }
        div[data-testid="stMetric"] label {
            color: #334155 !important;
            font-weight: 600 !important;
        }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: #0F172A !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] {
            background-color: #F8FAFC;
            border-right: 1px solid #CBD5E1;
        }
        section[data-testid="stSidebar"] span[data-baseweb="tag"] {
            background-color: #EFF6FF !important;
            color: #1E3A8A !important;
            border: 1px solid #93C5FD !important;
            border-radius: 5px !important;
            font-weight: 600 !important;
            font-size: 0.78rem !important;
        }
        section[data-testid="stSidebar"] span[data-baseweb="tag"] span[role="button"] {
            color: #1E3A8A !important;
        }
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            border-color: #CBD5E1 !important;
            border-radius: 6px !important;
        }
        section[data-testid="stSidebar"] .stButton button {
            padding: 0.25rem 0.55rem !important;
            font-size: 0.78rem !important;
            line-height: 1.25 !important;
            border-radius: 5px !important;
            background-color: #FFFFFF !important;
            color: #1E3A8A !important;
            border: 1px solid #CBD5E1 !important;
            font-weight: 600 !important;
            transition: all 0.15s ease;
        }
        section[data-testid="stSidebar"] .stButton button:hover {
            background-color: #EFF6FF !important;
            border-color: #2563EB !important;
            color: #1D4ED8 !important;
        }

        /* Onglets stylés */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background-color: #F1F5F9;
            padding: 6px 8px;
            border-radius: 10px;
            border: 1px solid #E2E8F0;
            margin-bottom: 0.65rem;
            flex-wrap: wrap;
        }
        .stTabs [data-baseweb="tab"] {
            height: 2.35rem;
            background-color: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 7px;
            padding: 0 15px;
            color: #334155;
            font-weight: 600;
            font-size: 0.85rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            transition: all 0.16s ease;
        }
        .stTabs [data-baseweb="tab"]:hover {
            border-color: #2563EB;
            color: #1D4ED8;
            background-color: #EFF6FF;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 100%) !important;
            color: #FFFFFF !important;
            border-color: #1D4ED8 !important;
            box-shadow: 0 3px 8px rgba(37, 99, 235, 0.28) !important;
        }
        .stTabs [data-baseweb="tab-highlight"],
        .stTabs [data-baseweb="tab-border"] {
            display: none !important;
        }

        .stDownloadButton button {
            background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 6px !important;
            font-weight: 600 !important;
            box-shadow: 0 2px 6px rgba(37, 99, 235, 0.22);
        }
        .stDownloadButton button:hover {
            background: linear-gradient(135deg, #1E40AF 0%, #1D4ED8 100%) !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Analyse SARR & Variance des Écarts")

TRANSITIONS_AUTORISEES = ["2022 → 2023", "2023 → 2024", "2024 → 2026"]


def detecter_annee_colonne(col_name: str):
    s = str(col_name).strip()
    m4 = re.search(r"\b(20\d{2}|19\d{2})\b", s)
    if m4:
        return int(m4.group(1))
    m2 = re.search(r"(?:^|[\s_\-])(\d{2})(?:$|[\s_\-])", s)
    if m2:
        val = int(m2.group(1))
        return 2000 + val if val < 80 else 1900 + val
    return None


def est_decembre(val_mois: str) -> bool:
    m = str(val_mois).strip().lower()
    return m in {"12", "dec", "déc", "décembre", "decembre", "december"}


def rang_mois(val_mois: str) -> int:
    m = str(val_mois).strip().lower()
    mapping = {
        "1": 1, "01": 1, "jan": 1, "janv": 1, "janvier": 1, "january": 1,
        "2": 2, "02": 2, "fev": 2, "fév": 2, "fevr": 2, "févr": 2, "fevrier": 2, "février": 2, "february": 2,
        "3": 3, "03": 3, "mar": 3, "mars": 3, "march": 3,
        "4": 4, "04": 4, "avr": 4, "avril": 4, "april": 4,
        "5": 5, "05": 5, "mai": 5, "may": 5,
        "6": 6, "06": 6, "jun": 6, "juin": 6, "june": 6,
        "7": 7, "07": 7, "jul": 7, "juil": 7, "juillet": 7, "july": 7,
        "8": 8, "08": 8, "aou": 8, "aoû": 8, "aout": 8, "août": 8, "august": 8,
        "9": 9, "09": 9, "sep": 9, "sept": 9, "septembre": 9, "september": 9,
        "10": 10, "oct": 10, "octobre": 10, "october": 10,
        "11": 11, "nov": 11, "novembre": 11, "november": 11,
        "12": 12, "dec": 12, "déc": 12, "decembre": 12, "décembre": 12, "december": 12,
    }
    return mapping.get(m, 99)


def trier_mois(mois_iterable) -> list[str]:
    return sorted(set(mois_iterable), key=lambda m: (rang_mois(m), str(m).lower()))


@st.cache_data(show_spinner="Lecture des onglets...")
def lister_onglets(file_bytes: bytes) -> list[str]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    return xls.sheet_names


@st.cache_data(show_spinner="Chargement des données...")
def charger_feuille(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)


@st.cache_data(show_spinner="Extraction des chiffres exacts du fichier...")
def extraire_agregat_annuel(df_raw: pd.DataFrame) -> pd.DataFrame:
    cols = list(df_raw.columns)
    col_agence = next((c for c in cols if "agence" in str(c).lower()), None)
    col_sku = next(
        (c for c in cols if any(k in str(c).lower() for k in ["référence", "reference", "article", "sku", "produit"])),
        None,
    )
    col_mois = next((c for c in cols if "mois" in str(c).lower()), None)
    col_annee = next((c for c in cols if "ann" in str(c).lower() or "year" in str(c).lower()), None)
    col_val = next(
        (c for c in cols if any(k in str(c).lower() for k in ["ventes", "real", "réalis", "vtes", "hecto", "vol"])),
        None,
    )

    annee_cols = {}
    for c in cols:
        if c in (col_agence, col_sku, col_mois, col_annee, col_val):
            continue
        if pd.api.types.is_numeric_dtype(df_raw[c]):
            yr = detecter_annee_colonne(str(c))
            if yr is not None:
                annee_cols[yr] = c

    if len(annee_cols) >= 2:
        annees_triees = sorted(annee_cols.keys())
        base = pd.DataFrame(index=df_raw.index)
        base["Agence"] = df_raw[col_agence].astype(str).str.strip() if col_agence else "Global"
        base["SKU"] = df_raw[col_sku].astype(str).str.strip() if col_sku else "Global"
        base["Mois"] = df_raw[col_mois].astype(str).str.strip() if col_mois else "Global"
        for yr in annees_triees:
            base[yr] = pd.to_numeric(df_raw[annee_cols[yr]], errors="coerce").fillna(0.0)

        long_df = base.melt(
            id_vars=["Agence", "Mois", "SKU"],
            value_vars=annees_triees,
            var_name="Annee",
            value_name="Ventes",
        )
        long_df["Annee"] = long_df["Annee"].astype(int)
        agg = long_df.groupby(["Agence", "Mois", "SKU", "Annee"], as_index=False)["Ventes"].sum()
    else:
        if not col_annee or not col_val:
            return pd.DataFrame()
        agg = pd.DataFrame(
            {
                "Agence": df_raw[col_agence].astype(str).str.strip() if col_agence else "Global",
                "Mois": df_raw[col_mois].astype(str).str.strip() if col_mois else "Global",
                "SKU": df_raw[col_sku].astype(str).str.strip() if col_sku else "Global",
                "Annee": pd.to_numeric(df_raw[col_annee], errors="coerce"),
                "Ventes": pd.to_numeric(df_raw[col_val], errors="coerce").fillna(0.0),
            }
        ).dropna(subset=["Annee"])
        agg["Annee"] = agg["Annee"].astype(int)
        agg = agg.groupby(["Agence", "Mois", "SKU", "Annee"], as_index=False)["Ventes"].sum()

    return agg.sort_values(["Agence", "Mois", "SKU", "Annee"]).reset_index(drop=True)


def _calc_dec_depuis_serie(df_2026_mois: pd.DataFrame) -> float:
    jan_nov = df_2026_mois[~df_2026_mois["Mois"].apply(est_decembre)]
    if jan_nov.empty:
        return 0.0
    M = float(jan_nov["Ventes"].mean())
    if M == 0.0:
        return 0.0
    coefs = jan_nov["Ventes"] / M
    coef_dec = 12.0 - float(coefs.sum())
    return M * coef_dec


@st.cache_data(show_spinner=False)
def injecter_dec_2026_pour_ecarts(agg_df: pd.DataFrame) -> pd.DataFrame:
    if agg_df.empty:
        return agg_df.copy()

    mois_dec_list = [m for m in agg_df["Mois"].unique() if est_decembre(m)]
    if not mois_dec_list:
        return agg_df.copy()
    m_dec = mois_dec_list[0]

    d2026 = agg_df[agg_df["Annee"] == 2026]
    if d2026.empty:
        return agg_df.copy()

    prev_global = _calc_dec_depuis_serie(d2026.groupby("Mois", as_index=False)["Ventes"].sum())

    prev_map = {}
    for (ag, sku), grp in d2026.groupby(["Agence", "SKU"]):
        prev_map[(ag, sku)] = _calc_dec_depuis_serie(grp.groupby("Mois", as_index=False)["Ventes"].sum())

    out = agg_df.copy()
    for (ag, sku), val_dec in prev_map.items():
        mask = (out["Agence"] == ag) & (out["SKU"] == sku) & (out["Annee"] == 2026) & (out["Mois"] == m_dec)
        if mask.any():
            out.loc[mask, "Ventes"] = val_dec
        else:
            out = pd.concat(
                [
                    out,
                    pd.DataFrame([{
                        "Agence": ag,
                        "Mois": m_dec,
                        "SKU": sku,
                        "Annee": 2026,
                        "Ventes": val_dec,
                    }]),
                ],
                ignore_index=True,
            )

    if prev_global != 0.0 and prev_map and sum(prev_map.values()) == 0.0:
        mask_all_dec = (out["Annee"] == 2026) & (out["Mois"] == m_dec)
        if mask_all_dec.any():
            out.loc[mask_all_dec, "Ventes"] = prev_global / max(int(mask_all_dec.sum()), 1)

    return out.sort_values(["Agence", "Mois", "SKU", "Annee"]).reset_index(drop=True)


def construire_transitions_directes(agg_df: pd.DataFrame) -> pd.DataFrame:
    if agg_df.empty:
        return pd.DataFrame()
    d = agg_df.sort_values(["Agence", "Mois", "SKU", "Annee"]).copy()
    d["Annee_Prec"] = d.groupby(["Agence", "Mois", "SKU"])["Annee"].shift(1)
    d["Ventes_Prec"] = d.groupby(["Agence", "Mois", "SKU"])["Ventes"].shift(1)
    consec = d.dropna(subset=["Annee_Prec", "Ventes_Prec"]).copy()
    if consec.empty:
        return pd.DataFrame()
    consec["Annee_Prec"] = consec["Annee_Prec"].astype(int)
    consec["Transition"] = consec["Annee_Prec"].astype(str) + " → " + consec["Annee"].astype(str)
    consec = consec[consec["Transition"].isin(TRANSITIONS_AUTORISEES)].copy()
    if consec.empty:
        return pd.DataFrame()
    consec["Ecart"] = consec["Ventes"] - consec["Ventes_Prec"]
    consec["Taux_annuel"] = np.where(
        consec["Ventes_Prec"] >= 1.0,
        np.clip((consec["Ventes"] - consec["Ventes_Prec"]) / consec["Ventes_Prec"], -2.0, 3.0),
        np.nan,
    )
    return consec


def calculer_sarr_cagr(serie_annuelle: pd.Series) -> dict:
    s = serie_annuelle.dropna().sort_index()
    n_etapes = len(s) - 1
    if n_etapes < 1:
        return {
            "SARR_arith_%": np.nan,
            "SARR_pond_%": np.nan,
            "CAGR_%": np.nan,
            "Ecart_SARR_CAGR_pts": np.nan,
            "Volatilite_taux_%": np.nan,
        }
    s_safe = s.where(s >= 1.0)
    taux = s_safe.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    sarr_arith = taux.mean() * 100.0 if len(taux) > 0 else np.nan
    base_sum = s.iloc[:-1].sum()
    ecart_sum = (s.iloc[1:].values - s.iloc[:-1].values).sum()
    sarr_pond = (ecart_sum / base_sum * 100.0) if base_sum != 0 else np.nan
    cagr = (
        ((s.iloc[-1] / s.iloc[0]) ** (1.0 / n_etapes) - 1.0) * 100.0
        if (s.iloc[0] >= 1.0 and s.iloc[-1] >= 0)
        else np.nan
    )
    vol_taux = taux.std(ddof=1) * 100.0 if len(taux) > 1 else 0.0
    return {
        "SARR_arith_%": sarr_arith,
        "SARR_pond_%": sarr_pond,
        "CAGR_%": cagr,
        "Ecart_SARR_CAGR_pts": (sarr_arith - cagr) if (pd.notna(sarr_arith) and pd.notna(cagr)) else np.nan,
        "Volatilite_taux_%": vol_taux,
    }


def apercu_sens_etat(ecart_cumule: float, taux_moy_pct: float, seuil_pct: float = 3.0) -> str:
    """Retourne 'up', 'flat' ou 'down'."""
    if pd.notna(taux_moy_pct):
        if taux_moy_pct > seuil_pct:
            return "up"
        if taux_moy_pct < -seuil_pct:
            return "down"
        return "flat"
    if ecart_cumule > 0:
        return "up"
    if ecart_cumule < 0:
        return "down"
    return "flat"


def symbole_html(etat: str) -> str:
    if etat == "up":
        return '<span class="sig-up">▲</span>'
    if etat == "down":
        return '<span class="sig-down">▼</span>'
    return '<span class="sig-flat">▬</span>'


def afficher_tableau_apercu(df_rows: list[dict], colonnes_gauche: list[str], formats_gauche: dict):
    if not df_rows:
        return
    headers = colonnes_gauche + ["Apercu_evol"]
    th_html = "".join(f"<th>{c}</th>" for c in headers)
    tr_html = []
    for row in df_rows:
        tds = []
        for c in colonnes_gauche:
            val = row.get(c)
            if c in formats_gauche and pd.notna(val):
                txt = formats_gauche[c].format(val)
            else:
                txt = str(val)
            tds.append(f"<td>{txt}</td>")
        tds.append(f"<td>{symbole_html(row['_etat'])}</td>")
        tr_html.append(f"<tr>{''.join(tds)}</tr>")

    st.markdown(
        f'<table class="apercu-table"><thead><tr>{th_html}</tr></thead><tbody>{"".join(tr_html)}</tbody></table>',
        unsafe_allow_html=True,
    )


def commenter_ligne_variance(facteur: str, eta_pct: float, p_anova: float, p_levene: float) -> str:
    sig_moy = pd.notna(p_anova) and p_anova < 0.05
    sig_disp = pd.notna(p_levene) and p_levene < 0.05

    if eta_pct >= 10.0:
        poids_txt = f"Levier majeur ({eta_pct:.2f}% de la variance)"
    elif eta_pct >= 1.5:
        poids_txt = f"Levier modéré ({eta_pct:.2f}% de la variance)"
    else:
        poids_txt = f"Impact marginal sur la moyenne ({eta_pct:.2f}% de la variance)"

    if sig_moy and sig_disp:
        return (
            f"{poids_txt} : écarts moyens significativement différents selon {facteur} "
            f"(p_ANOVA < 0,05) et volatilité très inégale entre modalités (p_Levene < 0,05)."
        )
    if sig_moy and not sig_disp:
        return (
            f"{poids_txt} : écarts moyens significativement différents selon {facteur} "
            f"(p_ANOVA < 0,05), avec une dispersion homogène (p_Levene ≥ 0,05)."
        )
    if not sig_moy and sig_disp:
        return (
            f"{poids_txt} : pas de différence franche de moyenne (p_ANOVA ≥ 0,05), "
            f"mais volatilité différente selon {facteur} (p_Levene < 0,05)."
        )
    return (
        f"{poids_txt} : ni les moyennes ni la dispersion ne diffèrent significativement "
        f"selon {facteur} (tests non significatifs)."
    )


def style_axe_pro(ax, title: str, ylabel: str = "", grid_axis: str = "y"):
    ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY_TEXT, loc="left", pad=9)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9, fontweight="bold", color=SLATE_TEXT)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, linestyle="--", linewidth=0.6, color=GRID_COLOR, alpha=0.9)
    ax.set_axisbelow(True)


def ajouter_etiquettes_barres(ax, bars, fmt="{:+.2f}", fontsize=7.8, color=NAVY_TEXT):
    for bar in bars:
        h = bar.get_height()
        if np.isnan(h):
            continue
        x_pos = bar.get_x() + bar.get_width() / 2.0
        if h >= 0:
            ax.annotate(
                fmt.format(h),
                xy=(x_pos, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=fontsize,
                fontweight="bold",
                color=color,
            )
        else:
            ax.annotate(
                fmt.format(h),
                xy=(x_pos, h),
                xytext=(0, -12),
                textcoords="offset points",
                ha="center",
                va="top",
                fontsize=fontsize,
                fontweight="bold",
                color=color,
            )


def ajouter_etiquette_ligne(ax, y_val, label_prefix, color, x_rel=0.985):
    if pd.isna(y_val):
        return
    ax.axhline(y_val, color=color, linestyle="--", linewidth=1.5, alpha=0.95)
    xlim = ax.get_xlim()
    x_pos = xlim[0] + (xlim[1] - xlim[0]) * x_rel
    ax.text(
        x_pos,
        y_val,
        f" {label_prefix}: {y_val:+.2f}% ",
        color="#FFFFFF",
        fontsize=7.8,
        fontweight="bold",
        ha="right",
        va="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor=color, edgecolor="none", alpha=0.95),
    )


def entete_filtre_epure(titre: str, count_sel: int, count_tot: int):
    st.markdown(
        f'<div class="filter-group-header">'
        f'<span class="filter-group-label">{titre}</span>'
        f'<span class="filter-group-count">{count_sel}/{count_tot}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def filtrer_df_focus(df_c: pd.DataFrame, df_a: pd.DataFrame, ag_val: str, sk_val: str):
    out_c = df_c.copy()
    out_a = df_a.copy()
    if ag_val != "Tout":
        out_c = out_c[out_c["Agence"] == ag_val]
        out_a = out_a[out_a["Agence"] == ag_val]
    if sk_val != "Tout":
        out_c = out_c[out_c["SKU"] == sk_val]
        out_a = out_a[out_a["SKU"] == sk_val]
    return out_c, out_a


# --- Chargement ---
uploaded_file = st.file_uploader("Fichier Excel (.xlsx ou .xls)", type=["xlsx", "xls"])

file_bytes = None
if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
else:
    for candidate in ("Anova_data.xlsx", "Anova_data_3.xlsx"):
        if os.path.exists(candidate):
            with open(candidate, "rb") as f:
                file_bytes = f.read()
            break

if file_bytes is None:
    st.info("Charger un fichier Excel (.xlsx ou .xls).")
    st.stop()

sheets = lister_onglets(file_bytes)
default_idx = sheets.index("Export") if "Export" in sheets else 0
sheet_name = st.selectbox("Onglet", sheets, index=default_idx)
df_raw = charger_feuille(file_bytes, sheet_name)

agg_raw = extraire_agregat_annuel(df_raw)
if agg_raw.empty:
    st.error("Aucune donnée annuelle détectée.")
    st.stop()

agg_base = injecter_dec_2026_pour_ecarts(agg_raw[agg_raw["Annee"] != 2025])
consec_base = construire_transitions_directes(agg_base)

if consec_base.empty:
    st.error("Aucune transition détectée.")
    st.stop()

# --- Barre latérale : Filtres ---
st.sidebar.header("Filtres")

if st.sidebar.button("Réinitialiser tous les filtres", key="reset_all_filters", use_container_width=True):
    for k in ["tr_ms", "ag_ms", "mo_ms", "sk_ms", "sku_search_txt"]:
        if k in st.session_state:
            del st.session_state[k]
    st.session_state["etiquettes_chk"] = True
    st.rerun()

afficher_etiquettes = st.sidebar.checkbox(
    "Étiquettes sur les graphiques",
    value=True,
    key="etiquettes_chk",
)

transitions_dispo = [t for t in TRANSITIONS_AUTORISEES if t in consec_base["Transition"].unique()]
agences_dispo = sorted(consec_base["Agence"].unique())
mois_dispo = trier_mois(consec_base["Mois"].unique())

if "tr_ms" not in st.session_state:
    st.session_state["tr_ms"] = list(transitions_dispo)
if "ag_ms" not in st.session_state:
    st.session_state["ag_ms"] = list(agences_dispo)
if "mo_ms" not in st.session_state:
    st.session_state["mo_ms"] = list(mois_dispo)

entete_filtre_epure(
    "Transitions",
    len([x for x in st.session_state["tr_ms"] if x in transitions_dispo]),
    len(transitions_dispo),
)
transitions_sel = st.sidebar.multiselect(
    "Transitions",
    transitions_dispo,
    key="tr_ms",
    label_visibility="collapsed",
)

entete_filtre_epure(
    "Agences",
    len([x for x in st.session_state["ag_ms"] if x in agences_dispo]),
    len(agences_dispo),
)
agences_sel = st.sidebar.multiselect(
    "Agences",
    agences_dispo,
    key="ag_ms",
    label_visibility="collapsed",
)

entete_filtre_epure(
    "Mois",
    len([x for x in st.session_state["mo_ms"] if x in mois_dispo]),
    len(mois_dispo),
)
mois_sel = st.sidebar.multiselect(
    "Mois",
    mois_dispo,
    key="mo_ms",
    label_visibility="collapsed",
)

agences_pour_sku = agences_sel if agences_sel else agences_dispo
skus_cascade = sorted(consec_base[consec_base["Agence"].isin(agences_pour_sku)]["SKU"].unique())
recherche_sku = st.sidebar.text_input(
    "Rechercher un SKU",
    placeholder="Ex. Beaufort, Booster...",
    key="sku_search_txt",
)
skus_filtres_texte = (
    [s for s in skus_cascade if recherche_sku.strip().lower() in s.lower()]
    if recherche_sku.strip()
    else skus_cascade
)
default_skus = skus_filtres_texte[:15] if len(skus_filtres_texte) > 15 else skus_filtres_texte

if "sk_ms" not in st.session_state:
    st.session_state["sk_ms"] = list(default_skus)
else:
    valid_existing = [s for s in st.session_state["sk_ms"] if s in skus_filtres_texte]
    st.session_state["sk_ms"] = valid_existing if valid_existing or not recherche_sku.strip() else list(default_skus)

entete_filtre_epure(
    "SKU",
    len(st.session_state["sk_ms"]),
    len(skus_filtres_texte),
)
skus_sel = st.sidebar.multiselect(
    "SKU",
    skus_filtres_texte,
    key="sk_ms",
    label_visibility="collapsed",
)

st.sidebar.markdown(
    f'<div class="filter-summary"><b>Périmètre actif :</b> {len(agences_sel)} agence(s) · '
    f'{len(skus_sel)} SKU · {len(mois_sel)} mois · {len(transitions_sel)} transition(s)</div>',
    unsafe_allow_html=True,
)

annees_actives = set()
for tr in transitions_sel:
    parts = [p.strip() for p in tr.split("→")]
    if len(parts) == 2:
        annees_actives.update([int(parts[0]), int(parts[1])])

f_agg = agg_base[
    agg_base["Annee"].isin(annees_actives)
    & agg_base["Agence"].isin(agences_sel)
    & agg_base["Mois"].isin(mois_sel)
    & agg_base["SKU"].isin(skus_sel)
].copy()

f_consec = consec_base[
    consec_base["Transition"].isin(transitions_sel)
    & consec_base["Agence"].isin(agences_sel)
    & consec_base["Mois"].isin(mois_sel)
    & consec_base["SKU"].isin(skus_sel)
].copy()

if f_consec.empty:
    st.warning("Aucune donnée pour ces filtres. Modifiez les sélections ou cliquez sur « Réinitialiser tous les filtres ».")
    st.stop()

# --- KPI globaux ---
st.markdown('<div class="section-banner">Synthèse SARR & Variance</div>', unsafe_allow_html=True)

serie_glob = f_agg.groupby("Annee")["Ventes"].sum().sort_index()
met_glob = calculer_sarr_cagr(serie_glob)
var_ecart_glob = f_consec["Ecart"].var(ddof=1) if len(f_consec) > 1 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("SARR arithmétique", f"{met_glob['SARR_arith_%']:+.2f}%" if pd.notna(met_glob["SARR_arith_%"]) else "N/A")
k2.metric("SARR pondéré", f"{met_glob['SARR_pond_%']:+.2f}%" if pd.notna(met_glob["SARR_pond_%"]) else "N/A")
k3.metric("CAGR", f"{met_glob['CAGR_%']:+.2f}%" if pd.notna(met_glob["CAGR_%"]) else "N/A")
k4.metric("Variance des écarts (σ²)", f"{var_ecart_glob:,.2f}")


def tableau_sarr_axe(axe: str) -> pd.DataFrame:
    lignes = []
    for val, grp_a in f_agg.groupby(axe):
        s_yr = grp_a.groupby("Annee")["Ventes"].sum()
        m = calculer_sarr_cagr(s_yr)
        grp_c = f_consec[f_consec[axe] == val]
        lignes.append({
            axe: val,
            "Ecart_cumule": grp_c["Ecart"].sum(),
            "Variance_ecart": grp_c["Ecart"].var(ddof=1) if len(grp_c) > 1 else 0.0,
            "Ecart_type": grp_c["Ecart"].std(ddof=1) if len(grp_c) > 1 else 0.0,
            "SARR_arith_%": m["SARR_arith_%"],
            "SARR_pond_%": m["SARR_pond_%"],
            "CAGR_%": m["CAGR_%"],
            "Ecart_SARR_CAGR_pts": m["Ecart_SARR_CAGR_pts"],
            "Volatilite_taux_%": m["Volatilite_taux_%"],
        })
    return pd.DataFrame(lignes).sort_values("Variance_ecart", ascending=False)


# --- Onglets ---
tab_sku_mo_ag, tab_tr, tab_ag, tab_mo, tab_sk, tab_mod_var, tab_formules, tab_conclusion = st.tabs([
    "SKU × Mois × Agence",
    "Transitions",
    "Agence",
    "Mois",
    "SKU",
    "Modélisation variance",
    "Formules & Méthodes",
    "Conclusion : Variance & Sens",
])

fmt_sarr = {
    "Ecart_cumule": "{:+,.2f}",
    "Variance_ecart": "{:,.2f}",
    "Ecart_type": "{:,.2f}",
    "SARR_arith_%": "{:+.2f}%",
    "SARR_pond_%": "{:+.2f}%",
    "CAGR_%": "{:+.2f}%",
    "Ecart_SARR_CAGR_pts": "{:+.2f}",
    "Volatilite_taux_%": "{:.2f}%",
}

with tab_sku_mo_ag:
    c_ag, c_sku = st.columns(2)
    options_ag_1 = ["Tout"] + sorted(f_consec["Agence"].unique())
    ag_focus = c_ag.selectbox("Agence", options_ag_1, key="focus_ag")

    base_sk_1 = f_consec if ag_focus == "Tout" else f_consec[f_consec["Agence"] == ag_focus]
    options_sk_1 = ["Tout"] + sorted(base_sk_1["SKU"].unique())
    sku_focus = c_sku.selectbox("SKU", options_sk_1, key="focus_sku")

    df_detail, sub_agg_1 = filtrer_df_focus(f_consec, f_agg, ag_focus, sku_focus)
    df_detail["ordre_tr"] = df_detail["Transition"].apply(
        lambda x: TRANSITIONS_AUTORISEES.index(x) if x in TRANSITIONS_AUTORISEES else 999
    )
    df_detail["ordre_m"] = df_detail["Mois"].apply(rang_mois)
    df_detail = df_detail.sort_values(["ordre_m", "ordre_tr"])

    st.dataframe(
        df_detail[["Agence", "SKU", "Mois", "Transition", "Ventes_Prec", "Ventes", "Ecart", "Taux_annuel"]]
        .assign(Taux_annuel=lambda d: d["Taux_annuel"] * 100.0)
        .rename(columns={"Taux_annuel": "Taux_annuel_%"})
        .style.format({
            "Ventes_Prec": "{:,.2f}",
            "Ventes": "{:,.2f}",
            "Ecart": "{:+,.2f}",
            "Taux_annuel_%": "{:+.2f}%",
        }),
        use_container_width=True,
    )

    piv_ecart = (
        df_detail.groupby(["Mois", "Transition"], as_index=False)["Ecart"]
        .sum()
        .pivot(index="Mois", columns="Transition", values="Ecart")
        .fillna(0.0)
    )
    piv_ecart = piv_ecart.reindex(trier_mois(piv_ecart.index))

    piv_ventes = (
        sub_agg_1.groupby(["Mois", "Annee"], as_index=False)["Ventes"]
        .sum()
        .pivot(index="Mois", columns="Annee", values="Ventes")
        .fillna(0.0)
    )
    piv_ventes = piv_ventes.reindex(trier_mois(piv_ventes.index))

    titre_scope_1 = f"{sku_focus} ({ag_focus})"
    palette_annees = [NAVY_TEXT, BANNER_BLUE, CORAL_ORANGE, EMERALD]
    palette_tr = {
        "2022 → 2023": SKY_BLUE,
        "2023 → 2024": CORAL_ORANGE,
        "2024 → 2026": INDIGO_DARK,
    }

    g1, g2 = st.columns(2)
    with g1:
        if not piv_ventes.empty:
            fig_v, ax_v = plt.subplots(figsize=(7.6, 4.5))
            mois_labels_v = piv_ventes.index.astype(str).tolist()
            for idx_a, col in enumerate(sorted(piv_ventes.columns)):
                c_line = palette_annees[idx_a % len(palette_annees)]
                ax_v.plot(
                    mois_labels_v,
                    piv_ventes[col],
                    marker="o",
                    linewidth=2.2,
                    markersize=5.5,
                    color=c_line,
                    label=str(col),
                )
                if afficher_etiquettes:
                    for idx_m, val_m in enumerate(piv_ventes[col]):
                        ax_v.annotate(
                            f"{val_m:,.2f}",
                            xy=(idx_m, val_m),
                            xytext=(0, 6),
                            textcoords="offset points",
                            ha="center",
                            va="bottom",
                            fontsize=7.3,
                            fontweight="bold",
                            color=c_line,
                        )
            style_axe_pro(ax_v, f"Valeurs mensuelles — {titre_scope_1}", ylabel="Valeur (fichier)")
            ax_v.tick_params(axis="x", rotation=25)
            ax_v.legend(title="Année", frameon=True, facecolor=PANEL_BG, edgecolor="#CBD5E1", fontsize=8)
            plt.tight_layout()
            st.pyplot(fig_v)
            plt.close(fig_v)

    with g2:
        if not piv_ecart.empty:
            fig_e, ax_e = plt.subplots(figsize=(7.6, 4.5))
            x_e = np.arange(len(piv_ecart.index))
            cols_e = [t for t in TRANSITIONS_AUTORISEES if t in piv_ecart.columns]
            w_e = 0.78 / max(len(cols_e), 1)
            for i_c, c_tr in enumerate(cols_e):
                pos_e = x_e - 0.39 + w_e * (i_c + 0.5)
                c_bar = palette_tr.get(c_tr, BANNER_BLUE)
                b_e = ax_e.bar(pos_e, piv_ecart[c_tr], width=w_e, color=c_bar, label=c_tr, alpha=0.92)
                if afficher_etiquettes:
                    ajouter_etiquettes_barres(ax_e, b_e, fmt="{:+,.2f}", fontsize=7.2, color=NAVY_TEXT)
            ax_e.axhline(0, color=NAVY_TEXT, linewidth=1.0)
            style_axe_pro(ax_e, f"Écarts mensuels — {titre_scope_1}", ylabel="Écart (fichier)")
            ax_e.set_xticks(x_e)
            ax_e.set_xticklabels(piv_ecart.index.astype(str), rotation=25, ha="right")
            ax_e.legend(frameon=True, facecolor=PANEL_BG, edgecolor="#CBD5E1", fontsize=8)
            plt.tight_layout()
            st.pyplot(fig_e)
            plt.close(fig_e)

with tab_tr:
    df_tr = (
        f_consec.groupby("Transition", as_index=False)
        .agg(
            Nb_lignes=("Ecart", "count"),
            Ecart_cumule=("Ecart", "sum"),
            Ecart_moyen=("Ecart", "mean"),
            Variance_ecart=("Ecart", lambda s: s.var(ddof=1) if len(s) > 1 else 0.0),
            Taux_moyen_pct=("Taux_annuel", lambda s: np.nanmean(s) * 100.0),
            Volatilite_taux_pct=("Taux_annuel", lambda s: np.nanstd(s, ddof=1) * 100.0 if np.sum(~np.isnan(s)) > 1 else 0.0),
        )
    )
    df_tr["ordre"] = df_tr["Transition"].apply(
        lambda x: TRANSITIONS_AUTORISEES.index(x) if x in TRANSITIONS_AUTORISEES else 999
    )
    df_tr = df_tr.sort_values("ordre").drop(columns=["ordre"])
    st.dataframe(
        df_tr.style.format({
            "Nb_lignes": "{:,.0f}",
            "Ecart_cumule": "{:+,.2f}",
            "Ecart_moyen": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Taux_moyen_pct": "{:+.2f}%",
            "Volatilite_taux_pct": "{:.2f}%",
        }),
        use_container_width=True,
    )

with tab_ag:
    df_ag = tableau_sarr_axe("Agence")
    st.dataframe(df_ag.style.format(fmt_sarr), use_container_width=True)

with tab_mo:
    df_mo = tableau_sarr_axe("Mois")
    st.dataframe(df_mo.style.format(fmt_sarr), use_container_width=True)

with tab_sk:
    df_sk = tableau_sarr_axe("SKU")
    st.dataframe(df_sk.style.format(fmt_sarr), use_container_width=True)

with tab_mod_var:
    y_all = f_consec["Ecart"].astype(float)
    ss_total = ((y_all - y_all.mean()) ** 2).sum()

    lignes_decomp = []
    for facteur in ["Transition", "Agence", "Mois", "SKU"]:
        groupes = [g["Ecart"].astype(float).values for _, g in f_consec.groupby(facteur) if len(g) > 0]
        groupes_valides = [g for g in groupes if len(g) > 1]
        ss_inter = sum(len(g) * ((g.mean() - y_all.mean()) ** 2) for g in groupes if len(g) > 0)
        eta_sq = (ss_inter / ss_total) if ss_total > 0 else 0.0
        eta_pct = eta_sq * 100.0
        f_stat, p_anova = (stats.f_oneway(*groupes_valides) if len(groupes_valides) >= 2 else (np.nan, np.nan))
        w_stat, p_levene = (stats.levene(*groupes_valides, center="median") if len(groupes_valides) >= 2 else (np.nan, np.nan))

        lignes_decomp.append({
            "Facteur": facteur,
            "Nb_modalites": f_consec[facteur].nunique(),
            "Part_variance_eta2_%": eta_pct,
            "F_ANOVA": f_stat,
            "p_ANOVA": p_anova,
            "W_Levene": w_stat,
            "p_Levene": p_levene,
            "Commentaire": commenter_ligne_variance(facteur, eta_pct, p_anova, p_levene),
        })

    df_decomp = pd.DataFrame(lignes_decomp)
    st.dataframe(
        df_decomp.style.format({
            "Part_variance_eta2_%": "{:.2f}%",
            "F_ANOVA": "{:,.2f}",
            "p_ANOVA": "{:.4g}",
            "W_Levene": "{:,.2f}",
            "p_Levene": "{:.4g}",
        }),
        use_container_width=True,
    )

    if len(f_consec) > 2:
        df_mod = f_consec[["Agence", "Mois", "SKU", "Transition", "Ecart"]].copy()
        mu = df_mod["Ecart"].mean()
        y_pred = (
            mu
            + (df_mod.groupby("Agence")["Ecart"].transform("mean") - mu)
            + (df_mod.groupby("Mois")["Ecart"].transform("mean") - mu)
            + (df_mod.groupby("SKU")["Ecart"].transform("mean") - mu)
            + (df_mod.groupby("Transition")["Ecart"].transform("mean") - mu)
        )
        residus = df_mod["Ecart"] - y_pred
        r2_additif = (1.0 - (residus ** 2).sum() / ss_total) * 100.0 if ss_total > 0 else np.nan

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Variance observée", f"{df_mod['Ecart'].var(ddof=1):,.2f}")
        m2.metric("Variance modélisée", f"{y_pred.var(ddof=1):,.2f}")
        m3.metric("Variance résiduelle", f"{residus.var(ddof=1):,.2f}")
        m4.metric("R² additif", f"{r2_additif:.2f}%" if pd.notna(r2_additif) else "N/A")

with tab_formules:
    st.subheader("1. Transitions, Écarts et Taux annuels")
    st.markdown("* L'année `2025` est exclue et seules les transitions `2022 → 2023`, `2023 → 2024` et `2024 → 2026` sont conservées.")
    st.markdown("* Les valeurs sont lues directement depuis le fichier Excel sans conversion en milliers.")
    st.latex(r"\text{Écart} = \text{Ventes}_{\text{arrivée}} - \text{Ventes}_{\text{départ}}")
    st.latex(r"\text{Taux\_annuel\_\%} = \frac{\text{Ventes}_{\text{arrivée}} - \text{Ventes}_{\text{départ}}}{\text{Ventes}_{\text{départ}}} \times 100")

    st.subheader("2. SARR et CAGR")
    st.markdown("* **SARR arithmétique** : moyenne simple des taux de variation $g_t$ d'une étape retenue à l'autre sur la série agrégée.")
    st.latex(r"\text{SARR}_{\text{arith}} = \frac{1}{K}\sum_{t=1}^{K} g_t \times 100, \quad g_t = \frac{V_t - V_{t-1}}{V_{t-1}}")
    st.markdown("* **SARR pondéré** : ratio de la somme des écarts sur la somme des bases précédentes.")
    st.latex(r"\text{SARR}_{\text{pond}} = \frac{\sum_{t=1}^{K} (V_t - V_{t-1})}{\sum_{t=1}^{K} V_{t-1}} \times 100")
    st.markdown("* **CAGR** : taux annuel moyen composé entre la première et la dernière valeur retenue sur $n = \text{len}(s) - 1$ étapes.")
    st.latex(r"\text{CAGR} = \left[\left(\frac{V_{\text{fin}}}{V_{\text{début}}}\right)^{\frac{1}{n}} - 1\right] \times 100")

    st.subheader("3. Variance globale & Modélisation de la variance")
    st.markdown("* **Variance globale ($\sigma^2$)** : variance échantillonnale (`ddof=1`) des écarts sur le périmètre.")
    st.latex(r"\sigma^2 = \frac{1}{N - 1}\sum_{i=1}^{N} (\text{Écart}_i - \overline{\text{Écart}})^2")
    st.markdown("* **Part de variance expliquée ($\eta^2$)** : ratio entre la somme des carrés inter-groupes et la somme des carrés totale.")
    st.latex(r"\eta^2 = \frac{SS_{\text{inter}}}{SS_{\text{total}}}, \quad SS_{\text{inter}} = \sum_{j} n_j (\bar{y}_j - \bar{y})^2, \quad SS_{\text{total}} = \sum_{i=1}^{N} (y_i - \bar{y})^2")
    st.markdown("* **Modèle additif** : décomposition de l'écart selon les effets moyens d'Agence, Mois, SKU et Transition.")
    st.latex(r"\widehat{\text{Écart}}_{a,m,s,\tau} = \mu + \alpha_a + \gamma_m + \beta_s + \delta_\tau, \quad R^2_{\text{additif}} = \left(1 - \frac{\sum \varepsilon_i^2}{SS_{\text{total}}}\right) \times 100")

with tab_conclusion:
    st.markdown('<div class="section-banner">Conclusion — Variance globale & Aperçu de l\'évolution</div>', unsafe_allow_html=True)

    ecart_type_glob = float(f_consec["Ecart"].std(ddof=1)) if len(f_consec) > 1 else 0.0
    taux_moy_glob = float(np.nanmean(f_consec["Taux_annuel"]) * 100.0) if not f_consec.empty else np.nan
    etat_glob = apercu_sens_etat(float(f_consec["Ecart"].sum()), taux_moy_glob)

    st.markdown(
        f'<div class="conclusion-box">'
        f'<b>Variance globale des écarts :</b> <b>{var_ecart_glob:,.2f}</b> '
        f'(écart-type : <b>{ecart_type_glob:,.2f}</b>) · '
        f'<b>Aperçu global :</b> {symbole_html(etat_glob)}'
        f'</div>',
        unsafe_allow_html=True,
    )

    c_concl_ag, c_concl_sk = st.columns(2)
    options_ag_c = ["Tout"] + sorted(f_consec["Agence"].unique())
    ag_concl = c_concl_ag.selectbox("Agence", options_ag_c, key="concl_ag")

    base_sk_c = f_consec if ag_concl == "Tout" else f_consec[f_consec["Agence"] == ag_concl]
    options_sk_c = ["Tout"] + sorted(base_sk_c["SKU"].unique())
    sku_concl = c_concl_sk.selectbox("SKU", options_sk_c, key="concl_sku")

    sub_tr_c, _ = filtrer_df_focus(f_consec, f_agg, ag_concl, sku_concl)

    st.subheader(f"Aperçu par mois — {sku_concl} ({ag_concl})")
    lignes_mois_apercu = []
    for m_nom in trier_mois(sub_tr_c["Mois"].unique()):
        gm = sub_tr_c[sub_tr_c["Mois"] == m_nom]
        ec_cum = float(gm["Ecart"].sum())
        var_m = float(gm["Ecart"].var(ddof=1)) if len(gm) > 1 else 0.0
        tx_m = float(np.nanmean(gm["Taux_annuel"]) * 100.0) if not gm.empty else np.nan
        lignes_mois_apercu.append({
            "Mois": m_nom,
            "Ecart_cumule": ec_cum,
            "Variance_ecart": var_m,
            "Evol_moy_%": tx_m,
            "_etat": apercu_sens_etat(ec_cum, tx_m),
        })

    afficher_tableau_apercu(
        lignes_mois_apercu,
        ["Mois", "Ecart_cumule", "Variance_ecart", "Evol_moy_%"],
        {
            "Ecart_cumule": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Evol_moy_%": "{:+.2f}%",
        },
    )

    st.subheader("Vue d'ensemble par Agence × SKU (Variance globale & Aperçu)")
    lignes_vue = []
    for (ag_k, sk_k), grp_c in sub_tr_c.groupby(["Agence", "SKU"]):
        ec_k = float(grp_c["Ecart"].sum())
        var_k = float(grp_c["Ecart"].var(ddof=1)) if len(grp_c) > 1 else 0.0
        tx_k = float(np.nanmean(grp_c["Taux_annuel"]) * 100.0) if not grp_c.empty else np.nan
        lignes_vue.append({
            "Agence": ag_k,
            "SKU": sk_k,
            "Ecart_cumule": ec_k,
            "Variance_globale": var_k,
            "Evol_moy_%": tx_k,
            "_etat": apercu_sens_etat(ec_k, tx_k),
        })

    lignes_vue.sort(key=lambda r: r["Variance_globale"], reverse=True)
    afficher_tableau_apercu(
        lignes_vue,
        ["Agence", "SKU", "Ecart_cumule", "Variance_globale", "Evol_moy_%"],
        {
            "Ecart_cumule": "{:+,.2f}",
            "Variance_globale": "{:,.2f}",
            "Evol_moy_%": "{:+.2f}%",
        },
    )

# --- Graphiques globaux ---
st.markdown('<div class="section-banner">Comparaisons Graphiques</div>', unsafe_allow_html=True)

tr_glob = (
    f_consec.groupby("Transition", as_index=False)
    .agg(Ventes_Prec=("Ventes_Prec", "sum"), Ventes=("Ventes", "sum"))
)
tr_glob["ordre"] = tr_glob["Transition"].apply(
    lambda x: TRANSITIONS_AUTORISEES.index(x) if x in TRANSITIONS_AUTORISEES else 999
)
tr_glob = tr_glob.sort_values("ordre")
tr_glob["Taux_%"] = np.where(
    tr_glob["Ventes_Prec"] > 0,
    (tr_glob["Ventes"] - tr_glob["Ventes_Prec"]) / tr_glob["Ventes_Prec"] * 100.0,
    np.nan,
)

if not tr_glob.empty:
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    cols_t = [EMERALD if v >= 0 else ALERT_RED for v in tr_glob["Taux_%"].fillna(0)]
    bars = ax.bar(tr_glob["Transition"], tr_glob["Taux_%"], color=cols_t, alpha=0.92, width=0.42)

    all_y = list(tr_glob["Taux_%"].dropna()) + [
        v for v in [met_glob["SARR_arith_%"], met_glob["SARR_pond_%"], met_glob["CAGR_%"], 0.0] if pd.notna(v)
    ]
    y_min, y_max = min(all_y), max(all_y)
    pad = max((y_max - y_min) * 0.20, 4.0)
    ax.set_ylim(y_min - pad, y_max + pad)

    if afficher_etiquettes:
        ajouter_etiquettes_barres(ax, bars, fmt="{:+.2f}%", fontsize=9, color=NAVY_TEXT)
        ajouter_etiquette_ligne(ax, met_glob["SARR_arith_%"], "SARR arith", BANNER_BLUE, x_rel=0.985)
        ajouter_etiquette_ligne(ax, met_glob["SARR_pond_%"], "SARR pond", INDIGO_DARK, x_rel=0.985)
        ajouter_etiquette_ligne(ax, met_glob["CAGR_%"], "CAGR", CORAL_ORANGE, x_rel=0.985)
    else:
        if pd.notna(met_glob["SARR_arith_%"]):
            ax.axhline(met_glob["SARR_arith_%"], color=BANNER_BLUE, linestyle="-", linewidth=2, label=f"SARR arith ({met_glob['SARR_arith_%']:+.2f}%)")
        if pd.notna(met_glob["SARR_pond_%"]):
            ax.axhline(met_glob["SARR_pond_%"], color=INDIGO_DARK, linestyle="-.", linewidth=1.8, label=f"SARR pond ({met_glob['SARR_pond_%']:+.2f}%)")
        if pd.notna(met_glob["CAGR_%"]):
            ax.axhline(met_glob["CAGR_%"], color=CORAL_ORANGE, linestyle="--", linewidth=2, label=f"CAGR ({met_glob['CAGR_%']:+.2f}%)")
        ax.legend(loc="upper left", frameon=True, facecolor=PANEL_BG, edgecolor="#CBD5E1", fontsize=8.5)

    ax.axhline(0, color=NAVY_TEXT, linewidth=1.0)
    style_axe_pro(ax, "Transitions vs SARR et CAGR", ylabel="Variation (%)")
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

axe_comp = st.selectbox("Axe comparatif", ["Agence", "Mois", "SKU"], index=0)
df_comp = tableau_sarr_axe(axe_comp)
if axe_comp == "SKU":
    df_comp = df_comp.head(10)

if not df_comp.empty:
    fig2, ax2 = plt.subplots(figsize=(12, 4.6))
    x2 = np.arange(len(df_comp))
    w2 = 0.36
    bars_sarr = ax2.bar(x2 - w2 / 2, df_comp["SARR_arith_%"], width=w2, color=SKY_BLUE, alpha=0.95, label="SARR arithmétique (%)")
    bars_cagr = ax2.bar(x2 + w2 / 2, df_comp["CAGR_%"], width=w2, color=CORAL_ORANGE, alpha=0.92, label="CAGR (%)")

    if afficher_etiquettes:
        ajouter_etiquettes_barres(ax2, bars_sarr, fmt="{:+.1f}%", fontsize=7.8, color=NAVY_TEXT)
        ajouter_etiquettes_barres(ax2, bars_cagr, fmt="{:+.1f}%", fontsize=7.8, color=NAVY_TEXT)

    ax2.axhline(0, color=NAVY_TEXT, linewidth=1.0)
    style_axe_pro(ax2, f"SARR vs CAGR — {axe_comp}", ylabel="Taux annuel moyen (%)")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(df_comp[axe_comp].astype(str), rotation=25, ha="right")
    ax2.legend(frameon=True, facecolor=PANEL_BG, edgecolor="#CBD5E1")
    plt.tight_layout()
    st.pyplot(fig2)
    plt.close(fig2)

# --- Export Excel ---
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as writer:
    df_tr.to_excel(writer, sheet_name="Transitions", index=False)
    df_ag.to_excel(writer, sheet_name="Agence", index=False)
    df_mo.to_excel(writer, sheet_name="Mois", index=False)
    df_sk.to_excel(writer, sheet_name="SKU", index=False)

st.download_button(
    label="Export Excel",
    data=buf.getvalue(),
    file_name="Analyse_SARR_Variance_Ecarts.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
