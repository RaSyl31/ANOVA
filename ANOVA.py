import io
import os
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
import streamlit as st

# --- Configuration de la page ---
st.set_page_config(
    page_title="Outil Multi-ANOVA S&OP",
    layout="wide",
)

st.title("Outil Multi-ANOVA — Analyse Prévision vs Réalisé")
st.caption(
    "Écart = Réalisé (Vtes A hecto) − Prévision (PV sem) | "
    "Un écart positif indique un réalisé supérieur à la prévision."
)

# --- 1. Chargement du fichier Excel ---
uploaded_file = st.file_uploader(
    "Charge ton fichier Excel (.xlsx ou .xls)",
    type=["xlsx", "xls"],
)

source_file = uploaded_file
if source_file is None and os.path.exists("Anova_data.xlsx"):
    source_file = "Anova_data.xlsx"

if source_file is None:
    st.info("Importe un fichier Excel ci-dessus pour démarrer l'analyse.")
    st.stop()

xls = pd.ExcelFile(source_file)
sheet_name = st.selectbox("Onglet à analyser", xls.sheet_names, index=0)
df_raw = pd.read_excel(source_file, sheet_name=sheet_name)

# Vérification des colonnes attendues
colonnes_requises = ["Jour", "nom agence", "Article", "Vtes A hecto", "PV sem"]
manquantes = [c for c in colonnes_requises if c not in df_raw.columns]
if manquantes:
    st.error(f"Colonnes manquantes dans l'onglet '{sheet_name}' : {', '.join(manquantes)}")
    st.stop()

# --- 2. Nettoyage et enrichissement des données ---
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


def extraire_famille(sku: str) -> str:
    parts = sku.split("-", 1)
    nom = parts[1] if len(parts) > 1 else parts[0]
    for motif in [
        " 200 cl", " 150 cl", " 100 cl", " 65 cl", " 50 cl", " 35 cl", " 33 cl", " 30 cl",
        " 20L", " 150cl", " 100cl", " 65cl", " 50cl", " 35cl", " 33cl", " 30cl",
    ]:
        if motif in nom:
            nom = nom.split(motif)[0]
            break
    return nom.strip()


def extraire_format(sku: str) -> str:
    maj = sku.upper()
    for fmt in ("CAN", "PET", "VER", "FUT"):
        if f" {fmt}" in maj or maj.endswith(fmt):
            return fmt
    return "Autre"


daily["Famille"] = daily["SKU"].apply(extraire_famille)
daily["Format"] = daily["SKU"].apply(extraire_format)

# --- 3. Filtres latéraux ---
st.sidebar.header("Filtres d'analyse")

agences_dispo = sorted(daily["Agence"].unique())
mois_dispo = sorted(daily["Mois"].unique())
formats_dispo = sorted(daily["Format"].unique())

agences_sel = st.sidebar.multiselect("Agences", agences_dispo, default=agences_dispo)
mois_sel = st.sidebar.multiselect("Mois", mois_dispo, default=mois_dispo)
formats_sel = st.sidebar.multiselect("Formats", formats_dispo, default=formats_dispo)

filtered = daily[
    daily["Agence"].isin(agences_sel)
    & daily["Mois"].isin(mois_sel)
    & daily["Format"].isin(formats_sel)
].copy()

if filtered.empty:
    st.warning("Aucune donnée ne correspond aux filtres sélectionnés.")
    st.stop()

# --- 4. Indicateurs clés (KPI) ---
total_realise = filtered["Realise"].sum()
total_prevision = filtered["Prevision"].sum()
ecart_total = filtered["Ecart"].sum()
ecart_pct_global = (ecart_total / total_prevision * 100) if total_prevision != 0 else 0.0
ecart_std = filtered["Ecart"].std(ddof=1)
ecart_var = filtered["Ecart"].var(ddof=1)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Réalisé total (HL)", f"{total_realise:,.2f}")
k2.metric("Prévision totale (HL)", f"{total_prevision:,.2f}")
k3.metric("Écart total (HL)", f"{ecart_total:+,.2f}", f"{ecart_pct_global:+.2f}% vs prév.")
k4.metric("Écart-type / Variance", f"{ecart_std:,.2f} / {ecart_var:,.2f}")

# --- 5. Fonction ANOVA à 1 facteur ---
grand_mean = filtered["Ecart"].mean()
ss_total = ((filtered["Ecart"] - grand_mean) ** 2).sum()


