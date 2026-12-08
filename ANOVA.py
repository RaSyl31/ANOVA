import io
import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="S&OP Boissons — Analyse SARR SKU × Agence",
    page_icon="📊",
    layout="wide",
)

# ==============================================================================
# 1. FONCTIONS DE CHARGEMENT & NETTOYAGE DES DONNÉES
# ==============================================================================

def extract_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.split("-").str[0].str.strip()


def extract_week_num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.extract(r"S(\d+)-")[0], errors="coerce")


def classify_format(name: str) -> str:
    u = str(name).upper()
    if "VER" in u:
        return "VER (Verre consigné)"
    if "PET" in u:
        return "PET"
    if "CAN" in u:
        return "CAN (Canette)"
    if "FUT" in u or "FÛT" in u:
        return "FÛT"
    return "Autre"


@st.cache_data(show_spinner=False)
def load_and_prepare_data(
    file_hist,
    file_2026,
    file_rup,
    cutoff_week: int = 48,
    exclude_2025_seasonality: bool = True,
    active_lookback_weeks: int = 13,
):
    # --- A. Historique mensuel 2023-2025 ---
    df_h_raw = pd.read_excel(file_hist)
    dh = df_h_raw[
        (df_h_raw["Année - mois"] != "Nom agence")
        & (df_h_raw["Année - mois"] != "Total")
        & (df_h_raw["Unnamed: 1"] != "Total")
        & (df_h_raw["Unnamed: 1"].notna())
    ].copy()
    dh["ag_code"] = extract_code(dh["Année - mois"])
    dh["sku_code"] = extract_code(dh["Unnamed: 1"])

    m_cols = [c for c in df_h_raw.columns if re.match(r"^\d{4}\s+\d{2}$", str(c))]
    for c in m_cols:
        dh[c] = pd.to_numeric(dh[c], errors="coerce").fillna(0.0)

    # Colonnes retenues pour les coefficients saisonniers
    base_years = ("2023", "2024") if exclude_2025_seasonality else ("2023", "2024", "2025")

    # Profil saisonnier national (fallback si SKU récent ou historique court)
    nat_monthly = np.zeros(12)
    for m in range(1, 13):
        cols_m = [f"{y} {m:02d}" for y in base_years if f"{y} {m:02d}" in dh.columns]
        nat_monthly[m - 1] = dh[cols_m].sum().sum() / max(len(cols_m), 1)
    nat_coeff = nat_monthly / nat_monthly.mean()

    # Profil saisonnier par SKU (agrégé toutes agences pour robustesse statistique)
    sku_hist = dh.groupby("sku_code")[m_cols].sum()
    sku_coeff_map = {}
    for sku, row in sku_hist.iterrows():
        m_vals = np.zeros(12)
        for m in range(1, 13):
            cols_m = [f"{y} {m:02d}" for y in base_years if f"{y} {m:02d}" in sku_hist.columns]
            m_vals[m - 1] = row[cols_m].mean() if cols_m else 0.0
        # Si historique suffisant (> 100 hl/an et tous les mois > 0), coefficient propre au SKU
        if m_vals.sum() > 100 and (m_vals > 0).sum() >= 10:
            sku_coeff_map[sku] = m_vals / m_vals.mean()
        else:
            sku_coeff_map[sku] = nat_coeff

    # --- B. Réalisé & Prévision 2026 (hebdomadaire) ---
    df35 = pd.read_excel(file_2026)
    d35 = df35[
        (df35["nom agence"] != "Total")
        & (df35["Article"] != "Total")
        & (df35["Semaine"].notna())
        & (df35["Semaine"] != "Total")
    ].copy()
    d35["w_num"] = extract_week_num(d35["Semaine"]).astype(int)
    d35["ag_code"] = extract_code(d35["nom agence"])
    d35["sku_code"] = extract_code(d35["Article"])
    d35["Vtes A hecto"] = pd.to_numeric(d35["Vtes A hecto"], errors="coerce").fillna(0.0)
    d35["PV sem"] = pd.to_numeric(d35["PV sem"], errors="coerce").fillna(0.0)

    max_w = int(d35["w_num"].max())
    active_start = max(1, max_w - active_lookback_weeks + 1)
    active_skus = set(
        d35[d35["w_num"] >= active_start]
        .groupby("Article")["Vtes A hecto"]
        .sum()
        .loc[lambda s: s > 0]
        .index
    )

    d35_cut = d35[d35["w_num"] <= cutoff_week].copy()

    # --- C. Ruptures hebdomadaires 2026 ---
    df36 = pd.read_excel(file_rup)
    d36 = df36[
        (df36["Semaine"] != "Total")
        & (df36["Agence"] != "Total")
        & (df36["Produit"] != "Total")
        & (df36["Produit"].notna())
    ].copy()
    d36["w_num"] = extract_week_num(d36["Semaine"]).astype(int)
    d36["ag_code"] = extract_code(d36["Agence"])
    d36["sku_code"] = extract_code(d36["Produit"])
    d36["Rup Hl"] = pd.to_numeric(d36["Rup Hl"], errors="coerce").fillna(0.0)
    d36_cut = d36[d36["w_num"] <= cutoff_week].copy()

    # --- D. Agrégation & Calcul SARR SKU × Agence ---
    pairs_sales = (
        d35_cut.groupby(["ag_code", "nom agence", "sku_code", "Article"])[
            ["Vtes A hecto", "PV sem"]
        ]
        .sum()
        .reset_index()
    )
    pairs_rup = (
        d36_cut.groupby(["ag_code", "sku_code"])["Rup Hl"].sum().reset_index()
    )
    df_res = pairs_sales.merge(pairs_rup, on=["ag_code", "sku_code"], how="left")
    df_res["Rup Hl"] = df_res["Rup Hl"].fillna(0.0)
    df_res["Actif_3M"] = df_res["Article"].isin(active_skus)
    df_res["Format"] = df_res["Article"].apply(classify_format)

    # Nb de mois équivalents couverts par cutoff_week (48 sem = 11 mois)
    months_covered = min(11, max(1, round(cutoff_week / 4.36)))

    def compute_sarr_row(r):
        coeffs = sku_coeff_map.get(r["sku_code"], nat_coeff)
        sum_c_ytd = float(coeffs[:months_covered].sum())
        c_dec = float(coeffs[11])
        real = float(r["Vtes A hecto"])
        pv = float(r["PV sem"])
        rup = float(r["Rup Hl"])
        dem_nc = real + rup

        sarr_c = real / sum_c_ytd if sum_c_ytd > 0 else 0.0
        sarr_nc = dem_nc / sum_c_ytd if sum_c_ytd > 0 else 0.0
        proj_dec_nc = sarr_nc * c_dec
        baseline_2027 = sarr_nc * 12.0
        ecart_pv_hl = real - pv
        ecart_pv_pct = (real / pv - 1.0) * 100.0 if pv > 0 else np.nan
        tx_rup = (rup / dem_nc) * 100.0 if dem_nc > 0 else 0.0
        # Ajustement recommandé 2027 vs rythme annualisé de la prévision 2026
        pv_annualise = (pv / sum_c_ytd) * 12.0 if sum_c_ytd > 0 else 0.0
        ajust_hl = baseline_2027 - pv_annualise
        ajust_pct = (baseline_2027 / pv_annualise - 1.0) * 100.0 if pv_annualise > 0 else np.nan

        return pd.Series({
            "Demande_NC_hl": dem_nc,
            "Tx_Rupture_%": tx_rup,
            "Ecart_PV_hl": ecart_pv_hl,
            "Ecart_PV_%": ecart_pv_pct,
            "SARR_Contraint_hl_m": sarr_c,
            "SARR_NC_hl_m": sarr_nc,
            "Proj_Dec_NC_hl": proj_dec_nc,
            "PV_Annualise_2026_hl": pv_annualise,
            "Baseline_2027_NC_hl": baseline_2027,
            "Ajustement_2027_hl": ajust_hl,
            "Ajustement_2027_%": ajust_pct,
            "Source_Saisonnalite": "SKU" if r["sku_code"] in sku_coeff_map else "National",
        })

    sarr_cols = df_res.apply(compute_sarr_row, axis=1)
    df_res = pd.concat([df_res, sarr_cols], axis=1)

    return df_res, d35, d36, dh, nat_coeff, sku_coeff_map


