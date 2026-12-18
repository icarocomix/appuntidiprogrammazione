"""
Azioni del menu: ognuna sa quale script lanciare, con quali argomenti e da quale
cartella, e fa le verifiche preliminari che eviterebbero un errore a metà lavoro.
"""

import json
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from . import core
from .diagnostica import ollama_attivo, richiedi_modelli


# ---------------------------------------------------------------------------
# 1. Raccolta fonti
# ---------------------------------------------------------------------------
def notizie_dal_web() -> None:
    """Flusso completo delle notizie: generazione e pubblicazione nel blog, notizia per
    notizia; le slide restano in _articoli/<data>-<slug>/, pronte per Instagram."""
    if not richiedi_modelli(["qwen2.5-coder", "mistral"]):
        return
    giorno = core.ask_date("Data di sessione (nomi file e front matter)")
    # Di norma tengo solo le notizie uscite dall'ultima notizia già online (ramo main su GitHub):
    # lascio la scelta perché le notizie senza data di pubblicazione vengono scartate, e con
    # fonti che non la dichiarano può servire una raccolta senza filtro.
    dopo_ultima = core.confirm("Solo le notizie pubblicate dopo l'ultima già online nel blog?", True)
    argomenti = ["--date", giorno.isoformat()] + (["--dopo-ultima"] if dopo_ultima else [])
    # Fotografo le cartelle esistenti per riconoscere dopo solo quelle generate adesso
    # (genera_notizie.py salta le URL già in cache, quindi le vecchie restano uguali).
    prima = {d.resolve() for d in _notizie_generate()}
    core.info("Scarico le notizie, genero fino a 5 articoli con Ollama e le slide del carosello (può richiedere molti minuti).")
    code = core.run_python(core.ARTICOLI_SCRIPT_DIR / "genera_notizie.py", argomenti, cwd=core.ARTICOLI_SCRIPT_DIR)
    nuove = [d for d in _notizie_generate() if d.resolve() not in prima]
    if not nuove:
        if code != 0:
            core.error(f"genera_notizie.py è terminato con codice {code} senza produrre notizie.")
        elif dopo_ultima:
            core.warn("Nessuna notizia nuova: URL già elaborate, oppure nessuna notizia datata dopo l'ultima online "
                      "(il riepilogo finale di genera_notizie.py dice quante ne ha scartate e perché).")
        else:
            core.warn("Nessuna notizia nuova (le URL trovate erano già state elaborate).")
        return
    if code != 0:
        core.warn(f"genera_notizie.py è terminato con codice {code}: proseguo con le {len(nuove)} notizie prodotte.")

    core.info(f"{len(nuove)} notizie nuove: per ognuna chiedo conferma prima di pubblicarla nel blog.")
    pubblicate = 0
    for i, cartella in enumerate(nuove, start=1):
        print(core.bold(f"\n── Notizia {i}/{len(nuove)} ──"))
        if _pubblica(cartella) is not None:
            pubblicate += 1
    core.ok(f"Notizie pubblicate nel blog: {pubblicate}/{len(nuove)}.")
    if pubblicate:
        core.info("Saranno online dopo 'Sito › Pubblica il sito'.")
    core.info(f"Controlla le slide, poi 'Instagram › Pubblica le slide di una data' con la data {giorno.isoformat()}.")


def trascrivi_video() -> None:
    sorgente = core.ask("URL del video o percorso di un file audio/video locale")
    if sorgente.startswith(("http://", "https://")):
        # Per gli URL uso la versione che nomina il .txt con il titolo del video
        core.run_python(core.VIDEO_DIR / "video_download_to_text.py", [sorgente], cwd=core.VIDEO_DIR)
        core.info(f"Il testo è in {core.rel(core.TRASCRIZIONI_DIR)}/<titolo_del_video>.txt")
    else:
        path = Path(sorgente).expanduser().resolve()
        if not path.is_file():
            core.error(f"File non trovato: {path}")
            return
        core.run_python(core.VIDEO_DIR / "video_to_text.py", [str(path)], cwd=core.VIDEO_DIR)
        core.info(f"Il testo è in {core.rel(core.TRASCRIZIONI_DIR)}/{path.stem}.txt")


