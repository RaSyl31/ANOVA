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
    "Écart annuel = Réalisé(N) − Réalisé(N−1) | "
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


@st.cache_data(show_spinner="Calcul des écarts, de la variance et du SARR...")
def preparer_donnees(df_raw: pd.DataFrame):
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
    return agg, consec


def calculer_sarr(serie_annuelle: pd.Series) -> dict:
    """Calcule le SARR arithmétique, le SARR pondéré et la volatilité des taux annuels."""
    s = serie_annuelle.dropna().sort_index()
    if len(s) < 2:
        return {
            "SARR_arith_%": np.nan,
            "SARR_pond_%": np.nan,
            "Volatilite_taux_%": np.nan,
        }
    taux = s.pct_change().dropna()
    sarr_arith = taux.mean() * 100.0
    base_sum = s.iloc[:-1].sum()
    ecart_sum = (s.iloc[1:].values - s.iloc[:-1].values).sum()
    sarr_pond = (ecart_sum / base_sum * 100.0) if base_sum != 0 else np.nan
    vol_taux = taux.std(ddof=1) * 100.0 if len(taux) > 1 else 0.0
    return {
        "SARR_arith_%": sarr_arith,
        "SARR_pond_%": sarr_pond,
        "Volatilite_taux_%": vol_taux,
    }


# --- 1. Chargement du fichier Excel ---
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

agg_df, consec_df = preparer_donnees(df_raw)
if consec_df.empty:
    st.error("Impossible de calculer les écarts d'années consécutives sur cet onglet.")
    st.stop()

# --- 2. Filtres ---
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

# --- 3. KPI globaux SARR & Variance des écarts ---
serie_glob = f_agg.groupby("Annee")["Ventes"].sum().sort_index()
met_glob = calculer_sarr(serie_glob)
var_ecart_glob = f_consec["Ecart"].var(ddof=1) if len(f_consec) > 1 else 0.0
std_ecart_glob = f_consec["Ecart"].std(ddof=1) if len(f_consec) > 1 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric(
    "SARR arithmétique",
    f"{met_glob['SARR_arith_%']:+.2f}%" if pd.notna(met_glob["SARR_arith_%"]) else "N/A",
)
k2.metric(
    "SARR pondéré (volumes)",
    f"{met_glob['SARR_pond_%']:+.2f}%" if pd.notna(met_glob["SARR_pond_%"]) else "N/A",
)
k3.metric("Variance des écarts (σ²)", f"{var_ecart_glob:,.2f}")
k4.metric("Écart-type des écarts (σ)", f"{std_ecart_glob:,.2f}")

st.caption(
    f"**Lecture rapide :** le **SARR arithmétique** ({met_glob['SARR_arith_%']:+.2f}%) donne la moyenne simple "
    f"des taux annuels consécutifs, et le **SARR pondéré** ({met_glob['SARR_pond_%']:+.2f}%) pondère par les volumes. "
    f"La variance des écarts annuels vaut **{var_ecart_glob:,.2f}** (écart-type = **{std_ecart_glob:,.2f}**)."
)

# --- 4. SARR, Écart-type et Variance par Agence / Mois / SKU ---
st.subheader("1. SARR et Variance des écarts — Par Agence / Par Mois / Par SKU")


def tableau_axe(axe: str) -> pd.DataFrame:
    lignes = []
    for val, grp_a in f_agg.groupby(axe):
        s_yr = grp_a.groupby("Annee")["Ventes"].sum()
        m = calculer_sarr(s_yr)
        grp_c = f_consec[f_consec[axe] == val]
        ecart_sum = grp_c["Ecart"].sum()
        ecart_moy = grp_c["Ecart"].mean() if len(grp_c) > 0 else 0.0
        var_ec = grp_c["Ecart"].var(ddof=1) if len(grp_c) > 1 else 0.0
        std_ec = grp_c["Ecart"].std(ddof=1) if len(grp_c) > 1 else 0.0

        sens = (
            "Hausse nette"
            if ecart_sum > 0
            else "Baisse nette"
            if ecart_sum < 0
            else "Stable"
        )
        disp = (
            "variance élevée (> moyenne)"
            if var_ecart_glob > 0 and var_ec > var_ecart_glob
            else "variance contenue"
        )

        lignes.append({
            axe: val,
            "Ecart_cumule": ecart_sum,
            "Ecart_moyen": ecart_moy,
            "Ecart_type": std_ec,
            "Variance": var_ec,
            "SARR_arith_%": m["SARR_arith_%"],
            "SARR_pond_%": m["SARR_pond_%"],
            "Volatilite_taux_%": m["Volatilite_taux_%"],
            "Interprétation concrète": f"{sens} ; {disp}.",
        })
    return pd.DataFrame(lignes).sort_values("Variance", ascending=False)


