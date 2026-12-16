"""Assistant S&OP via l'API gratuite Google Gemini. Réutilise les calculs de chatbot_sop.py."""
import base64
import html
import json
import os
import re
import time
from pathlib import Path

import streamlit as st

from chatbot_sop import TOOL, analyser

MODEL = "gemini-3.8-flash"
FALLBACK_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
)
GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

OUTIL = {
    "type": "function",
    "function": {
        "name": TOOL["name"],
        "description": TOOL["description"],
        "parameters": TOOL["input_schema"],
    },
}
ONGLETS_DISPONIBLES = [
    "tout",
    "budget_objectif_2027",
    "heijunka",
    "mix_segment_marque",
    "previsions_mensuelles_2027",
    "calendrier_2027_vs_2026",
    "contraintes_2027",
    "nouveaux_sku_2027",
    "filtres_actifs",
]
OUTIL_ONGLETS = {
    "type": "function",
    "function": {
        "name": "consulter_onglet",
        "description": (
            "Lit les données et KPIs en direct des onglets de l'outil S&OP : "
            "budget_objectif_2027 (fichier budget importé, budget total/hors prévision, objectif saisi, écarts, synthèse mensuelle, top 20 SKU×agence), "
            "heijunka (demande, stock initial, besoin net, prod planifiée, semaines critiques, alertes DLUO, top 15 SKU), "
            "mix_segment_marque (segments et top 20 marques), "
            "previsions_mensuelles_2027 (prévisions non contraintes et nettes Jan–Déc), "
            "calendrier_2027_vs_2026 (fêtes, semaines, glissement Pâques), "
            "contraintes_2027, nouveaux_sku_2027 et filtres_actifs."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "onglet": {
                    "type": "string",
                    "enum": ONGLETS_DISPONIBLES,
                    "description": "Nom de l'onglet à consulter ('tout' pour une vue d'ensemble).",
                },
                "filtre_texte": {
                    "type": "string",
                    "description": "Filtre texte optionnel (ex: un mois, un SKU, une agence, un segment ou une marque).",
                },
            },
            "required": ["onglet"],
        },
    },
}
SYSTEME = (
    "Tu es l'Analyste S&OP, un analyste S&OP expert de l'outil STAR Madagascar. "
    "Réponds brièvement en français, avec les unités (hl, %, jours, semaines). "
    "N'invente aucune donnée : si le chiffre exact figure dans le résumé ci-dessous, réponds directement ; "
    f"sinon, appelle `{TOOL['name']}` pour analyser les ventes 2026, ruptures, agences, SKU et momentum sur le périmètre filtré, "
    "ou `consulter_onglet` pour le détail des onglets (Budget & Objectif 2027, Heijunka / Stock / DLUO, "
    "MIX Segment/Marque, prévisions 2027, calendrier 2027 vs 2026, contraintes 2027, nouveaux SKU 2027, filtres actifs)."
)

SUGGESTIONS = (
    "Top 5 ruptures 2026 ?",
    "Top agences 2027 ?",
)

