import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
import streamlit as st

st.set_page_config(page_title="Outil Multi-ANOVA S&OP", layout="wide")
st.title("Outil Multi-ANOVA — Prévision vs Réalisé")

# 1. Chargement du fichier (upload utilisateur ou fichier local optionnel)
uploaded_file = st.file_uploader(
    "Charge ton fichier Excel (.xlsx)",
    type=["xlsx", "xls"],
)

source_file = uploaded_file
if source_file is None:
    # Optionnel : utilise un fichier local s'il est présent dans le dossier
    import os
    if os.path.exists("Anova_data.xlsx"):
        source_file = "Anova_data.xlsx"

if source_file is None:
    st.info("Importe un fichier Excel ci-dessus pour lancer l'analyse.")
    st.stop()

# 2. Choix de l'onglet
xls = pd.ExcelFile(source_file)
sheet_name = st.selectbox("Onglet à analyser", xls.sheet_names, index=0)
df_raw = pd.read_excel(source_file, sheet_name=sheet_name)

# 3. Nettoyage et préparation des colonnes
df_raw["Date"] = pd.to_datetime(df_raw["Jour"], errors="coerce")
daily = df_raw[
    df_raw["Date"].notna()
    & df_raw["nom agence"].notna()
    & df_raw["Article"].notna()
].copy()

daily["Agence"] = daily["nom agence"].astype(str).str.strip()
daily["SKU"] = daily["Article"].astype(str).str.strip()
daily["Mois"] = daily["Date"].dt.to_period("M").astype(str)
daily["Realise"] = pd.to_numeric(daily["Vtes A hecto"], errors="coerce").fillna(0.0)
daily["Prevision"] = pd.to_numeric(daily["PV sem"], errors="coerce").fillna(0.0)
daily["Ecart"] = daily["Realise"] - daily["Prevision"]

def extract_famille(sku: str) -> str:
    parts = sku.split("-", 1)
    name = parts[1] if len(parts) > 1 else parts[0]
    for tok in [
        " 65 cl", " 33 cl", " 50 cl", " 20L", " 100 cl", " 30 cl",
        " 150 cl", " 200 cl", " 35cl", " 35 cl", " 100cl", " 30cl",
        " 150cl", " 50cl", " 33cl", " 65cl"
    ]:
        if tok in name:
            name = name.split(tok)[0]
            break
    return name.strip()

def extract_format(sku: str) -> str:
    u = sku.upper()
    for fmt in ("CAN", "PET", "VER", "FUT"):
        if f" {fmt}" in u or u.endswith(fmt):
            return fmt
    return "Autre"

daily["Famille"] = daily["SKU"].apply(extract_famille)
daily["Format"] = daily["SKU"].apply(extract_format)

# Filtres interactifs dans la barre latérale
st.sidebar.header("Filtres")
agences_sel = st.sidebar.multiselect(
    "Agences", sorted(daily["Agence"].unique()), default=sorted(daily["Agence"].unique())
)
mois_sel = st.sidebar.multiselect(
    "Mois", sorted(daily["Mois"].unique()), default=sorted(daily["Mois"].unique())
)

filtered = daily[
    daily["Agence"].isin(agences_sel) & daily["Mois"].isin(mois_sel)
].copy()

if filtered.empty:
    st.warning("Aucune donnée avec les filtres sélectionnés.")
    st.stop()

# 4. KPI globaux
c1, c2, c3, c4 = st.columns(4)
c1.metric("Réalisé total (HL)", f"{filtered['Realise'].sum():,.2f}")
c2.metric("Prévision totale (HL)", f"{filtered['Prevision'].sum():,.2f}")
c3.metric("Écart total (HL)", f"{filtered['Ecart'].sum():+,.2f}")
c4.metric("Écart-type / Variance", f"{filtered['Ecart'].std(ddof=1):,.2f} / {filtered['Ecart'].var(ddof=1):,.2f}")

# 5. ANOVA à 1 facteur
grand_mean = filtered["Ecart"].mean()
ss_tot = ((filtered["Ecart"] - grand_mean) ** 2).sum()

def one_way_anova(df_in: pd.DataFrame, col: str) -> dict:
    groups = [g["Ecart"].values for _, g in df_in.groupby(col) if len(g) > 1]
    f_val, p_val = stats.f_oneway(*groups)
    ss_bet = sum(len(g) * ((g["Ecart"].mean() - grand_mean) ** 2) for _, g in df_in.groupby(col))
    ss_wit = ss_tot - ss_bet
    df_bet = df_in[col].nunique() - 1
    df_wit = len(df_in) - df_in[col].nunique()
    ms_bet = ss_bet / df_bet
    ms_wit = ss_wit / df_wit
    return {
        "Facteur": col,
        "Modalités": df_in[col].nunique(),
        "SC_Inter": ss_bet,
        "CM_Inter": ms_bet,
        "SC_Intra": ss_wit,
        "CM_Intra": ms_wit,
        "F": f_val,
        "p_value": p_val,
        "Eta_carre": ss_bet / ss_tot if ss_tot else 0.0,
    }

st.subheader("ANOVA à 1 facteur (Écart = Réalisé - Prévision)")
facteurs_dispo = [f for f in ["Agence", "SKU", "Mois", "Famille", "Format"] if filtered[f].nunique() > 1]
anova_1w_df = pd.DataFrame([one_way_anova(filtered, f) for f in facteurs_dispo])
st.dataframe(anova_1w_df, use_container_width=True)

# 6. ANOVA à 2 facteurs (sur sélection pour garder un temps de calcul rapide)
st.subheader("ANOVA à 2 facteurs (Type II)")
modele_2w = st.selectbox(
    "Choisir le croisement",
    ["Agence + Mois", "Agence + Format", "Famille + Mois"],
)
formula_map = {
    "Agence + Mois": "Ecart ~ C(Agence) + C(Mois) + C(Agence):C(Mois)",
    "Agence + Format": "Ecart ~ C(Agence) + C(Format) + C(Agence):C(Format)",
    "Famille + Mois": "Ecart ~ C(Famille) + C(Mois) + C(Famille):C(Mois)",
}
model = smf.ols(formula_map[modele_2w], data=filtered).fit()
tbl_2w = anova_lm(model, typ=2).reset_index().rename(columns={"index": "Source"})
tbl_2w["Eta_carre"] = tbl_2w["sum_sq"] / ss_tot if ss_tot else 0.0
st.dataframe(tbl_2w, use_container_width=True)

# 7. Détail Écart-type et Variance par dimension
st.subheader("Détail Réalisé, Prévision, Écart-type et Variance")
dim_detail = st.selectbox("Dimension détaillée", ["SKU", "Agence", "Mois", "Famille", "Format"])
detail_df = (
    filtered.groupby(dim_detail, as_index=False)
    .agg(
        n_obs=("Ecart", "count"),
        Realise_HL=("Realise", "sum"),
        Prevision_HL=("Prevision", "sum"),
        Ecart_HL=("Ecart", "sum"),
        Ecart_moyen=("Ecart", "mean"),
        Ecart_type=("Ecart", lambda s: s.std(ddof=1)),
        Variance=("Ecart", lambda s: s.var(ddof=1)),
    )
    .sort_values("Realise_HL", ascending=False)
)
st.dataframe(detail_df, use_container_width=True)