def tag_sop_action(row: pd.Series) -> str:
    tx_rup = row["Tx_Rupture_%"]
    ecart_pct = row["Ecart_PV_%"]
    ajust_hl = row["Ajustement_2027_hl"]
    if not row["Actif_3M"]:
        return "INACTIF (Purger 2027)"
    if tx_rup >= 5.0:
        return "CRITIQUE OFFRE : Sécuriser capacité/stock + Rehausser PV"
    if pd.notna(ecart_pct) and ecart_pct >= 10.0 and ajust_hl > 0:
        return "SOUS-PRÉVISION : Rehausser PV 2027"
    if pd.notna(ecart_pct) and ecart_pct <= -10.0 and tx_rup < 2.0:
        return "SUR-PRÉVISION : Raboter PV 2027"
    if tx_rup >= 2.0:
        return "TENSION MODÉRÉE : Réintégrer ruptures"
    return "ALIGNÉ : Reconduire SARR"


# ==============================================================================
# 2. INTERFACE STREAMLIT
# ==============================================================================

st.title("📊 Cockpit S&OP Boissons — Analyse SARR Granulaire (SKU × Agence)")
st.caption(
    "Méthodologie SARR (Seasonally Adjusted Run Rate) en volume (hl) • "
    "Retraitement 2025 & réintégration des ruptures"
)

