# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Perimetro del progetto (vincolo)

- Progetto personale e privato, indipendente dai progetti di lavoro Java/JS/Flutter (piattaforma Daisy, ecc.): le convenzioni di quei progetti non si applicano qui.
- Ogni file creato o modificato deve stare dentro questa directory. Non scrivere nel `CLAUDE.md` globale (`~/.claude/CLAUDE.md`), nella memoria di Claude Code sotto `~/.claude/` o in qualunque altro percorso esterno: regole e note di questo progetto vanno solo in questo file.

## Panoramica

Il repository contiene tre cose distinte che condividono la stessa radice:

1. **Il blog "DevLog"** — sito Jekyll statico pubblicato su GitHub Pages (`https://icarocomix.github.io/appuntidiprogrammazione/`, `baseurl: /appuntidiprogrammazione`). Contenuti in italiano.
2. **`script/`** — una raccolta di script Python locali (non eseguiti in CI) che generano contenuti per il blog e per i social usando LLM locali via **Ollama** (`mistral`, `qwen2.5-coder`) e formattatori Node (`prettier` + `prettier-plugin-java`, `sql-formatter`). Contiene solo codice.
3. **`lavoro/`** — tutti i dati degli script, esclusa dal build Jekyll come `script/`.

### Cartella `lavoro/` e `script/percorsi.py`

Ogni percorso di dati è definito una sola volta in `script/percorsi.py`, che gli script importano: **nessuno script dipende più dalla cartella corrente**, e nessun dato va scritto dentro `script/`. Un nuovo script che legge o scrive dati aggiunge `script/` a `sys.path`, importa `percorsi` e, se serve, vi aggiunge una costante.

- `lavoro/input/` (versionato, tranne `video/`): `libri/` (testi `.txt`), `infografiche/` (JSON scritti a mano), `video/`.
- `lavoro/output/` (non versionato, rigenerabile): `notizie/`, `libri/<libro>/`, `infografiche/<nome>/`, `knowledge_map/`, `trascrizioni/`, `instagram/`, `articoli_riformattati/`, `archivio/` (output di versioni precedenti).
- `lavoro/stato/` (versionato): `instagram_pubblicati.json` (caroselli già pubblicati), `notizie_elaborate.json` (URL → `.md`, percorsi relativi alla radice), `youtube_storico.json`, `tag_cache.json`, `top_tags.txt`.
- `lavoro/cache/` e `lavoro/log/` (non versionati): slide convertite in JPEG per Instagram (`cache/instagram/`), riassunti dei blocchi dei libri, log.
- `lavoro/privato/` (mai versionato): `instagram.json`, accesso all'API di Instagram.

Non esiste una suite di test né un linter configurato (`npm test` è il placeholder di default).

## Comandi

```bash
# Punto di ingresso unico: menu che lancia ogni script dalla cartella giusta (vedi sotto)
python3 script/menu.py            # --debug per lo stack trace degli errori

# Anteprima locale del sito (come da README: server statico + Decap CMS locale)
python3 -m http.server 8000
npx decap-server            # CMS su http://0.0.0.0:8000/admin/#/

# Build Jekyll locale (come fa la CI)
bundle install
bundle exec jekyll serve    # oppure: bundle exec jekyll build

# Gli script girano con il python3 di sistema; le librerie sono nel sito utente (pip --user), torch in versione CPU: dopo un salto di versione di Python vanno reinstallate (vedi docs/strategia-contenuti-e-menu.md §9.5)
python3 script/articoli/genera_notizie.py [--date YYYY-MM-DD] [--dopo-ultima | --dal YYYY-MM-DD] [--regenerate] [--fix-frontmatter]
python3 script/articoli/genera_notizie.py --libri _libri/<file>.md

# App Streamlit di estrazione knowledge-graph / infografiche
cd script/infografica && streamlit run app.py

# Pubblicazione: deploy.sh (solo da main, si ferma se non ci sono modifiche) fa add + commit "nuovi articoli" + push
./deploy.sh
```

La strategia d'uso, lo stato di ogni flusso e i limiti noti sono in `docs/strategia-contenuti-e-menu.md`; la pubblicazione su Instagram in `docs/pubblicazione-instagram-api.md`. `manuale_script.md`, `INSTAGRAM_SETUP.md` e il README descrivono una struttura precedente (es. `avvia_generazione_notizie.sh` non esiste).