tab_ag, tab_mo, tab_sk = st.tabs(["Par Agence", "Par Mois", "Par SKU"])

with tab_ag:
    df_ag = tableau_axe("Agence")
    st.dataframe(
        df_ag.style.format({
            "Ecart_cumule": "{:+,.2f}",
            "Ecart_moyen": "{:+,.2f}",
            "Ecart_type": "{:,.2f}",
            "Variance": "{:,.2f}",
            "SARR_arith_%": "{:+.2f}%",
            "SARR_pond_%": "{:+.2f}%",
            "Volatilite_taux_%": "{:.2f}%",
        }),
        use_container_width=True,
    )

with tab_mo:
    df_mo = tableau_axe("Mois")
    st.dataframe(
        df_mo.style.format({
            "Ecart_cumule": "{:+,.2f}",
            "Ecart_moyen": "{:+,.2f}",
            "Ecart_type": "{:,.2f}",
            "Variance": "{:,.2f}",
            "SARR_arith_%": "{:+.2f}%",
            "SARR_pond_%": "{:+.2f}%",
            "Volatilite_taux_%": "{:.2f}%",
        }),
        use_container_width=True,
    )

with tab_sk:
    df_sk = tableau_axe("SKU")
    st.dataframe(
        df_sk.style.format({
            "Ecart_cumule": "{:+,.2f}",
            "Ecart_moyen": "{:+,.2f}",
            "Ecart_type": "{:,.2f}",
            "Variance": "{:,.2f}",
            "SARR_arith_%": "{:+.2f}%",
            "SARR_pond_%": "{:+.2f}%",
            "Volatilite_taux_%": "{:.2f}%",
        }),
        use_container_width=True,
    )

# --- 5. Tests statistiques (ANOVA sur écarts moyens & Levene sur variances) ---
st.subheader("2. Tests ANOVA (moyennes d'écarts) et Levene (variances d'écarts)")
res_tests = []
for ax in ["Transition", "Agence", "Mois", "SKU"]:
    grps = [g["Ecart"].values for _, g in f_consec.groupby(ax) if len(g) > 1]
    if len(grps) >= 2:
        f_val, p_val = stats.f_oneway(*grps)
        w_val, pw_val = stats.levene(*grps, center="median")
        res_tests.append({
            "Axe": ax,
            "Groupes": len(grps),
            "ANOVA_F": f_val,
            "p_ANOVA": p_val,
            "Lecture_moyenne": (
                "Écarts moyens différents (p < 0,05)"
                if p_val < 0.05
                else "Écarts moyens comparables (p ≥ 0,05)"
            ),
            "Levene_W": w_val,
            "p_Levene": pw_val,
            "Lecture_variance": (
                "Variances différentes (p < 0,05)"
                if pw_val < 0.05
                else "Variances comparables (p ≥ 0,05)"
            ),
        })

if res_tests:
    tests_df = pd.DataFrame(res_tests)
    st.dataframe(
        tests_df.style.format({
            "ANOVA_F": "{:,.2f}",
            "p_ANOVA": "{:.2e}",
            "Levene_W": "{:,.2f}",
            "p_Levene": "{:.2e}",
        }),
        use_container_width=True,
    )

