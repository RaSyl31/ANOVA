import io
import os
import re
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import streamlit as st

st.set_page_config(
    page_title="Analyse SARR & Variance des Écarts Annuels",
    layout="wide",
)

st.title("Analyse SARR & Variance des Écarts entre Années Consécutives")
st.caption(
    "Substitution du CAGR par le SARR (Simple Annual Rate of Return) : "
    "SARR arithmétique = moyenne des taux annuels consécutifs (g_t = Réal_t / Réal_{t-1} − 1) | "
    "SARR pondéré = somme des écarts / somme des bases N−1."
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


@st.cache_data(show_spinner="Calcul des écarts et taux annuels (SARR)...")
def preparer_donnees_sarr(df_raw: pd.DataFrame):
    cols = list(df_raw.columns)
    col_agence = next((c for c in cols if "agence" in str(c).lower()), None)
    col_sku = next((c for c in cols if any(k in str(c).lower() for k in ["référence", "reference", "article", "sku", "produit"])), None)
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
            return pd.DataFrame(), pd.DataFrame()
        agg = pd.DataFrame({
            "Agence": df_raw[col_agence].astype(str).str.strip() if col_agence else "Global",
            "Mois": df_raw[col_mois].astype(str).str.strip() if col_mois else "Global",
            "SKU": df_raw[col_sku].astype(str).str.strip() if col_sku else "Global",
            "Annee": pd.to_numeric(df_raw[col_annee], errors="coerce"),
            "Ventes": pd.to_numeric(df_raw[col_val], errors="coerce").fillna(0.0),
        }).dropna(subset=["Annee"])
        agg["Annee"] = agg["Annee"].astype(int)
        agg = agg.groupby(["Agence", "Mois", "SKU", "Annee"], as_index=False)["Ventes"].sum()

    agg = agg.sort_values(["Agence", "Mois", "SKU", "Annee"]).copy()
    agg["Annee_Prec"] = agg.groupby(["Agence", "Mois", "SKU"])["Annee"].shift(1)
    agg["Ventes_Prec"] = agg.groupby(["Agence", "Mois", "SKU"])["Ventes"].shift(1)

    consec = agg[agg["Annee"] - agg["Annee_Prec"] == 1].copy()
    consec["Annee_Prec"] = consec["Annee_Prec"].astype(int)
    consec["Transition"] = consec["Annee_Prec"].astype(str) + " → " + consec["Annee"].astype(str)
    consec["Ecart"] = consec["Ventes"] - consec["Ventes_Prec"]
    consec["Taux_annuel"] = np.where(
        consec["Ventes_Prec"] > 0,
        (consec["Ventes"] - consec["Ventes_Prec"]) / consec["Ventes_Prec"],
        np.nan,
    )
    return agg, consec


def calculer_sarr_cagr(serie_annuelle: pd.Series) -> dict:
    """Calcule SARR arithmétique, SARR pondéré, CAGR et volatilité des taux sur une série indexée par année."""
    s = serie_annuelle.dropna().sort_index()
    if len(s) < 2:
        return {
            "SARR_arith_%": np.nan,
            "SARR_pond_%": np.nan,
            "CAGR_%": np.nan,
            "Ecart_SARR_CAGR_pts": np.nan,
            "Volatilite_taux_%": np.nan,
        }
    taux = s.pct_change().dropna()
    sarr_arith = taux.mean() * 100.0
    base_sum = s.iloc[:-1].sum()
    ecart_sum = (s.iloc[1:].values - s.iloc[:-1].values).sum()
    sarr_pond = (ecart_sum / base_sum * 100.0) if base_sum != 0 else np.nan
    n_ans = int(s.index[-1] - s.index[0])
    cagr = ((s.iloc[-1] / s.iloc[0]) ** (1.0 / n_ans) - 1.0) * 100.0 if (n_ans > 0 and s.iloc[0] > 0) else np.nan
    vol_taux = taux.std(ddof=1) * 100.0 if len(taux) > 1 else 0.0
    return {
        "SARR_arith_%": sarr_arith,
        "SARR_pond_%": sarr_pond,
        "CAGR_%": cagr,
        "Ecart_SARR_CAGR_pts": (sarr_arith - cagr) if pd.notna(cagr) else np.nan,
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

agg_df, consec_df = preparer_donnees_sarr(df_raw)
if consec_df.empty:
    st.error("Impossible de calculer les écarts d'années consécutives sur cet onglet.")
    st.stop()

# --- Filtres ---
st.sidebar.header("Filtres")
transitions_sel = st.sidebar.multiselect(
    "Transitions consécutives",
    sorted(consec_df["Transition"].unique()),
    default=sorted(consec_df["Transition"].unique()),
)
agences_sel = st.sidebar.multiselect(
    "Agences",
    sorted(consec_df["Agence"].unique()),
    default=sorted(consec_df["Agence"].unique()),
)
mois_sel = st.sidebar.multiselect(
    "Mois",
    sorted(consec_df["Mois"].unique()),
    default=sorted(consec_df["Mois"].unique()),
)

f_agg = agg_df[
    agg_df["Agence"].isin(agences_sel) & agg_df["Mois"].isin(mois_sel)
].copy()
f_consec = consec_df[
    consec_df["Transition"].isin(transitions_sel)
    & consec_df["Agence"].isin(agences_sel)
    & consec_df["Mois"].isin(mois_sel)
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
    f"**Lecture SARR vs CAGR :** le **SARR arithmétique** ({met_glob['SARR_arith_%']:+.2f}%) "
    f"et le **SARR pondéré** ({met_glob['SARR_pond_%']:+.2f}%) intègrent chaque variation annuelle consécutive "
    f"(volatilité des taux = **{met_glob['Volatilite_taux_%']:.2f}%**), là où le **CAGR** ({met_glob['CAGR_%']:+.2f}%) "
    f"ne relie que la première et la dernière année."
)

# --- Tableaux SARR & Variance par Agence / Mois / SKU ---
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
                "CAGR nettement plus bas que SARR : forte irrégularité ou creux intermédiaire."
                if pd.notna(m["Ecart_SARR_CAGR_pts"]) and abs(m["Ecart_SARR_CAGR_pts"]) >= 3.0
                else "Trajectoire annuelle relativement régulière entre SARR et CAGR."
            ),
        })
    return pd.DataFrame(lignes).sort_values("Variance_ecart", ascending=False)