def aggiorna_canali_youtube() -> None:
    core.info("Controllo i feed dei canali in youtube_updater.py e trascrivo i video nuovi.")
    core.run_python(core.VIDEO_DIR / "youtube_updater.py", cwd=core.VIDEO_DIR)


# ---------------------------------------------------------------------------
# 2. Blog: articoli
# ---------------------------------------------------------------------------
def _notizie_generate() -> list[Path]:
    if not core.NOTIZIE_DIR.is_dir():
        return []
    return sorted((d for d in core.NOTIZIE_DIR.iterdir() if d.is_dir() and any(d.glob("*.md"))), reverse=True)


def pubblica_notizia() -> None:
    """Copio una notizia da lavoro/output/notizie/ nella collection _articoli/ (con le sue slide),
    passo che prima si faceva a mano."""
    cartelle = _notizie_generate()
    if not cartelle:
        core.warn(f"Nessuna notizia generata in {core.rel(core.NOTIZIE_DIR)}.")
        return
    cartella = core.choose("Notizia da pubblicare", cartelle, label=lambda d: d.name)
    if _pubblica(cartella) is not None:
        core.info("Per Instagram: 'Instagram › Pubblica le slide di una data'.")


def _pubblica(cartella: Path) -> Path | None:
    """Mostro la notizia e, se confermata, la copio in _articoli/ con le sue slide.
    Restituisco la cartella delle slide pubblicate, None se l'utente rinuncia."""
    md = sorted(cartella.glob("*.md"))[0]
    fm = core.read_front_matter(md)
    testo = md.read_text(encoding="utf-8")
    print(core.bold(f"\n{fm.get('title', md.stem)}") + core.dim(f"  ({fm.get('date', '?')}, tech: {fm.get('tech', '?')})"))
    print(core.dim(fm.get("link", "")))
    if "```markdown" in testo:
        core.warn("Il corpo contiene un blocco ```markdown: Jekyll lo mostrerebbe come codice. Correggi il file prima di pubblicare.")

    dest_md = core.ARTICOLI_DIR / md.name
    dest_slide = core.ARTICOLI_DIR / md.stem
    if dest_md.exists() and not core.confirm(f"{core.rel(dest_md)} esiste già: sovrascrivo?"):
        return None
    if not core.confirm(f"Copio l'articolo in {core.rel(dest_md)} e le slide in {core.rel(dest_slide)}/?", True):
        return None
    shutil.copy2(md, dest_md)
    slide = core.images_in(cartella)
    if slide:
        dest_slide.mkdir(exist_ok=True)
        for img in slide:
            shutil.copy2(img, dest_slide / img.name)
    core.ok(f"Articolo pubblicato nella collection ({len(slide)} slide copiate). Sarà online dopo 'Sito › Pubblica'.")
    return dest_slide


def carosello_codice() -> None:
    core.info("Rigenera le slide del codice per TUTTI gli articoli con layout: code (_articoli/<articolo>/slide_NN.png).")
    if core.confirm("Procedo? (circa 160 articoli, qualche minuto)", True):
        core.run_python(core.SCRIPT_DIR / "genera_carosello_codice.py", cwd=core.REPO_ROOT)


def formatta_problema_perche() -> None:
    core.info("Uniforma in grassetto 'Problema:' e 'Perché:' negli articoli con '## Analisi Tecnica'. Modifica i file sul posto.")
    if core.confirm("Procedo? (le modifiche restano verificabili con git diff)"):
        core.run_python(core.ARTICOLI_SCRIPT_DIR / "formatta_articoli.py", cwd=core.REPO_ROOT)


