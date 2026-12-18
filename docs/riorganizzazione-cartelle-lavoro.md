# Riorganizzazione delle cartelle: codice in `script/`, dati in `lavoro/`

## 1. Obiettivo

Mettere ordine nella gerarchia delle cartelle prima di usare a regime il menu degli script. In particolare:
- separare il codice dai dati;
- tenere una sola copia di ogni input;
- distinguere lo stato da conservare dagli output rigenerabili;
- evitare che materiale di lavoro finisca sul sito pubblico.

Gli script che leggono o scrivono dati vanno adeguati alla nuova struttura.

## 2. Situazione di partenza

- **`script/` veniva pubblicata sul sito.** Non era tra le esclusioni di `_config.yml`, quindi il build di GitHub Pages copiava sul sito tutto ciò che vi era versionato: script, calendario Instagram, trascrizioni, cache del codice formattato e PNG delle mind map.
- **Gli Excel della serie tecnica esistevano in tre copie.** `articoli/excel_input/` era letta da `excel_to_articoli.py`, `articoli/generazione_slide/` da `generate_manuals_dark.py`, mentre `generazione_slide/originali/` conteneva versioni diverse. Le prime due erano identiche byte per byte, ma alla prima modifica i due flussi avrebbero letto dati diversi.
- **Lo stato era confuso con gli output.** La cache delle URL già elaborate (`articoli/output/processed_urls.json`) stava in una cartella ignorata da git e dall'aspetto "usa e getta": se cancellata, tutte le notizie sarebbero state rielaborate. Il calendario stava dentro una cartella di codice (`generazione_slide/`).
- **Gli output erano sparsi in nove posizioni** con nomi diversi (`output`, `_output`, `output_news`, `output_img`, `output_instagram`, …) e una cartella vuota residua. Le trascrizioni stavano accanto agli script, insieme a un video da 267 MB.
- **La politica di versionamento era incoerente.** Alcuni output erano versionati (PNG delle mind map, cache del codice, trascrizioni), altri no (slide Excel, notizie). Erano versionati anche file `.pyc`.
- **Molti script dipendevano dalla cartella corrente** (`output/`, `_articoli`, `cache_code`, `download_history.json`…): lanciati da un'altra cartella, scrivevano nel posto sbagliato.

## 3. Decisioni

- **Una cartella `lavoro/` alla radice, divisa per natura del contenuto:**
  - `input/`: materiale di partenza scritto a mano o scaricato;
  - `output/`: risultati rigenerabili;
  - `stato/`: file piccoli che ricordano cosa è già stato fatto;
  - `cache/`: intermedi costosi da ricalcolare;
  - `log/`.

  Alternative scartate:
  - cartelle `input/` e `output/` uniformi dentro ogni strumento: lascia dati e codice mescolati e lo stato sparso;
  - solo correzioni puntuali senza spostamenti: non risolve la dispersione degli output.
- **Politica git: si versionano solo input e stato.** Output, cache, log e video restano in locale. I file prima versionati in quelle categorie sono stati tolti dall'indice, non dal disco. Alternative scartate: mantenere lo stato attuale (incoerente) oppure versionare tutti gli output (appesantisce il repository con migliaia di PNG rigenerabili).
- **Un unico modulo dei percorsi, `script/percorsi.py`** (solo libreria standard), importato da tutti gli script e dal menu. Ogni percorso è assoluto e calcolato dalla posizione del modulo, quindi nessuno script dipende più dalla cartella corrente. È stata scartata l'alternativa di duplicare il calcolo dei percorsi in ogni script, perché i nomi delle cartelle sarebbero tornati a divergere.
- **I file di stato usano percorsi relativi alla radice del repository**, come già faceva la colonna `folder` del calendario, così restano validi spostando il clone. Il file delle notizie elaborate è passato da percorsi relativi a `script/articoli/` a percorsi relativi alla radice.
- **Nomi descrittivi per i file di stato:** `processed_urls.json` è diventato `notizie_elaborate.json`, `download_history.json` è diventato `youtube_storico.json`.
- **Nessuna cancellazione.** Le quattro copie Excel duplicate sono state spostate in `script/_obsoleti/articoli/generazione_slide/copie_excel/`. Gli output di versioni precedenti degli script (`output_img/` e tre tabelle PNG da 5 MB in `mind_map/`) sono in `lavoro/output/archivio/`. Le cartelle rimosse erano solo quelle rimaste vuote.

