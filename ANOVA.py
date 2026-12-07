import io
import os
import re
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import streamlit as st

st.set_page_config(
    page_title="Analyse SARR & Variance des Écarts Annuels (Sans 2025 -> 2026)",
    layout="wide",
)

st.title("Analyse SARR & Variance des Écarts entre Années (2025 exclu -> 2026)")
st.caption(
    "L'année 2025 est exclue de la série : l'analyse compare les années retenues jusqu'à 2026 "
    "(transition directe 2024 -> 2026 après 2022 -> 2023 et 2023 -> 2024)."
)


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


@st.cache_data(show_spinner="Lecture des onglets Excel...")
def lister_onglets(file_bytes: bytes) -> list[str]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    return xls.sheet_names


@st.cache_data(show_spinner="Chargement des données...")
def charger_feuille(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)


@st.cache_data(show_spinner="Préparation des séries annuelles...")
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
    """Calcule les écarts et taux sur les années consécutives retenues (ex: 2024 passe directement à 2026)."""
    if agg_df.empty:
        return pd.DataFrame()
    d = agg_df.sort_values(["Agence", "Mois", "SKU", "Annee"]).copy()
    d["Annee_Prec"] = d.groupby(["Agence", "Mois", "SKU"])["Annee"].shift(1)
    d["Ventes_Prec"] = d.groupby(["Agence", "Mois", "SKU"])["Ventes"].shift(1)
    consec = d.dropna(subset=["Annee_Prec", "Ventes_Prec"]).copy()
    if consec.empty:
        return pd.DataFrame()
    consec["Annee_Prec"] = consec["Annee_Prec"].astype(int)
    consec["Transition"] = consec["Annee_Prec"].astype(str) + " -> " + consec["Annee"].astype(str)
    consec["Ecart"] = consec["Ventes"] - consec["Ventes_Prec"]
    consec["Taux_annuel"] = np.where(
        consec["Ventes_Prec"] > 0,
        (consec["Ventes"] - consec["Ventes_Prec"]) / consec["Ventes_Prec"],
        np.nan,
    )
    return consec


def calculer_sarr_cagr(serie_annuelle: pd.Series) -> dict:
    """Calcule SARR arithmétique, SARR pondéré, CAGR (sur nb d'étapes retenues) et volatilité."""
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


# --- Chargement ---
uploaded_file = st.file_uploader("Charge ton fichier Excel (.xlsx ou .xls)", type=["xlsx", "xls"])

file_bytes = None
if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
elif os.path.exists("Anova_data.xlsx"):
    with open("Anova_data.xlsx", "rb") as f:
        file_bytes = f.read()

if file_bytes is None:
    st.info("Importe un fichier Excel (.xlsx ou .xls) pour lancer l'analyse.")
    st.stop()

sheets = lister_onglets(file_bytes)
default_idx = sheets.index("Export") if "Export" in sheets else 0
sheet_name = st.selectbox("Onglet à analyser", sheets, index=default_idx)
df_raw = charger_feuille(file_bytes, sheet_name)

agg_raw = extraire_agregat_annuel(df_raw)
if agg_raw.empty:
    st.error("Impossible d'extraire la série annuelle sur cet onglet.")
    st.stop()

# --- Filtres ---
st.sidebar.header("Filtres")
exclure_2025 = st.sidebar.checkbox("Exclure 2025 (aller directement à 2026)", value=True)

agg_sans_2025 = agg_raw[agg_raw["Annee"] != 2025].copy() if exclure_2025 else agg_raw.copy()
consec_base = construire_transitions_directes(agg_sans_2025)

if consec_base.empty:
    st.warning("Pas assez d'années disponibles après filtrage pour calculer les transitions.")
    st.stop()