def riformatta_codice() -> None:
    core.info("Riformatta il primo blocco dopo '## Esempio Implementativo' e scrive le copie in lavoro/output/articoli_riformattati/ (gli originali non vengono toccati).")
    if core.confirm("Procedo?", True):
        core.run_python(core.ARTICOLI_SCRIPT_DIR / "formatta_codice_articoli.py", cwd=core.REPO_ROOT)


def genera_tag() -> None:
    if not richiedi_modelli(["qwen2.5-coder:3b"]):
        return
    core.info("Chiede a Ollama i tag di ogni articolo (cache in tag_cache.json) e scrive la classifica in top_tags.txt.")
    core.run_python(core.ARTICOLI_SCRIPT_DIR / "genera_tags.py", cwd=core.REPO_ROOT)


def applica_tag() -> None:
    if not core.TAG_CACHE_JSON.exists():
        core.warn("Prima esegui 'Genera tag suggeriti': manca tag_cache.json.")
        return
    core.warn("Riscrive la riga tags: di ogni articolo tenendo solo la whitelist di sostituisci_tags.py "
              "(tag come 'news', 'ai', 'jdk' verrebbero eliminati).")
    if core.confirm("Procedo?"):
        core.run_python(core.ARTICOLI_SCRIPT_DIR / "sostituisci_tags.py", cwd=core.REPO_ROOT)


def rigenera_slide_notizie() -> None:
    if richiedi_modelli(["qwen2.5-coder"]):
        core.run_python(core.ARTICOLI_SCRIPT_DIR / "genera_notizie.py", ["--regenerate"], cwd=core.ARTICOLI_SCRIPT_DIR)


def rigenera_frontmatter_notizie() -> None:
    if richiedi_modelli(["qwen2.5-coder"]):
        core.run_python(core.ARTICOLI_SCRIPT_DIR / "genera_notizie.py", ["--fix-frontmatter"], cwd=core.ARTICOLI_SCRIPT_DIR)


# ---------------------------------------------------------------------------
# 3. Libri
# ---------------------------------------------------------------------------
def recensione_da_testo() -> None:
    libri_txt = core.LIBRI_TESTI_DIR
    files = sorted(libri_txt.glob("*.txt"))
    core.info(f"Testi dei libri in {core.rel(libri_txt)}: {len(files)}")
    for f in files:
        stato = "già elaborato" if (core.LIBRI_OUTPUT_DIR / f.stem / "review.md").exists() else "da elaborare"
        print(f"   - {f.name}  {core.dim(stato)}")
    core.info(f"Per ogni testo genera review.md, mindmap.json e cheatsheet.json in {core.rel(core.LIBRI_OUTPUT_DIR)}/<nome>/.")
    core.info("Usa OpenRouter se OPENROUTER_API_KEY è impostata, altrimenti Ollama locale (gemma2, qwen2.5-coder).")
    if not files:
        core.warn("Copia prima il testo del libro (.txt) nella cartella indicata.")
        return
    args = ["--force"] if core.confirm("Rigenerare anche quelli già elaborati?") else []
    if core.confirm("Procedo?", True):
        core.run_python(core.LIBRI_SCRIPT_DIR / "libri_generator_llm.py", args, cwd=core.LIBRI_SCRIPT_DIR)


def pubblica_recensione() -> None:
    reviews = sorted(core.LIBRI_OUTPUT_DIR.glob("*/review.md"))
    if not reviews:
        core.warn(f"Nessuna review.md in {core.rel(core.LIBRI_OUTPUT_DIR)}/: genera prima la recensione.")
        return
    review = core.choose("Recensione da pubblicare", reviews, label=lambda p: p.parent.name)
    fm = core.read_front_matter(review)
    print(core.bold(f"\n{fm.get('title', '?')}") + f" di {fm.get('autore', '?')}")
    core.warn("Il testo è generato da un LLM: verifica autore, link Amazon e copertina prima di pubblicare.")
    giorno = core.ask_date("Data di pubblicazione", date.today())
    slug = core.ask("Nome del file (senza data)", core.slugify(fm.get("title", review.parent.name), "_"))
    dest = core.LIBRI_DIR / f"{giorno.isoformat()}-{slug}.md"
    if dest.exists() and not core.confirm(f"{core.rel(dest)} esiste già: sovrascrivo?"):
        return
    shutil.copy2(review, dest)
    core.ok(f"Recensione copiata in {core.rel(dest)}. Correggi il campo date: del front matter se diverso da {giorno}.")
    core.info("Poi: 'Libri › Slide consigli di lettura' e 'Infografiche' per mind map e tabella.")


