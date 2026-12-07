import io
import os
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
import streamlit as st

# --- 0. Configuration de la page ---
st.set_page_config(
    page_title="Outil Multi-ANOVA S&OP — Prévision vs Réalisé",
    layout="wide",
)

st.title("Outil Multi-ANOVA S&OP — Analyse Prévision vs Réalisé")
st.caption(
    "Écart = Réalisé (Vtes A hecto) − Prévision (PV sem) | "
    "Écart > 0 : Réalisé supérieur à la Prévision (sous-prévision) | "
    "Écart < 0 : Réalisé inférieur à la Prévision (sur-prévision)."
)

JOURS_FR = {
    0: "01-Lundi",
    1: "02-Mardi",
    2: "03-Mercredi",
    3: "04-Jeudi",
    4: "05-Vendredi",
    5: "06-Samedi",
    6: "07-Dimanche",
}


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


@st.cache_data(show_spinner="Lecture du fichier Excel...")
def lister_onglets(file_bytes: bytes) -> list[str]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    return xls.sheet_names


@st.cache_data(show_spinner="Préparation et nettoyage des données...")
def charger_et_preparer(file_bytes: bytes, sheet_name: str):
    df_raw = pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)
    colonnes_requises = ["Jour", "nom agence", "Article", "Vtes A hecto", "PV sem"]
    manquantes = [c for c in colonnes_requises if c not in df_raw.columns]
    if manquantes:
        return None, manquantes

    df_raw["Date"] = pd.to_datetime(df_raw["Jour"], errors="coerce")
    daily = df_raw[
        df_raw["Date"].notna()
        & df_raw["nom agence"].notna()
        & df_raw["Article"].notna()
    ].copy()

    if daily.empty:
        return pd.DataFrame(), []

    daily["Agence"] = daily["nom agence"].astype(str).str.strip()
    daily["SKU"] = daily["Article"].astype(str).str.strip()
    daily["Mois"] = daily["Date"].dt.to_period("M").astype(str)
    daily["Jour_semaine"] = daily["Date"].dt.dayofweek.map(JOURS_FR)
    daily["Realise"] = pd.to_numeric(daily["Vtes A hecto"], errors="coerce").fillna(0.0)
    daily["Prevision"] = pd.to_numeric(daily["PV sem"], errors="coerce").fillna(0.0)
    daily["Ecart"] = daily["Realise"] - daily["Prevision"]
    daily["Famille"] = daily["SKU"].apply(extraire_famille)
    daily["Format"] = daily["SKU"].apply(extraire_format)
    return daily, []


# --- 1. Chargement du fichier Excel ---
uploaded_file = st.file_uploader(
    "Charge ton fichier Excel (.xlsx ou .xls)",
    type=["xlsx", "xls"],
)

file_bytes = None
if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
elif os.path.exists("Anova_data.xlsx"):
    with open("Anova_data.xlsx", "rb") as f:
        file_bytes = f.read()

if file_bytes is None:
    st.info("Importe un fichier Excel (.xlsx ou .xls) ci-dessus pour lancer l'analyse.")
    st.stop()

try:
    sheets = lister_onglets(file_bytes)
except Exception as exc:
    st.error(f"Impossible de lire le fichier Excel : {exc}")
    st.stop()

default_sheet_idx = sheets.index("Export") if "Export" in sheets else 0
sheet_name = st.selectbox("Onglet à analyser", sheets, index=default_sheet_idx)

daily, manquantes = charger_et_preparer(file_bytes, sheet_name)
if manquantes:
    st.error(f"Colonnes manquantes dans l'onglet '{sheet_name}' : {', '.join(manquantes)}")
    st.stop()

if daily.empty:
    st.warning("Aucune ligne journalière valide n'a été trouvée.")
    st.stop()

# --- 2. Filtres latéraux (Janvier à Novembre) ---
st.sidebar.header("Filtres d'analyse")

annee_ref = int(daily["Date"].dt.year.mode()[0])
mois_jan_nov = [f"{annee_ref}-{m:02d}" for m in range(1, 12)]

agences_dispo = sorted(daily["Agence"].unique())
formats_dispo = sorted(daily["Format"].unique())
familles_dispo = sorted(daily["Famille"].unique())