FLOATING_CHAT_CSS = """
<style>
.st-key-sop_chat_fab {
    position: fixed !important;
    bottom: 42px !important;
    right: 26px !important;
    z-index: 9999 !important;
    width: auto !important;
}
.st-key-sop_chat_fab button {
    background: linear-gradient(135deg, #0B3B36 0%, #14534B 100%) !important;
    color: #F4F7F5 !important;
    border: 2px solid rgba(110, 231, 183, 0.65) !important;
    border-radius: 999px !important;
    padding: 0.95rem 1.75rem !important;
    font-weight: 800 !important;
    font-size: 1.14rem !important;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.62) !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
}
.st-key-sop_chat_fab button p {
    color: #F4F7F5 !important;
}
.st-key-sop_chat_fab button:hover {
    transform: translateY(-2px) !important;
    border-color: #6EE7B7 !important;
    box-shadow: 0 16px 38px rgba(0, 0, 0, 0.65) !important;
}

.st-key-sop_chat_window,
[data-testid="stVerticalBlockBorderWrapper"]:has(.sop-chat-win-marker) {
    position: fixed !important;
    bottom: 42px !important;
    right: 26px !important;
    width: min(820px, calc(100vw - 44px)) !important;
    max-height: calc(100vh - 70px) !important;
    z-index: 9999 !important;
    background: linear-gradient(180deg, #0B2B26 0%, #061D1E 100%) !important;
    border: 1.5px solid rgba(110, 231, 183, 0.38) !important;
    border-radius: 22px !important;
    padding: 14px 16px 14px 16px !important;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.72) !important;
    color: #F4F7F5 !important;
    font-family: "Plus Jakarta Sans", sans-serif !important;
}

.st-key-chat_cloud_reset button,
.st-key-sop_chat_minimize button,
.st-key-sop_chat_collapse button {
    background: rgba(22, 56, 50, 0.96) !important;
    color: #6EE7B7 !important;
    border: 1px solid rgba(110, 231, 183, 0.40) !important;
    border-radius: 50% !important;
    min-height: 34px !important;
    height: 34px !important;
    width: 34px !important;
    padding: 0 !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.32) !important;
}
.st-key-chat_cloud_reset button p,
.st-key-sop_chat_minimize button p,
.st-key-sop_chat_collapse button p {
    color: #6EE7B7 !important;
    font-weight: 700 !important;
    margin: 0 !important;
}
.st-key-chat_cloud_reset button:hover,
.st-key-sop_chat_minimize button:hover,
.st-key-sop_chat_collapse button:hover {
    background: #1B4B43 !important;
    border-color: #6EE7B7 !important;
}

.sop-chat-top-row {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 10px;
}
.sop-chat-avatar {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    object-fit: cover;
    object-position: center top;
    border: 1.5px solid #6EE7B7;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.40);
    flex-shrink: 0;
}
.sop-chat-top-title {
    text-align: right;
    font-weight: 800;
    font-size: 1.05rem;
    letter-spacing: 0.03em;
    color: #6EE7B7;
    padding-top: 4px;
    line-height: 1.2;
}
.sop-chat-top-sub {
    text-align: right;
    font-size: 0.75rem;
    color: #B7D4C3;
    margin-top: 2px;
}

.sop-bubble-row {
    display: flex;
    width: 100%;
    margin: 9px 0;
}
.sop-bubble-row.bot {
    justify-content: flex-start;
}
.sop-bubble-row.user {
    justify-content: flex-end;
}
.sop-bubble {
    max-width: 86%;
    padding: 11px 15px;
    font-size: 0.94rem;
    line-height: 1.48;
    word-wrap: break-word;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.sop-bubble.bot {
    background: #103531;
    color: #F4F7F5;
    border: 1px solid rgba(142, 182, 155, 0.28);
    border-radius: 18px 18px 18px 4px;
}
.sop-bubble.user {
    background: linear-gradient(135deg, #15806B 0%, #0F6253 100%);
    color: #FFFFFF;
    border: 1px solid rgba(110, 231, 183, 0.42);
    border-radius: 18px 18px 4px 18px;
}

.st-key-sop_sug_1 button,
.st-key-sop_sug_2 button {
    background: rgba(16, 53, 49, 0.92) !important;
    color: #F4F7F5 !important;
    border: 1px solid rgba(110, 231, 183, 0.38) !important;
    border-radius: 999px !important;
    font-size: 0.82rem !important;
    padding: 0.32rem 0.75rem !important;
}
.st-key-sop_sug_1 button p,
.st-key-sop_sug_2 button p {
    color: #F4F7F5 !important;
}
.st-key-sop_sug_1 button:hover,
.st-key-sop_sug_2 button:hover {
    border-color: #6EE7B7 !important;
    background: #164842 !important;
}

.st-key-sop_chat_window [data-testid="stForm"] {
    background: rgba(5, 31, 32, 0.92) !important;
    border-radius: 16px !important;
    padding: 5px 8px !important;
    border: 1px solid rgba(110, 231, 183, 0.32) !important;
}
.st-key-sop_chat_window input[type="text"],
.st-key-sop_chat_window textarea {
    background: rgba(11, 43, 38, 0.95) !important;
    color: #F4F7F5 !important;
    -webkit-text-fill-color: #F4F7F5 !important;
    border: none !important;
    border-radius: 12px !important;
    font-size: 0.93rem !important;
    line-height: 1.4 !important;
}
.st-key-sop_chat_window textarea {
    resize: vertical !important;
    min-height: 52px !important;
    max-height: 220px !important;
}
.st-key-sop_chat_window input[type="text"]::placeholder,
.st-key-sop_chat_window textarea::placeholder {
    color: #9FB8AC !important;
    -webkit-text-fill-color: #9FB8AC !important;
}
.st-key-sop_chat_window [data-testid="stFormSubmitButton"] button {
    background: #14534B !important;
    color: #6EE7B7 !important;
    border: 1px solid rgba(110, 231, 183, 0.42) !important;
    border-radius: 12px !important;
    font-size: 1.05rem !important;
    font-weight: 700 !important;
}
.st-key-sop_chat_window [data-testid="stFormSubmitButton"] button p {
    color: #6EE7B7 !important;
}
.st-key-sop_chat_window [data-testid="stExpander"] {
    background: rgba(16, 53, 49, 0.85) !important;
    border-radius: 12px !important;
    border: 1px solid rgba(110, 231, 183, 0.25) !important;
    color: #F4F7F5 !important;
}
</style>
"""


