"""Assistant S&OP via l'API gratuite Google Gemini. Réutilise les calculs de chatbot_sop.py."""
import json
import os
import time

import streamlit as st

from chatbot_sop import TOOL, analyser

MODEL = "gemini-3.8-flash"
FALLBACK_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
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
SYSTEME = (
    "Tu es le Chargé S&OP, un analyste S&OP expert. Réponds brièvement en français, avec les unités. "
    "Appelle toujours l'outil pour obtenir un chiffre et n'en invente aucun."
)

SUGGESTIONS = (
    "Top 5 ruptures 2026 ?",
    "Quelle agence a le plus de volume en 2027 ?",
)

FLOATING_CHAT_CSS = """
<style>
.st-key-sop_chat_fab {
    position: fixed !important;
    bottom: 38px !important;
    right: 24px !important;
    z-index: 9999 !important;
    width: auto !important;
}
.st-key-sop_chat_fab button {
    background: linear-gradient(135deg, #0B3B36 0%, #14534B 100%) !important;
    color: #F4F7F5 !important;
    border: 1px solid rgba(110, 231, 183, 0.48) !important;
    border-radius: 999px !important;
    padding: 0.62rem 1.2rem !important;
    font-weight: 700 !important;
    font-size: 0.94rem !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.48) !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
}
.st-key-sop_chat_fab button:hover {
    transform: translateY(-2px) !important;
    border-color: #6EE7B7 !important;
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.58) !important;
}

.st-key-sop_chat_window,
[data-testid="stVerticalBlockBorderWrapper"]:has(.sop-chat-win-marker) {
    position: fixed !important;
    bottom: 38px !important;
    right: 24px !important;
    width: 390px !important;
    max-width: calc(100vw - 28px) !important;
    z-index: 9999 !important;
    background: rgba(6, 30, 31, 0.97) !important;
    border: 1px solid rgba(110, 231, 183, 0.35) !important;
    border-radius: 16px !important;
    padding: 10px 12px 10px 12px !important;
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.62) !important;
    backdrop-filter: blur(10px) !important;
}

.sop-chat-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 2px 0 4px 0;
}
.sop-chat-avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: linear-gradient(135deg, #CE2424 0%, #991B1B 100%);
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.95rem;
    flex-shrink: 0;
    box-shadow: 0 2px 8px rgba(206, 36, 36, 0.4);
}
.sop-chat-title {
    font-weight: 700;
    font-size: 0.96rem;
    color: #F4F7F5;
    line-height: 1.15;
}
.sop-chat-status {
    font-size: 0.74rem;
    color: #6EE7B7;
    display: flex;
    align-items: center;
    gap: 5px;
    margin-top: 2px;
}
.sop-chat-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #22C55E;
    display: inline-block;
}
</style>
"""


def _cle_api():
    try:
        return st.secrets["GEMINI_API_KEY"].strip()
    except Exception:
        val = os.getenv("GEMINI_API_KEY")
        return val.strip() if val else val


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


def _creer_completion(client, messages):
    dernier_err = None
    modeles = (MODEL, *FALLBACK_MODELS)
    for passe in range(2):
        for mdl in modeles:
            try:
                return client.chat.completions.create(
                    model=mdl,
                    messages=messages,
                    tools=[OUTIL],
                )
            except Exception as exc:
                dernier_err = exc
                if _est_erreur_recuperable(exc):
                    continue
                raise
        if passe == 0:
            time.sleep(1.5)
    raise dernier_err


def _repondre(client, historique, df):
    messages = [{"role": "system", "content": SYSTEME}] + historique[-7:]
    resultats = []
    for _ in range(5):
        msg = _creer_completion(client, messages).choices[0].message
        if not msg.tool_calls:
            return msg.content or "Pas de réponse, reformulez.", resultats
        messages.append(msg.model_dump(exclude_none=True))
        for appel in msg.tool_calls:
            try:
                sortie = analyser(df, **json.loads(appel.function.arguments))
            except Exception as exc:
                sortie = {"erreur": str(exc)}
            resultats.append(sortie)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": appel.id,
                    "content": json.dumps(sortie, ensure_ascii=False),
                }
            )
    return "Question trop complexe : découpez-la.", resultats


