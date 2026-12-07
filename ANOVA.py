import io
import os
import re
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
import streamlit as st

st.set_page_config(
    page_title="Outil ANOVA — Écarts Réalisé Années Consécutives",
    layout="wide",
)

st.title("Outil ANOVA — Écarts de Réalisation entre Années Consécutives")
st.caption(
    "Écart annuel = Réalisé(N) − Réalisé(N−1) (ex. Réal 23 − Réal 22, Réal 24 − Réal 23) | "
    "Écart > 0 : hausse vs année précédente | Écart < 0 : baisse vs année précédente."
)


def extraire_famille(sku: str) -> str:
    parts = str(sku).split("-", 1)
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
    maj = str(sku).upper()
    for fmt in ("CAN", "PET", "VER", "FUT"):
        if f" {fmt}" in maj or maj.endswith(fmt):
            return fmt
    return "Autre"


def detecter_annee_colonne(col_name: str):
    """Détecte une année (ex. 2022, 2023, 2024 ou 22, 23, 24) dans un nom de colonne."""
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


def construire_table_ecarts_annuels(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Transforme les données en table d'écarts d'années consécutives :
    colonnes produites : Agence, SKU, Famille, Format, Transition, Annee_Prec, Annee_Act, Real_Prec, Real_Act, Ecart
    """
    cols = list(df_raw.columns)

    # Détection colonnes dimensionnelles
    col_agence = next((c for c in cols if "agence" in str(c).lower()), None)
    col_sku = next((c for c in cols if any(k in str(c).lower() for k in ["article", "sku", "produit"])), None)
    col_mois = next((c for c in cols if "mois" in str(c).lower()), None)

    # Cas 1 : plusieurs colonnes numériques représentant des années (ex. Réal 22, Réal 23, Réal 24 ou 2022, 2023, 2024)
    annee_cols = {}
    for c in cols:
        if c in (col_agence, col_sku, col_mois):
            continue
        if pd.api.types.is_numeric_dtype(df_raw[c]):
            yr = detecter_annee_colonne(str(c))
            if yr is not None:
                annee_cols[yr] = c

    rows_list = []

    if len(annee_cols) >= 2:
        annees_triees = sorted(annee_cols.keys())
        base = pd.DataFrame(index=df_raw.index)
        base["Agence"] = df_raw[col_agence].astype(str).str.strip() if col_agence else "Global"
        base["SKU"] = df_raw[col_sku].astype(str).str.strip() if col_sku else "Global"
        if col_mois:
            base["Mois"] = df_raw[col_mois].astype(str).str.strip()

        group_cols = ["Agence", "SKU"] + (["Mois"] if "Mois" in base.columns else [])

        # Agrégation par dimension et année au cas où il y a plusieurs lignes par SKU/Agence
        agg_dict = {}
        for yr in annees_triees:
            col_name = f"Y_{yr}"
            base[col_name] = pd.to_numeric(df_raw[annee_cols[yr]], errors="coerce").fillna(0.0)
            agg_dict[col_name] = "sum"

        grouped = base.groupby(group_cols, as_index=False).agg(agg_dict)

        for i in range(1, len(annees_triees)):
            y_prev = annees_triees[i - 1]
            y_curr = annees_triees[i]
            c_prev = f"Y_{y_prev}"
            c_curr = f"Y_{y_curr}"

            sub = grouped[group_cols].copy()
            sub["Annee_Prec"] = y_prev
            sub["Annee_Act"] = y_curr
            sub["Transition"] = f"Réal {str(y_curr)[-2:]} - Réal {str(y_prev)[-2:]}"
            sub["Real_Prec"] = grouped[c_prev]
            sub["Real_Act"] = grouped[c_curr]
            sub["Ecart"] = sub["Real_Act"] - sub["Real_Prec"]
            rows_list.append(sub)

    else:
        # Cas 2 : format long avec une colonne Année ou Date + une colonne Réalisé/Volume
        col_annee = next((c for c in cols if "ann" in str(c).lower() or "year" in str(c).lower()), None)
        col_date = next((c for c in cols if any(k in str(c).lower() for k in ["jour", "date"])), None)
        col_val = next(
            (c for c in cols if any(k in str(c).lower() for k in ["real", "réalis", "vtes", "vente", "hecto", "vol"])),
            None,
        )

        temp = pd.DataFrame()
        temp["Agence"] = df_raw[col_agence].astype(str).str.strip() if col_agence else "Global"
        temp["SKU"] = df_raw[col_sku].astype(str).str.strip() if col_sku else "Global"
        if col_annee:
            temp["Annee"] = pd.to_numeric(df_raw[col_annee], errors="coerce")
        elif col_date:
            dt = pd.to_datetime(df_raw[col_date], errors="coerce")
            temp["Annee"] = dt.dt.year
            if not col_mois:
                temp["Mois"] = dt.dt.to_period("M").astype(str)
        if col_mois and "Mois" not in temp.columns:
            temp["Mois"] = df_raw[col_mois].astype(str).str.strip()

        temp["Realise"] = pd.to_numeric(df_raw[col_val], errors="coerce").fillna(0.0) if col_val else 0.0
        temp = temp.dropna(subset=["Annee"])
        temp["Annee"] = temp["Annee"].astype(int)

        group_cols = ["Agence", "SKU"] + (["Mois"] if "Mois" in temp.columns else []) + ["Annee"]
        agg_df = temp.groupby(group_cols, as_index=False)["Realise"].sum().sort_values("Annee")

        id_cols = ["Agence", "SKU"] + (["Mois"] if "Mois" in temp.columns else [])
        agg_df["Annee_Prec"] = agg_df.groupby(id_cols)["Annee"].shift(1)
        agg_df["Real_Prec"] = agg_df.groupby(id_cols)["Realise"].shift(1)
        valid = agg_df.dropna(subset=["Annee_Prec", "Real_Prec"]).copy()
        valid["Annee_Prec"] = valid["Annee_Prec"].astype(int)
        valid["Annee_Act"] = valid["Annee"].astype(int)
        valid["Transition"] = valid.apply(
            lambda r: f"Réal {str(r['Annee_Act'])[-2:]} - Réal {str(r['Annee_Prec'])[-2:]}",
            axis=1,
        )
        valid["Real_Act"] = valid["Realise"]
        valid["Ecart"] = valid["Real_Act"] - valid["Real_Prec"]
        keep_cols = id_cols + ["Annee_Prec", "Annee_Act", "Transition", "Real_Prec", "Real_Act", "Ecart"]
        rows_list.append(valid[keep_cols])

    if not rows_list:
        return pd.DataFrame()

    out = pd.concat(rows_list, ignore_index=True)
    out["Famille"] = out["SKU"].apply(extraire_famille)
    out["Format"] = out["SKU"].apply(extraire_format)
    return out


# --- 1. Chargement ---
uploaded_file = st.file_uploader("Charge ton fichier Excel (.xlsx ou .xls)", type=["xlsx", "xls"])

file_bytes = None
if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
else:
    for candidate in ("Anova_data_3.xlsx", "Anova_data.xlsx"):
        if os.path.exists(candidate):
            with open(candidate, "rb") as f:
                file_bytes = f.read()
            break

if file_bytes is None:
    st.info("Importe un fichier Excel (.xlsx ou .xls) pour analyser les écarts entre années consécutives.")
    st.stop()

sheets = lister_onglets(file_bytes)
sheet_name = st.selectbox("Onglet à analyser", sheets, index=0)
df_raw = charger_feuille(file_bytes, sheet_name)

ecarts_df = construire_table_ecarts_annuels(df_raw)
if ecarts_df.empty:
    st.error(
        "Impossible de construire les écarts entre années consécutives : vérifie que le fichier "
        "contient au moins deux années (ex. colonnes Réal 22, Réal 23, Réal 24 ou colonne Année/Date)."
    )
    st.stop()

# --- 2. Filtres ---
st.sidebar.header("Filtres d'analyse")

transitions_dispo = sorted(ecarts_df["Transition"].unique())
agences_dispo = sorted(ecarts_df["Agence"].unique())
formats_dispo = sorted(ecarts_df["Format"].unique())

transitions_sel = st.sidebar.multiselect("Transitions d'années", transitions_dispo, default=transitions_dispo)
agences_sel = st.sidebar.multiselect("Agences", agences_dispo, default=agences_dispo)
formats_sel = st.sidebar.multiselect("Formats", formats_dispo, default=formats_dispo)

sens_filtre = st.sidebar.radio(
    "Sens de l'écart annuel",
    ["Tous", "Hausse (Écart > 0)", "Baisse (Écart < 0)"],
)

filtered = ecarts_df[
    ecarts_df["Transition"].isin(transitions_sel)
    & ecarts_df["Agence"].isin(agences_sel)
    & ecarts_df["Format"].isin(formats_sel)
].copy()

if sens_filtre == "Hausse (Écart > 0)":
    filtered = filtered[filtered["Ecart"] > 0].copy()
elif sens_filtre == "Baisse (Écart < 0)":
    filtered = filtered[filtered["Ecart"] < 0].copy()

if filtered.empty:
    st.warning("Aucune donnée ne correspond aux filtres sélectionnés.")
    st.stop()

# --- 3. KPI globaux ---
ecart_somme = filtered["Ecart"].sum()
ecart_moy = filtered["Ecart"].mean()
ecart_std = filtered["Ecart"].std(ddof=1) if len(filtered) > 1 else 0.0
ecart_var = filtered["Ecart"].var(ddof=1) if len(filtered) > 1 else 0.0
real_prec_somme = filtered["Real_Prec"].sum()
ecart_pct_global = (ecart_somme / real_prec_somme * 100.0) if real_prec_somme != 0 else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Écart cumulé (N − N−1)", f"{ecart_somme:+,.2f}", f"{ecart_pct_global:+.2f}% vs N−1")
c2.metric("Écart moyen", f"{ecart_moy:+,.4f}")
c3.metric("Écart-type (σ)", f"{ecart_std:,.2f}")
c4.metric("Variance (σ²)", f"{ecart_var:,.2f}")

st.caption(
    f"**Lecture rapide :** sur le périmètre filtré, l'écart cumulé entre années consécutives est de "
    f"**{ecart_somme:+,.2f}** ({'progression globale' if ecart_somme > 0 else 'recul global' if ecart_somme < 0 else 'stable'}). "
    f"L'écart-type vaut **{ecart_std:,.2f}** et la variance **{ecart_var:,.2f}**."
)

# --- 4. ANOVA à 1 facteur ---
st.subheader("1. ANOVA à 1 facteur — La variation moyenne d'une année sur l'autre est-elle la même ?")

grand_mean = filtered["Ecart"].mean()
ss_total = ((filtered["Ecart"] - grand_mean) ** 2).sum()


def interpreter_1w(facteur: str, p_val: float, poids: float) -> str:
    if pd.isna(p_val):
        return "Non testable sur ce filtre."
    if p_val >= 0.05:
        return f"Écarts annuels moyens comparables selon {facteur} (pas de différence significative)."
    if poids >= 5.0:
        return f"Écarts annuels très différents selon {facteur} ({poids:.1f}% de variance) : levier prioritaire."
    if poids >= 1.0:
        return f"Écarts annuels différents selon {facteur} ({poids:.1f}% de variance) : impact modéré."
    return f"Écarts annuels différents selon {facteur}, mais faible part ({poids:.2f}%) de la variance totale."


def anova_1w(df_in: pd.DataFrame, facteur: str) -> dict:
    groupes = [g["Ecart"].values for _, g in df_in.groupby(facteur, observed=False) if len(g) > 1]
    if len(groupes) < 2:
        return {
            "Facteur": facteur,
            "Modalités": df_in[facteur].nunique(),
            "F": np.nan,
            "p_value": np.nan,
            "Eta_carre": 0.0,
            "Variance_expliquée_%": 0.0,
            "Interprétation concrète": "Pas assez de groupes comparables.",
        }
    f_val, p_val = stats.f_oneway(*groupes)
    ss_inter = sum(len(g) * ((g["Ecart"].mean() - grand_mean) ** 2) for _, g in df_in.groupby(facteur, observed=False))
    eta_sq = (ss_inter / ss_total) if ss_total > 0 else 0.0
    poids = eta_sq * 100.0
    return {
        "Facteur": facteur,
        "Modalités": df_in[facteur].nunique(),
        "F": f_val,
        "p_value": p_val,
        "Eta_carre": eta_sq,
        "Variance_expliquée_%": poids,
        "Interprétation concrète": interpreter_1w(facteur, p_val, poids),
    }


axes_1w = [ax for ax in ["Transition", "Agence", "SKU", "Famille", "Format"] if filtered[ax].nunique() > 1]
if axes_1w:
    anova_1w_df = pd.DataFrame([anova_1w(filtered, ax) for ax in axes_1w])
    st.dataframe(
        anova_1w_df.style.format({
            "F": "{:,.2f}",
            "p_value": "{:.2e}",
            "Eta_carre": "{:.6f}",
            "Variance_expliquée_%": "{:.2f}%",
        }),
        use_container_width=True,
    )
else:
    anova_1w_df = pd.DataFrame()

# --- 5. ANOVA à 2 facteurs (à la demande) ---
st.subheader("2. ANOVA à 2 facteurs — Effets principaux et interaction (Type II)")
croisements = {
    "Transition × Agence": "Ecart ~ C(Transition) + C(Agence) + C(Transition):C(Agence)",
    "Transition × Format": "Ecart ~ C(Transition) + C(Format) + C(Transition):C(Format)",
    "Transition × Famille": "Ecart ~ C(Transition) + C(Famille) + C(Transition):C(Famille)",
}
choix_2w = st.selectbox("Choisir le croisement", list(croisements.keys()))
if "tbl_2w_annuel" not in st.session_state:
    st.session_state["tbl_2w_annuel"] = pd.DataFrame()

if st.button("Calculer l'ANOVA à 2 facteurs"):
    with st.spinner("Calcul en cours..."):
        mod = smf.ols(croisements[choix_2w], data=filtered).fit()
        t2 = anova_lm(mod, typ=2).reset_index().rename(columns={"index": "Source"})
        t2["Eta_carre"] = np.where(ss_total > 0, t2["sum_sq"] / ss_total, 0.0)
        t2["Variance_expliquée_%"] = t2["Eta_carre"] * 100.0
        t2["Interprétation concrète"] = t2.apply(
            lambda r: (
                "Non testable" if pd.isna(r["PR(>F)"])
                else "Pas d'effet significatif (p ≥ 0,05)." if r["PR(>F)"] >= 0.05
                else f"Croisement significatif ({r['Variance_expliquée_%']:.2f}% variance) : l'écart annuel dépend de la combinaison."
                if ":" in r["Source"]
                else f"Effet propre significatif ({r['Variance_expliquée_%']:.2f}% variance)."
            ),
            axis=1,
        )
        st.session_state["tbl_2w_annuel"] = t2

tbl_2w = st.session_state["tbl_2w_annuel"]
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

# --- 6. Détail par dimension (Écart cumulé, Écart moyen, Écart-type, Variance) ---
st.subheader("3. Détail des écarts annuels, Écart-type et Variance")
dim_detail = st.selectbox("Dimension détaillée", ["Transition", "Agence", "SKU", "Famille", "Format"])


def interpreter_ligne(r: pd.Series) -> str:
    sens = (
        "Hausse vs année précédente (Écart > 0)"
        if r["Ecart_cumule"] > 0
        else "Baisse vs année précédente (Écart < 0)"
        if r["Ecart_cumule"] < 0
        else "Stable vs année précédente"
    )
    vol = (
        "forte dispersion d'une ligne à l'autre"
        if pd.notna(r["Ecart_type"]) and ecart_std > 0 and r["Ecart_type"] > ecart_std
        else "dispersion modérée ou faible"
    )
    return f"{sens} ; {vol}."


detail_df = (
    filtered.groupby(dim_detail, as_index=False, observed=False)
    .agg(
        n_obs=("Ecart", "count"),
        Real_Prec=("Real_Prec", "sum"),
        Real_Act=("Real_Act", "sum"),
        Ecart_cumule=("Ecart", "sum"),
        Ecart_moyen=("Ecart", "mean"),
        Ecart_type=("Ecart", lambda s: s.std(ddof=1) if len(s) > 1 else 0.0),
        Variance=("Ecart", lambda s: s.var(ddof=1) if len(s) > 1 else 0.0),
    )
)
detail_df["Ecart_%"] = np.where(
    detail_df["Real_Prec"] != 0,
    detail_df["Ecart_cumule"] / detail_df["Real_Prec"] * 100.0,
    0.0,
)
detail_df["Interprétation concrète"] = detail_df.apply(interpreter_ligne, axis=1)
detail_df = detail_df.sort_values("Transition" if dim_detail == "Transition" else "Real_Act", ascending=(dim_detail == "Transition"))

st.dataframe(
    detail_df.style.format({
        "n_obs": "{:,.0f}",
        "Real_Prec": "{:,.2f}",
        "Real_Act": "{:,.2f}",
        "Ecart_cumule": "{:+,.2f}",
        "Ecart_%": "{:+.2f}%",
        "Ecart_moyen": "{:+,.4f}",
        "Ecart_type": "{:,.2f}",
        "Variance": "{:,.2f}",
    }),
    use_container_width=True,
)

# --- 7. Interprétation guidée ---
st.subheader("4. Comment lire ces résultats en S&OP / Budget")
st.markdown(
    """
    * **Écart (`Réalisé N − Réalisé N−1`) :** positif (`+`) = hausse de réalisation par rapport à l'année précédente ; négatif (`-`) = baisse par rapport à l'année précédente.
    * **Écart-type (`Écart_type`) et Variance (`Variance`) :** montrent si les variations d'une année sur l'autre sont homogènes ou très éclatées. Une moyenne d'écart proche de zéro avec un écart-type élevé cache des hausses et des baisses marquées qui se compensent.
    * **`p_value` vs `Eta_carre` :** `p < 0,05` indique que les écarts moyens diffèrent significativement entre les groupes ; `Eta_carre` (ou `% variance expliquée`) indique le poids réel du facteur dans la dispersion totale.
    """
)

# --- 8. Export Excel ---
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as writer:
    if not anova_1w_df.empty:
        anova_1w_df.to_excel(writer, sheet_name="ANOVA_1_Facteur", index=False)
    if not tbl_2w.empty:
        tbl_2w.to_excel(writer, sheet_name="ANOVA_2_Facteurs", index=False)
    detail_df.to_excel(writer, sheet_name=f"Detail_{dim_detail}", index=False)

st.download_button(
    label="Télécharger les résultats (Excel)",
    data=buf.getvalue(),
    file_name="Resultats_ANOVA_Ecarts_Annuels.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