AVATAR_FILENAME = "bcc2c0bb-a5d6-411a-b03e-6e25357382f2.jpg"


def _load_avatar_b64_uncached() -> str:
    fpath = Path(__file__).resolve().parent / AVATAR_FILENAME
    if not fpath.exists():
        return ""
    try:
        return base64.b64encode(fpath.read_bytes()).decode("ascii")
    except Exception:
        return ""


if hasattr(st, "cache_data"):
    _load_avatar_b64 = st.cache_data(show_spinner=False)(_load_avatar_b64_uncached)
else:
    _load_avatar_b64 = _load_avatar_b64_uncached


def _format_bubble_html(text: str) -> str:
    safe = html.escape(str(text or ""))
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    return safe.replace("\n", "<br>")


def _cle_api():
    try:
        return st.secrets["GEMINI_API_KEY"].strip()
    except Exception:
        val = os.getenv("GEMINI_API_KEY")
        return val.strip() if val else val


def _get_openai_client_uncached(cle: str):
    from openai import OpenAI

    return OpenAI(base_url=GEMINI_OPENAI_BASE_URL, api_key=cle)


if hasattr(st, "cache_resource"):
    _get_openai_client = st.cache_resource(show_spinner=False)(_get_openai_client_uncached)
else:
    _get_openai_client = _get_openai_client_uncached


def _rerun_fragment():
    try:
        st.rerun(scope="fragment")
    except TypeError:
        st.rerun()


def _est_erreur_recuperable(exc):
    msg_err = str(exc).lower()
    mots_cles = (
        "404",
        "429",
        "500",
        "502",
        "503",
        "504",
        "not found",
        "not supported",
        "unavailable",
        "overloaded",
        "resource_exhausted",
        "rate limit",
        "timeout",
    )
    return any(k in msg_err for k in mots_cles)


def _modeles_ordonnes():
    base = [MODEL, *FALLBACK_MODELS]
    sticky = st.session_state.get("sop_working_model") if hasattr(st, "session_state") else None
    if sticky and sticky in base:
        return [sticky] + [m for m in base if m != sticky]
    return base


class _ToolCallObj:
    def __init__(self, tc_id: str, name: str, arguments: str):
        self.id = tc_id
        self.type = "function"
        self.function = type("Fn", (), {"name": name, "arguments": arguments})()

    def to_dict(self):
        return {
            "id": self.id,
            "type": "function",
            "function": {"name": self.function.name, "arguments": self.function.arguments},
        }


def _decouvrir_modeles_gemini(client):
    try:
        listed = [m.id for m in client.models.list() if getattr(m, "id", None)]
        flash = [m for m in listed if "flash" in m.lower() and "tts" not in m.lower() and "image" not in m.lower()]
        return flash or listed[:5]
    except Exception:
        return []