## 4. Struttura risultante

- `script/`: solo codice, più `percorsi.py`.
- `lavoro/input/`:
  - `excel/`: unica copia letta dagli script, con `originali/` come archivio;
  - `libri/`: testi dei libri;
  - `infografiche/`: JSON per mind map e cheatsheet;
  - `video/`: non versionata.
- `lavoro/output/`:
  - `notizie/`, `slide_excel/<tech>/<foglio>/<argomento>/`, `libri/<libro>/`, `infografiche/<nome>/`;
  - `knowledge_map/`, `trascrizioni/` (con la sottocartella `fatti/`), `instagram/`, `articoli_riformattati/`, `debug/`, `archivio/`.
- `lavoro/stato/`: `calendario_instagram.csv`, `notizie_elaborate.json`, `youtube_storico.json`, `tag_cache.json`, `top_tags.txt` (gli ultimi due sono creati alla prima generazione dei tag).
- `lavoro/cache/`:
  - `codice_excel/`: codice formattato dei fogli Excel;
  - `libri/<libro>/`: riassunti dei blocchi di testo, prima in una sottocartella dell'output del libro.
- `lavoro/log/`: log dell'app Knowledge Mapper e il vecchio `esecuzione.log` della radice.

`_config.yml` esclude dal build `script/`, `lavoro/`, `venv/` e `__pycache__/`. `.gitignore` esclude `lavoro/output/`, `lavoro/cache/`, `lavoro/log/` e `lavoro/input/video/`.

## 5. Adeguamenti degli script

- **Menu (`devlog/`):**
  - `core.py` importa i percorsi dei dati da `percorsi.py`;
  - azioni e calendario usano le nuove costanti;
  - le descrizioni delle voci citano le nuove cartelle;
  - il salvataggio del calendario crea la cartella se manca.
- **`genera_notizie.py`:**
  - output delle notizie in `lavoro/output/notizie/`;
  - stato delle URL in `lavoro/stato/`, con scrittura e lettura dei percorsi relativi alla radice;
  - slide dei libri sempre in `_libri/<nome>/` della radice, indipendentemente dalla cartella corrente.
- **`excel_to_articoli.py`, `generate_manuals_dark.py`:**
  - lettura dall'unica copia degli Excel;
  - cache del codice in `lavoro/cache/codice_excel/`;
  - slide in `lavoro/output/slide_excel/`;
  - l'opzione `--tech all` elenca gli Excel della nuova cartella.
- **`genera_csv_insta.py`:**
  - radice di scansione predefinita: `lavoro/output/slide_excel/`;
  - nuova opzione `--output`, che per default punta al calendario in `lavoro/stato/` (prima scriveva nella cartella corrente).
- **`genera_tags.py`, `sostituisci_tags.py`, `formatta_articoli.py`, `genera_carosello_codice.py`:** percorsi assoluti di `_articoli/` e dei file dei tag.
- **`formatta_codice_articoli.py`:** copie riformattate in `lavoro/output/articoli_riformattati/` (prima `_nuovi_articoli/` alla radice).
- **`libri_generator_llm.py`:**
  - testi letti da `lavoro/input/libri/`;
  - output in `lavoro/output/libri/`;
  - riassunti dei blocchi in `lavoro/cache/libri/`.
- **`mind_map_generator.py`:** cartella di output predefinita `lavoro/output/infografiche/`.
- **Trascrizioni:**
  - `video_to_text.py` e `video_download_to_text.py` scrivono in `lavoro/output/trascrizioni/`;
  - `youtube_updater.py` usa lo storico in `lavoro/stato/` e lancia `video_to_text.py` per percorso assoluto con lo stesso interprete.
  - Corretto anche un difetto preesistente: `video_to_text.py` usava `tqdm` senza importarlo, quindi ogni trascrizione si interrompeva con un errore.
