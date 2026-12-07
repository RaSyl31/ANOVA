import io
import os
import re
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import streamlit as st

st.set_page_config(
    page_title="Variance Écarts Années Consécutives — Transition / Mois / SKU / Agence",
    layout="wide",
)

st.title("Variance des Écarts entre Années Consécutives")
st.caption(
    "Écart = Réalisé(N) − Réalisé(N−1) (ex. Réal 23 − Réal 22, Réal 24 − Réal 23) | "
    "Analyses et graphiques par Transition d'année, Mois, SKU et Agence."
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


@st.cache_data(show_spinner="Chargement de l'onglet...")
def charger_feuille(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)


@st.cache_data(show_spinner="Calcul des écarts entre années consécutives...")
def preparer_ecarts(df_raw: pd.DataFrame) -> pd.DataFrame:
    cols = list(df_raw.columns)
    col_agence = next((c for c in cols if "agence" in str(c).lower()), None)
    col_sku = next((c for c in cols if any(k in str(c).lower() for k in ["article", "sku", "produit"])), None)
    col_mois = next((c for c in cols if "mois" in str(c).lower()), None)
    col_annee = next((c for c in cols if "ann" in str(c).lower() or "year" in str(c).lower()), None)
    col_date = next((c for c in cols if any(k in str(c).lower() for k in ["jour", "date"])), None)

    annee_cols = {}
    for c in cols:
        if c in (col_agence, col_sku, col_mois, col_annee, col_date):
            continue
        if pd.api.types.is_numeric_dtype(df_raw[c]):
            yr = detecter_annee_colonne(str(c))
            if yr is not None:
                annee_cols[yr] = c

    rows = []
    if len(annee_cols) >= 2:
        annees_triees = sorted(annee_cols.keys())
        base = pd.DataFrame(index=df_raw.index)
        base["Agence"] = df_raw[col_agence].astype(str).str.strip() if col_agence else "Global"
        base["SKU"] = df_raw[col_sku].astype(str).str.strip() if col_sku else "Global"
        base["Mois"] = df_raw[col_mois].astype(str).str.strip() if col_mois else "Global"

        group_cols = ["Agence", "Mois", "SKU"]
        agg_dict = {}
        for yr in annees_triees:
            k = f"Y_{yr}"
            base[k] = pd.to_numeric(df_raw[annee_cols[yr]], errors="coerce").fillna(0.0)
            agg_dict[k] = "sum"

        grouped = base.groupby(group_cols, as_index=False).agg(agg_dict)
        for i in range(1, len(annees_triees)):
            y_prev = annees_triees[i - 1]
            y_curr = annees_triees[i]
            sub = grouped[group_cols].copy()
            sub["Transition"] = f"Réal {str(y_curr)[-2:]} - Réal {str(y_prev)[-2:]}"
            sub["Real_Prec"] = grouped[f"Y_{y_prev}"]
            sub["Real_Act"] = grouped[f"Y_{y_curr}"]
            sub["Ecart"] = sub["Real_Act"] - sub["Real_Prec"]
            rows.append(sub)
    else:
        col_val = next(
            (c for c in cols if any(k in str(c).lower() for k in ["real", "réalis", "vtes", "vente", "hecto", "vol"])),
            None,
        )
        temp = pd.DataFrame()
        temp["Agence"] = df_raw[col_agence].astype(str).str.strip() if col_agence else "Global"
        temp["SKU"] = df_raw[col_sku].astype(str).str.strip() if col_sku else "Global"
        if col_annee:
            temp["Annee"] = pd.to_numeric(df_raw[col_annee], errors="coerce")
            temp["Mois"] = df_raw[col_mois].astype(str).str.strip() if col_mois else "Global"
        elif col_date:
            dt = pd.to_datetime(df_raw[col_date], errors="coerce")
            temp["Annee"] = dt.dt.year
            temp["Mois"] = df_raw[col_mois].astype(str).str.strip() if col_mois else dt.dt.strftime("%m")
        else:
            return pd.DataFrame()

        temp["Realise"] = pd.to_numeric(df_raw[col_val], errors="coerce").fillna(0.0) if col_val else 0.0
        temp = temp.dropna(subset=["Annee"])
        temp["Annee"] = temp["Annee"].astype(int)

        agg_df = temp.groupby(["Agence", "Mois", "SKU", "Annee"], as_index=False)["Realise"].sum().sort_values("Annee")
        agg_df["Annee_Prec"] = agg_df.groupby(["Agence", "Mois", "SKU"])["Annee"].shift(1)
        agg_df["Real_Prec"] = agg_df.groupby(["Agence", "Mois", "SKU"])["Realise"].shift(1)
        valid = agg_df.dropna(subset=["Annee_Prec", "Real_Prec"]).copy()
        valid["Annee_Prec"] = valid["Annee_Prec"].astype(int)
        valid["Annee_Act"] = valid["Annee"].astype(int)
        valid["Transition"] = valid.apply(
            lambda r: f"Réal {str(r['Annee_Act'])[-2:]} - Réal {str(r['Annee_Prec'])[-2:]}",
            axis=1,
        )
        valid["Real_Act"] = valid["Realise"]
        valid["Ecart"] = valid["Real_Act"] - valid["Real_Prec"]
        rows.append(valid[["Agence", "Mois", "SKU", "Transition", "Real_Prec", "Real_Act", "Ecart"]])

    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)


