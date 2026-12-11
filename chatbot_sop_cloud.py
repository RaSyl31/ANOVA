"""Assistant S&OP via l'API gratuite Google Gemini. Réutilise les calculs de chatbot_sop.py."""
import json
import os

import streamlit as st

from chatbot_sop import TOOL, analyser

MODEL = "gemini-3.8-flash"
FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-2.5-flash")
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
    "Tu es un analyste S&OP. Réponds brièvement en français, avec les unités. "
    "Appelle toujours l'outil pour obtenir un chiffre et n'en invente aucun."
)


def _cle_api():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.getenv("GEMINI_API_KEY")


def _creer_completion(client, messages):
    dernier_err = None
    for mdl in (MODEL, *FALLBACK_MODELS):
        try:
            return client.chat.completions.create(
                model=mdl,
                messages=messages,
                tools=[OUTIL],
            )
        except Exception as exc:
            dernier_err = exc
            msg_err = str(exc).lower()
            if "404" in msg_err or "not found" in msg_err or "not supported" in msg_err:
                continue
            raise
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


def render_chatbot(df_view):
    st.subheader("Assistant S&OP")
    cle = _cle_api()
    if not cle:
        st.warning("Ajoutez GEMINI_API_KEY dans les secrets Streamlit.")
        return
    try:
        from openai import OpenAI
    except ImportError:
        st.error("Installez le package : pip install openai")
        return

    historique = st.session_state.setdefault("chat_sop_cloud", [])
    if st.button("Effacer la conversation", key="chat_cloud_reset"):
        historique.clear()
    zone = st.container(height=450)
    for m in historique:
        zone.chat_message(m["role"]).markdown(m["content"])

    question = st.chat_input("Ex. : Top 5 SKU en rupture à Tamatave ?", key="chat_cloud_input")
    if not question:
        return
    zone.chat_message("user").markdown(question)
    try:
        with st.spinner("Analyse en cours…"):
            texte, resultats = _repondre(
                OpenAI(base_url=GEMINI_OPENAI_BASE_URL, api_key=cle),
                historique + [{"role": "user", "content": question}],
                df_view,
            )
    except Exception as exc:
        st.error(f"Erreur API : {exc}")
        return
    historique += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": texte},
    ]
    bulle = zone.chat_message("assistant")
    bulle.markdown(texte)
    if resultats:
        bulle.expander("Vérifier les chiffres").json(resultats)
