import io
import os
import re
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Analyse SARR & Variance des Écarts",
    layout="wide",
)

st.title("Analyse SARR & Variance des Écarts")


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


@st.cache_data(show_spinner="Lecture des onglets...")
def lister_onglets(file_bytes: bytes) -> list[str]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    return xls.sheet_names


@st.cache_data(show_spinner="Chargement des données...")
def charger_feuille(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name)


@st.cache_data(show_spinner="Calcul des écarts et taux...")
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
    """Compare chaque année retenue à la précédente dans la série filtrée (ex: 2024 → 2026)."""
    if agg_df.empty:
        return pd.DataFrame()
    d = agg_df.sort_values(["Agence", "Mois", "SKU", "Annee"]).copy()
    d["Annee_Prec"] = d.groupby(["Agence", "Mois", "SKU"])["Annee"].shift(1)
    d["Ventes_Prec"] = d.groupby(["Agence", "Mois", "SKU"])["Ventes"].shift(1)
    consec = d.dropna(subset=["Annee_Prec", "Ventes_Prec"]).copy()
    if consec.empty:
        return pd.DataFrame()
    consec["Annee_Prec"] = consec["Annee_Prec"].astype(int)
    consec["Transition"] = consec["Annee_Prec"].astype(str) + " → " + consec["Annee"].astype(str)
    consec["Ecart"] = consec["Ventes"] - consec["Ventes_Prec"]
    consec["Taux_annuel"] = np.where(
        consec["Ventes_Prec"] > 0,
        (consec["Ventes"] - consec["Ventes_Prec"]) / consec["Ventes_Prec"],
        np.nan,
    )
    return consec


def calculer_sarr_cagr(serie_annuelle: pd.Series) -> dict:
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


