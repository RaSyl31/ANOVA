import io
import os
import re
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
from scipy import stats
import streamlit as st

# --- Configuration générale ---
st.set_page_config(
    page_title="Analyse SARR & Variance des Écarts",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Palette professionnelle sobre (marine, ardoise, émeraude, ambre, corail)
NAVY = "#0F2942"
SLATE = "#334155"
MUTED = "#64748B"
BLUE = "#1D4ED8"
TEAL = "#0F766E"
AMBER = "#B45309"
POS_GREEN = "#15803D"
NEG_RED = "#B91C1C"
GRID_COLOR = "#CBD5E1"
BG_LIGHT = "#F8FAFC"

plt.rcParams.update({
    "font.sans-serif": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.facecolor": "#FFFFFF",
    "figure.facecolor": "#FFFFFF",
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "text.color": NAVY,
})

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2rem;
            max-width: 96%;
        }
        h1 {
            color: #0F2942 !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em;
            margin-bottom: 0.25rem !important;
        }
        h2, h3 {
            color: #0F2942 !important;
            font-weight: 600 !important;
            margin-top: 1.1rem !important;
        }
        div[data-testid="stMetric"] {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #0F2942;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            box-shadow: 0 1px 2px rgba(15, 41, 66, 0.04);
        }
        div[data-testid="stMetric"] label {
            color: #475569 !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
        }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: #0F2942 !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] {
            background-color: #F8FAFC;
            border-right: 1px solid #E2E8F0;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid #E2E8F0;
        }
        .stTabs [data-baseweb="tab"] {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-bottom: none;
            border-radius: 6px 6px 0 0;
            padding: 8px 16px;
            color: #334155;
            font-weight: 600;
        }
        .stTabs [aria-selected="true"] {
            background-color: #0F2942 !important;
            color: #FFFFFF !important;
            border-color: #0F2942 !important;
        }
        .stDownloadButton button {
            background-color: #0F2942 !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 6px !important;
            font-weight: 600 !important;
            padding: 0.5rem 1.2rem !important;
        }
        .stDownloadButton button:hover {
            background-color: #1E3A5F !important;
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


@st.cache_data(show_spinner="Lecture des onglets...")
def lister_onglets(file_bytes: bytes) -> list[str]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    return xls.sheet_names


@st.cache_data(show_spinner="Chargement des données...")
def charger_feuille(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)


@st.cache_data(show_spinner="Calcul des écarts et taux...")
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
        consec["Ventes_Prec"] > 0,
        (consec["Ventes"] - consec["Ventes_Prec"]) / consec["Ventes_Prec"],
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
    taux = s.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    sarr_arith = taux.mean() * 100.0 if len(taux) > 0 else np.nan
    base_sum = s.iloc[:-1].sum()
    ecart_sum = (s.iloc[1:].values - s.iloc[:-1].values).sum()
    sarr_pond = (ecart_sum / base_sum * 100.0) if base_sum != 0 else np.nan
    cagr = (
        ((s.iloc[-1] / s.iloc[0]) ** (1.0 / n_etapes) - 1.0) * 100.0
        if (s.iloc[0] > 0 and s.iloc[-1] >= 0)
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


def style_axe_pro(ax, title: str, ylabel: str = "", grid_axis: str = "y"):
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, loc="left", pad=10)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9.5, fontweight="bold", color=SLATE)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, linestyle="--", linewidth=0.6, color=GRID_COLOR, alpha=0.8)
    ax.set_axisbelow(True)


def ajouter_etiquettes_barres(ax, bars, fmt="{:+.1f}%", fontsize=8.2, color=NAVY):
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
    ax.axhline(y_val, color=color, linestyle="--", linewidth=1.5, alpha=0.9)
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

agg_base = agg_raw[agg_raw["Annee"] != 2025].copy()
consec_base = construire_transitions_directes(agg_base)

if consec_base.empty:
    st.error("Aucune transition détectée.")
    st.stop()