# --- Chargement fichier ---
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
    st.info("Importe un fichier Excel (.xlsx ou .xls) pour lancer l'analyse.")
    st.stop()

sheets = lister_onglets(file_bytes)
sheet_name = st.selectbox("Onglet à analyser", sheets, index=0)
df_raw = charger_feuille(file_bytes, sheet_name)
ecarts_df = preparer_ecarts(df_raw)

if ecarts_df.empty:
    st.error("Impossible de calculer les écarts d'années consécutives : vérifie les colonnes d'années/dates et de réalisation.")
    st.stop()

# --- Filtres ---
st.sidebar.header("Filtres")
transitions_sel = st.sidebar.multiselect(
    "Années consécutives (Transitions)",
    sorted(ecarts_df["Transition"].unique()),
    default=sorted(ecarts_df["Transition"].unique()),
)
mois_sel = st.sidebar.multiselect(
    "Mois",
    sorted(ecarts_df["Mois"].unique()),
    default=sorted(ecarts_df["Mois"].unique()),
)
agences_sel = st.sidebar.multiselect(
    "Agences",
    sorted(ecarts_df["Agence"].unique()),
    default=sorted(ecarts_df["Agence"].unique()),
)
skus_dispo = sorted(ecarts_df["SKU"].unique())
skus_sel = st.sidebar.multiselect(
    "SKU",
    skus_dispo,
    default=skus_dispo[:30] if len(skus_dispo) > 30 else skus_dispo,
)

filtered = ecarts_df[
    ecarts_df["Transition"].isin(transitions_sel)
    & ecarts_df["Mois"].isin(mois_sel)
    & ecarts_df["Agence"].isin(agences_sel)
    & ecarts_df["SKU"].isin(skus_sel)
].copy()

if filtered.empty:
    st.warning("Aucune donnée avec ces filtres.")
    st.stop()

# --- KPI globaux ---
var_glob = filtered["Ecart"].var(ddof=1) if len(filtered) > 1 else 0.0
std_glob = filtered["Ecart"].std(ddof=1) if len(filtered) > 1 else 0.0
moy_glob = filtered["Ecart"].mean()
cum_glob = filtered["Ecart"].sum()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Variance globale (σ²)", f"{var_glob:,.2f}")
k2.metric("Écart-type global (σ)", f"{std_glob:,.2f}")
k3.metric("Écart moyen", f"{moy_glob:+,.2f}")
k4.metric("Écart cumulé", f"{cum_glob:+,.2f}")