def anova_un_facteur(df_in: pd.DataFrame, facteur: str) -> dict:
    groupes = [g["Ecart"].values for _, g in df_in.groupby(facteur) if len(g) > 1]
    f_val, p_val = stats.f_oneway(*groupes)
    ss_inter = sum(len(g) * ((g["Ecart"].mean() - grand_mean) ** 2) for _, g in df_in.groupby(facteur))
    ss_intra = ss_total - ss_inter
    ddl_inter = df_in[facteur].nunique() - 1
    ddl_intra = len(df_in) - df_in[facteur].nunique()
    cm_inter = ss_inter / ddl_inter if ddl_inter > 0 else np.nan
    cm_intra = ss_intra / ddl_intra if ddl_intra > 0 else np.nan
    eta_sq = (ss_inter / ss_total) if ss_total > 0 else 0.0
    return {
        "Facteur": facteur,
        "Modalités": df_in[facteur].nunique(),
        "SC_Inter": ss_inter,
        "CM_Inter": cm_inter,
        "SC_Intra": ss_intra,
        "CM_Intra": cm_intra,
        "F": f_val,
        "p_value": p_val,
        "Eta_carre": eta_sq,
    }


st.subheader("1. ANOVA à 1 facteur sur l'Écart (Agence, SKU, Mois, Famille, Format)")
facteurs_possibles = [
    f for f in ["Agence", "SKU", "Mois", "Famille", "Format"]
    if filtered[f].nunique() > 1
]

if facteurs_possibles:
    anova_1w_df = pd.DataFrame([anova_un_facteur(filtered, f) for f in facteurs_possibles])
    st.dataframe(
        anova_1w_df.style.format({
            "SC_Inter": "{:,.2f}",
            "CM_Inter": "{:,.2f}",
            "SC_Intra": "{:,.2f}",
            "CM_Intra": "{:,.2f}",
            "F": "{:,.2f}",
            "p_value": "{:.2e}",
            "Eta_carre": "{:.6f}",
        }),
        use_container_width=True,
    )
else:
    anova_1w_df = pd.DataFrame()
    st.info("Sélectionne au moins 2 modalités sur un facteur pour lancer l'ANOVA à 1 facteur.")

# --- 6. ANOVA à 2 facteurs (Type II) ---
st.subheader("2. ANOVA à 2 facteurs avec interaction (Type II)")

options_2w = {
    "Agence × Mois": ("Agence", "Mois", "Ecart ~ C(Agence) + C(Mois) + C(Agence):C(Mois)"),
    "Agence × Format": ("Agence", "Format", "Ecart ~ C(Agence) + C(Format) + C(Agence):C(Format)"),
    "Famille × Mois": ("Famille", "Mois", "Ecart ~ C(Famille) + C(Mois) + C(Famille):C(Mois)"),
    "Agence × SKU": ("Agence", "SKU", "Ecart ~ C(Agence) + C(SKU) + C(Agence):C(SKU)"),
}

choix_2w = st.selectbox("Croisement à tester", list(options_2w.keys()))
col_a, col_b, formule_2w = options_2w[choix_2w]

if filtered[col_a].nunique() > 1 and filtered[col_b].nunique() > 1:
    modele_2w = smf.ols(formule_2w, data=filtered).fit()
    tbl_2w = anova_lm(modele_2w, typ=2).reset_index().rename(columns={"index": "Source"})
    tbl_2w["Eta_carre"] = np.where(ss_total > 0, tbl_2w["sum_sq"] / ss_total, 0.0)
    st.dataframe(
        tbl_2w.style.format({
            "sum_sq": "{:,.2f}",
            "df": "{:,.0f}",
            "F": "{:,.2f}",
            "PR(>F)": "{:.2e}",
            "Eta_carre": "{:.6f}",
        }),
        use_container_width=True,
    )
else:
    tbl_2w = pd.DataFrame()
    st.info(f"Il faut au moins 2 modalités pour '{col_a}' et '{col_b}' afin d'exécuter ce modèle.")

