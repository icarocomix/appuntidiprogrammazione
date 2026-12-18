"""
Percorsi condivisi da tutti gli script (solo libreria standard).

La radice del repository contiene il sito Jekyll; gli script stanno in `script/`
(solo codice) e tutti i dati di lavoro stanno in `lavoro/`, esclusa dal build:

    lavoro/input/   materiale di partenza scritto a mano o scaricato (versionato, video esclusi)
    lavoro/output/  risultati rigenerabili degli script (non versionato)
    lavoro/stato/   file piccoli che ricordano cosa è già stato fatto (versionato)
    lavoro/cache/   risultati intermedi costosi da ricalcolare (non versionato)
    lavoro/log/     log delle esecuzioni (non versionato)
    lavoro/privato/ accesso a Instagram (mai versionato)

Uno script in una sottocartella di `script/` lo importa aggiungendo `script/` a
sys.path; il menu lo fa già tramite PYTHONPATH.
"""

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent

# Collection del sito Jekyll
ARTICOLI_DIR = REPO_ROOT / "_articoli"
LIBRI_DIR = REPO_ROOT / "_libri"

LAVORO_DIR = REPO_ROOT / "lavoro"

INPUT_DIR = LAVORO_DIR / "input"
LIBRI_TESTI_DIR = INPUT_DIR / "libri"                  # testo completo dei libri (.txt)
INFOGRAFICHE_INPUT_DIR = INPUT_DIR / "infografiche"    # JSON scritti a mano per mind map e cheatsheet
VIDEO_INPUT_DIR = INPUT_DIR / "video"                  # file audio/video locali da trascrivere

OUTPUT_DIR = LAVORO_DIR / "output"
NOTIZIE_DIR = OUTPUT_DIR / "notizie"                   # genera_notizie.py: <data>-<slug>/<data>-<slug>.md + slide
LIBRI_OUTPUT_DIR = OUTPUT_DIR / "libri"                # libri_generator_llm.py: <libro>/review.md, mindmap.json, cheatsheet.json
INFOGRAFICHE_OUTPUT_DIR = OUTPUT_DIR / "infografiche"  # mind map e tabelle: <nome>/
KNOWLEDGE_MAP_DIR = OUTPUT_DIR / "knowledge_map"       # grafi HTML dell'app Streamlit
TRASCRIZIONI_DIR = OUTPUT_DIR / "trascrizioni"         # testi dei video
INSTAGRAM_DIR = OUTPUT_DIR / "instagram"               # caroselli preparati a mano: <data>_<slug>/01.png… + caption.txt
ARTICOLI_RIFORMATTATI_DIR = OUTPUT_DIR / "articoli_riformattati"  # formatta_codice_articoli.py
DEBUG_DIR = OUTPUT_DIR / "debug"                       # debug_formatter.py
ARCHIVIO_DIR = OUTPUT_DIR / "archivio"                 # output di versioni precedenti degli script

STATO_DIR = LAVORO_DIR / "stato"
INSTAGRAM_PUBBLICATI_JSON = STATO_DIR / "instagram_pubblicati.json"  # caroselli già pubblicati, relativo alla radice
NOTIZIE_ELABORATE_JSON = STATO_DIR / "notizie_elaborate.json"   # URL → .md, relativo alla radice del repo
YOUTUBE_STORICO_JSON = STATO_DIR / "youtube_storico.json"       # ultimo video trascritto per canale
TAG_CACHE_JSON = STATO_DIR / "tag_cache.json"
TOP_TAGS_TXT = STATO_DIR / "top_tags.txt"

CACHE_DIR = LAVORO_DIR / "cache"
CACHE_INSTAGRAM_DIR = CACHE_DIR / "instagram"          # slide convertite in JPEG prima del caricamento
CACHE_LIBRI_DIR = CACHE_DIR / "libri"                  # riassunti dei blocchi di testo: <libro>/summary_chunk_N.txt

LOG_DIR = LAVORO_DIR / "log"

PRIVATO_DIR = LAVORO_DIR / "privato"
INSTAGRAM_CONFIG_JSON = PRIVATO_DIR / "instagram.json"  # token dell'API di Instagram e id dell'account


def relativo(path) -> str:
    """Percorso relativo alla radice del repo in formato POSIX (assoluto se è fuori dal repo).

    È la forma usata nei file di stato (notizie elaborate, caroselli pubblicati), così restano
    validi qualunque sia la cartella corrente o la posizione del clone."""
    p = Path(path).resolve()
    try:
        return p.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(p)


def assoluto(path) -> Path:
    """Inverso di `relativo`: risolvo un percorso dei file di stato rispetto alla radice del repo."""
    p = Path(path)
    return p if p.is_absolute() else REPO_ROOT / p