# --- Tableaux de variance par Transition / Mois / Agence / SKU ---
def resume_par_axe(df_in: pd.DataFrame, axe: str) -> pd.DataFrame:
    out = (
        df_in.groupby(axe, as_index=False)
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
    out["Interprétation concrète"] = out.apply(
        lambda r: (
            f"{'Hausse' if r['Ecart_cumule'] > 0 else 'Baisse' if r['Ecart_cumule'] < 0 else 'Stable'} ; "
            f"{'variance élevée (> moyenne)' if var_glob > 0 and r['Variance'] > var_glob else 'variance contenue'}."
        ),
        axis=1,
    )
    return out.sort_values("Variance", ascending=False)


st.subheader("1. Variance et Écart-type par Transition d'année / Mois / Agence / SKU")
t_tr, t_mo, t_ag, t_sk = st.tabs(["Par Transition d'année", "Par Mois", "Par Agence", "Par SKU"])

with t_tr:
    df_t_tr = resume_par_axe(filtered, "Transition")
    st.dataframe(df_t_tr.style.format({"n_obs": "{:,.0f}", "Real_Prec": "{:,.2f}", "Real_Act": "{:,.2f}", "Ecart_cumule": "{:+,.2f}", "Ecart_moyen": "{:+,.2f}", "Ecart_type": "{:,.2f}", "Variance": "{:,.2f}"}), use_container_width=True)

with t_mo:
    df_t_mo = resume_par_axe(filtered, "Mois")
    st.dataframe(df_t_mo.style.format({"n_obs": "{:,.0f}", "Real_Prec": "{:,.2f}", "Real_Act": "{:,.2f}", "Ecart_cumule": "{:+,.2f}", "Ecart_moyen": "{:+,.2f}", "Ecart_type": "{:,.2f}", "Variance": "{:,.2f}"}), use_container_width=True)

with t_ag:
    df_t_ag = resume_par_axe(filtered, "Agence")
    st.dataframe(df_t_ag.style.format({"n_obs": "{:,.0f}", "Real_Prec": "{:,.2f}", "Real_Act": "{:,.2f}", "Ecart_cumule": "{:+,.2f}", "Ecart_moyen": "{:+,.2f}", "Ecart_type": "{:,.2f}", "Variance": "{:,.2f}"}), use_container_width=True)

with t_sk:
    df_t_sk = resume_par_axe(filtered, "SKU")
    st.dataframe(df_t_sk.style.format({"n_obs": "{:,.0f}", "Real_Prec": "{:,.2f}", "Real_Act": "{:,.2f}", "Ecart_cumule": "{:+,.2f}", "Ecart_moyen": "{:+,.2f}", "Ecart_type": "{:,.2f}", "Variance": "{:,.2f}"}), use_container_width=True)

# --- Tests statistiques (ANOVA sur moyenne & Levene sur variance) ---
st.subheader("2. Tests ANOVA (moyennes d'écarts) et Levene (variances d'écarts)")
res_tests = []
for ax in ["Transition", "Mois", "Agence", "SKU"]:
    grps = [g["Ecart"].values for _, g in filtered.groupby(ax) if len(g) > 1]
    if len(grps) >= 2:
        f_val, p_val = stats.f_oneway(*grps)
        w_val, pw_val = stats.levene(*grps, center="median")
        res_tests.append({
            "Axe": ax,
            "Groupes": len(grps),
            "ANOVA_F": f_val,
            "p_ANOVA": p_val,
            "Lecture_moyenne": "Moyennes d'écart différentes (p < 0,05)" if p_val < 0.05 else "Moyennes d'écart comparables (p ≥ 0,05)",
            "Levene_W": w_val,
            "p_Levene": pw_val,
            "Lecture_variance": "Variances différentes (p < 0,05)" if pw_val < 0.05 else "Variances comparables (p ≥ 0,05)",
        })

if res_tests:
    tests_df = pd.DataFrame(res_tests)
    st.dataframe(tests_df.style.format({"ANOVA_F": "{:,.2f}", "p_ANOVA": "{:.2e}", "Levene_W": "{:,.2f}", "p_Levene": "{:.2e}"}), use_container_width=True)

# --- Graphiques ---
st.subheader("3. Graphiques de variation et de variance des écarts")
col_g1, col_g2 = st.columns(2)
axe_g1 = col_g1.selectbox("Axe du graphe 1 (Écart moyen ± Écart-type)", ["Transition", "Mois", "Agence", "SKU"], index=1)
axe_g2 = col_g2.selectbox("Axe du graphe 2 (Variance σ²)", ["Agence", "SKU", "Mois", "Transition"], index=0)

def tracer_axe(df_in: pd.DataFrame, axe: str, mode: str):
    d_plot = df_in.copy()
    if axe == "SKU":
        top_s = d_plot.groupby("SKU")["Ecart"].apply(lambda s: s.var(ddof=1) if len(s) > 1 else 0.0).sort_values(ascending=False).head(10).index
        d_plot = d_plot[d_plot["SKU"].isin(top_s)]

    agg_p = d_plot.groupby([axe, "Transition"], as_index=False).agg(
        moy=("Ecart", "mean"),
        std=("Ecart", lambda s: s.std(ddof=1) if len(s) > 1 else 0.0),
        var=("Ecart", lambda s: s.var(ddof=1) if len(s) > 1 else 0.0),
    )
    cats = sorted(agg_p[axe].unique())
    trs = sorted(agg_p["Transition"].unique())

    fig, ax_p = plt.subplots(figsize=(6.5, 4.2))
    x = np.arange(len(cats))
    w = 0.8 / max(len(trs), 1)

    for i, tr in enumerate(trs):
        sub = agg_p[agg_p["Transition"] == tr].set_index(axe).reindex(cats).fillna(0.0)
        pos = x - 0.4 + w * (i + 0.5)
        if mode == "moy_std":
            ax_p.bar(pos, sub["moy"], width=w, yerr=sub["std"], capsize=3, label=tr, alpha=0.85)
        else:
            ax_p.bar(pos, sub["var"], width=w, label=tr, alpha=0.85)

    if mode == "moy_std":
        ax_p.axhline(0, color="black", linestyle="--", linewidth=0.9)
        ax_p.set_title(f"Écart moyen ± Écart-type ({axe})")
        ax_p.set_ylabel("Écart (Réal N − Réal N−1)")
    else:
        ax_p.set_title(f"Variance des écarts σ² ({axe})")
        ax_p.set_ylabel("Variance (σ²)")

    ax_p.set_xticks(x)
    ax_p.set_xticklabels(cats, rotation=25, ha="right")
    ax_p.legend()
    ax_p.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

g_left, g_right = st.columns(2)
with g_left:
    tracer_axe(filtered, axe_g1, "moy_std")
with g_right:
    tracer_axe(filtered, axe_g2, "var")

# --- Export Excel ---
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as writer:
    df_t_tr.to_excel(writer, sheet_name="Par_Transition", index=False)
    df_t_mo.to_excel(writer, sheet_name="Par_Mois", index=False)
    df_t_ag.to_excel(writer, sheet_name="Par_Agence", index=False)
    df_t_sk.to_excel(writer, sheet_name="Par_SKU", index=False)
    if res_tests:
        tests_df.to_excel(writer, sheet_name="Tests_ANOVA_Levene", index=False)

st.download_button(
    label="Télécharger les résultats (Excel)",
    data=buf.getvalue(),
    file_name="Analyse_Variance_Ecarts_Annuels.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
