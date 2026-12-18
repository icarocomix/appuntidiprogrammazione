# app.py — sezione del bottone, aggiornata per ricevere
# la tupla (html_path, log_path) e offrire entrambi i download

import streamlit as st
import streamlit.components.v1 as components
import logging
import traceback
import tempfile
import os

from modules.pipeline_coordinator import PipelineCoordinator

st.set_page_config(page_title="Knowledge Mapper", layout="wide")
st.title("🧠 Local Knowledge Mapping Engine")

with st.sidebar:
    st.header("Configurazione")
    model_name = st.selectbox(
        "Modello LLM locale",
        [
            "mistral:7b-instruct-v0.3-q2_K",  # 2.7GB — più leggero, buon bilanciamento
            "mistral:latest",                  # 4.4GB — qualità migliore di estrazione
            "llama3:latest",                   # 4.7GB
            "gemma2:latest",                   # 5.4GB
            "qwen2.5-coder:latest",            # 4.7GB — orientato al codice, meno utile qui
            "llama3.2:3b",                     # 2.0GB — veloce ma qualità JSON bassa
            "qwen2.5-coder:3b",               # 1.9GB — sconsigliato per testo generico
        ],
        index=0
    )

uploaded_file = st.file_uploader(
    "Carica documento (PDF, Markdown o testo semplice)",
    type=["pdf", "md", "txt"]
)

if uploaded_file and st.button("🚀 Genera Mappa"):
    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=os.path.splitext(uploaded_file.name)[1]
    ) as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    progress_bar = st.progress(0)
    status_text = st.empty()

    def update_progress(value: float, message: str):
        progress_bar.progress(value)
        status_text.text(message)

    log_path = None
    try:
        coordinator = PipelineCoordinator(model_name=model_name)

        # run() restituisce ora una tupla
        html_path, log_path = coordinator.run(
            tmp_path,
            progress_callback=update_progress
        )

        st.success("Pipeline completata!")

        col1, col2 = st.columns(2)
        with col1:
            with open(html_path, "rb") as f:
                st.download_button("⬇️ Scarica mappa HTML", f, file_name="knowledge_map.html")
        with col2:
            with open(log_path, "rb") as f:
                st.download_button("📋 Scarica log pipeline", f, file_name="pipeline.log")

        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        components.html(html_content, height=800, scrolling=False)

    except Exception as e:
        st.error(f"Errore: {e}")
        st.code(traceback.format_exc(), language="text")

        # Offro il log anche in caso di errore: è lì che
        # si trova la causa reale del problema
        if log_path and os.path.exists(log_path):
            with open(log_path, "rb") as f:
                st.download_button("📋 Scarica log (debug)", f, file_name="pipeline_error.log")
    finally:
        os.unlink(tmp_path)