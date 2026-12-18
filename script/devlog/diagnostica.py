"""
Verifica dell'ambiente: Ollama e modelli, librerie Python, strumenti esterni.

Gli script del progetto falliscono spesso a metà lavoro per una dipendenza mancante
(modello Ollama non scaricato, Chromium di Playwright assente, ffmpeg): controllo tutto
prima, in un colpo solo.
"""

import importlib.util
import json
import os
import shutil
import urllib.request
from pathlib import Path

from . import core

OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")

# Modelli richiesti dagli script, con l'uso che ne fanno
MODELLI = {
    "qwen2.5-coder": "genera_notizie.py (filtro, slide, front matter)",
    "mistral": "genera_notizie.py (scrittura articolo)",
    "qwen2.5-coder:3b": "genera_tags.py, sostituisci_tags.py, code_formatter.py",
    "gemma2": "libri_generator_llm.py (fallback locale)",
}

# Librerie Python: modulo importabile → dove serve
LIBRERIE = {
    "requests": "notizie, tag",
    "bs4": "notizie (beautifulsoup4)",
    "ollama": "notizie",
    "yt_dlp": "notizie, video",
    "whisper": "notizie (openai-whisper)",
    "faster_whisper": "video_to_text",
    "tqdm": "video_to_text",
    "feedparser": "youtube_updater",
    "playwright": "slide, caroselli, tabelle",
    "yaml": "carosello codice (pyyaml)",
    "jinja2": "tabella riassuntiva",
    "matplotlib": "mind map PNG",
    "openai": "recensioni libri (client OpenRouter/Ollama)",
    "streamlit": "Knowledge Mapper",
    "pyvis": "Knowledge Mapper",
    "networkx": "Knowledge Mapper",
    "community": "Knowledge Mapper (python-louvain)",
    "langchain_community": "Knowledge Mapper",
    "pdfplumber": "Knowledge Mapper (PDF)",
    "PIL": "pubblicazione Instagram (conversione in JPEG, pillow)",
}

STRUMENTI = {
    "ollama": "LLM locali",
    "npx": "Prettier e CMS Decap",
    "ffmpeg": "estrazione audio da video",
    "bundle": "anteprima Jekyll",
    "git": "pubblicazione",
}


def modelli_installati() -> list[str] | None:
    """Elenco dei modelli Ollama, o None se il server non risponde."""
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=3) as resp:
            data = json.load(resp)
        return [m.get("name", "") for m in data.get("models", [])]
    except (OSError, ValueError):
        return None


def ollama_attivo() -> bool:
    return modelli_installati() is not None


def _presente(modello: str, installati: list[str]) -> bool:
    # "mistral" è soddisfatto da "mistral:latest"; "qwen2.5-coder:3b" richiede quel tag preciso
    if ":" in modello:
        return modello in installati
    return any(m == modello or m == f"{modello}:latest" for m in installati)


def richiedi_modelli(modelli: list[str]) -> bool:
    """Verifico che Ollama sia attivo e abbia i modelli indicati prima di lanciare uno script."""
    installati = modelli_installati()
    if installati is None:
        core.error(f"Ollama non risponde su {OLLAMA_URL}: avvialo con 'ollama serve' (o il servizio di sistema).")
        return False
    mancanti = [m for m in modelli if not _presente(m, installati)]
    if mancanti:
        core.error("Modelli Ollama mancanti: " + ", ".join(mancanti))
        core.info("Scaricali con: " + " && ".join(f"ollama pull {m}" for m in mancanti))
        return False
    return True


def _chromium_playwright() -> bool:
    cache = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", Path.home() / ".cache" / "ms-playwright"))
    return cache.is_dir() and any(cache.glob("chromium*"))


def controlla_ambiente() -> None:
    print(core.bold("\nInterprete Python"))
    print(f"  {core.PYTHON}")

    print(core.bold("\nOllama"))
    installati = modelli_installati()
    if installati is None:
        core.error(f"non risponde su {OLLAMA_URL}")
    else:
        core.ok(f"attivo ({len(installati)} modelli)")
        for m, uso in MODELLI.items():
            (core.ok if _presente(m, installati) else core.error)(f"{m:<18} {core.dim(uso)}")

    print(core.bold("\nLibrerie Python"))
    for mod, uso in LIBRERIE.items():
        (core.ok if importlib.util.find_spec(mod) else core.error)(f"{mod:<20} {core.dim(uso)}")
    (core.ok if _chromium_playwright() else core.error)(
        f"{'chromium (playwright)':<20} {core.dim('se manca: python3 -m playwright install chromium')}")

    print(core.bold("\nStrumenti"))
    for tool, uso in STRUMENTI.items():
        (core.ok if shutil.which(tool) else core.error)(f"{tool:<20} {core.dim(uso)}")
    plugin = core.REPO_ROOT / "node_modules" / "prettier-plugin-java"
    (core.ok if plugin.is_dir() else core.error)(f"{'prettier-plugin-java':<20} {core.dim('npm install nella radice del repo')}")

    print(core.bold("\nVariabili d'ambiente (facoltative)"))
    for var, uso in (("OPENROUTER_API_KEY", "recensioni libri con modelli remoti; senza, solo Ollama"),):
        stato = core.green("impostata") if os.environ.get(var) else core.dim("non impostata")
        print(f"  {var:<20} {stato}  {core.dim(uso)}")

    print(core.bold("\nInstagram"))
    # Controllo solo la presenza della configurazione: la verifica del token passa dalla rete (voce 5.3)
    configurato = core.INSTAGRAM_CONFIG_JSON.is_file() and core.INSTAGRAM_CONFIG_JSON.stat().st_size > 0
    (core.ok if configurato else core.warn)(
        f"{'accesso API':<20} {core.dim('configurato' if configurato else 'non configurato: Instagram › Configura l’accesso')}")