- **Knowledge Mapper:** grafi HTML in `lavoro/output/knowledge_map/` e log in `lavoro/log/knowledge_map/`.
- **`publish.py`, `debug_formatter.py`:** calendario e file di debug nelle nuove posizioni.

## 6. Migrazione dei dati e verifiche

- Spostamento con `mv -n`, che non sovrascrive mai. Per ogni cartella di origine sono stati contati file e byte prima e dopo: tutti i conteggi coincidono.
- Calendario: aggiornata la colonna `folder` di tutte le 154 righe, che ora puntano a `lavoro/output/slide_excel/…`. Tutte le cartelle esistono; date, caption e hashtag sono invariati.
- Notizie elaborate: i 31 URL sono stati conservati. Solo 2 dei `.md` indicati esistono su disco, come già prima dello spostamento: le altre notizie erano state rimosse in precedenza. Una notizia con l'URL in stato ma senza file viene comunque saltata.
- Verifiche eseguite:
  - compilazione di tutti gli script modificati;
  - avvio del menu con elenco di notizie, JSON delle infografiche, cartelle dei caroselli e verifica del calendario: nessuna cartella mancante;
  - script lanciati da una cartella estranea al repository:
    - mind map in HTML;
    - generazione di un calendario di prova da `slide_excel/`: 154 post;
    - `publish.py --dry-run`;
    - `generate_manuals_dark.py` con una tecnologia inesistente, per controllare il percorso cercato;
    - `--help` di `genera_notizie.py`;
  - simulazione del flusso completo delle notizie del menu.
- Verifica del versionamento: in `lavoro/` risultano versionabili solo gli Excel, i JSON delle infografiche, il testo del libro e i tre file di stato.

## 7. Limiti noti

- Gli output prima versionati (cache del codice formattato, PNG delle mind map, trascrizioni) restano solo in locale. La cache del codice e le trascrizioni sono costose da rigenerare: un backup della cartella `lavoro/` è consigliato.
- `video_to_text.py`, lanciato con un URL, scrive sempre `trascrizione_online.txt`, quindi `youtube_updater.py` sovrascrive la trascrizione precedente a ogni video (comportamento preesistente, non modificato).
- Restano versionati `node_modules/` e `__pycache__/` della radice (esclusi dal build Jekyll, ma presenti nel repository).
- I file di documentazione della radice (`README.md`, `manuale_script.md`, `INSTAGRAM_SETUP.md`) non sono esclusi dal build e descrivono ancora la struttura precedente.
- Le sezioni storiche di `docs/strategia-contenuti-e-menu.md` citano le posizioni precedenti; le parti operative sono aggiornate.

## 8. File toccati

- `script/percorsi.py` (nuovo)
- `script/devlog/core.py`, `azioni.py`, `calendario.py`, `app.py`
- `script/articoli/genera_notizie.py`, `excel_to_articoli.py`, `formatta_articoli.py`, `formatta_codice_articoli.py`, `genera_tags.py`, `sostituisci_tags.py`
- `script/articoli/generazione_slide/generate_manuals_dark.py`, `genera_csv_insta.py`
- `script/genera_carosello_codice.py`, `script/debug_formatter.py`, `script/publish.py`
- `script/libri/libri_generator_llm.py`
- `script/mind_map/mind_map_generator.py`
- `script/video_to_text/video_to_text.py`, `video_download_to_text.py`, `youtube_updater.py`
- `script/infografica/modules/pipeline_coordinator.py`
- `script/_obsoleti/README.md`
- `lavoro/stato/calendario_instagram.csv`, `lavoro/stato/notizie_elaborate.json` (contenuto dei percorsi aggiornato)
- `.gitignore`, `_config.yml`
- `CLAUDE.md`, `docs/strategia-contenuti-e-menu.md`
