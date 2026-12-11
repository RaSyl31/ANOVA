"""Assistant S&OP : le LLM choisit le calcul, pandas produit les chiffres."""
import json
import os

import numpy as np
import pandas as pd
import streamlit as st

MODEL = "claude-sonnet-5-5"
MOIS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]

DIMENSIONS = {"agence": "nom agence", "sku": "Article", "marque": "Marque",
              "segment": "Segment", "format": "Format", "decision": "Action_SOP"}
VOLUMES = {
    "realise_2026_hl": "Real_2026_hl",
    "prevision_2026_hl": "PV_Annualise_2026_hl",
    "ruptures_2026_hl": "Rup_Total_2026_hl",
    "demande_nc_2026_hl": "Demande_NC_hl",
    "sarr_nc_hl_mois": "SARR_NC_hl_m",
    "demande_nc_2027_hl": "Baseline_2027_NC_hl",
    "ruptures_2027_hl": "Rupture_2027_hl",
    "prevision_nette_2027_hl": "Prev_2027_Contrainte_hl",
}
# Les ratios sont recalculés à partir des sommes (jamais de somme ni de moyenne de %).
RATIOS = ["taux_rupture_2026_pct", "ecart_realise_vs_prevision_2026_pct",
          "croissance_nette_2027_vs_realise_2026_pct", "momentum_pct"]
INDICATEURS = list(VOLUMES) + RATIOS

TOOL = {
    "name": "analyser_donnees",
    "description": (
        "Agrège les données S&OP actuellement filtrées à l'écran. À utiliser pour tout chiffre. "
        "Sans grouper_par, renvoie le total. 'mois' ajoute la prévision 2027 mensuelle."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "indicateurs": {"type": "array", "items": {"type": "string", "enum": INDICATEURS}},
            "grouper_par": {"type": "array", "items": {"type": "string", "enum": list(DIMENSIONS)}},
            "filtres": {"type": "object",
                        "properties": {k: {"type": "string"} for k in DIMENSIONS}},
            "mois": {"type": "array", "items": {"type": "string", "enum": MOIS}},
            "trier_par": {"type": "string", "enum": INDICATEURS},
            "croissant": {"type": "boolean"},
            "limite": {"type": "integer", "minimum": 1, "maximum": 50},
        },
        "required": ["indicateurs"],
    },
}


def _pct(num, den, ecart=False):
    r = np.divide(num, den, out=np.full(len(num), np.nan), where=den > 0)
    return (r - 1 if ecart else r) * 100


def analyser(df, indicateurs, grouper_par=None, filtres=None, mois=None,
             trier_par=None, croissant=False, limite=15):
    d = df.copy()
    for cle, val in (filtres or {}).items():
        col = d[DIMENSIONS[cle]].astype(str)
        if cle in ("marque", "segment"):  # exact : « Cristal » ≠ « Cristalline »
            masque = col.str.casefold() == val.casefold()
        else:
            masque = col.str.contains(val, case=False, regex=False)
        if not masque.any():
            return {"erreur": f"Aucun résultat pour {cle}={val}",
                    "valeurs_disponibles": sorted(col.unique())[:80]}
        d = d[masque]
    if d.empty:
        return {"erreur": "Aucune donnée avec les filtres de l'écran."}

    # Même exclusion que l'onglet Momentum
    hors = d["sku_code"].astype(str) == "132ANN"
    d["_base"] = d["SARR_Base_8M_hl_m"].mask(hors, 0)
    d["_recent"] = d["SARR_Recent_3M_hl_m"].mask(hors, 0)

    mois_cols = {f"{lib}_{m}_2027_hl": f"{pref}_2027_{m}"
                 for m in (mois or [])
                 for lib, pref in (("demande_nc", "Prev"), ("prevision_nette", "Net"))}
    cols = list(VOLUMES.values()) + list(mois_cols.values()) + ["_base", "_recent"]
    cles = [DIMENSIONS[g] for g in (grouper_par or [])]
    agg = d.groupby(cles, as_index=False)[cols].sum() if cles else d[cols].sum().to_frame().T

    v = {k: agg[c].to_numpy(dtype=float) for k, c in VOLUMES.items()}
    calc = dict(v)
    calc["taux_rupture_2026_pct"] = _pct(v["ruptures_2026_hl"], v["demande_nc_2026_hl"])
    calc["ecart_realise_vs_prevision_2026_pct"] = _pct(
        v["realise_2026_hl"], v["prevision_2026_hl"], True)
    calc["croissance_nette_2027_vs_realise_2026_pct"] = _pct(
        v["prevision_nette_2027_hl"], v["realise_2026_hl"], True)
    calc["momentum_pct"] = _pct(agg["_recent"].to_numpy(float), agg["_base"].to_numpy(float), True)

    res = pd.DataFrame({c: agg[c] for c in cles})
    noms = list(dict.fromkeys(indicateurs + ([trier_par] if trier_par else [])))
    for nom in noms:
        res[nom] = calc[nom]
    for nom, col in mois_cols.items():
        res[nom] = agg[col].to_numpy(float)
    if cles:
        res = res.sort_values(trier_par or noms[0], ascending=croissant, na_position="last")
    return {"nb_lignes_total": len(res),
            "lignes": json.loads(res.head(limite).round(2).to_json(orient="records"))}