agences_sel = st.sidebar.multiselect("Agences", agences_dispo, default=agences_dispo)
mois_sel = st.sidebar.multiselect("Mois (Janvier à Novembre)", mois_jan_nov, default=mois_jan_nov)
formats_sel = st.sidebar.multiselect("Formats", formats_dispo, default=formats_dispo)
familles_sel = st.sidebar.multiselect("Familles produits", familles_dispo, default=familles_dispo)

type_ecart = st.sidebar.radio(
    "Focus sur le sens de l'écart",
    [
        "Tous les écarts",
        "Sous-prévision uniquement (Écart > 0)",
        "Sur-prévision uniquement (Écart < 0)",
    ],
)

mois_presents = sorted(set(daily["Mois"].unique()) & set(mois_sel))
if len(mois_presents) < len(mois_sel):
    mois_absents = [m for m in mois_sel if m not in mois_presents]
    st.caption(f"Mois sélectionnés sans données dans l'export : {', '.join(mois_absents)}.")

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

# --- 3. KPI globaux ---
total_realise = filtered["Realise"].sum()
total_prevision = filtered["Prevision"].sum()
ecart_total = filtered["Ecart"].sum()
ecart_pct_global = (ecart_total / total_prevision * 100.0) if total_prevision != 0 else 0.0
ecart_moyen = filtered["Ecart"].mean()
ecart_std = filtered["Ecart"].std(ddof=1) if len(filtered) > 1 else 0.0
ecart_var = filtered["Ecart"].var(ddof=1) if len(filtered) > 1 else 0.0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Réalisé total (HL)", f"{total_realise:,.2f}")
k2.metric("Prévision total (HL)", f"{total_prevision:,.2f}")
k3.metric("Écart total (HL)", f"{ecart_total:+,.2f}", f"{ecart_pct_global:+.2f}% vs prév.")
k4.metric("Écart moyen / obs.", f"{ecart_moyen:+,.4f}")
k5.metric("Écart-type / Variance", f"{ecart_std:,.2f} / {ecart_var:,.2f}")

if ecart_total > 0:
    sens_txt = "Les ventes dépassent la prévision (sous-prévision globale : vigilance stocks et capacités)."
elif ecart_total < 0:
    sens_txt = "Les ventes sont sous la prévision (sur-prévision globale : vigilance surstocks)."
else:
    sens_txt = "Le réalisé est égal à la prévision sur le périmètre sélectionné."

st.caption(
    f"**Lecture rapide :** {sens_txt} L'écart-type de **{ecart_std:,.2f} HL** montre "
    f"l'ampleur habituelle des variations autour de la moyenne d'écart (variance = **{ecart_var:,.2f}**)."
)

# --- 4. ANOVA à 1 facteur ---
grand_mean = filtered["Ecart"].mean()
ss_total = ((filtered["Ecart"] - grand_mean) ** 2).sum()


def interpreter_1w(facteur: str, p_val: float, poids: float) -> str:
    if pd.isna(p_val):
        return "Non testable sur ce périmètre."
    if p_val >= 0.05:
        return "Moyennes d'écart comparables entre groupes (pas de différence prouvée)."
    if poids >= 5.0:
        return f"Moyennes d'écart très différentes ({poids:.1f}% de la variance) : facteur prioritaire."
    if poids >= 1.0:
        return f"Moyennes d'écart différentes ({poids:.1f}% de la variance) : impact modéré."
    return f"Moyennes d'écart différentes, mais poids faible ({poids:.2f}%) face au bruit quotidien."