with st.sidebar:
    st.header("1. Sources de données")
    up_hist = st.file_uploader("Historique mensuel (2023–2025)", type=["xlsx"])
    up_2026 = st.file_uploader("Réalisé & Prévision hebdo 2026", type=["xlsx"])
    up_rup = st.file_uploader("Ruptures hebdo 2026", type=["xlsx"])

    st.header("2. Paramètres SARR")
    cutoff_week = st.slider("Semaine d'arrêté 2026 (S48 = fin nov.)", 40, 52, 48)
    excl_2025 = st.checkbox("Exclure 2025 des coefficients saisonniers", value=True)
    only_active = st.checkbox("Filtrer uniquement les SKU actifs (3 derniers mois)", value=True)

if not (up_hist and up_2026 and up_rup):
    st.info(
        "Chargez les trois fichiers Excel dans la barre latérale pour lancer le moteur SARR "
        "(historique mensuel 2023–2025, hebdomadaire 2026 réalisé vs prévision, et ruptures 2026)."
    )
    st.stop()

df_res, d35, d36, dh, nat_coeff, sku_coeff_map = load_and_prepare_data(
    up_hist, up_2026, up_rup, cutoff_week=cutoff_week, exclude_2025_seasonality=excl_2025
)
df_res["Action_SOP"] = df_res.apply(tag_sop_action, axis=1)

if only_active:
    df_view = df_res[df_res["Actif_3M"]].copy()
else:
    df_view = df_res.copy()

# Filtres transversaux
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    sel_ag = st.multiselect("Filtrer par Agence", sorted(df_view["nom agence"].unique()))
with col_f2:
    sel_fmt = st.multiselect("Filtrer par Format", sorted(df_view["Format"].unique()))
with col_f3:
    sel_act = st.multiselect("Filtrer par Décision S&OP", sorted(df_view["Action_SOP"].unique()))

if sel_ag:
    df_view = df_view[df_view["nom agence"].isin(sel_ag)]
if sel_fmt:
    df_view = df_view[df_view["Format"].isin(sel_fmt)]
if sel_act:
    df_view = df_view[df_view["Action_SOP"].isin(sel_act)]

# KPI Globaux
k1, k2, k3, k4, k5 = st.columns(5)
tot_real = df_view["Vtes A hecto"].sum()
tot_pv = df_view["PV sem"].sum()
tot_rup = df_view["Rup Hl"].sum()
tot_base27 = df_view["Baseline_2027_NC_hl"].sum()
tot_ajust = df_view["Ajustement_2027_hl"].sum()

k1.metric("Réalisé YTD (hl)", f"{tot_real:,.0f}".replace(",", " "), f"{(tot_real/tot_pv-1)*100:+.2f}% vs PV" if tot_pv else None)
k2.metric("Ruptures (hl)", f"{tot_rup:,.0f}".replace(",", " "), f"{tot_rup/(tot_real+tot_rup)*100:.2f}% demande" if (tot_real+tot_rup) else None)
k3.metric("SARR Non Contraint", f"{df_view['SARR_NC_hl_m'].sum():,.0f} hl/m".replace(",", " "))
k4.metric("Baseline 2027 (hl)", f"{tot_base27:,.0f}".replace(",", " "))
k5.metric("Ajustement 2027 net", f"{tot_ajust:+,.0f} hl".replace(",", " "))

# ==============================================================================
# ONGLETS D'ANALYSE
# ==============================================================================
tab1, tab2, tab3 = st.tabs([
    "📋 Matrice d'ajustement SKU × Agence",
    "🔍 Zoom détaillé SKU par SKU",
    "🏭 Synthèse Formats & Export 2027",
])

