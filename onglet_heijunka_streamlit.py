"""
Module prêt à intégrer dans votre application Streamlit S&OP
(onglet "Besoin Production Heijunka" branché directement sur df_out et week_labels).

Parseurs dynamiques (aucune valeur figée) adaptés à vos deux fichiers :
1. Stock en main (ex: data (43).xlsx, feuille 'Export', colonne 'Total' en cols -> converti en hL)
2. En-cours de route (ex: 61-0044-Situation_des_jours_de_couvertures-V23.xls, feuille 'En-cours de route', colonne 'TOTAL' en cols -> converti en hL)
3. Prévisions de vente hebdomadaires issues de votre outil S&OP (W_Net_ ou W_NC_ en hL)

Utilisation dans votre app.py :
    from onglet_heijunka_streamlit import render_onglet_heijunka
    with tab_heijunka:
        render_onglet_heijunka(df_out, week_labels)
"""

import io
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def extraire_hl_par_col(article_name: str) -> float:
    """
    Déduit le facteur de conversion (1 col -> X hectolitres) depuis le libellé de l'article.
    Exemples : '65 cl' -> 0.0065 hL | '150cl' -> 0.015 hL | '20L' -> 0.20 hL.
    Retourne 0.0 si aucun volume n'est détecté.
    """
    s = str(article_name).lower().replace(",", ".")
    m_cl = re.search(r"(\d+(?:\.\d+)?)\s*cl\b", s)
    if m_cl:
        return float(m_cl.group(1)) / 10000.0
    m_l = re.search(r"(\d+(?:\.\d+)?)\s*l\b", s)
    if m_l:
        return float(m_l.group(1)) / 100.0
    return 0.0


def parse_stock_en_main_file(uploaded_file) -> pd.DataFrame:
    """
    Parse dynamiquement le fichier de stock en main (format export cube 'Export' ou tableau standard).
    Retourne un DataFrame avec colonnes : ['sku_code', 'Article_Stock', 'Stock_En_Main_cols', 'Stock_En_Main_hl']
    """
    xl = pd.ExcelFile(uploaded_file)
    sheet = "Export" if "Export" in xl.sheet_names else xl.sheet_names[0]
    raw = xl.parse(sheet, header=None)

    # Recherche dynamique de la ligne d'en-tête contenant 'Article' et de la colonne 'Total'
    header_row_idx = None
    total_col_idx = None
    for r in range(min(15, len(raw))):
        row_vals = [str(v).strip().lower() if pd.notna(v) else "" for v in raw.iloc[r]]
        if "article" in row_vals:
            header_row_idx = r
        for c_idx, val in enumerate(row_vals):
            if val == "total":
                total_col_idx = c_idx

    if header_row_idx is None:
        header_row_idx = 1
    if total_col_idx is None:
        total_col_idx = raw.shape[1] - 1

    # Localiser la colonne Article
    art_col_idx = 0
    for c_idx, val in enumerate(raw.iloc[header_row_idx]):
        if pd.notna(val) and str(val).strip().lower() == "article":
            art_col_idx = c_idx
            break

    records = []
    for r in range(header_row_idx + 1, len(raw)):
        art_val = raw.iat[r, art_col_idx]
        if pd.isna(art_val):
            continue
        art_str = str(art_val).strip()
        low = art_str.lower()
        if not art_str or low == "total" or low.startswith("filtres"):
            continue

        qty_cols = pd.to_numeric(raw.iat[r, total_col_idx], errors="coerce")
        qty_cols = float(qty_cols) if pd.notna(qty_cols) else 0.0

        sku_code = art_str.split("-", 1)[0].strip() if "-" in art_str else art_str
        hl_factor = extraire_hl_par_col(art_str)
        qty_hl = qty_cols * hl_factor if hl_factor > 0 else 0.0

        records.append({
            "sku_code": sku_code,
            "Article_Stock": art_str,
            "Stock_En_Main_cols": round(qty_cols, 2),
            "Stock_En_Main_hl": round(qty_hl, 2),
        })

    if not records:
        return pd.DataFrame(columns=["sku_code", "Article_Stock", "Stock_En_Main_cols", "Stock_En_Main_hl"])

    df_res = pd.DataFrame(records)
    return df_res.groupby("sku_code", as_index=False).agg({
        "Article_Stock": "first",
        "Stock_En_Main_cols": "sum",
        "Stock_En_Main_hl": "sum",
    })


