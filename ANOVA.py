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
    page_title="Outil Multi-ANOVA S&OP — Tous angles",
    layout="wide",
)

st.title("Outil Multi-ANOVA S&OP — Analyse des Écarts sous tous les angles")
st.caption(
    "Écart = Réalisé (Vtes A hecto) − Prévision (PV sem) | "
    "Écart > 0 : Réalisé supérieur à la Prévision (sous-prévision) | "
    "Écart < 0 : Réalisé inférieur à la Prévision (sur-prévision)."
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

colonnes_requises = ["Jour", "nom agence", "Article", "Vtes A hecto", "PV sem"]
manquantes = [c for c in colonnes_requises if c not in df_raw.columns]
if manquantes:
    st.error(f"Colonnes manquantes dans l'onglet '{sheet_name}' : {', '.join(manquantes)}")
    st.stop()

# --- 2. Nettoyage et création des angles d'analyse ---
df_raw["Date"] = pd.to_datetime(df_raw["Jour"], errors="coerce")
daily = df_raw[
    df_raw["Date"].notna()
    & df_raw["nom agence"].notna()
    & df_raw["Article"].notna()
].copy()

JOURS_FR = {
    0: "01-Lundi",
    1: "02-Mardi",
    2: "03-Mercredi",
    3: "04-Jeudi",
    4: "05-Vendredi",
    5: "06-Samedi",
    6: "07-Dimanche",
}

daily["Agence"] = daily["nom agence"].astype(str).str.strip()
daily["SKU"] = daily["Article"].astype(str).str.strip()
daily["Mois"] = daily["Date"].dt.to_period("M").astype(str)
daily["Jour_semaine"] = daily["Date"].dt.dayofweek.map(JOURS_FR)
daily["Realise"] = pd.to_numeric(daily["Vtes A hecto"], errors="coerce").fillna(0.0)
daily["Prevision"] = pd.to_numeric(daily["PV sem"], errors="coerce").fillna(0.0)
daily["Ecart"] = daily["Realise"] - daily["Prevision"]
daily["Ecart_abs"] = daily["Ecart"].abs()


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
familles_dispo = sorted(daily["Famille"].unique())

agences_sel = st.sidebar.multiselect("Agences", agences_dispo, default=agences_dispo)
mois_sel = st.sidebar.multiselect("Mois", mois_dispo, default=mois_dispo)
formats_sel = st.sidebar.multiselect("Formats", formats_dispo, default=formats_dispo)
familles_sel = st.sidebar.multiselect("Familles produits", familles_dispo, default=familles_dispo)

type_ecart = st.sidebar.radio(
    "Focus sur le sens de l'écart",
    ["Tous les écarts", "Sous-prévision uniquement (Écart > 0)", "Sur-prévision uniquement (Écart < 0)"],
)

filtered = daily[
    daily["Agence"].isin(agences_sel)
    & daily["Mois"].isin(mois_sel)
    & daily["Format"].isin(formats_sel)
    & daily["Famille"].isin(familles_sel)
].copy()

if type_ecart == "Sous-prévision uniquement (Écart > 0)":
    filtered = filtered[filtered["Ecart"] > 0].copy()
elif type_ecart == "Sur-prévision uniquement (Écart < 0)":
    filtered = filtered[filtered["Ecart"] < 0].copy()

if filtered.empty:
    st.warning("Aucune donnée ne correspond aux filtres sélectionnés.")
    st.stop()

# --- 4. KPI globaux ---
total_realise = filtered["Realise"].sum()
total_prevision = filtered["Prevision"].sum()
ecart_total = filtered["Ecart"].sum()
ecart_pct_global = (ecart_total / total_prevision * 100) if total_prevision != 0 else 0.0
ecart_moyen = filtered["Ecart"].mean()
ecart_std = filtered["Ecart"].std(ddof=1)
ecart_var = filtered["Ecart"].var(ddof=1)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Réalisé total (HL)", f"{total_realise:,.2f}")
k2.metric("Prévision totale (HL)", f"{total_prevision:,.2f}")
k3.metric("Écart total (HL)", f"{ecart_total:+,.2f}", f"{ecart_pct_global:+.2f}% vs prév.")
k4.metric("Écart moyen / obs.", f"{ecart_moyen:+,.4f}")
k5.metric("Écart-type / Variance", f"{ecart_std:,.2f} / {ecart_var:,.2f}")

# --- 5. ANOVA à 1 facteur sur tous les axes ---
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
        "Variance_expliquée_%": eta_sq * 100,
    }