def _cle_api():
    try:
        return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        return os.getenv("ANTHROPIC_API_KEY")


def _repondre(client, historique, df):
    systeme = (
        "Tu es un analyste S&OP pour des boissons à Madagascar. Réponds en français, "
        "brièvement, avec les unités. Tout chiffre doit venir de l'outil, appelé à nouveau "
        "à chaque question car les filtres de l'écran peuvent avoir changé. N'invente aucune "
        "cause : présente les explications comme des hypothèses. Dis-le si la donnée manque."
    )
    messages = list(historique[-11:])  # commence et finit par un message utilisateur
    appels = []
    for _ in range(6):
        rep = client.messages.create(model=MODEL, max_tokens=4096, system=systeme,
                                     tools=[TOOL], messages=messages)
        if rep.stop_reason != "tool_use":
            texte = "".join(b.text for b in rep.content if b.type == "text")
            if rep.stop_reason == "max_tokens":
                texte += "\n\n*(Réponse tronquée : précisez la question.)*"
            return texte or "Pas de réponse, reformulez la question.", appels
        messages.append({"role": "assistant", "content": rep.content})
        resultats = []
        for b in rep.content:
            if b.type != "tool_use":
                continue
            try:
                sortie, erreur = analyser(df, **b.input), False
            except Exception as exc:
                sortie, erreur = {"erreur": str(exc)}, True
            appels.append(b.input)
            resultats.append({"type": "tool_result", "tool_use_id": b.id, "is_error": erreur,
                              "content": json.dumps(sortie, ensure_ascii=False)})
        messages.append({"role": "user", "content": resultats})
    return "Question trop complexe : découpez-la.", appels


def render_chatbot(df_view: pd.DataFrame):
    st.subheader("Assistant S&OP")
    st.caption("Répond sur le périmètre filtré à l'écran.")
    cle = _cle_api()
    if not cle:
        st.warning("Ajoutez ANTHROPIC_API_KEY dans .streamlit/secrets.toml")
        return
    try:
        import anthropic
    except ImportError:
        st.error("Installez le package : pip install anthropic")
        return

    historique = st.session_state.setdefault("chat_sop", [])
    if st.button("Effacer la conversation", key="chat_sop_reset"):
        historique.clear()

    zone = st.container(height=450)
    for m in historique:
        zone.chat_message(m["role"]).markdown(m["content"])

    question = st.chat_input("Ex. : Top 5 SKU en rupture à Tamatave ?", key="chat_sop_input")
    if not question:
        return
    zone.chat_message("user").markdown(question)
    try:
        with st.spinner("Analyse en cours…"):
            texte, appels = _repondre(
                anthropic.Anthropic(api_key=cle),
                historique + [{"role": "user", "content": question}],
                df_view,
            )
    except Exception as exc:
        st.error(f"Erreur API : {exc}")
        return
    historique += [{"role": "user", "content": question},
                   {"role": "assistant", "content": texte}]
    bulle = zone.chat_message("assistant")
    bulle.markdown(texte)
    if appels:
        bulle.expander("Voir les calculs demandés").json(appels)