def _creer_completion_stream(client, messages, on_token=None):
    dernier_err = None
    modeles = _modeles_ordonnes()
    for passe in range(2):
        if passe == 1 and dernier_err is not None and "404" in str(dernier_err).lower():
            extra = [m for m in _decouvrir_modeles_gemini(client) if m not in modeles]
            if extra:
                modeles = modeles + extra
        for mdl in modeles:
            try:
                stream = client.chat.completions.create(
                    model=mdl,
                    messages=messages,
                    tools=[OUTIL, OUTIL_ONGLETS],
                    stream=True,
                )
                content_parts = []
                tool_calls_map = {}
                for chunk in stream:
                    choices = getattr(chunk, "choices", None) or []
                    if not choices:
                        continue
                    delta = getattr(choices[0], "delta", None)
                    if delta is None:
                        continue
                    piece = getattr(delta, "content", None)
                    if piece:
                        content_parts.append(piece)
                        if on_token is not None:
                            on_token("".join(content_parts))
                    tcs = getattr(delta, "tool_calls", None) or []
                    for tc in tcs:
                        idx = getattr(tc, "index", 0) or 0
                        entry = tool_calls_map.setdefault(
                            idx, {"id": "", "name": "", "arguments": []}
                        )
                        if getattr(tc, "id", None):
                            entry["id"] = tc.id
                        fn = getattr(tc, "function", None)
                        if fn is not None:
                            if getattr(fn, "name", None):
                                entry["name"] += fn.name
                            if getattr(fn, "arguments", None):
                                entry["arguments"].append(fn.arguments)

                if hasattr(st, "session_state"):
                    st.session_state["sop_working_model"] = mdl

                tool_calls = [
                    _ToolCallObj(
                        entry["id"] or f"call_{idx}",
                        entry["name"],
                        "".join(entry["arguments"]),
                    )
                    for idx, entry in sorted(tool_calls_map.items())
                ]
                return "".join(content_parts), tool_calls
            except Exception as exc:
                dernier_err = exc
                if _est_erreur_recuperable(exc):
                    continue
                raise
        if passe == 0:
            time.sleep(0.5)
    raise dernier_err


def _creer_completion(client, messages):
    """Appel synchrone préservant intégralement model_dump (ex: thought_signature Gemini)."""
    dernier_err = None
    modeles = _modeles_ordonnes()
    for passe in range(2):
        if passe == 1 and dernier_err is not None and "404" in str(dernier_err).lower():
            extra = [m for m in _decouvrir_modeles_gemini(client) if m not in modeles]
            if extra:
                modeles = modeles + extra
        for mdl in modeles:
            try:
                resp = client.chat.completions.create(
                    model=mdl,
                    messages=messages,
                    tools=[OUTIL, OUTIL_ONGLETS],
                )
                if hasattr(st, "session_state"):
                    st.session_state["sop_working_model"] = mdl
                return resp
            except Exception as exc:
                dernier_err = exc
                if _est_erreur_recuperable(exc):
                    continue
                raise
        if passe == 0:
            time.sleep(0.5)
    raise dernier_err


def _json_safe(obj):
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, float) and obj != obj:  # NaN
        return None
    if hasattr(obj, "item"):
        try:
            v = obj.item()
            return None if (isinstance(v, float) and v != v) else v
        except Exception:
            return str(obj)
    return obj


_MOIS_ALIAS = {
    "janvier": "jan", "fevrier": "fév", "février": "fév", "mars": "mar",
    "avril": "avr", "mai": "mai", "juin": "juin", "juillet": "juil",
    "aout": "août", "août": "août", "septembre": "sep", "octobre": "oct",
    "novembre": "nov", "decembre": "déc", "décembre": "déc",
}