tab_ag, tab_mo, tab_sk = st.tabs(["Par Agence", "Par Mois", "Par SKU"])

with tab_ag:
    df_sarr_ag = tableau_sarr_axe("Agence")
    st.dataframe(
        df_sarr_ag.style.format({
            "Ecart_cumule_HL": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Ecart_type_ecart": "{:,.2f}",
            "SARR_arith_%": "{:+.2f}%",
            "SARR_pond_%": "{:+.2f}%",
            "CAGR_%": "{:+.2f}%",
            "Ecart_SARR_CAGR_pts": "{:+.2f}",
            "Volatilite_taux_%": "{:.2f}%",
        }),
        use_container_width=True,
    )

with tab_mo:
    df_sarr_mo = tableau_sarr_axe("Mois")
    st.dataframe(
        df_sarr_mo.style.format({
            "Ecart_cumule_HL": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Ecart_type_ecart": "{:,.2f}",
            "SARR_arith_%": "{:+.2f}%",
            "SARR_pond_%": "{:+.2f}%",
            "CAGR_%": "{:+.2f}%",
            "Ecart_SARR_CAGR_pts": "{:+.2f}",
            "Volatilite_taux_%": "{:.2f}%",
        }),
        use_container_width=True,
    )

with tab_sk:
    df_sarr_sk = tableau_sarr_axe("SKU")
    st.dataframe(
        df_sarr_sk.style.format({
            "Ecart_cumule_HL": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Ecart_type_ecart": "{:,.2f}",
            "SARR_arith_%": "{:+.2f}%",
            "SARR_pond_%": "{:+.2f}%",
            "CAGR_%": "{:+.2f}%",
            "Ecart_SARR_CAGR_pts": "{:+.2f}",
            "Volatilite_taux_%": "{:.2f}%",
        }),
        use_container_width=True,
    )

# --- Graphique SARR vs CAGR ---
st.subheader("2. Graphique — Taux annuels consécutifs, SARR et CAGR")
taux_glob = serie_glob.pct_change().dropna()
if not taux_glob.empty:
    fig, ax = plt.subplots(figsize=(10, 4.2))
    labels_t = [f"{int(serie_glob.index[i])}→{int(serie_glob.index[i+1])}" for i in range(len(serie_glob) - 1)]
    vals_t = taux_glob.values * 100.0
    cols_t = ["#2f855a" if v >= 0 else "#c53030" for v in vals_t]
    ax.bar(labels_t, vals_t, color=cols_t, alpha=0.88, width=0.45, label="Taux annuel consécutif (%)")
    if pd.notna(met_glob["SARR_arith_%"]):
        ax.axhline(met_glob["SARR_arith_%"], color="#1d4ed8", linestyle="-", linewidth=2, label=f"SARR arithmétique ({met_glob['SARR_arith_%']:+.2f}%)")
    if pd.notna(met_glob["SARR_pond_%"]):
        ax.axhline(met_glob["SARR_pond_%"], color="#0d9488", linestyle="-.", linewidth=1.8, label=f"SARR pondéré ({met_glob['SARR_pond_%']:+.2f}%)")
    if pd.notna(met_glob["CAGR_%"]):
        ax.axhline(met_glob["CAGR_%"], color="#d97706", linestyle="--", linewidth=2, label=f"CAGR ({met_glob['CAGR_%']:+.2f}%)")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Croissance annuelle (%)")
    ax.set_title("Évolution annuelle : Taux consécutifs vs SARR et CAGR")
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

st.download_button(
    label="Télécharger l'analyse SARR (Excel)",
    data=buf.getvalue(),
    file_name="Analyse_SARR_vs_CAGR.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