transitions_dispo = sorted(consec_base["Transition"].unique())
transitions_sel = st.sidebar.multiselect(
    "Transitions retenues",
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

f_agg = agg_sans_2025[
    agg_sans_2025["Agence"].isin(agences_sel) & agg_sans_2025["Mois"].isin(mois_sel)
].copy()
f_consec = consec_base[
    consec_base["Transition"].isin(transitions_sel)
    & consec_base["Agence"].isin(agences_sel)
    & consec_base["Mois"].isin(mois_sel)
].copy()

if f_consec.empty:
    st.warning("Aucune donnée ne correspond aux filtres sélectionnés.")
    st.stop()

# --- KPI globaux SARR vs CAGR & Variance ---
serie_glob = f_agg.groupby("Annee")["Ventes"].sum().sort_index()
met_glob = calculer_sarr_cagr(serie_glob)
var_ecart_glob = f_consec["Ecart"].var(ddof=1) if len(f_consec) > 1 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("SARR arithmétique (remplace CAGR)", f"{met_glob['SARR_arith_%']:+.2f}%" if pd.notna(met_glob["SARR_arith_%"]) else "N/A")
k2.metric("SARR pondéré (volumes)", f"{met_glob['SARR_pond_%']:+.2f}%" if pd.notna(met_glob["SARR_pond_%"]) else "N/A")
k3.metric("CAGR (repère lissé)", f"{met_glob['CAGR_%']:+.2f}%" if pd.notna(met_glob["CAGR_%"]) else "N/A")
k4.metric("Variance des écarts (σ²)", f"{var_ecart_glob:,.2f}")

st.caption(
    f"Années prises en compte : **{', '.join(str(a) for a in serie_glob.index)}** | "
    f"SARR arithmétique = **{met_glob['SARR_arith_%']:+.2f}%** | "
    f"SARR pondéré = **{met_glob['SARR_pond_%']:+.2f}%** | "
    f"CAGR = **{met_glob['CAGR_%']:+.2f}%** | "
    f"Volatilité des taux = **{met_glob['Volatilite_taux_%']:.2f}%**."
)

# --- Tableaux SARR & Variance par Agence / Mois / SKU / Transition ---
st.subheader("1. SARR (substitution du CAGR) et Variance des écarts par axe")


def tableau_sarr_axe(axe: str) -> pd.DataFrame:
    lignes = []
    for val, grp_a in f_agg.groupby(axe):
        s_yr = grp_a.groupby("Annee")["Ventes"].sum()
        m = calculer_sarr_cagr(s_yr)
        grp_c = f_consec[f_consec[axe] == val]
        ecart_sum = grp_c["Ecart"].sum()
        var_ec = grp_c["Ecart"].var(ddof=1) if len(grp_c) > 1 else 0.0
        std_ec = grp_c["Ecart"].std(ddof=1) if len(grp_c) > 1 else 0.0
        lignes.append({
            axe: val,
            "Ecart_cumule_HL": ecart_sum,
            "Variance_ecart": var_ec,
            "Ecart_type_ecart": std_ec,
            "SARR_arith_%": m["SARR_arith_%"],
            "SARR_pond_%": m["SARR_pond_%"],
            "CAGR_%": m["CAGR_%"],
            "Ecart_SARR_CAGR_pts": m["Ecart_SARR_CAGR_pts"],
            "Volatilite_taux_%": m["Volatilite_taux_%"],
            "Interprétation concrète": (
                "Écart marqué entre SARR et CAGR : trajectoire non linéaire sur la période."
                if pd.notna(m["Ecart_SARR_CAGR_pts"]) and abs(m["Ecart_SARR_CAGR_pts"]) >= 3.0
                else "Évolution régulière entre SARR et CAGR."
            ),
        })
    return pd.DataFrame(lignes).sort_values("Variance_ecart", ascending=False)


tab_ag, tab_mo, tab_sk, tab_tr = st.tabs(["Par Agence", "Par Mois", "Par SKU", "Par Transition"])

fmt_sarr = {
    "Ecart_cumule_HL": "{:+,.2f}",
    "Variance_ecart": "{:,.2f}",
    "Ecart_type_ecart": "{:,.2f}",
    "SARR_arith_%": "{:+.2f}%",
    "SARR_pond_%": "{:+.2f}%",
    "CAGR_%": "{:+.2f}%",
    "Ecart_SARR_CAGR_pts": "{:+.2f}",
    "Volatilite_taux_%": "{:.2f}%",
}

with tab_ag:
    df_sarr_ag = tableau_sarr_axe("Agence")
    st.dataframe(df_sarr_ag.style.format(fmt_sarr), use_container_width=True)

with tab_mo:
    df_sarr_mo = tableau_sarr_axe("Mois")
    st.dataframe(df_sarr_mo.style.format(fmt_sarr), use_container_width=True)

with tab_sk:
    df_sarr_sk = tableau_sarr_axe("SKU")
    st.dataframe(df_sarr_sk.style.format(fmt_sarr), use_container_width=True)

with tab_tr:
    df_sarr_tr = (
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
    st.dataframe(
        df_sarr_tr.style.format({
            "Nb_lignes": "{:,.0f}",
            "Ecart_cumule": "{:+,.2f}",
            "Ecart_moyen": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Taux_moyen_pct": "{:+.2f}%",
            "Volatilite_taux_pct": "{:.2f}%",
        }),
        use_container_width=True,
    )

# --- Graphique SARR vs CAGR ---
st.subheader("2. Graphique — Taux par transition, SARR et CAGR")
taux_glob = serie_glob.pct_change().dropna()
if not taux_glob.empty:
    fig, ax = plt.subplots(figsize=(10, 4.2))
    labels_t = [f"{int(serie_glob.index[i])} -> {int(serie_glob.index[i+1])}" for i in range(len(serie_glob) - 1)]
    vals_t = taux_glob.values * 100.0
    cols_t = ["#2f855a" if v >= 0 else "#c53030" for v in vals_t]
    ax.bar(labels_t, vals_t, color=cols_t, alpha=0.88, width=0.45, label="Taux par transition (%)")
    if pd.notna(met_glob["SARR_arith_%"]):
        ax.axhline(met_glob["SARR_arith_%"], color="#1d4ed8", linestyle="-", linewidth=2, label=f"SARR arithmétique ({met_glob['SARR_arith_%']:+.2f}%)")
    if pd.notna(met_glob["SARR_pond_%"]):
        ax.axhline(met_glob["SARR_pond_%"], color="#0d9488", linestyle="-.", linewidth=1.8, label=f"SARR pondéré ({met_glob['SARR_pond_%']:+.2f}%)")
    if pd.notna(met_glob["CAGR_%"]):
        ax.axhline(met_glob["CAGR_%"], color="#d97706", linestyle="--", linewidth=2, label=f"CAGR ({met_glob['CAGR_%']:+.2f}%)")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Variation (%)")
    ax.set_title("Évolution par transition (2025 exclu -> 2026) : Taux vs SARR et CAGR")
    ax.legend(fontsize=8.5)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# --- Export Excel ---
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as writer:
    df_sarr_ag.to_excel(writer, sheet_name="SARR_Par_Agence", index=False)
    df_sarr_mo.to_excel(writer, sheet_name="SARR_Par_Mois", index=False)
    df_sarr_sk.to_excel(writer, sheet_name="SARR_Par_SKU", index=False)
    df_sarr_tr.to_excel(writer, sheet_name="Par_Transition", index=False)

st.download_button(
    label="Télécharger l'analyse SARR (Excel)",
    data=buf.getvalue(),
    file_name="Analyse_SARR_Sans_2025_Vers_2026.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
