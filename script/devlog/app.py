"""
Struttura del menu e ciclo principale.

Le sezioni seguono l'ordine del flusso di lavoro: prima si raccolgono le fonti,
poi si producono articoli e recensioni, poi le immagini (caroselli e infografiche),
infine si pubblicano le slide su Instagram e il sito.
"""

import sys
from dataclasses import dataclass
from typing import Callable

from . import azioni, core, diagnostica, instagram


@dataclass
class Voce:
    titolo: str
    descrizione: str
    azione: Callable[[], None]


@dataclass
class Sezione:
    titolo: str
    descrizione: str
    voci: list[Voce]


GUIDA = """
FLUSSO CONSIGLIATO

  Notizie   1.1 Notizie dal web: genera articoli e slide e pubblica ogni notizia
            confermata in _articoli/<data>-<slug>/ (2.1 per ripubblicarne una a mano)

  Libri     3.1 Recensione da testo (.txt)  →  3.2 Pubblica recensione  →  3.3 Slide consigli di lettura
            →  4.1 Mind map + 4.2 Tabella riassuntiva (JSON generati al passo 3.1)

  Instagram controlla le slide nella cartella con la data, poi
            5.1 Pubblica le slide di una data (la prima volta: 5.2 Configura l'accesso)

  Sito      6.3 Pubblica il sito quando ci sono articoli nuovi

  Diagnostica (voce 7) prima di tutto se qualcosa non parte.

Documentazione completa: docs/strategia-contenuti-e-menu.md
"""


def guida() -> None:
    print(GUIDA)


SEZIONI = [
    Sezione("Raccolta fonti", "notizie dal web, trascrizione video", [
        Voce("Notizie dal web → blog e Instagram", "genera articoli e slide, pubblica nel blog, pianifica al venerdì", azioni.notizie_dal_web),
        Voce("Trascrivi un video", "URL YouTube o file locale → testo (faster-whisper)", azioni.trascrivi_video),
        Voce("Aggiorna canali YouTube seguiti", "trascrive i video nuovi dei feed configurati", azioni.aggiorna_canali_youtube),
    ]),
    Sezione("Blog: articoli", "pubblicazione nella collection _articoli/ e manutenzione", [
        Voce("Pubblica una notizia generata", "da lavoro/output/notizie/ a _articoli/ con le slide", azioni.pubblica_notizia),
        Voce("Carosello del codice", "slide del codice per gli articoli layout: code", azioni.carosello_codice),
        Voce("Uniforma Problema/Perché", "grassetto e spaziatura nell'Analisi Tecnica", azioni.formatta_problema_perche),
        Voce("Riformatta il codice degli articoli", "copie in lavoro/output/articoli_riformattati/", azioni.riformatta_codice),
        Voce("Genera tag suggeriti", "Ollama → tag_cache.json e top_tags.txt", azioni.genera_tag),
        Voce("Applica la whitelist dei tag", "riscrive i tags: degli articoli", azioni.applica_tag),
        Voce("Rigenera slide delle notizie", "genera_notizie.py --regenerate su lavoro/output/notizie/", azioni.rigenera_slide_notizie),
        Voce("Rigenera front matter delle notizie", "genera_notizie.py --fix-frontmatter", azioni.rigenera_frontmatter_notizie),
    ]),
    Sezione("Libri", "recensioni e slide consigli di lettura", [
        Voce("Recensione da testo del libro", "lavoro/input/libri/*.txt → review.md, mindmap.json, cheatsheet.json", azioni.recensione_da_testo),
        Voce("Pubblica una recensione", "review.md → _libri/<data>-<nome>.md", azioni.pubblica_recensione),
        Voce("Slide consigli di lettura", "copertina + titoli #### → _libri/<libro>/slide_NN.png", azioni.slide_libro),
    ]),
    Sezione("Infografiche", "mind map e tabelle riassuntive da JSON", [
        Voce("Mind map", "overview + una slide 1080x1080 per categoria", azioni.mind_map),
        Voce("Tabella riassuntiva (cheatsheet)", "card con tabelle, liste, tag → PNG largo 1080", azioni.tabella_riassuntiva),
        Voce("Knowledge Mapper (sperimentale)", "grafo dei concetti da PDF/testo, app Streamlit", azioni.knowledge_mapper),
    ]),
    Sezione("Instagram", "pubblicazione dei caroselli con l'API ufficiale", [
        Voce("Pubblica le slide di una data", "sceglie la cartella <data>-…, propone la caption e pubblica", instagram.pubblica),
        Voce("Configura l'accesso", "token dell'API di Instagram (una volta ogni 60 giorni al massimo)", instagram.configura),
        Voce("Verifica l'accesso", "account collegato, quota giornaliera, scadenza del token", instagram.verifica),
    ]),
    Sezione("Sito", "anteprima e pubblicazione su GitHub Pages", [
        Voce("Anteprima locale (Jekyll)", "bundle exec jekyll serve", azioni.anteprima_jekyll),
        Voce("CMS Decap locale", "npx decap-server + server statico su :8000", azioni.cms_locale),
        Voce("Pubblica il sito", "mostra le modifiche, poi deploy.sh", azioni.pubblica_sito),
    ]),
    Sezione("Diagnostica ambiente", "Ollama, modelli, librerie, strumenti", []),
    Sezione("Guida al flusso di lavoro", "l'ordine consigliato delle operazioni", []),
]

