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

st.title("Outil Multi-ANOVA S&OP — Analyse Prévision vs Réalisé")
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

# --- 2. Nettoyage et préparation des données ---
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

annee_ref = int(daily["Date"].dt.year.mode()[0]) if not daily.empty else 2026
mois_jan_nov = [f"{annee_ref}-{m:02d}" for m in range(1, 12)]

daily["Agence"] = daily["nom agence"].astype(str).str.strip()
daily["SKU"] = daily["Article"].astype(str).str.strip()
daily["Mois"] = daily["Date"].dt.to_period("M").astype(str)
daily["Jour_semaine"] = daily["Date"].dt.dayofweek.map(JOURS_FR)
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
mois_dispo = mois_jan_nov
formats_dispo = sorted(daily["Format"].unique())
familles_dispo = sorted(daily["Famille"].unique())

agences_sel = st.sidebar.multiselect("Agences", agences_dispo, default=agences_dispo)
mois_sel = st.sidebar.multiselect("Mois (Janvier à Novembre)", mois_dispo, default=mois_dispo)
formats_sel = st.sidebar.multiselect("Formats", formats_dispo, default=formats_dispo)
familles_sel = st.sidebar.multiselect("Familles produits", familles_dispo, default=familles_dispo)

type_ecart = st.sidebar.radio(
    "Focus sur le sens de l'écart",
    ["Tous les écarts", "Sous-prévision uniquement (Écart > 0)", "Sur-prévision uniquement (Écart < 0)"],
)

mois_presents = sorted(set(daily["Mois"].unique()) & set(mois_sel))
if len(mois_presents) < len(mois_sel):
    absents = [m for m in mois_sel if m not in mois_presents]
    st.caption(f"Note : les mois suivants n'ont pas de lignes dans le fichier chargé : {', '.join(absents)}.")