def slide_libro() -> None:
    schede = sorted(core.LIBRI_DIR.glob("*.md"))
    if not schede:
        core.warn("Nessuna scheda libro in _libri/.")
        return
    scheda = core.choose("Libro", schede, label=lambda p: f"{p.stem}  ({core.read_front_matter(p).get('title', '')})")
    fm = core.read_front_matter(scheda)
    if not fm.get("autore"):
        core.warn("Il front matter non ha il campo 'autore': la copertina uscirà senza autore.")
    out = core.LIBRI_DIR / scheda.stem
    esistenti = core.images_in(out)
    # Le versioni precedenti dello script nominavano le slide slide_1.png, quella
    # attuale slide_01.png: senza pulizia la cartella conterrebbe entrambe le serie.
    if esistenti and core.confirm(f"Elimino le {len(esistenti)} slide esistenti in {core.rel(out)}/ prima di rigenerare?", True):
        for img in esistenti:
            img.unlink()
    core.run_python(core.ARTICOLI_SCRIPT_DIR / "genera_notizie.py", ["--libri", str(scheda)], cwd=core.REPO_ROOT)
    core.info(f"Slide in {core.rel(out)}/")


# ---------------------------------------------------------------------------
# 4. Infografiche
# ---------------------------------------------------------------------------
def _json_infografiche(tipo: str) -> list[Path]:
    """Cerco i JSON del tipo richiesto: 'mindmap' (chiavi left/right) o 'cheatsheet' (chiave cards)."""
    candidati = sorted(core.INFOGRAFICHE_INPUT_DIR.glob("*.json")) + sorted(core.LIBRI_OUTPUT_DIR.glob("*/*.json"))
    trovati = []
    for p in candidati:
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if tipo == "mindmap" and isinstance(data, dict) and ("left" in data or "right" in data):
            trovati.append(p)
        elif tipo == "cheatsheet" and isinstance(data, dict) and "cards" in data:
            trovati.append(p)
    return trovati


def _scegli_json(tipo: str) -> Path:
    trovati = _json_infografiche(tipo)
    extra = "oppure scrivi un percorso"
    core.info(f"JSON di tipo {tipo} trovati: {len(trovati)} ({extra} con 'altro')")
    scelta = core.choose("File JSON", [*trovati, "altro"], label=lambda p: p if isinstance(p, str) else core.rel(p))
    if scelta == "altro":
        scelta = Path(core.ask("Percorso del file JSON")).expanduser().resolve()
        if not scelta.is_file():
            core.error(f"File non trovato: {scelta}")
            raise core.Annullato()
    return scelta


def _nome_output(json_path: Path) -> str:
    # I JSON generati dai libri si chiamano tutti mindmap.json/cheatsheet.json:
    # uso il nome della cartella del libro per non sovrascrivere un libro con l'altro.
    if json_path.stem in ("mindmap", "cheatsheet"):
        return json_path.parent.name
    return json_path.stem


def mind_map() -> None:
    src = _scegli_json("mindmap")
    html = core.confirm("Formato HTML invece di PNG?")
    # Copio il JSON con un nome univoco in una cartella temporanea, perché
    # mind_map_generator.py usa il nome del file come nome della cartella di output.
    nome = _nome_output(src)
    with tempfile.TemporaryDirectory(prefix="devlog_mindmap_") as tmp:
        tmp_json = Path(tmp) / f"{nome}.json"
        shutil.copy2(src, tmp_json)
        args = [str(tmp_json), "--output-dir", str(core.INFOGRAFICHE_OUTPUT_DIR)] + (["--html"] if html else [])
        core.run_python(core.MIND_MAP_DIR / "mind_map_generator.py", args, cwd=core.MIND_MAP_DIR)
    core.info(f"overview = mappa completa (orizzontale); NN_*.png = una slide 1080x1080 per categoria, adatte al carosello.")