def ajouter_etiquettes_barres(ax, bars, fmt="{:+.1f}%", fontsize=8.5):
    for bar in bars:
        h = bar.get_height()
        if np.isnan(h):
            continue
        x_pos = bar.get_x() + bar.get_width() / 2.0
        if h >= 0:
            ax.annotate(
                fmt.format(h),
                xy=(x_pos, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=fontsize,
                fontweight="bold",
            )
        else:
            ax.annotate(
                fmt.format(h),
                xy=(x_pos, h),
                xytext=(0, -12),
                textcoords="offset points",
                ha="center",
                va="top",
                fontsize=fontsize,
                fontweight="bold",
            )


def ajouter_etiquette_ligne(ax, y_val, label_prefix, color, x_rel=0.98):
    if pd.isna(y_val):
        return
    ax.axhline(y_val, color=color, linestyle="--", linewidth=1.5, alpha=0.9)
    xlim = ax.get_xlim()
    x_pos = xlim[0] + (xlim[1] - xlim[0]) * x_rel
    ax.text(
        x_pos,
        y_val,
        f" {label_prefix}: {y_val:+.2f}% ",
        color="white",
        fontsize=8,
        fontweight="bold",
        ha="right",
        va="center",
        bbox=dict(boxstyle="round,pad=0.2", facecolor=color, edgecolor="none", alpha=0.9),
    )


uploaded_file = st.file_uploader("Fichier Excel (.xlsx ou .xls)", type=["xlsx", "xls"])

file_bytes = None
if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
else:
    for candidate in ("Anova_data.xlsx", "Anova_data_3.xlsx"):
        if os.path.exists(candidate):
            with open(candidate, "rb") as f:
                file_bytes = f.read()
            break

if file_bytes is None:
    st.info("Charger un fichier Excel (.xlsx ou .xls).")
    st.stop()

sheets = lister_onglets(file_bytes)
default_idx = sheets.index("Export") if "Export" in sheets else 0
sheet_name = st.selectbox("Onglet", sheets, index=default_idx)
df_raw = charger_feuille(file_bytes, sheet_name)

agg_raw = extraire_agregat_annuel(df_raw)
if agg_raw.empty:
    st.error("Aucune donnée annuelle détectée.")
    st.stop()

st.sidebar.header("Filtres")
exclure_2025 = st.sidebar.checkbox("Exclure 2025 (2024 → 2026)", value=True)
agg_base = agg_raw[agg_raw["Annee"] != 2025].copy() if exclure_2025 else agg_raw.copy()
consec_base = construire_transitions_directes(agg_base)

if consec_base.empty:
    st.error("Aucune transition détectée.")
    st.stop()

transitions_dispo = sorted(consec_base["Transition"].unique())
transitions_sel = st.sidebar.multiselect(
    "Transitions",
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
afficher_etiquettes = st.sidebar.checkbox("Étiquettes sur les graphiques", value=True)

annees_actives = set()
for tr in transitions_sel:
    parts = [p.strip() for p in tr.split("→")]
    if len(parts) == 2:
        annees_actives.update([int(parts[0]), int(parts[1])])

f_agg = agg_base[
    agg_base["Annee"].isin(annees_actives)
    & agg_base["Agence"].isin(agences_sel)
    & agg_base["Mois"].isin(mois_sel)
].copy()

f_consec = consec_base[
    consec_base["Transition"].isin(transitions_sel)
    & consec_base["Agence"].isin(agences_sel)
    & consec_base["Mois"].isin(mois_sel)
].copy()

if f_consec.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

serie_glob = f_agg.groupby("Annee")["Ventes"].sum().sort_index()
met_glob = calculer_sarr_cagr(serie_glob)
var_ecart_glob = f_consec["Ecart"].var(ddof=1) if len(f_consec) > 1 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("SARR arithmétique", f"{met_glob['SARR_arith_%']:+.2f}%" if pd.notna(met_glob["SARR_arith_%"]) else "N/A")
k2.metric("SARR pondéré", f"{met_glob['SARR_pond_%']:+.2f}%" if pd.notna(met_glob["SARR_pond_%"]) else "N/A")
k3.metric("CAGR", f"{met_glob['CAGR_%']:+.2f}%" if pd.notna(met_glob["CAGR_%"]) else "N/A")
k4.metric("Variance des écarts (σ²)", f"{var_ecart_glob:,.2f}")


def tableau_sarr_axe(axe: str) -> pd.DataFrame:
    lignes = []
    for val, grp_a in f_agg.groupby(axe):
        s_yr = grp_a.groupby("Annee")["Ventes"].sum()
        m = calculer_sarr_cagr(s_yr)
        grp_c = f_consec[f_consec[axe] == val]
        lignes.append({
            axe: val,
            "Ecart_cumule": grp_c["Ecart"].sum(),
            "Variance_ecart": grp_c["Ecart"].var(ddof=1) if len(grp_c) > 1 else 0.0,
            "Ecart_type": grp_c["Ecart"].std(ddof=1) if len(grp_c) > 1 else 0.0,
            "SARR_arith_%": m["SARR_arith_%"],
            "SARR_pond_%": m["SARR_pond_%"],
            "CAGR_%": m["CAGR_%"],
            "Ecart_SARR_CAGR_pts": m["Ecart_SARR_CAGR_pts"],
            "Volatilite_taux_%": m["Volatilite_taux_%"],
        })
    return pd.DataFrame(lignes).sort_values("Variance_ecart", ascending=False)


tab_tr, tab_ag, tab_mo, tab_sk = st.tabs(["Transitions", "Agence", "Mois", "SKU"])

fmt_sarr = {
    "Ecart_cumule": "{:+,.2f}",
    "Variance_ecart": "{:,.2f}",
    "Ecart_type": "{:,.2f}",
    "SARR_arith_%": "{:+.2f}%",
    "SARR_pond_%": "{:+.2f}%",
    "CAGR_%": "{:+.2f}%",
    "Ecart_SARR_CAGR_pts": "{:+.2f}",
    "Volatilite_taux_%": "{:.2f}%",
}

with tab_tr:
    df_tr = (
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
        df_tr.style.format({
            "Nb_lignes": "{:,.0f}",
            "Ecart_cumule": "{:+,.2f}",
            "Ecart_moyen": "{:+,.2f}",
            "Variance_ecart": "{:,.2f}",
            "Taux_moyen_pct": "{:+.2f}%",
            "Volatilite_taux_pct": "{:.2f}%",
        }),
        use_container_width=True,
    )

with tab_ag:
    df_ag = tableau_sarr_axe("Agence")
    st.dataframe(df_ag.style.format(fmt_sarr), use_container_width=True)

with tab_mo:
    df_mo = tableau_sarr_axe("Mois")
    st.dataframe(df_mo.style.format(fmt_sarr), use_container_width=True)

with tab_sk:
    df_sk = tableau_sarr_axe("SKU")
    st.dataframe(df_sk.style.format(fmt_sarr), use_container_width=True)

tr_glob = (
    f_consec.groupby("Transition", as_index=False)
    .agg(Ventes_Prec=("Ventes_Prec", "sum"), Ventes=("Ventes", "sum"))
)
tr_glob["ordre"] = tr_glob["Transition"].apply(lambda x: int(x.split("→")[1].strip()))
tr_glob = tr_glob.sort_values("ordre")
tr_glob["Taux_%"] = np.where(
    tr_glob["Ventes_Prec"] > 0,
    (tr_glob["Ventes"] - tr_glob["Ventes_Prec"]) / tr_glob["Ventes_Prec"] * 100.0,
    np.nan,
)

if not tr_glob.empty:
    fig, ax = plt.subplots(figsize=(11, 4.6))
    cols_t = ["#2f855a" if v >= 0 else "#c53030" for v in tr_glob["Taux_%"].fillna(0)]
    bars = ax.bar(tr_glob["Transition"], tr_glob["Taux_%"], color=cols_t, alpha=0.88, width=0.45)

    all_y = list(tr_glob["Taux_%"].dropna()) + [
        v for v in [met_glob["SARR_arith_%"], met_glob["SARR_pond_%"], met_glob["CAGR_%"], 0.0] if pd.notna(v)
    ]
    y_min, y_max = min(all_y), max(all_y)
    pad = max((y_max - y_min) * 0.18, 4.0)
    ax.set_ylim(y_min - pad, y_max + pad)

    if afficher_etiquettes:
        ajouter_etiquettes_barres(ax, bars, fmt="{:+.2f}%", fontsize=9)
        ajouter_etiquette_ligne(ax, met_glob["SARR_arith_%"], "SARR arith", "#1d4ed8")
        ajouter_etiquette_ligne(ax, met_glob["SARR_pond_%"], "SARR pond", "#0d9488")
        ajouter_etiquette_ligne(ax, met_glob["CAGR_%"], "CAGR", "#d97706")
    else:
        if pd.notna(met_glob["SARR_arith_%"]):
            ax.axhline(met_glob["SARR_arith_%"], color="#1d4ed8", linestyle="-", linewidth=2, label=f"SARR arith ({met_glob['SARR_arith_%']:+.2f}%)")
        if pd.notna(met_glob["SARR_pond_%"]):
            ax.axhline(met_glob["SARR_pond_%"], color="#0d9488", linestyle="-.", linewidth=1.8, label=f"SARR pond ({met_glob['SARR_pond_%']:+.2f}%)")
        if pd.notna(met_glob["CAGR_%"]):
            ax.axhline(met_glob["CAGR_%"], color="#d97706", linestyle="--", linewidth=2, label=f"CAGR ({met_glob['CAGR_%']:+.2f}%)")
        ax.legend(loc="upper left", fontsize=8.5)

    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_ylabel("Variation (%)")
    ax.set_title("Transitions vs SARR et CAGR")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

axe_comp = st.selectbox("Axe comparatif", ["Agence", "Mois", "SKU"], index=0)
df_comp = tableau_sarr_axe(axe_comp)
if axe_comp == "SKU":
    df_comp = df_comp.head(10)

if not df_comp.empty:
    fig2, ax2 = plt.subplots(figsize=(12, 4.6))
    x2 = np.arange(len(df_comp))
    w2 = 0.36
    bars_sarr = ax2.bar(x2 - w2 / 2, df_comp["SARR_arith_%"], width=w2, color="#1d4ed8", alpha=0.88, label="SARR arithmétique (%)")
    bars_cagr = ax2.bar(x2 + w2 / 2, df_comp["CAGR_%"], width=w2, color="#d97706", alpha=0.85, label="CAGR (%)")

    if afficher_etiquettes:
        ajouter_etiquettes_barres(ax2, bars_sarr, fmt="{:+.1f}%", fontsize=7.8)
        ajouter_etiquettes_barres(ax2, bars_cagr, fmt="{:+.1f}%", fontsize=7.8)

    ax2.axhline(0, color="black", linewidth=0.9)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(df_comp[axe_comp].astype(str), rotation=25, ha="right")
    ax2.set_ylabel("Taux annuel moyen (%)")
    ax2.set_title(f"SARR vs CAGR — {axe_comp}")
    ax2.legend()
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    st.pyplot(fig2)
    plt.close(fig2)

buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as writer:
    df_tr.to_excel(writer, sheet_name="Transitions", index=False)
    df_ag.to_excel(writer, sheet_name="Agence", index=False)
    df_mo.to_excel(writer, sheet_name="Mois", index=False)
    df_sk.to_excel(writer, sheet_name="SKU", index=False)

st.download_button(
    label="Export Excel",
    data=buf.getvalue(),
    file_name="Analyse_SARR_Variance_Ecarts.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