filtered = daily[
    daily["Agence"].isin(agences_sel)
    & daily["Mois"].isin(mois_presents)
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

# --- 4. KPI globaux + interprétation concrète ---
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

sens_global = (
    "Les ventes ont dépassé la prévision (sous-prévision globale : risque de tension / manque à gagner)."
    if ecart_total > 0
    else "Les ventes sont restées sous la prévision (sur-prévision globale : risque de surstock)."
    if ecart_total < 0
    else "Le réalisé est exactement égal à la prévision sur ce périmètre."
)
st.caption(
    f"**Lecture rapide :** {sens_global} L'écart-type de **{ecart_std:,.2f} HL** mesure la dispersion "
    f"habituelle autour de la moyenne d'écart (variance = **{ecart_var:,.2f}**)."
)

# --- 5. ANOVA à 1 facteur ---
grand_mean = filtered["Ecart"].mean()
ss_total = ((filtered["Ecart"] - grand_mean) ** 2).sum()


def interpreter_1w(row: pd.Series) -> str:
    if pd.isna(row["p_value"]):
        return "Non testable sur ce filtre."
    if row["p_value"] >= 0.05:
        return "Moyennes d'écart comparables entre groupes (pas de différence prouvée)."
    poids = row["Variance_expliquée_%"]
    if poids >= 5:
        return f"Écart moyen très différent selon {row['Facteur']} et poids fort ({poids:.1f}% de la variance) : prioritaire."
    if poids >= 1:
        return f"Écart moyen différent selon {row['Facteur']} avec poids modéré ({poids:.1f}% de la variance)."
    return f"Écart moyen différent selon {row['Facteur']}, mais poids faible ({poids:.2f}%) face au bruit quotidien."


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
    res = {
        "Facteur": facteur,
        "Modalités": df_in[facteur].nunique(),
        "CM_Inter": cm_inter,
        "CM_Intra": cm_intra,
        "F": f_val,
        "p_value": p_val,
        "Eta_carre": eta_sq,
        "Variance_expliquée_%": eta_sq * 100,
    }
    res["Interprétation concrète"] = interpreter_1w(res)
    return res


st.subheader("1. ANOVA à 1 facteur — La moyenne des écarts est-elle la même selon le facteur ?")
axes_1w = ["Agence", "SKU", "Mois", "Famille", "Format", "Jour_semaine"]
facteurs_dispo = [ax for ax in axes_1w if filtered[ax].nunique() > 1]

if facteurs_dispo:
    anova_1w_df = pd.DataFrame([anova_un_facteur(filtered, ax) for ax in facteurs_dispo])
    st.dataframe(
        anova_1w_df.style.format({
            "CM_Inter": "{:,.2f}",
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

# --- 6. ANOVA à 2 facteurs (Type II) ---
st.subheader("2. ANOVA à 2 facteurs — Effets principaux et interaction (Type II)")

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


def interpreter_2w(source_name: str, p_val: float, pct_var: float) -> str:
    if pd.isna(p_val):
        return "Non calculable sur ce périmètre."
    est_inter = ":" in source_name
    if p_val >= 0.05:
        return "Pas d'effet significatif détecté (p ≥ 0,05)."
    if est_inter:
        return f"Croisement significatif ({pct_var:.2f}% variance) : l'écart dépend de la combinaison des deux facteurs."
    return f"Effet propre significatif ({pct_var:.2f}% variance) à l'autre facteur constant."


if filtered[col_a].nunique() > 1 and filtered[col_b].nunique() > 1:
    modele_2w = smf.ols(formule_2w, data=filtered).fit()
    tbl_2w = anova_lm(modele_2w, typ=2).reset_index().rename(columns={"index": "Source"})
    tbl_2w["Eta_carre"] = np.where(ss_total > 0, tbl_2w["sum_sq"] / ss_total, 0.0)
    tbl_2w["Variance_expliquée_%"] = tbl_2w["Eta_carre"] * 100
    tbl_2w["Interprétation concrète"] = tbl_2w.apply(
        lambda r: interpreter_2w(r["Source"], r["PR(>F)"], r["Variance_expliquée_%"]),
        axis=1,
    )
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

# --- 7. Analyse détaillée par dimension + interprétation ligne par ligne ---
st.subheader("3. Détail par dimension (Réalisé, Prévision, Écart, Écart-type, Variance)")
dim_detail = st.selectbox(
    "Choisir la dimension détaillée",
    ["Mois", "Agence", "SKU", "Famille", "Format", "Jour_semaine"],
)

std_ecart_global = filtered["Ecart"].std(ddof=1)


def interpreter_ligne_detail(row: pd.Series) -> str:
    if row.get("n_obs", 0) == 0:
        return "Aucune donnée sur ce mois dans le fichier."
    sens = (
        "Sous-prévision (réalisé > prévu)"
        if row["Ecart_HL"] > 0
        else "Sur-prévision (réalisé < prévu)"
        if row["Ecart_HL"] < 0
        else "Aligné sur la prévision"
    )
    vol = (
        "forte volatilité"
        if pd.notna(row["Ecart_type"]) and row["Ecart_type"] > std_ecart_global
        else "volatilité modérée/faible"
    )
    return f"{sens} ; {vol}."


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

if dim_detail == "Mois":
    grille_mois = pd.DataFrame({"Mois": mois_sel})
    detail_df = grille_mois.merge(detail_df, on="Mois", how="left")
    for c_num in ["n_obs", "Realise_HL", "Prevision_HL", "Ecart_HL", "Ecart_moyen", "Ecart_type", "Variance", "Ecart_%"]:
        detail_df[c_num] = detail_df[c_num].fillna(0.0)
    detail_df = detail_df.sort_values("Mois", ascending=True)
else:
    detail_df = detail_df.sort_values("Realise_HL", ascending=False)

detail_df["Interprétation concrète"] = detail_df.apply(interpreter_ligne_detail, axis=1)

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
    if dim_colonnes == "Mois":
        cols_ordonnees = [m for m in mois_sel if m in pivot_df.columns]
        pivot_df = pivot_df[cols_ordonnees]
    if dim_lignes == "Mois":
        idx_ordonnes = [m for m in mois_sel if m in pivot_df.index]
        pivot_df = pivot_df.reindex(idx_ordonnes)

    st.dataframe(pivot_df.style.format("{:,.2f}"), use_container_width=True)
    st.caption(
        f"**Comment lire cette matrice ({indicateur_matrice}) :** chaque case croise **{dim_lignes}** (en ligne) "
        f"et **{dim_colonnes}** (en colonne)."
    )
else:
    st.info("Choisis deux dimensions différentes pour construire la matrice croisée.")

# --- 9. Synthèse d'interprétation globale ---
st.subheader("5. Guide de lecture et synthèse des résultats")

st.markdown(
    """
    * **Écart (`Réalisé − Prévision`) :** positif (`+`) = réalisé supérieur à la prévision ; négatif (`-`) = réalisé inférieur à la prévision.
    * **Écart-type (`Écart_type`) et Variance (`Variance`) :** mesurent la dispersion des écarts autour de la moyenne.
    * **Moyennes d'écarts égales ou différentes (`p_value`) :** si **`p < 0,05`**, les moyennes d'écart diffèrent significativement entre les groupes ; si **`p ≥ 0,05`**, pas de différence significative prouvée.
    * **Poids réel (`Eta_carre` / `Variance_expliquée_%`) :** indique la part de dispersion totale expliquée par le facteur.
    """
)

if not anova_1w_df.empty:
    for _, r_ax in anova_1w_df.iterrows():
        st.write(
            f"- **{r_ax['Facteur']}** : {r_ax['Interprétation concrète']} "
            f"*(F = {r_ax['F']:,.2f}, p = {r_ax['p_value']:.2e}, η² = {r_ax['Eta_carre']:.4f})*"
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