def anova_un_facteur(df_in: pd.DataFrame, facteur: str) -> dict:
    groupes = [g["Ecart"].values for _, g in df_in.groupby(facteur, observed=False) if len(g) > 1]
    if len(groupes) < 2:
        return {
            "Facteur": facteur,
            "Modalités": df_in[facteur].nunique(),
            "CM_Inter": np.nan,
            "CM_Intra": np.nan,
            "F": np.nan,
            "p_value": np.nan,
            "Eta_carre": 0.0,
            "Variance_expliquée_%": 0.0,
            "Interprétation concrète": "Pas assez de groupes avec plusieurs observations.",
        }
    f_val, p_val = stats.f_oneway(*groupes)
    ss_inter = sum(
        len(g) * ((g["Ecart"].mean() - grand_mean) ** 2)
        for _, g in df_in.groupby(facteur, observed=False)
    )
    ss_intra = max(ss_total - ss_inter, 0.0)
    ddl_inter = df_in[facteur].nunique() - 1
    ddl_intra = max(len(df_in) - df_in[facteur].nunique(), 1)
    cm_inter = ss_inter / ddl_inter if ddl_inter > 0 else np.nan
    cm_intra = ss_intra / ddl_intra if ddl_intra > 0 else np.nan
    eta_sq = (ss_inter / ss_total) if ss_total > 0 else 0.0
    poids = eta_sq * 100.0
    return {
        "Facteur": facteur,
        "Modalités": df_in[facteur].nunique(),
        "CM_Inter": cm_inter,
        "CM_Intra": cm_intra,
        "F": f_val,
        "p_value": p_val,
        "Eta_carre": eta_sq,
        "Variance_expliquée_%": poids,
        "Interprétation concrète": interpreter_1w(facteur, p_val, poids),
    }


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
    st.info("Sélectionne au moins 2 modalités pour lancer l'ANOVA à 1 facteur.")

# --- 5. ANOVA à 2 facteurs (calculée à la demande pour préserver le CPU) ---
st.subheader("2. ANOVA à 2 facteurs — Effets principaux et interaction (Type II)")