st.subheader("1. ANOVA à 1 facteur — Comparaison des moyennes d'écart par axe")
axes_1w = ["Agence", "SKU", "Mois", "Famille", "Format", "Jour_semaine"]
facteurs_dispo = [ax for ax in axes_1w if filtered[ax].nunique() > 1]

if facteurs_dispo:
    anova_1w_df = pd.DataFrame([anova_un_facteur(filtered, ax) for ax in facteurs_dispo])
    st.dataframe(
        anova_1w_df.style.format({
            "SC_Inter": "{:,.2f}",
            "CM_Inter": "{:,.2f}",
            "SC_Intra": "{:,.2f}",
            "CM_Intra": "{:,.2f}",
            "F": "{:,.2f}",
            "p_value": "{:.2e}",
            "Eta_carre": "{:.6f}",
            "Variance_expliquée_%": "{:.2f}%",
        }),
        use_container_width=True,
    )
else:
    anova_1w_df = pd.DataFrame()
    st.info("Pas assez de modalités pour calculer l'ANOVA à 1 facteur.")

# --- 6. ANOVA à 2 facteurs (Type II) sur tous les croisements clés ---
st.subheader("2. ANOVA à 2 facteurs — Effets principaux et interactions (Type II)")

options_2w = {
    "Agence × Mois": ("Agence", "Mois", "Ecart ~ C(Agence) + C(Mois) + C(Agence):C(Mois)"),
    "Agence × Format": ("Agence", "Format", "Ecart ~ C(Agence) + C(Format) + C(Agence):C(Format)"),
    "Famille × Mois": ("Famille", "Mois", "Ecart ~ C(Famille) + C(Mois) + C(Famille):C(Mois)"),
    "SKU × Mois": ("SKU", "Mois", "Ecart ~ C(SKU) + C(Mois) + C(SKU):C(Mois)"),
    "Agence × SKU": ("Agence", "SKU", "Ecart ~ C(Agence) + C(SKU) + C(Agence):C(SKU)"),
    "Agence × Jour_semaine": ("Agence", "Jour_semaine", "Ecart ~ C(Agence) + C(Jour_semaine) + C(Agence):C(Jour_semaine)"),
}

choix_2w = st.selectbox("Choisir le croisement à analyser", list(options_2w.keys()))
col_a, col_b, formule_2w = options_2w[choix_2w]

if filtered[col_a].nunique() > 1 and filtered[col_b].nunique() > 1:
    modele_2w = smf.ols(formule_2w, data=filtered).fit()
    tbl_2w = anova_lm(modele_2w, typ=2).reset_index().rename(columns={"index": "Source"})
    tbl_2w["Eta_carre"] = np.where(ss_total > 0, tbl_2w["sum_sq"] / ss_total, 0.0)
    tbl_2w["Variance_expliquée_%"] = tbl_2w["Eta_carre"] * 100
    st.dataframe(
        tbl_2w.style.format({
            "sum_sq": "{:,.2f}",
            "df": "{:,.0f}",
            "F": "{:,.2f}",
            "PR(>F)": "{:.2e}",
            "Eta_carre": "{:.6f}",
            "Variance_expliquée_%": "{:.2f}%",
        }),
        use_container_width=True,
    )
else:
    tbl_2w = pd.DataFrame()
    st.info(f"Il faut au moins 2 modalités sur '{col_a}' et '{col_b}' pour exécuter ce modèle.")