def _build_quick_summary(tabs_context):
    """Extrait un mini-résumé JSON valide des KPIs et synthèses mensuelles pour répondre en 1 appel."""
    if not isinstance(tabs_context, dict) or not tabs_context:
        return ""
    compact = {}
    if "filtres_actifs" in tabs_context:
        compact["filtres_actifs"] = tabs_context["filtres_actifs"]
    if "previsions_mensuelles_2027" in tabs_context:
        compact["previsions_mensuelles_2027"] = tabs_context["previsions_mensuelles_2027"]
    if isinstance(tabs_context.get("budget_objectif_2027"), dict):
        bo = tabs_context["budget_objectif_2027"]
        bo_c = {k: v for k, v in bo.items() if not isinstance(v, list)}
        if isinstance(bo.get("synthese_mensuelle"), list):
            bo_c["mensuel"] = [
                {
                    "Mois": r.get("Mois"),
                    "Budget_hl": r.get("Budget (hl)"),
                    "Prev_hl": r.get("Prévision (hl)"),
                    "Obj_hl": r.get("Objectif (hl)"),
                }
                for r in bo["synthese_mensuelle"]
            ]
        compact["budget_objectif_2027"] = bo_c
    if isinstance(tabs_context.get("heijunka"), dict):
        hj = tabs_context["heijunka"]
        compact["heijunka"] = {k: v for k, v in hj.items() if not isinstance(v, list)}
    if isinstance(tabs_context.get("mix_segment_marque"), dict):
        mx = tabs_context["mix_segment_marque"]
        if isinstance(mx.get("segments"), list):
            compact["mix_segments"] = [
                {"Segment": s.get("Segment"), "Prev_2027_hl": s.get("Prev_2027_hl"), "Part_%": s.get("Part_Global_2027_%")}
                for s in mx["segments"][:10]
            ]
    if isinstance(tabs_context.get("contraintes_2027"), list):
        compact["nb_contraintes_2027"] = len(tabs_context["contraintes_2027"])
    if not compact:
        return ""
    return json.dumps(_json_safe(compact), ensure_ascii=False)


def _consulter_onglet(tabs_context, onglet="tout", filtre_texte=""):
    ctx = tabs_context if isinstance(tabs_context, dict) else {}
    if not ctx:
        return {"info": "Aucun contexte d'onglet disponible pour le moment."}

    ft_raw = str(filtre_texte or "").strip().lower()
    ft = _MOIS_ALIAS.get(ft_raw, ft_raw)

    def _filtrer_liste(items, limit=30):
        if not isinstance(items, list):
            return items
        if ft:
            items = [
                it for it in items
                if ft in json.dumps(_json_safe(it), ensure_ascii=False).lower()
            ]
        return items[:limit]

    if onglet == "tout":
        resume = {}
        for k, v in ctx.items():
            if isinstance(v, dict):
                sub = {}
                for sk, sv in v.items():
                    if isinstance(sv, list):
                        sub[sk] = _filtrer_liste(sv, limit=12)
                    else:
                        sub[sk] = sv
                resume[k] = sub
            elif isinstance(v, list):
                resume[k] = _filtrer_liste(v, limit=15)
            else:
                resume[k] = v
        return _json_safe(resume)

    if onglet not in ctx:
        return {
            "info": f"Onglet '{onglet}' non encore calculé ou vide.",
            "onglets_disponibles": list(ctx.keys()),
        }

    section = ctx[onglet]
    if isinstance(section, dict):
        out = {}
        for sk, sv in section.items():
            out[sk] = _filtrer_liste(sv, limit=40) if isinstance(sv, list) else sv
        return _json_safe(out)
    if isinstance(section, list):
        return _json_safe(_filtrer_liste(section, limit=40))
    return _json_safe(section)


def _repondre(client, historique, df, tabs_context=None, on_token=None):
    ctx = tabs_context if tabs_context is not None else st.session_state.get("sop_tabs_context", {})
    dispo = list(ctx.keys()) if isinstance(ctx, dict) else []
    sys_msg = SYSTEME
    if dispo:
        sys_msg += f" Onglets actuellement chargés : {', '.join(dispo)}."
    quick = _build_quick_summary(ctx)
    if quick:
        sys_msg += f" Résumé en direct des onglets : {quick}"

    hist_clean = [
        {"role": m["role"], "content": str(m.get("content") or "")}
        for m in historique[-7:]
        if m.get("role") in ("user", "assistant")
    ]
    messages = [{"role": "system", "content": sys_msg}] + hist_clean
    resultats = []
    for _ in range(6):
        msg = _creer_completion(client, messages).choices[0].message
        if not getattr(msg, "tool_calls", None):
            texte_final = msg.content or "Pas de réponse, reformulez."
            if on_token is not None:
                on_token(texte_final)
            return texte_final, resultats
        messages.append(msg.model_dump(exclude_none=True))
        for appel in msg.tool_calls:
            try:
                args = json.loads(appel.function.arguments or "{}")
                if appel.function.name == "consulter_onglet":
                    sortie = _consulter_onglet(ctx, **args)
                else:
                    sortie = analyser(df, **args)
            except Exception as exc:
                sortie = {"erreur": str(exc)}
            sortie = _json_safe(sortie)
            resultats.append(sortie)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": appel.id,
                    "content": json.dumps(sortie, ensure_ascii=False),
                }
            )
    return "Question trop complexe : découpez-la.", resultats


