"""Assistant S&OP via l'API gratuite Google Gemini. Réutilise les calculs de chatbot_sop.py."""
import html
import json
import os
import re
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
    "Top agences 2027 ?",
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
    background: linear-gradient(135deg, #7A74D9 0%, #5F58C7 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.45) !important;
    border-radius: 999px !important;
    padding: 0.65rem 1.25rem !important;
    font-weight: 700 !important;
    font-size: 0.94rem !important;
    box-shadow: 0 12px 30px rgba(72, 66, 165, 0.42) !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
}
.st-key-sop_chat_fab button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 16px 34px rgba(72, 66, 165, 0.55) !important;
}

.st-key-sop_chat_window,
[data-testid="stVerticalBlockBorderWrapper"]:has(.sop-chat-win-marker) {
    position: fixed !important;
    bottom: 38px !important;
    right: 24px !important;
    width: 370px !important;
    max-width: calc(100vw - 28px) !important;
    z-index: 9999 !important;
    background: linear-gradient(180deg, #ECEFFF 0%, #E5EDFA 62%, #D7ECEA 100%) !important;
    border: 1px solid rgba(255, 255, 255, 0.85) !important;
    border-radius: 22px !important;
    padding: 12px 14px 12px 14px !important;
    box-shadow: 0 20px 50px rgba(15, 23, 42, 0.35) !important;
    color: #2E334D !important;
}

.st-key-sop_chat_window [data-testid="stHorizontalBlock"] button {
    border-radius: 999px !important;
}

.st-key-chat_cloud_reset button,
.st-key-sop_chat_minimize button {
    background: rgba(255, 255, 255, 0.88) !important;
    color: #5B57B5 !important;
    border: 1px solid rgba(91, 87, 181, 0.16) !important;
    border-radius: 50% !important;
    min-height: 30px !important;
    height: 30px !important;
    width: 30px !important;
    padding: 0 !important;
    font-weight: 700 !important;
    box-shadow: 0 2px 6px rgba(91, 87, 181, 0.12) !important;
}

.sop-chat-top-title {
    text-align: right;
    font-weight: 800;
    font-size: 0.96rem;
    letter-spacing: 0.03em;
    color: #5B57B5;
    padding-top: 4px;
    line-height: 1.2;
}

.sop-bubble-row {
    display: flex;
    width: 100%;
    margin: 7px 0;
}
.sop-bubble-row.bot {
    justify-content: flex-start;
}
.sop-bubble-row.user {
    justify-content: flex-end;
}
.sop-bubble {
    max-width: 84%;
    padding: 10px 14px;
    font-size: 0.88rem;
    line-height: 1.42;
    word-wrap: break-word;
    box-shadow: 0 3px 10px rgba(72, 66, 165, 0.09);
}
.sop-bubble.bot {
    background: rgba(255, 255, 255, 0.92);
    color: #313652;
    border-radius: 18px 18px 18px 4px;
}
.sop-bubble.user {
    background: linear-gradient(135deg, #7E78DF 0%, #6E67D6 100%);
    color: #FFFFFF;
    border-radius: 18px 18px 4px 18px;
}

.st-key-sop_sug_1 button,
.st-key-sop_sug_2 button {
    background: rgba(255, 255, 255, 0.78) !important;
    color: #5B57B5 !important;
    border: 1px solid rgba(122, 116, 217, 0.3) !important;
    border-radius: 999px !important;
    font-size: 0.78rem !important;
    padding: 0.25rem 0.65rem !important;
}

.st-key-sop_chat_window [data-testid="stForm"] {
    background: rgba(255, 255, 255, 0.62) !important;
    border-radius: 16px !important;
    padding: 4px 6px !important;
    border: 1px solid rgba(255, 255, 255, 0.8) !important;
}
.st-key-sop_chat_window input[type="text"] {
    background: rgba(255, 255, 255, 0.92) !important;
    color: #2E334D !important;
    border: none !important;
    border-radius: 12px !important;
    font-size: 0.88rem !important;
}
.st-key-sop_chat_window input[type="text"]::placeholder {
    color: #8B91AD !important;
}
.st-key-sop_chat_window [data-testid="stFormSubmitButton"] button {
    background: transparent !important;
    color: #5B57B5 !important;
    border: none !important;
    font-size: 1.1rem !important;
    font-weight: 700 !important;
}
.st-key-sop_chat_window [data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.75) !important;
    border-radius: 12px !important;
    border: 1px solid rgba(91, 87, 181, 0.16) !important;
    color: #2E334D !important;
}
</style>
"""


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
        col_min, col_rst, col_ttl = st.columns([1.1, 1.1, 6.2])
        with col_min:
            if st.button("✕", key="sop_chat_minimize", help="Fermer"):
                st.session_state["sop_chat_open"] = False
                st.rerun()
        with col_rst:
            if st.button("—", key="chat_cloud_reset", help="Nouvelle conversation"):
                historique.clear()
                st.rerun()
        with col_ttl:
            st.markdown('<div class="sop-chat-top-title">CHARGÉ S&amp;OP 😎</div>', unsafe_allow_html=True)

        cle = _cle_api()
        if not cle:
            st.warning("Ajoutez GEMINI_API_KEY dans les secrets Streamlit.")
            return
        try:
            import openai  # noqa: F401
        except ImportError:
            st.error("Installez le package : pip install openai")
            return

        zone = st.container(height=290, border=False)
        if not historique:
            zone.markdown(
                '<div class="sop-bubble-row bot"><div class="sop-bubble bot">'
                'Bonjour ! Je suis le <strong>Chargé S&amp;OP 😎</strong>. Comment puis-je vous aider ?'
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
            col_inp, col_btn = st.columns([5.3, 1.0])
            saisie = col_inp.text_input(
                "Message",
                placeholder="Écrivez votre message...",
                label_visibility="collapsed",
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