## Architettura del sito

- **Interfaccia «Linee»** (decisioni in `docs/interfaccia-sito.md`): mappa di linee (tecnologie, `_data/linee.yml`) e stazioni (serie, un file per ciascuna in `_serie/`, pubblicate in `/serie/<chiave>/`). La homepage è `index.html` + `_includes/mappa.html`; `post`, `code` e `libro` rimandano tutti a `_layouts/nota.html`; stile e script in `assets/css/linee.css` e `assets/js/linee.js`; la ricerca usa `indice.json`. Solo Liquid: il gem `github-pages` ignora i plugin personalizzati.
- **Campo `serie`**: ogni articolo o libro deve avere `serie: "<chiave>"` con la `chiave` di un file di `_serie/`. Una stazione appare sulla mappa solo se ha note pubblicate; per una nuova servono il file in `_serie/` con le coordinate e la voce in `admin/config.yml`.
- **Slide dei libri**: dopo averne aggiunte in `_libri/<libro>/` eseguire `python3 script/libri/slide_sito.py`, che crea i JPEG in `assets/img/libri/`.
- Il layout precedente è in `docs/interfaccia-precedente/`.

- **Collection** (`_config.yml`), oltre a `serie`: `articoli` (`_articoli/`, permalink `/articoli/:title/`, layout di default `post`) e `libri` (`_libri/`, layout `libro`). Nomi file `YYYY-MM-DD-slug.md`.
- **Front matter articoli**: `layout` (`code` o `post`), `title`, `date`, `sintesi` (anteprima quando manca la frase «Problema:»), `tech`, `serie`, `tags`, `pdf_file` opzionale (risolto in `assets/pdf/<pdf_file>` dai layout). Il corpo segue di norma le sezioni `## Esigenza Reale`, `## Analisi Tecnica` (con **Problema:** / **Perché:**), `## Esempio Implementativo`: `_layouts/nota.html`, `_includes/problema.html` e diversi script (`formatta_articoli.py`, `formatta_codice_articoli.py`) fanno parsing di queste intestazioni, quindi vanno mantenute.
- **Il codice va nel corpo Markdown**, mai in una variabile YAML del front matter (altrimenti viene reso su una riga). Highlighting con kramdown GFM + Rouge.
- **Libri**: ogni `_libri/<data>-<nome>.md` (campi extra `autore`, `link`, `link_img`) può avere accanto una cartella omonima con le slide PNG generate.

### Pubblicazione programmata (importante)

`future: true` in `_config.yml` è **voluto**: Jekyll builda tutti i post, e il filtro sulla data avviene in `index.html`, `indice.json` e `_includes/serie-note.html` confrontando solo la stringa `YYYY-MM-DD` di `date` con `site.time`. Questo evita che un post datato con un'ora successiva a quella del build notturno venga escluso. Un articolo con data futura è quindi generato ma non elencato in homepage finché non arriva il giorno. Non cambiare `future` né sostituire il confronto con `post.date <= site.time`.

### CI (`.github/workflows/`)

- `jekyll.yml`: build + deploy su Pages ad ogni push su `main`.
- `daily-publish.yml`: build giornaliero alle 22:05 UTC (e su push) con deploy via `peaceiris/actions-gh-pages` — serve a far comparire i post programmati.
- I workflow `*.yml.old` (`ai-tagger`, `instagram`) sono **disattivati**; il README li descrive ancora come attivi. `.github/scripts/tagger.py` (tagging con Gemini, richiede `GEMINI_API_KEY`) resta solo come riferimento.

## Architettura degli script (`script/`)

### Menu (`script/menu.py` + pacchetto `script/devlog/`)

Solo libreria standard. `core.py` importa i percorsi dei dati da `percorsi.py`, aggiunge quelli delle cartelle del codice e contiene `run`/`run_python`, che lanciano ogni script con il `python3` corrente, la cartella di lavoro giusta e `script/` nel `PYTHONPATH`. `azioni.py` ha una funzione per voce, con i controlli preliminari (modelli Ollama tramite `diagnostica.richiedi_modelli`, conferma prima delle modifiche sul posto). `instagram.py` ha le voci di pubblicazione su Instagram. `app.py` definisce le sezioni. Per aggiungere uno script: una funzione in `azioni.py` e una `Voce` in `app.SEZIONI`; la cartella di lavoro va dichiarata esplicitamente nella chiamata.