# --- 7. Détail par dimension (Réalisé, Prévision, Écart, Écart-type, Variance) ---
st.subheader("3. Détail Réalisé vs Prévision, Écart-type et Variance")
dim_detail = st.selectbox(
    "Dimension détaillée",
    ["SKU", "Agence", "Mois", "Famille", "Format"],
)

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
)
detail_df["Ecart_%"] = np.where(
    detail_df["Prevision_HL"] != 0,
    detail_df["Ecart_HL"] / detail_df["Prevision_HL"] * 100,
    np.nan,
)
detail_df = detail_df.sort_values(
    "Mois" if dim_detail == "Mois" else "Realise_HL",
    ascending=(dim_detail == "Mois"),
)

st.dataframe(
    detail_df.style.format({
        "n_obs": "{:,.0f}",
        "Realise_HL": "{:,.2f}",
        "Prevision_HL": "{:,.2f}",
        "Ecart_HL": "{:+,.2f}",
        "Ecart_%": "{:+.2f}%",
        "Ecart_moyen": "{:+,.4f}",
        "Ecart_type": "{:,.2f}",
        "Variance": "{:,.2f}",
    }),
    use_container_width=True,
)

# --- 8. Interprétation des résultats ---
st.subheader("4. Interprétation des résultats (aide à la lecture S&OP)")

st.markdown(
    """
    * **Écart (`Ecart_HL` / `Ecart_moyen`) :** un écart **positif** indique que le réalisé dépasse la prévision (sous-prévision) ; un écart **négatif** indique que le réalisé est sous la prévision (sur-prévision).
    * **Écart-type (`Écart_type`) et Variance (`Variance`) :** mesurent l'irrégularité des écarts autour de la moyenne. Plus l'écart-type est élevé, plus les écarts varient fortement d'une observation à l'autre.
    * **Significativité (`p_value` / `PR(>F)`) :** lorsque **`p < 0,05`**, la différence entre les groupes est statistiquement significative (peu probable qu'elle soit due au seul hasard).
    * **Poids pratique (`Eta_carre`) :** indique la part de variabilité totale de l'écart expliquée par le facteur. Avec de grands volumes de données journalières, `p_value` est souvent très faible : **`Eta_carre`** permet d'évaluer si l'effet pèse vraiment dans la pratique.
    """
)

if not anova_1w_df.empty:
    signif_1w = anova_1w_df[anova_1w_df["p_value"] < 0.05].sort_values("Eta_carre", ascending=False)
    if not signif_1w.empty:
        top_facteur = signif_1w.iloc[0]
        st.success(
            f"Facteurs significatifs (p < 0,05) en ANOVA à 1 facteur : "
            f"**{', '.join(signif_1w['Facteur'].tolist())}**. "
            f"Le poids relatif le plus élevé est porté par **{top_facteur['Facteur']}** "
            f"(F = {top_facteur['F']:,.2f}, p = {top_facteur['p_value']:.2e}, η² = {top_facteur['Eta_carre']:.4f})."
        )
    else:
        st.info("Aucun facteur à 1 facteur n'est significatif au seuil de 5 % sur le périmètre filtré.")

if not tbl_2w.empty:
    interaction_row = tbl_2w[tbl_2w["Source"].str.contains(":", na=False)]
    if not interaction_row.empty and pd.notna(interaction_row.iloc[0]["PR(>F)"]):
        p_inter = interaction_row.iloc[0]["PR(>F)"]
        eta_inter = interaction_row.iloc[0]["Eta_carre"]
        if p_inter < 0.05:
            st.warning(
                f"Effet d'interaction significatif sur **{choix_2w}** "
                f"(p = {p_inter:.2e}, η² = {eta_inter:.4f}) : l'écart dépend du croisement "
                f"entre **{col_a}** et **{col_b}**, pas uniquement de chacun pris séparément."
            )
        else:
            st.info(
                f"Pas d'effet d'interaction significatif sur **{choix_2w}** "
                f"(p = {p_inter:.2e}, η² = {eta_inter:.4f})."
            )

# --- 9. Export Excel des résultats ---
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    if not anova_1w_df.empty:
        anova_1w_df.to_excel(writer, sheet_name="ANOVA_1_Facteur", index=False)
    if not tbl_2w.empty:
        tbl_2w.to_excel(writer, sheet_name="ANOVA_2_Facteurs", index=False)
    detail_df.to_excel(writer, sheet_name=f"Detail_{dim_detail}", index=False)

st.download_button(
    label="Télécharger les résultats (Excel)",
    data=buffer.getvalue(),
    file_name="Resultats_Multi_ANOVA_SOP.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