def tabella_riassuntiva() -> None:
    src = _scegli_json("cheatsheet")
    nome = _nome_output(src)
    out_dir = core.INFOGRAFICHE_OUTPUT_DIR / nome
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / (f"{nome}.png" if "cheatsheet" in nome else f"{nome}_cheatsheet.png")
    core.run_python(core.MIND_MAP_DIR / "table_generator.py", ["-i", str(src), "-o", str(out)], cwd=core.MIND_MAP_DIR)
    core.info("Larghezza 1080 px, altezza variabile: per Instagram serve un ritaglio 1080x1350 o più slide.")


def knowledge_mapper() -> None:
    core.warn("Sperimentale: con Ollama su CPU l'estrazione è lenta (minuti per blocco di testo) e produce un grafo HTML interattivo, non immagini.")
    if not ollama_attivo():
        core.error("Ollama non risponde su localhost:11434.")
        return
    core.info("Si apre nel browser; Ctrl+C qui per chiuderla.")
    core.run([core.PYTHON, "-m", "streamlit", "run", "app.py"], cwd=core.INFOGRAFICA_APP_DIR)


# ---------------------------------------------------------------------------
# 6. Sito
# ---------------------------------------------------------------------------
def anteprima_jekyll() -> None:
    if not (core.REPO_ROOT / "Gemfile.lock").exists():
        core.info("Prima esecuzione: installo le gem con bundle install.")
        if core.run(["bundle", "install"], cwd=core.REPO_ROOT) != 0:
            return
    core.info("Sito su http://127.0.0.1:4000/appuntidiprogrammazione/ — Ctrl+C per fermare.")
    core.run(["bundle", "exec", "jekyll", "serve"], cwd=core.REPO_ROOT)


def cms_locale() -> None:
    core.info("Avvio il CMS Decap: http://0.0.0.0:8000/admin/#/ — Ctrl+C per fermare.")
    decap = subprocess.Popen(["npx", "decap-server"], cwd=str(core.REPO_ROOT))
    try:
        core.run([core.PYTHON, "-m", "http.server", "8000"], cwd=core.REPO_ROOT)
    finally:
        decap.terminate()
        try:
            decap.wait(timeout=5)
        except subprocess.TimeoutExpired:
            decap.kill()


def pubblica_sito() -> None:
    code, stato = core.capture(["git", "status", "--short"])
    if not stato:
        core.ok("Nessuna modifica da pubblicare.")
        return
    righe = stato.splitlines()
    print(core.bold(f"\nModifiche ({len(righe)} file):"))
    for r in righe[:40]:
        print("  " + r)
    if len(righe) > 40:
        print(core.dim(f"  … altri {len(righe) - 40}"))
    # deploy.sh fa "git add .": avviso se finirebbero nel commit file pesanti non ancora tracciati
    # (anche dentro cartelle nuove, che git status mostra come una riga sola).
    _, nuovi = core.capture(["git", "ls-files", "--others", "--exclude-standard"])
    for nome in nuovi.splitlines():
        path = core.REPO_ROOT / nome
        if path.is_file() and path.stat().st_size > 20 * 1024 * 1024:
            core.warn(f"File nuovo oltre 20 MB che verrebbe committato: {nome} ({path.stat().st_size // (1024 * 1024)} MB)")
    core.warn("deploy.sh esegue git add . + commit 'nuovi articoli' + push su main: TUTTE le modifiche sopra vanno online.")
    if core.confirm("Pubblico?"):
        core.run(["bash", "deploy.sh"], cwd=core.REPO_ROOT)