options_2w = {
    "Agence × Mois": ("Agence", "Mois", "Ecart ~ C(Agence) + C(Mois) + C(Agence):C(Mois)"),
    "Agence × Format": ("Agence", "Format", "Ecart ~ C(Agence) + C(Format) + C(Agence):C(Format)"),
    "Famille × Mois": ("Famille", "Mois", "Ecart ~ C(Famille) + C(Mois) + C(Famille):C(Mois)"),
    "Agence × Jour_semaine": ("Agence", "Jour_semaine", "Ecart ~ C(Agence) + C(Jour_semaine) + C(Agence):C(Jour_semaine)"),
    "SKU × Mois (lourd)": ("SKU", "Mois", "Ecart ~ C(SKU) + C(Mois) + C(SKU):C(Mois)"),
    "Agence × SKU (lourd)": ("Agence", "SKU", "Ecart ~ C(Agence) + C(SKU) + C(Agence):C(SKU)"),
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


if "tbl_2w" not in st.session_state:
    st.session_state["tbl_2w"] = pd.DataFrame()

lancer_2w = st.button("Calculer l'ANOVA à 2 facteurs sélectionnée")
if lancer_2w:
    if filtered[col_a].nunique() > 1 and filtered[col_b].nunique() > 1:
        with st.spinner("Calcul du modèle ANOVA à 2 facteurs..."):
            modele_2w = smf.ols(formule_2w, data=filtered).fit()
            tbl = anova_lm(modele_2w, typ=2).reset_index().rename(columns={"index": "Source"})
            tbl["Eta_carre"] = np.where(ss_total > 0, tbl["sum_sq"] / ss_total, 0.0)
            tbl["Variance_expliquée_%"] = tbl["Eta_carre"] * 100.0
            tbl["Interprétation concrète"] = tbl.apply(
                lambda r: interpreter_2w(r["Source"], r["PR(>F)"], r["Variance_expliquée_%"]),
                axis=1,
            )
            st.session_state["tbl_2w"] = tbl
    else:
        st.info(f"Il faut au moins 2 modalités sur '{col_a}' et '{col_b}' pour exécuter ce modèle.")

tbl_2w = st.session_state["tbl_2w"]
if not tbl_2w.empty:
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

# --- 6. Détail par dimension ---
st.subheader("3. Détail par dimension (Réalisé, Prévision, Écart, Écart-type, Variance)")
dim_detail = st.selectbox(
    "Choisir la dimension détaillée",
    ["Mois", "Agence", "SKU", "Famille", "Format", "Jour_semaine"],
)


def interpreter_ligne_detail(row: pd.Series) -> str:
    if row.get("n_obs", 0) == 0:
        return "Aucune donnée enregistrée sur cette période dans le fichier."
    if row["Ecart_HL"] > 0:
        sens = "Sous-prévision (réalisé > prévu)"
    elif row["Ecart_HL"] < 0:
        sens = "Sur-prévision (réalisé < prévu)"
    else:
        sens = "Aligné sur la prévision"

    if pd.notna(row["Ecart_type"]) and ecart_std > 0 and row["Ecart_type"] > ecart_std:
        vol = "forte volatilité (écarts irréguliers)"
    else:
        vol = "volatilité modérée ou faible"
    return f"{sens} ; {vol}."


detail_df = (
    filtered.groupby(dim_detail, as_index=False, observed=False)
    .agg(
        n_obs=("Ecart", "count"),
        Realise_HL=("Realise", "sum"),
        Prevision_HL=("Prevision", "sum"),
        Ecart_HL=("Ecart", "sum"),
        Ecart_moyen=("Ecart", "mean"),
        Ecart_type=("Ecart", lambda s: s.std(ddof=1) if len(s) > 1 else 0.0),
        Variance=("Ecart", lambda s: s.var(ddof=1) if len(s) > 1 else 0.0),
    )
)
detail_df["Ecart_%"] = np.where(
    detail_df["Prevision_HL"] != 0,
    detail_df["Ecart_HL"] / detail_df["Prevision_HL"] * 100.0,
    0.0,
)

if dim_detail == "Mois":
    grille_mois = pd.DataFrame({"Mois": mois_sel})
    detail_df = grille_mois.merge(detail_df, on="Mois", how="left")
    for c_num in [
        "n_obs", "Realise_HL", "Prevision_HL", "Ecart_HL",
        "Ecart_moyen", "Ecart_type", "Variance", "Ecart_%",
    ]:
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

# --- 7. Matrice croisée ---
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
        "Ecart_type": lambda s: s.std(ddof=1) if len(s) > 1 else 0.0,
        "Variance": lambda s: s.var(ddof=1) if len(s) > 1 else 0.0,
        "Realise_HL": "sum",
        "Prevision_HL": "sum",
    }[indicateur_matrice]

    col_cible = (
        "Ecart"
        if indicateur_matrice in ("Ecart_HL", "Ecart_moyen", "Ecart_type", "Variance")
        else ("Realise" if indicateur_matrice == "Realise_HL" else "Prevision")
    )

    pivot_df = filtered.pivot_table(
        index=dim_lignes,
        columns=dim_colonnes,
        values=col_cible,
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
else:
    st.info("Choisis deux dimensions différentes pour construire la matrice croisée.")

# --- 8. Interprétation concrète et analyse approfondie ---
st.subheader("5. Interprétation concrète et analyse approfondie")

st.markdown(
    """
    * **Écart (`Réalisé − Prévision`) :** positif (`+`) = réalisé au-dessus de la prévision (sous-prévision) ; négatif (`-`) = réalisé en dessous de la prévision (sur-prévision).
    * **Écart-type (`Écart_type`) et Variance (`Variance`) :** mesurent l'ampleur des variations autour de la moyenne. Une moyenne proche de zéro avec un **écart-type élevé** signifie que les gros écarts positifs et négatifs se compensent : il faut surveiller la volatilité et les stocks de sécurité.
    * **Significativité (`p_value` / `PR(>F)`) vs Poids réel (`Eta_carre`) :** quand **`p < 0,05`**, les moyennes d'écart diffèrent significativement entre les groupes ; **`Eta_carre`** (ou `% de variance expliquée`) indique quelle part de la dispersion globale vient réellement de ce facteur.
    * **Croisements (`ANOVA à 2 facteurs` + `Matrice`) :** si l'interaction est significative (`p < 0,05`), l'écart dépend de la combinaison des deux facteurs (ex. un mois particulier dans une agence particulière).
    """
)

if not anova_1w_df.empty:
    for _, r_ax in anova_1w_df.iterrows():
        st.write(
            f"- **{r_ax['Facteur']}** : {r_ax['Interprétation concrète']} "
            f"*(F = {r_ax['F']:,.2f}, p = {r_ax['p_value']:.2e}, η² = {r_ax['Eta_carre']:.4f})*"
        )

# --- 9. Export Excel ---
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