def parse_en_cours_route_file(uploaded_file) -> pd.DataFrame:
    """
    Parse dynamiquement le fichier des en-cours de route (.xls ou .xlsx, feuille 'En-cours de route').
    Ignore automatiquement les lignes de sous-totaux par marque (sans code SKU).
    Retourne un DataFrame avec colonnes : ['sku_code', 'Article_En_Cours', 'Stock_En_Cours_cols', 'Stock_En_Cours_Route_hl']
    """
    xl = pd.ExcelFile(uploaded_file)
    sheet = "En-cours de route" if "En-cours de route" in xl.sheet_names else xl.sheet_names[0]
    raw = xl.parse(sheet, header=None)

    # Recherche dynamique de la ligne et colonne contenant 'TOTAL'
    total_row_idx = None
    total_col_idx = None
    for r in range(min(20, len(raw))):
        for c in range(raw.shape[1]):
            val = raw.iat[r, c]
            if pd.notna(val) and str(val).strip().upper() == "TOTAL":
                total_row_idx = r
                total_col_idx = c
                break
        if total_col_idx is not None:
            break

    if total_row_idx is None:
        total_row_idx = 6
    if total_col_idx is None:
        total_col_idx = raw.shape[1] - 1

    # Détection dynamique des colonnes Code SKU et Libellé Article dans les premières lignes de données
    sku_col_idx = 2
    art_col_idx = 3
    for r in range(total_row_idx + 1, min(total_row_idx + 15, len(raw))):
        # Une vraie ligne article a un code SKU alphanumérique court et un libellé texte juste à droite
        for c in range(min(6, raw.shape[1] - 1)):
            v_code = raw.iat[r, c]
            v_lib = raw.iat[r, c + 1]
            if pd.notna(v_code) and pd.notna(v_lib):
                s_code = str(v_code).strip()
                s_lib = str(v_lib).strip()
                if re.match(r"^[0-9]{2,4}[A-Z0-9]*$", s_code) and len(s_lib) > 4:
                    sku_col_idx = c
                    art_col_idx = c + 1
                    break
        else:
            continue
        break

    records = []
    for r in range(total_row_idx + 1, len(raw)):
        v_code = raw.iat[r, sku_col_idx]
        v_lib = raw.iat[r, art_col_idx]
        # Ignorer les lignes de sous-totaux (ex: '1-Queen s', '1-BIERES') où le code SKU est vide
        if pd.isna(v_code) or not str(v_code).strip():
            continue
        sku_code = str(v_code).strip()
        art_str = str(v_lib).strip() if pd.notna(v_lib) else ""

        qty_cols = pd.to_numeric(raw.iat[r, total_col_idx], errors="coerce")
        qty_cols = float(qty_cols) if pd.notna(qty_cols) else 0.0

        hl_factor = extraire_hl_par_col(art_str)
        qty_hl = qty_cols * hl_factor if hl_factor > 0 else 0.0

        records.append({
            "sku_code": sku_code,
            "Article_En_Cours": art_str,
            "Stock_En_Cours_cols": round(qty_cols, 2),
            "Stock_En_Cours_Route_hl": round(qty_hl, 2),
        })

    if not records:
        return pd.DataFrame(columns=["sku_code", "Article_En_Cours", "Stock_En_Cours_cols", "Stock_En_Cours_Route_hl"])

    df_res = pd.DataFrame(records)
    return df_res.groupby("sku_code", as_index=False).agg({
        "Article_En_Cours": "first",
        "Stock_En_Cours_cols": "sum",
        "Stock_En_Cours_Route_hl": "sum",
    })