def _executer_question(question, historique, df_view, cle):
    from openai import OpenAI

    texte, resultats = _repondre(
        OpenAI(base_url=GEMINI_OPENAI_BASE_URL, api_key=cle),
        historique + [{"role": "user", "content": question}],
        df_view,
    )
    historique.append({"role": "user", "content": question})
    historique.append({"role": "assistant", "content": texte, "resultats": resultats})


def render_chatbot(df_view):
    st.markdown(FLOATING_CHAT_CSS, unsafe_allow_html=True)
    is_open = st.session_state.setdefault("sop_chat_open", False)
    historique = st.session_state.setdefault("chat_sop_cloud", [])

    if not is_open:
        if st.button("💬 Chargé S&OP 😎", key="sop_chat_fab"):
            st.session_state["sop_chat_open"] = True
            st.rerun()
        return

    try:
        fenetre = st.container(key="sop_chat_window")
    except TypeError:
        fenetre = st.container()

    with fenetre:
        st.markdown('<span class="sop-chat-win-marker"></span>', unsafe_allow_html=True)
        col_hdr, col_rst, col_min = st.columns([6.5, 1.3, 1.3])
        with col_hdr:
            st.markdown(
                """
                <div class="sop-chat-header">
                    <div class="sop-chat-avatar">😎</div>
                    <div>
                        <div class="sop-chat-title">Chargé S&amp;OP 😎</div>
                        <div class="sop-chat-status"><span class="sop-chat-dot"></span>En ligne</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_rst:
            if st.button("↻", key="chat_cloud_reset", help="Nouvelle conversation"):
                historique.clear()
                st.rerun()
        with col_min:
            if st.button("—", key="sop_chat_minimize", help="Réduire"):
                st.session_state["sop_chat_open"] = False
                st.rerun()

        cle = _cle_api()
        if not cle:
            st.warning("Ajoutez GEMINI_API_KEY dans les secrets Streamlit.")
            return
        try:
            import openai  # noqa: F401
        except ImportError:
            st.error("Installez le package : pip install openai")
            return

        zone = st.container(height=290)
        if not historique:
            zone.chat_message("assistant").markdown(
                "Bonjour ! Je suis votre **Chargé S&OP 😎**. Posez-moi une question sur vos ventes 2026, ruptures ou prévisions 2027."
            )
        for m in historique:
            bulle = zone.chat_message(m["role"])
            bulle.markdown(m["content"])
            if m.get("resultats"):
                bulle.expander("Vérifier les chiffres").json(m["resultats"])

        question_a_traiter = None
        if not historique:
            c_s1, c_s2 = st.columns(2)
            if c_s1.button(SUGGESTIONS[0], key="sop_sug_1", use_container_width=True):
                question_a_traiter = SUGGESTIONS[0]
            if c_s2.button(SUGGESTIONS[1], key="sop_sug_2", use_container_width=True):
                question_a_traiter = SUGGESTIONS[1]

        with st.form("sop_chat_form", clear_on_submit=True, border=False):
            col_inp, col_btn = st.columns([5.2, 1.1])
            saisie = col_inp.text_input(
                "Message",
                placeholder="Posez votre question S&OP...",
                label_visibility="collapsed",
                key="sop_chat_text_input",
            )
            envoye = col_btn.form_submit_button("➤", use_container_width=True)
            if envoye and saisie and saisie.strip():
                question_a_traiter = saisie.strip()

        if question_a_traiter:
            zone.chat_message("user").markdown(question_a_traiter)
            try:
                with zone:
                    with st.spinner("Analyse en cours…"):
                        _executer_question(question_a_traiter, historique, df_view, cle)
                st.rerun()
            except Exception as exc:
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