# --- 6. Graphiques : Taux annuels + SARR & Variance des écarts ---
st.subheader("3. Graphiques — Taux annuels / SARR et Variance des écarts")
col_g1, col_g2 = st.columns(2)

with col_g1:
    taux_glob = serie_glob.pct_change().dropna()
    if not taux_glob.empty:
        fig1, ax1 = plt.subplots(figsize=(6.5, 4.2))
        labels_t = [
            f"{int(serie_glob.index[i])}→{int(serie_glob.index[i+1])}"
            for i in range(len(serie_glob) - 1)
        ]
        vals_t = taux_glob.values * 100.0
        cols_t = ["#2f855a" if v >= 0 else "#c53030" for v in vals_t]
        ax1.bar(labels_t, vals_t, color=cols_t, alpha=0.88, width=0.45, label="Taux annuel consécutif (%)")
        if pd.notna(met_glob["SARR_arith_%"]):
            ax1.axhline(
                met_glob["SARR_arith_%"],
                color="#1d4ed8",
                linestyle="-",
                linewidth=2,
                label=f"SARR arithmétique ({met_glob['SARR_arith_%']:+.2f}%)",
            )
        if pd.notna(met_glob["SARR_pond_%"]):
            ax1.axhline(
                met_glob["SARR_pond_%"],
                color="#0d9488",
                linestyle="-.",
                linewidth=1.8,
                label=f"SARR pondéré ({met_glob['SARR_pond_%']:+.2f}%)",
            )
        ax1.axhline(0, color="black", linewidth=0.8)
        ax1.set_ylabel("Croissance annuelle (%)")
        ax1.set_title("Taux annuels consécutifs vs SARR")
        ax1.legend(fontsize=8)
        ax1.grid(axis="y", linestyle=":", alpha=0.5)
        plt.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)

with col_g2:
    axe_var = st.selectbox("Variance des écarts par axe", ["Agence", "Mois", "SKU", "Transition"])
    d_var = f_consec.copy()
    if axe_var == "SKU":
        top_s = (
            d_var.groupby("SKU")["Ecart"]
            .apply(lambda s: s.var(ddof=1) if len(s) > 1 else 0.0)
            .sort_values(ascending=False)
            .head(10)
            .index
        )
        d_var = d_var[d_var["SKU"].isin(top_s)]

    agg_v = (
        d_var.groupby([axe_var, "Transition"], as_index=False)["Ecart"]
        .agg(var=lambda s: s.var(ddof=1) if len(s) > 1 else 0.0)
    )
    cats = sorted(agg_v[axe_var].unique())
    trs = sorted(agg_v["Transition"].unique())

    if cats and trs:
        fig2, ax2 = plt.subplots(figsize=(6.5, 4.2))
        x = np.arange(len(cats))
        w = 0.8 / max(len(trs), 1)
        for i, tr in enumerate(trs):
            sub = agg_v[agg_v["Transition"] == tr].set_index(axe_var).reindex(cats).fillna(0.0)
            pos = x - 0.4 + w * (i + 0.5)
            ax2.bar(pos, sub["var"], width=w, label=tr, alpha=0.85)
        ax2.set_title(f"Variance des écarts σ² ({axe_var})")
        ax2.set_xticks(x)
        ax2.set_xticklabels(cats, rotation=25, ha="right")
        ax2.set_ylabel("Variance (σ²)")
        ax2.legend(fontsize=8)
        ax2.grid(axis="y", linestyle=":", alpha=0.5)
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

# --- 7. Export Excel ---
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as writer:
    df_ag.to_excel(writer, sheet_name="SARR_Var_Agence", index=False)
    df_mo.to_excel(writer, sheet_name="SARR_Var_Mois", index=False)
    df_sk.to_excel(writer, sheet_name="SARR_Var_SKU", index=False)
    if res_tests:
        tests_df.to_excel(writer, sheet_name="Tests_ANOVA_Levene", index=False)

st.download_button(
    label="Télécharger les résultats (Excel)",
    data=buf.getvalue(),
    file_name="Analyse_SARR_Variance_Ecarts.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