### Instagram: convenzioni

- Niente calendario: si controllano le slide e si pubblica dal menu (Instagram › Pubblica le slide di una data). Il menu cerca le cartelle con nome `AAAA-MM-GG…` in `_articoli/`, `_libri/`, `lavoro/output/instagram/`, `lavoro/output/infografiche/` e `lavoro/output/notizie/` (a parità di nome vince la prima); un `caption.txt` nella cartella sostituisce la caption proposta dal `.md`.
- `script/pubblica_instagram.py` usa l'**API ufficiale** (Instagram API with Instagram Login: gratuita, richiede l'account professionale). L'API accetta solo URL pubblici di JPEG: le slide vengono convertite e caricate sul ramo `instagram-media` del repo (pubblico) con comandi git di basso livello (indice temporaneo + `commit-tree` + push), senza toccare `main`, l'indice o la cartella di lavoro; gli URL sono `raw.githubusercontent.com/<repo>/<commit>/…`.
- Il ramo `instagram-media` non va unito a `main`; i workflow filtrano su `main` e non partono.
- L'accesso dura 60 giorni e si rinnova da solo a ogni pubblicazione se ha più di 7 giorni; se scade si rigenera dalla dashboard dell'app Meta (Instagram › Configura l'accesso).
- Le slide possono chiamarsi `1.png`, `slide_1.png` o `slide_01.png` a seconda dello script: vanno sempre ordinate per numero (`core.natural_key`), mai in ordine alfabetico.

### Singoli script

- `articoli/`: pipeline di contenuti. `genera_notizie.py` fa scraping di fonti tech, trascrizione, riscrittura con Ollama e rendering di slide/caroselli (Playwright), con lo stato delle URL già elaborate in `lavoro/stato/notizie_elaborate.json`; `genera_tags.py`/`sostituisci_tags.py` gestiscono i tag. `generazione_slide/` ha un proprio `package.json`/`node_modules`.
- `code_formatter.py` / `debug_formatter.py`: formattazione multi-linguaggio del codice degli articoli (normalizzazione + `npx prettier` / `sql-formatter` + rifinitura Ollama).
- `infografica/`: app Streamlit con pipeline modulare `ingest` (loader + chunker) → `extract` (triple extractor LLM + `entity_resolver` per deduplicare entità) → `graph` (graph builder, cluster Louvain) → `visualization` (pyvis), orchestrata da `modules/pipeline_coordinator.py`. I chunk successivi ricevono come "anchor" le ultime entità estratte per mantenere coerenza cross-chunk; i risultati per chunk sono in cache su disco. Dettagli e note di tuning CPU-only in `logica.txt`.
- `libri/libri_generator_llm.py`: da `lavoro/input/libri/*.txt` genera `lavoro/output/libri/<nome>/review.md`, `mindmap.json` e `cheatsheet.json`. Usa OpenRouter se è impostata `OPENROUTER_API_KEY`, altrimenti Ollama.
- `mind_map/`:
  - `mind_map_generator.py` (v5) trasforma il JSON `{title, left[], right[]}` in un overview più una slide 1080x1080 per categoria;
  - `table_generator.py` + `template.html.j2` trasformano il JSON `{meta, cards[]}` in un PNG largo 1080; lo schema dei blocchi è validato da `validate_cards`, da tenere allineato a `render_cb` nel template.
  - L'output va in `lavoro/output/infografiche/<nome>/`; i JSON scritti a mano stanno in `lavoro/input/infografiche/`.
- `video_to_text/`: download (yt-dlp) e trascrizione (Whisper) di video, con output in `lavoro/output/trascrizioni/`.
- `pubblica_instagram.py`: `configura`, `verifica` (account e quota giornaliera), `pubblica <cartella> --caption-file <file> [--dry-run]`.

Gli articoli `layout: code` di `_articoli/` (programmati fino a 2027-09) vengono da una vecchia importazione da Excel, ora rimossa insieme ai suoi script e ai `.xlsx`: restano normali contenuti del blog.

`script/_obsoleti/` contiene versioni superate (vedi il suo README): non vanno usate né aggiornate.