# Sezioni senza sottovoci: selezionarle esegue direttamente l'azione
AZIONI_DIRETTE = {
    "Diagnostica ambiente": diagnostica.controlla_ambiente,
    "Guida al flusso di lavoro": guida,
}


def _esegui(azione: Callable[[], None]) -> None:
    try:
        azione()
    except core.Annullato:
        core.warn("Operazione annullata.")
    except KeyboardInterrupt:
        print()
        core.warn("Operazione interrotta.")
    except Exception as e:  # noqa: BLE001 — il menu non deve chiudersi per un errore di una voce
        core.error(f"Errore imprevisto: {type(e).__name__}: {e}")
        if "--debug" in sys.argv:
            raise
    core.pause()


def _intestazione(titolo: str) -> None:
    print("\n" + core.bold(core.cyan(f"══ {titolo} ".ljust(64, "═"))))


def _leggi_scelta(prompt: str) -> str:
    try:
        return input(prompt).strip().lower()
    except EOFError:
        return "q"


def _menu_sezione(n: int, sezione: Sezione) -> bool:
    """Restituisco False se l'utente vuole uscire dal programma."""
    while True:
        _intestazione(f"{n}. {sezione.titolo}")
        for i, voce in enumerate(sezione.voci, start=1):
            print(f"  {core.bold(f'{n}.{i}'):>6}  {voce.titolo:<40} {core.dim(voce.descrizione)}")
        print(core.dim("\n  0 = indietro, q = esci"))
        scelta = _leggi_scelta("Scelta: ")
        if scelta in ("0", ""):
            return True
        if scelta == "q":
            return False
        # Accetto sia "3" sia "2.3" come scelta
        scelta = scelta.split(".")[-1]
        if scelta.isdigit() and 1 <= int(scelta) <= len(sezione.voci):
            voce = sezione.voci[int(scelta) - 1]
            _intestazione(voce.titolo)
            _esegui(voce.azione)
        else:
            core.warn("Scelta non valida.")


def main() -> None:
    while True:
        _intestazione("DevLog — appunti di programmazione")
        for n, sezione in enumerate(SEZIONI, start=1):
            print(f"  {core.bold(str(n)):>4}  {sezione.titolo:<30} {core.dim(sezione.descrizione)}")
        print(core.dim("\n  q = esci   ·   scorciatoie: 2.1, 5.2 …"))
        scelta = _leggi_scelta("Scelta: ")
        if scelta == "q":
            return
        parti = scelta.split(".")
        if not parti[0].isdigit() or not 1 <= int(parti[0]) <= len(SEZIONI):
            core.warn("Scelta non valida.")
            continue
        n = int(parti[0])
        sezione = SEZIONI[n - 1]
        if sezione.titolo in AZIONI_DIRETTE:
            _intestazione(sezione.titolo)
            _esegui(AZIONI_DIRETTE[sezione.titolo])
            continue
        # Scorciatoia "2.1": eseguo direttamente la voce, poi torno al menu della sezione
        if len(parti) == 2 and parti[1].isdigit() and 1 <= int(parti[1]) <= len(sezione.voci):
            voce = sezione.voci[int(parti[1]) - 1]
            _intestazione(voce.titolo)
            _esegui(voce.azione)
        if not _menu_sezione(n, sezione):
            return