# --- Barre latérale ---
st.sidebar.header("Filtres")
transitions_dispo = [t for t in TRANSITIONS_AUTORISEES if t in consec_base["Transition"].unique()]
transitions_sel = st.sidebar.multiselect(
    "Transitions",
    transitions_dispo,
    default=transitions_dispo,
)
agences_sel = st.sidebar.multiselect(
    "Agences",
    sorted(consec_base["Agence"].unique()),
    default=sorted(consec_base["Agence"].unique()),
)
mois_sel = st.sidebar.multiselect(
    "Mois",
    sorted(consec_base["Mois"].unique()),
    default=sorted(consec_base["Mois"].unique()),
)
skus_dispo = sorted(consec_base["SKU"].unique())
skus_sel = st.sidebar.multiselect(
    "SKU",
    skus_dispo,
    default=skus_dispo[:15] if len(skus_dispo) > 15 else skus_dispo,
)
afficher_etiquettes = st.sidebar.checkbox("Étiquettes sur les graphiques", value=True)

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
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

# --- KPI globaux ---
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
tab_sku_mo_ag, tab_tr, tab_ag, tab_mo, tab_sk, tab_mod_var = st.tabs([
    "SKU × Mois × Agence",
    "Transitions",
    "Agence",
    "Mois",
    "SKU",
    "Modélisation variance",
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
    ag_focus = c_ag.selectbox("Agence", sorted(f_consec["Agence"].unique()), key="focus_ag")
    skus_ag = sorted(f_consec[f_consec["Agence"] == ag_focus]["SKU"].unique())
    sku_focus = c_sku.selectbox("SKU", skus_ag, key="focus_sku")

    df_detail = f_consec[
        (f_consec["Agence"] == ag_focus) & (f_consec["SKU"] == sku_focus)
    ].copy()
    df_detail["ordre_tr"] = df_detail["Transition"].apply(
        lambda x: TRANSITIONS_AUTORISEES.index(x) if x in TRANSITIONS_AUTORISEES else 999
    )
    df_detail = df_detail.sort_values(["Mois", "ordre_tr"])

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

    piv_ecart = df_detail.pivot(index="Mois", columns="Transition", values="Ecart").fillna(0.0)
    piv_ventes = (
        f_agg[(f_agg["Agence"] == ag_focus) & (f_agg["SKU"] == sku_focus)]
        .groupby(["Mois", "Annee"], as_index=False)["Ventes"]
        .sum()
        .pivot(index="Mois", columns="Annee", values="Ventes")
        .fillna(0.0)
    )

    palette_annees = [NAVY, BLUE, TEAL, AMBER]
    palette_tr = {
        "2022 → 2023": BLUE,
        "2023 → 2024": TEAL,
        "2024 → 2026": NAVY,
    }

    g1, g2 = st.columns(2)
    with g1:
        if not piv_ventes.empty:
            fig_v, ax_v = plt.subplots(figsize=(7.6, 4.5))
            for idx_a, col in enumerate(sorted(piv_ventes.columns)):
                c_line = palette_annees[idx_a % len(palette_annees)]
                ax_v.plot(
                    piv_ventes.index.astype(str),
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
                            f"{val_m:,.0f}",
                            xy=(idx_m, val_m),
                            xytext=(0, 6),
                            textcoords="offset points",
                            ha="center",
                            va="bottom",
                            fontsize=7.5,
                            fontweight="bold",
                            color=c_line,
                        )
            style_axe_pro(ax_v, f"Volumes mensuels — {sku_focus} ({ag_focus})", ylabel="Volume")
            ax_v.tick_params(axis="x", rotation=25)
            ax_v.legend(title="Année", frameon=True, facecolor=BG_LIGHT, edgecolor="#E2E8F0", fontsize=8)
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
                c_bar = palette_tr.get(c_tr, BLUE)
                b_e = ax_e.bar(pos_e, piv_ecart[c_tr], width=w_e, color=c_bar, label=c_tr, alpha=0.92)
                if afficher_etiquettes:
                    ajouter_etiquettes_barres(ax_e, b_e, fmt="{:+,.0f}", fontsize=7.4, color=c_bar)
            ax_e.axhline(0, color=NAVY, linewidth=1.0)
            style_axe_pro(ax_e, f"Écarts mensuels — {sku_focus} ({ag_focus})", ylabel="Écart")
            ax_e.set_xticks(x_e)
            ax_e.set_xticklabels(piv_ecart.index.astype(str), rotation=25, ha="right")
            ax_e.legend(frameon=True, facecolor=BG_LIGHT, edgecolor="#E2E8F0", fontsize=8)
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
        f_stat, p_anova = (stats.f_oneway(*groupes_valides) if len(groupes_valides) >= 2 else (np.nan, np.nan))
        w_stat, p_levene = (stats.levene(*groupes_valides, center="median") if len(groupes_valides) >= 2 else (np.nan, np.nan))

        lignes_decomp.append({
            "Facteur": facteur,
            "Nb_modalites": f_consec[facteur].nunique(),
            "Part_variance_eta2_%": eta_sq * 100.0,
            "F_ANOVA": f_stat,
            "p_ANOVA": p_anova,
            "W_Levene": w_stat,
            "p_Levene": p_levene,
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

# --- Graphique global des transitions vs SARR et CAGR ---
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
    cols_t = [POS_GREEN if v >= 0 else NEG_RED for v in tr_glob["Taux_%"].fillna(0)]
    bars = ax.bar(tr_glob["Transition"], tr_glob["Taux_%"], color=cols_t, alpha=0.92, width=0.42)

    all_y = list(tr_glob["Taux_%"].dropna()) + [
        v for v in [met_glob["SARR_arith_%"], met_glob["SARR_pond_%"], met_glob["CAGR_%"], 0.0] if pd.notna(v)
    ]
    y_min, y_max = min(all_y), max(all_y)
    pad = max((y_max - y_min) * 0.20, 4.0)
    ax.set_ylim(y_min - pad, y_max + pad)

    if afficher_etiquettes:
        ajouter_etiquettes_barres(ax, bars, fmt="{:+.2f}%", fontsize=9, color=NAVY)
        ajouter_etiquette_ligne(ax, met_glob["SARR_arith_%"], "SARR arith", BLUE, x_rel=0.985)
        ajouter_etiquette_ligne(ax, met_glob["SARR_pond_%"], "SARR pond", TEAL, x_rel=0.985)
        ajouter_etiquette_ligne(ax, met_glob["CAGR_%"], "CAGR", AMBER, x_rel=0.985)
    else:
        if pd.notna(met_glob["SARR_arith_%"]):
            ax.axhline(met_glob["SARR_arith_%"], color=BLUE, linestyle="-", linewidth=2, label=f"SARR arith ({met_glob['SARR_arith_%']:+.2f}%)")
        if pd.notna(met_glob["SARR_pond_%"]):
            ax.axhline(met_glob["SARR_pond_%"], color=TEAL, linestyle="-.", linewidth=1.8, label=f"SARR pond ({met_glob['SARR_pond_%']:+.2f}%)")
        if pd.notna(met_glob["CAGR_%"]):
            ax.axhline(met_glob["CAGR_%"], color=AMBER, linestyle="--", linewidth=2, label=f"CAGR ({met_glob['CAGR_%']:+.2f}%)")
        ax.legend(loc="upper left", frameon=True, facecolor=BG_LIGHT, edgecolor="#E2E8F0", fontsize=8.5)

    ax.axhline(0, color=NAVY, linewidth=1.0)
    style_axe_pro(ax, "Transitions vs SARR et CAGR", ylabel="Variation (%)")
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# --- Graphique comparatif par axe ---
axe_comp = st.selectbox("Axe comparatif", ["Agence", "Mois", "SKU"], index=0)
df_comp = tableau_sarr_axe(axe_comp)
if axe_comp == "SKU":
    df_comp = df_comp.head(10)

if not df_comp.empty:
    fig2, ax2 = plt.subplots(figsize=(12, 4.6))
    x2 = np.arange(len(df_comp))
    w2 = 0.36
    bars_sarr = ax2.bar(x2 - w2 / 2, df_comp["SARR_arith_%"], width=w2, color=NAVY, alpha=0.92, label="SARR arithmétique (%)")
    bars_cagr = ax2.bar(x2 + w2 / 2, df_comp["CAGR_%"], width=w2, color=AMBER, alpha=0.88, label="CAGR (%)")

    if afficher_etiquettes:
        ajouter_etiquettes_barres(ax2, bars_sarr, fmt="{:+.1f}%", fontsize=7.8, color=NAVY)
        ajouter_etiquettes_barres(ax2, bars_cagr, fmt="{:+.1f}%", fontsize=7.8, color=AMBER)

    ax2.axhline(0, color=NAVY, linewidth=1.0)
    style_axe_pro(ax2, f"SARR vs CAGR — {axe_comp}", ylabel="Taux annuel moyen (%)")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(df_comp[axe_comp].astype(str), rotation=25, ha="right")
    ax2.legend(frameon=True, facecolor=BG_LIGHT, edgecolor="#E2E8F0")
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