# --- 7. Analyse détaillée par dimension + classements ---
st.subheader("3. Détail par dimension (Réalisé, Prévision, Écart, Écart-type, Variance)")
dim_detail = st.selectbox(
    "Choisir l'angle détaillé",
    ["Agence", "SKU", "Mois", "Famille", "Format", "Jour_semaine"],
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

# Classements rapides : Top sous-prévision, Top sur-prévision, Top volatilité
c_pos, c_neg, c_vol = st.columns(3)

with c_pos:
    st.markdown("**Top 5 sous-prévision (Écart HL le plus positif)**")
    top_pos = detail_df.sort_values("Ecart_HL", ascending=False).head(5)[[dim_detail, "Ecart_HL", "Ecart_%"]]
    st.dataframe(top_pos.style.format({"Ecart_HL": "{:+,.2f}", "Ecart_%": "{:+.2f}%"}), use_container_width=True)

with c_neg:
    st.markdown("**Top 5 sur-prévision (Écart HL le plus négatif)**")
    top_neg = detail_df.sort_values("Ecart_HL", ascending=True).head(5)[[dim_detail, "Ecart_HL", "Ecart_%"]]
    st.dataframe(top_neg.style.format({"Ecart_HL": "{:+,.2f}", "Ecart_%": "{:+.2f}%"}), use_container_width=True)

with c_vol:
    st.markdown("**Top 5 plus forte volatilité (Écart-type)**")
    top_vol = detail_df.sort_values("Ecart_type", ascending=False).head(5)[[dim_detail, "Ecart_type", "Variance"]]
    st.dataframe(top_vol.style.format({"Ecart_type": "{:,.2f}", "Variance": "{:,.2f}"}), use_container_width=True)

# --- 8. Matrice croisée (2 dimensions) ---
st.subheader("4. Matrice croisée à 2 dimensions")
m_col1, m_col2, m_col3 = st.columns(3)
dims_matrice = ["Agence", "Mois", "Format", "Famille", "Jour_semaine"]
dim_lignes = m_col1.selectbox("Lignes de la matrice", dims_matrice, index=0)
dim_colonnes = m_col2.selectbox("Colonnes de la matrice", dims_matrice, index=1)
indicateur_matrice = m_col3.selectbox(
    "Indicateur affiché",
    ["Ecart_HL", "Ecart_moyen", "Ecart_type", "Variance", "Realise_HL", "Prevision_HL"],
)

if dim_lignes != dim_colonnes:
    agg_func = {
        "Ecart_HL": "sum",
        "Ecart_moyen": "mean",
        "Ecart_type": lambda s: s.std(ddof=1),
        "Variance": lambda s: s.var(ddof=1),
        "Realise_HL": "sum",
        "Prevision_HL": "sum",
    }[indicateur_matrice]

    pivot_df = filtered.pivot_table(
        index=dim_lignes,
        columns=dim_colonnes,
        values="Ecart" if indicateur_matrice in ("Ecart_HL", "Ecart_moyen", "Ecart_type", "Variance") else (
            "Realise" if indicateur_matrice == "Realise_HL" else "Prevision"
        ),
        aggfunc=agg_func,
        fill_value=0.0,
    )
    st.dataframe(pivot_df.style.format("{:,.2f}"), use_container_width=True)
else:
    st.info("Choisis deux dimensions différentes pour construire la matrice croisée.")

# --- 9. Interprétation automatique des résultats ---
st.subheader("5. Interprétation des résultats (lecture S&OP)")

st.markdown(
    """
    * **Moyenne des écarts comparable (`p ≥ 0,05`) :** rien ne prouve que le biais moyen (`Réalisé − Prévision`) diffère d'un groupe à l'autre sur ce facteur ; il faut regarder la moyenne globale, la dispersion (**écart-type / variance**) ou d'autres axes.
    * **Moyenne des écarts différente (`p < 0,05`) :** le biais moyen varie significativement selon le facteur (par exemple certaines agences ou certains mois sont davantage en sous-prévision `+` ou en sur-prévision `-`).
    * **Poids réel (`Eta_carre` / `Variance_expliquée_%`) :** indique la part de variabilité totale de l'écart expliquée par le facteur. Un `p` très petit avec un faible `Eta_carre` signifie que l'effet est réel mais reste faible face aux fluctuations quotidiennes.
    * **Interaction (`A:B`) :** indique si l'écart dépend du croisement entre deux axes (ex. un mois ou un format qui réagit différemment selon l'agence).
    """
)

if not anova_1w_df.empty:
    for _, r_ax in anova_1w_df.iterrows():
        est_signif = pd.notna(r_ax["p_value"]) and r_ax["p_value"] < 0.05
        statut = "Différence significative des moyennes d'écart (p < 0,05)" if est_signif else "Pas de différence significative des moyennes d'écart (p ≥ 0,05)"
        st.write(
            f"- **{r_ax['Facteur']}** : {statut} "
            f"(F = {r_ax['F']:,.2f}, p = {r_ax['p_value']:.2e}, "
            f"η² = {r_ax['Eta_carre']:.4f}, soit {r_ax['Variance_expliquée_%']:.2f}% de la variance totale)."
        )

if not tbl_2w.empty:
    inter_rows = tbl_2w[tbl_2w["Source"].str.contains(":", na=False)]
    if not inter_rows.empty and pd.notna(inter_rows.iloc[0]["PR(>F)"]):
        p_int = inter_rows.iloc[0]["PR(>F)"]
        eta_int = inter_rows.iloc[0]["Eta_carre"]
        if p_int < 0.05:
            st.warning(
                f"Interaction significative sur **{choix_2w}** "
                f"(p = {p_int:.2e}, η² = {eta_int:.4f}) : l'écart dépend du croisement "
                f"entre **{col_a}** et **{col_b}**."
            )
        else:
            st.info(
                f"Pas d'interaction significative détectée sur **{choix_2w}** "
                f"(p = {p_int:.2e}, η² = {eta_int:.4f})."
            )

# --- 10. Export Excel ---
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