def _executer_question(question, historique, df_view, cle, tabs_context=None, on_token=None):
    client = _get_openai_client(cle)
    texte, resultats = _repondre(
        client,
        historique + [{"role": "user", "content": question}],
        df_view,
        tabs_context=tabs_context,
        on_token=on_token,
    )
    historique.append({"role": "user", "content": question})
    historique.append({"role": "assistant", "content": texte, "resultats": resultats})


def _render_chatbot_impl(df_view, tabs_context=None):
    st.markdown(FLOATING_CHAT_CSS, unsafe_allow_html=True)
    is_open = st.session_state.setdefault("sop_chat_open", False)
    historique = st.session_state.setdefault("chat_sop_cloud", [])

    if not is_open:
        _av_b64_fab = _load_avatar_b64()
        if _av_b64_fab:
            st.markdown(
                f"""<style>
                .st-key-sop_chat_fab button {{
                    display: inline-flex !important;
                    align-items: center !important;
                    gap: 10px !important;
                    padding: 0.62rem 1.45rem 0.62rem 0.85rem !important;
                }}
                .st-key-sop_chat_fab button::before {{
                    content: "";
                    display: inline-block;
                    width: 32px;
                    height: 32px;
                    border-radius: 50%;
                    background-image: url("data:image/jpeg;base64,{_av_b64_fab}");
                    background-size: cover;
                    background-position: center top;
                    border: 1.5px solid #6EE7B7;
                    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
                    flex-shrink: 0;
                }}
                </style>""",
                unsafe_allow_html=True,
            )
            _fab_lbl = "Analyste S&OP"
        else:
            _fab_lbl = "💬 Analyste S&OP"
        if st.button(_fab_lbl, key="sop_chat_fab"):
            st.session_state["sop_chat_open"] = True
            st.session_state["sop_chat_minimized"] = False
            _rerun_fragment()
        return

    is_minimized = st.session_state.setdefault("sop_chat_minimized", False)
    if is_minimized:
        st.markdown(
            """<style>
            .st-key-sop_chat_window,
            [data-testid="stVerticalBlockBorderWrapper"]:has(.sop-chat-win-marker) {
                width: min(460px, calc(100vw - 44px)) !important;
                padding: 10px 14px !important;
            }
            </style>""",
            unsafe_allow_html=True,
        )

    try:
        fenetre = st.container(key="sop_chat_window")
    except TypeError:
        fenetre = st.container()

    with fenetre:
        st.markdown('<span class="sop-chat-win-marker"></span>', unsafe_allow_html=True)
        col_col, col_min, col_rst, col_ttl = st.columns([0.9, 0.9, 0.9, 6.3])
        with col_col:
            _col_ico = "▢" if is_minimized else "─"
            _col_help = "Agrandir la discussion" if is_minimized else "Réduire la discussion"
            if st.button(_col_ico, key="sop_chat_collapse", help=_col_help):
                st.session_state["sop_chat_minimized"] = not is_minimized
                _rerun_fragment()
        with col_min:
            if st.button("✕", key="sop_chat_minimize", help="Fermer"):
                st.session_state["sop_chat_open"] = False
                st.session_state["sop_chat_minimized"] = False
                _rerun_fragment()
        with col_rst:
            if st.button("↻", key="chat_cloud_reset", help="Nouvelle conversation"):
                historique.clear()
                _rerun_fragment()
        with col_ttl:
            _av_b64 = _load_avatar_b64()
            _av_html = (
                f'<img src="data:image/jpeg;base64,{_av_b64}" class="sop-chat-avatar" alt="Analyste S&amp;OP" />'
                if _av_b64
                else ""
            )
            st.markdown(
                '<div class="sop-chat-top-row">'
                '<div>'
                '<div class="sop-chat-top-title">ANALYSTE S&amp;OP</div>'
                '<div class="sop-chat-top-sub">● En ligne</div>'
                '</div>'
                f'{_av_html}'
                '</div>',
                unsafe_allow_html=True,
            )

        if is_minimized:
            return

        cle = _cle_api()
        if not cle:
            st.warning("Ajoutez GEMINI_API_KEY dans les secrets Streamlit.")
            return
        try:
            import openai  # noqa: F401
        except ImportError:
            st.error("Installez le package : pip install openai")
            return

        zone = st.container(height=540, border=False)
        if not historique:
            zone.markdown(
                '<div class="sop-bubble-row bot"><div class="sop-bubble bot">'
                "Bonjour ! Je suis l'<strong>Analyste S&amp;OP</strong>. Posez-moi une question sur vos ventes 2026, ruptures ou prévisions 2027."
                '</div></div>',
                unsafe_allow_html=True,
            )
        for m in historique:
            role_cls = "user" if m["role"] == "user" else "bot"
            zone.markdown(
                f'<div class="sop-bubble-row {role_cls}"><div class="sop-bubble {role_cls}">'
                f'{_format_bubble_html(m["content"])}'
                f'</div></div>',
                unsafe_allow_html=True,
            )
        if historique and historique[-1].get("resultats"):
            with zone.expander("Vérifier les chiffres"):
                st.json(historique[-1]["resultats"])

        question_a_traiter = None
        if not historique:
            c_s1, c_s2 = st.columns(2)
            if c_s1.button(SUGGESTIONS[0], key="sop_sug_1", use_container_width=True):
                question_a_traiter = SUGGESTIONS[0]
            if c_s2.button(SUGGESTIONS[1], key="sop_sug_2", use_container_width=True):
                question_a_traiter = SUGGESTIONS[1]

        with st.form("sop_chat_form", clear_on_submit=True, border=False):
            col_inp, col_btn = st.columns([5.8, 0.8])
            saisie = col_inp.text_area(
                "Message",
                placeholder="Écrivez votre message... (Ctrl+Entrée ou ➤ pour envoyer)",
                label_visibility="collapsed",
                height=68,
                key="sop_chat_text_input",
            )
            envoye = col_btn.form_submit_button("➤", use_container_width=True)
            if envoye and saisie and saisie.strip():
                question_a_traiter = saisie.strip()

        if question_a_traiter:
            zone.markdown(
                f'<div class="sop-bubble-row user"><div class="sop-bubble user">'
                f'{_format_bubble_html(question_a_traiter)}'
                f'</div></div>',
                unsafe_allow_html=True,
            )
            stream_slot = zone.empty()
            stream_slot.markdown(
                '<div class="sop-bubble-row bot"><div class="sop-bubble bot">'
                '<em>Analyse en cours…</em>'
                '</div></div>',
                unsafe_allow_html=True,
            )

            def _on_token(partial_text):
                stream_slot.markdown(
                    f'<div class="sop-bubble-row bot"><div class="sop-bubble bot">'
                    f'{_format_bubble_html(partial_text)} ▌'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )

            try:
                _executer_question(
                    question_a_traiter,
                    historique,
                    df_view,
                    cle,
                    tabs_context=tabs_context,
                    on_token=_on_token,
                )
                _rerun_fragment()
            except Exception as exc:
                stream_slot.empty()
                msg_err = str(exc).lower()
                if "503" in msg_err or "unavailable" in msg_err or "overloaded" in msg_err:
                    st.warning(
                        "Les serveurs gratuits Google Gemini sont temporairement saturés (erreur 503). "
                        "Réessayez dans quelques secondes."
                    )
                elif "429" in msg_err or "resource_exhausted" in msg_err:
                    st.warning(
                        "Quota gratuit temporairement atteint (erreur 429). "
                        "Patientez quelques secondes avant de relancer."
                    )
                else:
                    st.error(f"Erreur API : {exc}")


if hasattr(st, "fragment"):
    _render_chatbot_fragment = st.fragment(_render_chatbot_impl)
else:
    _render_chatbot_fragment = _render_chatbot_impl


def render_chatbot(df_view, tabs_context=None):
    return _render_chatbot_fragment(df_view, tabs_context=tabs_context)