def calculer_heijunka_depuis_sop(
    df_out: pd.DataFrame,
    week_labels: list[str],
    stocks_df: pd.DataFrame,
    col_prefix: str = "W_Net_",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Agrège les prévisions hebdomadaires nationales par SKU depuis df_out (toutes agences confondues)
    et calcule le planning de production lissé (Heijunka) sans contrainte d'usine.
    """
    w_cols = [f"{col_prefix}{w}" for w in week_labels if f"{col_prefix}{w}" in df_out.columns]
    if not w_cols:
        return pd.DataFrame(), pd.DataFrame()

    agg_df = df_out.groupby(["sku_code", "Article"], as_index=False)[w_cols].sum()

    stocks_clean = stocks_df.copy()
    stocks_clean["sku_code"] = stocks_clean["sku_code"].astype(str).str.strip()
    agg_df["sku_code"] = agg_df["sku_code"].astype(str).str.strip()

    for col_num in ("Stock_En_Main_hl", "Stock_En_Cours_Route_hl", "Stock_Securite_Jours"):
        if col_num not in stocks_clean.columns:
            stocks_clean[col_num] = 0.0

    merged = agg_df.merge(
        stocks_clean[["sku_code", "Stock_En_Main_hl", "Stock_En_Cours_Route_hl", "Stock_Securite_Jours"]],
        on="sku_code",
        how="left",
    )
    for col_num in ("Stock_En_Main_hl", "Stock_En_Cours_Route_hl", "Stock_Securite_Jours"):
        merged[col_num] = pd.to_numeric(merged[col_num], errors="coerce").fillna(0.0)

    n_sem = len(w_cols)
    active_weeks = [c.replace(col_prefix, "") for c in w_cols]

    lignes_detail = []
    lignes_synthese = []

    for _, row in merged.iterrows():
        sku = row["sku_code"]
        article = row["Article"]
        stk_main = float(row["Stock_En_Main_hl"])
        stk_route = float(row["Stock_En_Cours_Route_hl"])
        stk_init_total = stk_main + stk_route
        ss_jours = float(row["Stock_Securite_Jours"])

        prevs = [float(row[c]) for c in w_cols]
        total_prev = sum(prevs)

        if total_prev <= 0 and stk_init_total <= 0:
            continue

        ss_cibles = [round(p * (ss_jours / 7.0), 2) for p in prevs]
        ss_final = ss_cibles[-1] if ss_cibles else 0.0

        besoin_net_total = max(0.0, total_prev + ss_final - stk_init_total)
        cadence_pure = round(besoin_net_total / n_sem, 2) if n_sem > 0 else 0.0

        # Enveloppe Heijunka sans rupture
        prod_lissee = [0.0] * n_sem
        stock_courant = stk_init_total
        for t in range(n_sem):
            prev_restant = sum(prevs[t:])
            besoin_restant = max(0.0, prev_restant + ss_final - stock_courant)
            cadence_req = besoin_restant / (n_sem - t)

            cumul_p = 0.0
            for k in range(t, n_sem):
                cumul_p += prevs[k]
                besoin_k = cumul_p + ss_cibles[k] - stock_courant
                if besoin_k > 0:
                    cadence_k = besoin_k / (k - t + 1)
                    if cadence_k > cadence_req:
                        cadence_req = cadence_k

            prod_t = round(max(0.0, cadence_req), 2)
            prod_lissee[t] = prod_t
            stock_courant = round(stock_courant + prod_t - prevs[t], 2)

        stk_deb = stk_init_total
        for idx, sem in enumerate(active_weeks):
            p_sem = prevs[idx]
            prod_sem = prod_lissee[idx]
            stk_fin = round(stk_deb + prod_sem - p_sem, 2)
            lignes_detail.append({
                "sku_code": sku,
                "Article": article,
                "Semaine": sem,
                "Stock_Debut_Total_hl": round(stk_deb, 2),
                "Demande_Prev_hl": round(p_sem, 2),
                "Prod_Heijunka_hl": prod_sem,
                "Stock_Fin_hl": stk_fin,
                "Stock_Secu_hl": ss_cibles[idx],
            })
            stk_deb = stk_fin

        lignes_synthese.append({
            "sku_code": sku,
            "Article": article,
            "Stock_En_Main_hl": round(stk_main, 2),
            "Stock_En_Cours_Route_hl": round(stk_route, 2),
            "Stock_Total_Dispo_hl": round(stk_init_total, 2),
            "Demande_Totale_hl": round(total_prev, 2),
            "Besoin_Net_Total_hl": round(besoin_net_total, 2),
            "Cadence_Heijunka_Moy_hl": cadence_pure,
            "Prod_Totale_Planifiee_hl": round(sum(prod_lissee), 2),
        })

    return pd.DataFrame(lignes_detail), pd.DataFrame(lignes_synthese)


def render_onglet_heijunka(df_out: pd.DataFrame, week_labels: list[str]) -> None:
    """Affiche l'onglet Streamlit complet de planification Heijunka avec import dynamique des deux fichiers."""
    st.subheader("Planification Production Heijunka (Sans Contraintes Usine)")

    if df_out is None or df_out.empty:
        st.info("Aucune donnée S&OP chargée pour calculer le besoin Heijunka.")
        return

    c_opt1, c_opt2 = st.columns([2, 1])
    with c_opt1:
        source_demande = st.radio(
            "Base de prévision de vente hebdomadaire",
            options=["Demande Contrainte (W_Net_)", "Demande Non Contrainte (W_NC_)"],
            index=0,
            horizontal=True,
        )
    with c_opt2:
        ss_jours_defaut = st.number_input(
            "Stock de sécurité global (jours)",
            min_value=0,
            max_value=60,
            value=0,
            step=1,
            help="Appliqué par défaut aux SKU (modifiable ligne par ligne ci-dessous).",
        )
    col_prefix = "W_Net_" if "W_Net_" in source_demande else "W_NC_"

    skus_uniques = (
        df_out[["sku_code", "Article"]]
        .drop_duplicates()
        .sort_values("Article")
        .reset_index(drop=True)
    )
    skus_uniques["sku_code"] = skus_uniques["sku_code"].astype(str).str.strip()

    with st.expander("Importer les fichiers Stock en Main & En-cours de Route", expanded=True):
        up_col1, up_col2 = st.columns(2)
        with up_col1:
            up_main = st.file_uploader(
                "1. Fichier Stock en Main (ex: data.xlsx — feuille Export)",
                type=["xlsx", "xls"],
                key="up_heijunka_stock_main",
            )
        with up_col2:
            up_route = st.file_uploader(
                "2. Fichier En-cours de Route (ex: Situation_des_jours_de_couvertures.xls)",
                type=["xls", "xlsx"],
                key="up_heijunka_stock_route",
            )

        base_stk = skus_uniques.copy()
        base_stk["Stock_En_Main_hl"] = 0.0
        base_stk["Stock_En_Cours_Route_hl"] = 0.0
        base_stk["Stock_Securite_Jours"] = int(ss_jours_defaut)

        if up_main is not None:
            df_main = parse_stock_en_main_file(up_main)
            base_stk = base_stk.drop(columns=["Stock_En_Main_hl"]).merge(
                df_main[["sku_code", "Stock_En_Main_hl"]], on="sku_code", how="left"
            )
            base_stk["Stock_En_Main_hl"] = base_stk["Stock_En_Main_hl"].fillna(0.0)

        if up_route is not None:
            df_route = parse_en_cours_route_file(up_route)
            base_stk = base_stk.drop(columns=["Stock_En_Cours_Route_hl"]).merge(
                df_route[["sku_code", "Stock_En_Cours_Route_hl"]], on="sku_code", how="left"
            )
            base_stk["Stock_En_Cours_Route_hl"] = base_stk["Stock_En_Cours_Route_hl"].fillna(0.0)

        edited_stocks = st.data_editor(
            base_stk,
            use_container_width=True,
            hide_index=True,
            disabled=["sku_code", "Article"],
            key="editor_heijunka_stk_dyn",
        )

    detail_df, synthese_df = calculer_heijunka_depuis_sop(
        df_out, week_labels, edited_stocks, col_prefix=col_prefix
    )

    if detail_df.empty:
        st.warning("Aucune colonne hebdomadaire (W_Net_ / W_NC_) trouvée dans df_out.")
        return

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Demande Totale", f"{synthese_df['Demande_Totale_hl'].sum():,.0f} hl")
    m2.metric("Stock en Main", f"{synthese_df['Stock_En_Main_hl'].sum():,.0f} hl")
    m3.metric("Stock en Route", f"{synthese_df['Stock_En_Cours_Route_hl'].sum():,.0f} hl")
    m4.metric("Besoin Net Prod.", f"{synthese_df['Besoin_Net_Total_hl'].sum():,.0f} hl")
    m5.metric("Prod. Heijunka", f"{synthese_df['Prod_Totale_Planifiee_hl'].sum():,.0f} hl")

    sku_sel = st.selectbox("Visualiser un SKU", options=synthese_df["Article"].tolist(), key="heijunka_sku_sel")
    sub_df = detail_df[detail_df["Article"] == sku_sel]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=sub_df["Semaine"], y=sub_df["Demande_Prev_hl"],
        name="Prévision Vente (hl)", marker_color="#38BDF8", opacity=0.75,
    ))
    fig.add_trace(go.Scatter(
        x=sub_df["Semaine"], y=sub_df["Prod_Heijunka_hl"],
        name="Production Lissée Heijunka (hl)", mode="lines+markers",
        line=dict(color="#BEF264", width=3),
    ))
    fig.add_trace(go.Scatter(
        x=sub_df["Semaine"], y=sub_df["Stock_Fin_hl"],
        name="Stock Projeté Fin Semaine (hl)", mode="lines",
        line=dict(color="#6EE7B7", width=2, dash="dot"),
    ))
    fig.update_layout(
        title=f"Lissage Heijunka vs Demande — {sku_sel}",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8,36,37,0.65)",
        font=dict(color="#FFFFFF"),
        barmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(synthese_df, use_container_width=True, hide_index=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        synthese_df.to_excel(writer, sheet_name="Synthese_Heijunka", index=False)
        detail_df.to_excel(writer, sheet_name="Planning_Hebdo_Heijunka", index=False)
    st.download_button(
        label="Télécharger le Planning Heijunka (Excel)",
        data=buf.getvalue(),
        file_name="planning_heijunka_sop.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