with tab1:
    st.subheader("Plan d'action par couple SKU × Agence")
    cols_show = [
        "nom agence", "Article", "Format", "Vtes A hecto", "PV sem",
        "Ecart_PV_hl", "Ecart_PV_%", "Rup Hl", "Tx_Rupture_%",
        "SARR_NC_hl_m", "Baseline_2027_NC_hl", "Ajustement_2027_hl", "Ajustement_2027_%", "Action_SOP"
    ]
    st.dataframe(
        df_view[cols_show].sort_values("Ajustement_2027_hl", key=abs, ascending=False),
        use_container_width=True,
        height=460,
    )

    fig_quad = px.scatter(
        df_view[df_view["Vtes A hecto"] > 50],
        x="Ecart_PV_%",
        y="Tx_Rupture_%",
        size="Vtes A hecto",
        color="Action_SOP",
        hover_data=["nom agence", "Article", "Ajustement_2027_hl"],
        title="Matrice de diagnostic : Écart Prévision (%) vs Taux de Rupture (%)",
        labels={"Ecart_PV_%": "Écart Réalisé vs Prévision (%)", "Tx_Rupture_%": "Taux de Rupture (%)"},
    )
    fig_quad.add_vline(x=0, line_dash="dash", line_color="gray")
    fig_quad.add_hline(y=5.0, line_dash="dash", line_color="red")
    st.plotly_chart(fig_quad, use_container_width=True)

with tab2:
    st.subheader("Diagnostic hebdomadaire et saisonnalité d'un SKU dans une Agence")
    c1, c2 = st.columns(2)
    sku_sel = c1.selectbox("Sélectionner un SKU actif", sorted(df_view["Article"].unique()))
    ag_options = sorted(df_view[df_view["Article"] == sku_sel]["nom agence"].unique())
    ag_sel = c2.selectbox("Sélectionner une Agence", ag_options)

    ag_code_sel = ag_sel.split("-")[0].strip()
    sku_code_sel = sku_sel.split("-")[0].strip()

    w_sales = d35[(d35["ag_code"] == ag_code_sel) & (d35["sku_code"] == sku_code_sel)].sort_values("w_num")
    w_rup = d36[(d36["ag_code"] == ag_code_sel) & (d36["sku_code"] == sku_code_sel)].groupby("w_num")["Rup Hl"].sum().reset_index()
    w_merged = w_sales.merge(w_rup, on="w_num", how="left").fillna({"Rup Hl": 0.0})

    fig_w = go.Figure()
    fig_w.add_trace(go.Scatter(x=w_merged["w_num"], y=w_merged["Vtes A hecto"], name="Réalisé (hl)", line=dict(color="#0284C7", width=2.5)))
    fig_w.add_trace(go.Scatter(x=w_merged["w_num"], y=w_merged["PV sem"], name="Prévision (hl)", line=dict(color="#475569", dash="dot")))
    fig_w.add_trace(go.Bar(x=w_merged["w_num"], y=w_merged["Rup Hl"], name="Ruptures (hl)", marker_color="rgba(220, 38, 38, 0.45)"))
    fig_w.update_layout(title=f"Trajectoire hebdomadaire 2026 — {sku_sel} @ {ag_sel}", xaxis_title="Semaine", yaxis_title="Volume (hl)")
    st.plotly_chart(fig_w, use_container_width=True)

    # Coefficients saisonniers du SKU
    coeffs_sku = sku_coeff_map.get(sku_code_sel, nat_coeff)
    mois_lbl = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
    fig_c = px.bar(x=mois_lbl, y=coeffs_sku, title=f"Coefficients saisonniers SARR ({sku_code_sel})", labels={"x": "Mois", "y": "Coefficient (base 1,00)"})
    fig_c.add_hline(y=1.0, line_dash="dash", line_color="gray")
    st.plotly_chart(fig_c, use_container_width=True)

with tab3:
    st.subheader("Consolidation par Format & Export Excel")
    fmt_tbl = (
        df_view.groupby("Format")[["Vtes A hecto", "PV sem", "Rup Hl", "Baseline_2027_NC_hl", "Ajustement_2027_hl"]]
        .sum()
        .reset_index()
    )
    st.dataframe(fmt_tbl, use_container_width=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_res.to_excel(writer, sheet_name="SARR_SKU_Agence_2027", index=False)
        fmt_tbl.to_excel(writer, sheet_name="Synthese_Formats", index=False)
    st.download_button(
        label="📥 Télécharger la matrice complète d'ajustement 2027 (.xlsx)",
        data=buf.getvalue(),
        file_name="Plan_Ajustement_SARR_2027_SKU_Agence.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
