# Strategia dei contenuti e menu unico degli script

> Aggiornamento: la parte Excel e il calendario Instagram descritti qui sono stati rimossi; la pubblicazione su Instagram è ora descritta in `docs/pubblicazione-instagram-api.md`.

> I percorsi dei dati sono stati riorganizzati in seguito sotto `lavoro/` (vedi `docs/riorganizzazione-cartelle-lavoro.md`): le sezioni storiche di questo documento citano ancora le posizioni precedenti.

## 1. Obiettivo

Il progetto ha tre scopi:
- leggere articoli, notizie, video e libri;
- ricavarne contenuti per il blog DevLog (articoli tecnici, notizie, recensioni di libri);
- produrre caroselli Instagram, sia riassuntivi sia sotto forma di infografica.

Negli ultimi mesi gli script sono cresciuti in modo disordinato. Ci sono più versioni dello stesso strumento, ognuno va lanciato da una cartella diversa, alcuni flussi sono rotti e nessun passaggio collega i risultati tra loro.

Obiettivi di questo intervento:
1. verificare quali parti del flusso esistono e funzionano davvero;
2. correggere i difetti che impediscono l'uso quotidiano;
3. mettere da parte le versioni superate;
4. definire una strategia di utilizzo;
5. offrire un unico menu da terminale che guidi tutte le operazioni senza dover ricordare nomi, argomenti e cartelle dei singoli script.

## 2. Stato di partenza: cosa copre ogni esigenza

| Esigenza | Strumento | Stato prima dell'intervento |
|---|---|---|
| Notizie dal web → articolo + carosello | `script/articoli/genera_notizie.py` | Funzionante. Per due virgole mancanti nella lista delle fonti, 4 siti su 11 non venivano mai letti. Il modello Whisper veniva caricato anche quando non serviva. Mistral a volte racchiudeva l'articolo in un blocco di codice. |
| Pubblicazione di una notizia nel blog | nessuno | Copia manuale da `output_news/` ad `_articoli/`. |
| Articoli tecnici da Excel | `excel_to_articoli.py` | Non partiva, per un import di `code_formatter` rotto. Se lanciato dalla radice **cancellava tutti gli articoli** della collection. |
| Slide tecniche da Excel | `generate_manuals_dark.py` | Non partiva (import dal percorso sbagliato). L'output storico, 933 slide, esisteva già. |
| Carosello del codice degli articoli | `genera_carosello_codice.py` | Funzionante. |
| Formattazione del codice | `code_formatter.py` | Prettier per Java falliva in silenzio, perché Prettier 3 richiede il plugin esplicito. |
| Trascrizione video | `video_to_text.py`, `video_download_to_text.py`, `youtube_updater.py` | Funzionanti. `start.py` e `start_fast.py` erano copie con liste di link scritte nel codice. |
| Recensione del libro dal testo completo | `libri_generator_llm.py` | Utilizzabile, ma le chiavi OpenRouter erano scritte in chiaro nel file e il prompt della mind map era contraddittorio. La variante NLP senza LLM produceva contenuti di qualità insufficiente. |
| Slide "consigli di lettura" | `genera_notizie.py --libri` | Funzionante solo se lanciato dalla radice. Due convenzioni di nomi (`slide_1` e `slide_01`) convivevano nelle cartelle. |
| Mind map | `mind_map_generator.py` (v5) più due versioni precedenti | Funzionante. Prima di scrivere cancellava l'intera cartella di output. Apostrofi e accenti finivano nei nomi dei file. |
| Tabelle riassuntive (cheatsheet) | `table_generator.py` + `template.html.j2` | Funzionante, ma senza alcuna validazione: i blocchi con campi errati uscivano vuoti. Nel JSON di esempio lo erano 3 card su 6. |
| Knowledge graph da documento | app Streamlit in `script/infografica/` | Lavoro in corso: modello non installato, prompt malformato, nessun output in immagine. |
| Calendario Instagram | `calendario_instagram.csv` + `genera_csv_insta.py` | Tutte le 154 righe puntavano a una cartella inesistente (`output_img`). La cartella reale è `output`. |
| Pubblicazione su Instagram | `publish.py` (instagrapi) | Non poteva pubblicare: percorsi relativi alla cartella sbagliata, file `slide_N.png` non ordinati, workflow CI disattivato. |

## 3. Decisioni

### 3.1 Menu da terminale in Python, solo libreria standard
- È un'applicazione testuale a sezioni numerate, con scorciatoie tipo `2.1`.
- Non usa `rich`, `questionary` o una GUI: deve partire con qualunque interprete, anche quando manca proprio la libreria che la diagnostica deve segnalare.
- Per le liste lunghe (oltre 300 articoli) c'è un filtro testuale al posto della paginazione.

### 3.2 Il menu orchestra, gli script restano autonomi
- Ogni voce sa da quale cartella lanciare lo script, con quali argomenti e con quali prerequisiti (modelli Ollama, file di input).
- Gli script restano utilizzabili anche da soli.
- **Scartato:** riscrivere gli script come moduli di una libreria unica, perché sarebbe stata una riscrittura estesa senza beneficio immediato.

### 3.3 Solo correzioni mirate
Sono state corrette solo le cause che impedivano alle voci di menu di funzionare o che mettevano a rischio i dati. Il resto è elencato fra i limiti noti.

### 3.4 Pubblicazione Instagram semi-manuale
Per il post del giorno il menu fa tre cose:
- copia le slide in una cartella con nomi `01.png…NN.png`, così l'ordine alfabetico coincide con quello del carosello in qualsiasi selettore di file;
- scrive `caption.txt` con caption e hashtag e, se disponibile, la copia negli appunti;
- apre la cartella.

Il caricamento si fa da Meta Business Suite o dall'app.

Alternative scartate:
- **instagrapi** (`publish.py`): è un'API non ufficiale che simula il client mobile. Può portare a blocchi o verifiche dell'account e dà problemi con la 2FA. Lo script resta disponibile ma non è collegato al menu.
- **API ufficiale Meta (Instagram Graph API)**: richiede un account Business/Creator collegato a una Pagina Facebook, un'app Meta e un token a lunga durata da rinnovare. Richiede anche che le immagini siano raggiungibili da un URL pubblico. Sarebbe l'unica via automatica stabile, e le immagini potrebbero essere servite da GitHub Pages. Resta come evoluzione possibile.

### 3.5 Convenzione unica per il calendario
- La colonna `folder` del CSV è relativa alla **radice del repository** e non più alla cartella da cui si lanciava `publish.py`.
- In questo modo lo stesso calendario può contenere slide provenienti da `_articoli/`, `_libri/`, `lavoro/output/notizie/`, dalle infografiche e dalle slide Excel.
- `publish.py` e `genera_csv_insta.py` sono stati allineati a questa convenzione.

### 3.6 Giorni di pubblicazione separati
- **Lunedì e mercoledì:** la serie tecnica generata dagli Excel, già pianificata fino a settembre 2027.
- **Venerdì:** il menu lo propone per notizie, libri e infografiche. Accodati al lunedì/mercoledì sarebbero finiti a un anno di distanza, e una notizia dopo un anno ha perso valore.

### 3.7 Riordino senza cancellazioni
Le versioni superate sono state spostate in `script/_obsoleti/`, riproducendo la cartella di origine, con un README che indica per ciascuna il sostituto.

### 3.8 Nessuna nuova funzione di generazione in questo intervento
Le infografiche riassuntive in formato Instagram nativo (vedi §6) sono rimandate a un intervento dedicato.

## 4. Architettura del menu

**Avvio.** `python3 script/menu.py` da qualunque cartella. La logica è nel pacchetto `script/devlog/`:
- **core**: percorsi del repository, esecuzione degli script con cartella di lavoro e `PYTHONPATH` corretti, Ctrl+C che interrompe lo script ma non il menu, input da terminale con annullamento (`q`), lettura dei front matter.
- **azioni**: una funzione per ogni voce, con le verifiche preliminari (modelli Ollama presenti, file di input esistenti, conferma prima delle modifiche sul posto).
- **calendario**: lettura e scrittura del CSV (ordinamento per data, scrittura atomica, stesso fine riga dell'originale), controlli di pubblicabilità, preparazione del post, pianificazione di nuove cartelle.
- **diagnostica**: Ollama e modelli, librerie Python, Chromium di Playwright, ffmpeg, npx e plugin Prettier, variabili d'ambiente facoltative.
- **app**: struttura delle sezioni e ciclo principale.

**Sezioni, nell'ordine del flusso di lavoro:**
1. Raccolta fonti: notizie dal web (generazione, pubblicazione nel blog e pianificazione Instagram in un unico flusso), trascrizione di un video, aggiornamento dei canali YouTube seguiti.
2. Blog e articoli: pubblicazione di una notizia generata, importazione da Excel, slide da Excel, carosello del codice, uniformazione di Problema/Perché, riformattazione del codice, generazione e applicazione dei tag, rigenerazione di slide e front matter delle notizie.
3. Libri: recensione dal testo completo, pubblicazione della recensione in `_libri/`, slide "consigli di lettura".
4. Infografiche: mind map, tabella riassuntiva, Knowledge Mapper (sperimentale).
5. Instagram: prossimi post con lo stato di ciascuno, preparazione del post, aggiunta di un carosello al calendario, verifica del calendario.
6. Sito: anteprima Jekyll, CMS Decap locale, pubblicazione con riepilogo delle modifiche e avviso sui file nuovi oltre 20 MB.
7. Diagnostica dell'ambiente.
8. Guida al flusso di lavoro.

All'avvio il menu segnala se per quel giorno c'è un post Instagram in calendario.

## 5. Strategia di utilizzo

### 5.1 Flussi di produzione

**Notizie (settimanale).**
La voce 1.1 esegue l'intero flusso in un'unica sessione:
1. Raccolta delle notizie dal web, con generazione di articoli e slide in `lavoro/output/notizie/`.
2. Per ogni notizia nuova (riconosciuta confrontando le cartelle presenti prima e dopo la generazione): riepilogo di titolo, data, tecnologia e link, con conferma esplicita prima della pubblicazione. Una notizia rifiutata resta in `lavoro/output/notizie/` e non viene pianificata.
3. Pubblicazione nel blog: articolo in `_articoli/` e slide nella cartella omonima.
4. Pianificazione del carosello al primo venerdì libero, con caption e hashtag proposti e modificabili. Il calendario punta alla cartella in `_articoli/` (versionata) e non a `lavoro/output/notizie/`; più notizie della stessa sessione occupano venerdì successivi.

Le voci 2.1 (pubblica una notizia generata) e 5.3 (aggiungi un carosello) restano disponibili per ripubblicare o ripianificare a mano una singola notizia.

La revisione (al momento della conferma del passo 2) è necessaria: i testi sono generati da modelli locali piccoli e possono contenere imprecisioni o nomi di persone nella sintesi.

**Articoli tecnici (a blocchi).**
1. Nuove righe nei file Excel di `lavoro/input/excel/`.
2. Importazione (2.2), che salta gli articoli già presenti.
3. Slide da Excel (2.3) oppure carosello del codice (2.4).
4. Pianificazione (5.3).

Il calendario della serie tecnica è già pieno fino a settembre 2027: nuovi contenuti tecnici si accodano oltre quella data, oppure si anticipano scegliendo a mano una data diversa.

**Recensioni di libri.**
1. Testo completo del libro in `lavoro/input/libri/<nome>.txt`.
2. Recensione (3.1): genera `review.md`, `mindmap.json` e `cheatsheet.json`.
3. **Verifica manuale** di autore, link e copertina: in una prova precedente il modello aveva inventato l'autore e il link.
4. Pubblicazione della recensione (3.2).
5. Slide consigli di lettura (3.3).
6. Mind map (4.1) e tabella riassuntiva (4.2) dai JSON del libro.
7. Pianificazione al venerdì delle slide del libro e, in un'altra data, delle slide della mind map (5.3).

Per le recensioni scritte a mano basta creare il file in `_libri/` con i campi `title`, `autore`, `sintesi`, `date`, `link`, `link_img` e i punti chiave come titoli `####`, poi ripartire dal punto 5.

**Video e conferenze.**
1. Trascrizione (1.2).
2. Il testo diventa materia prima per un articolo o per la recensione (come `.txt` in `lavoro/input/libri/`).

### 5.2 Routine
- **Nei giorni di pubblicazione (lunedì, mercoledì, venerdì):** preparazione del post (5.2) e caricamento da Meta Business Suite, dove si può anche programmare l'ora.
- **Quando ci sono articoli nuovi:** pubblicazione del sito (6.3). Il build notturno delle 22:05 UTC rende visibili gli articoli datati nel futuro man mano che arriva il loro giorno.
- **Periodicamente:** verifica del calendario (5.4) e diagnostica (7) dopo aggiornamenti di sistema o di Ollama.

## 6. Infografiche riassuntive: perché non sono ancora adeguate

Gli strumenti di rendering esistono e funzionano. Mancano però tre elementi perché diventino infografiche pubblicabili:

1. **Formato.**
   - La tabella riassuntiva è larga 1080 px ma ha altezza libera (per esempio 553 px) e testi a 11–12 px, pensati per il web e illeggibili su telefono.
   - Della mind map sono adatte al carosello solo le viste per categoria (1080×1080). La vista d'insieme è orizzontale e molto grande.
   - Serve un template a pagina fissa 1080×1350, con testi più grandi e la suddivisione delle card su più slide.
2. **Contenuto.** I JSON vengono solo dai testi completi dei libri (`libri_generator_llm.py`) o sono scritti a mano. Manca un passaggio che ricavi `mindmap.json` e `cheatsheet.json` da una recensione o da un articolo già pubblicati, usando titoli `####`, sintesi e sezioni.
3. **Qualità del JSON.** Ora la validazione blocca i campi errati (vedi §7), ma il contenuto generato va comunque rivisto.

Le infografiche di qualità presenti nel repository (`script/mind_map/ux_*.png`) sono state prodotte esternamente con NotebookLM. Restano un'alternativa pratica finché non esiste un template Instagram dedicato.

## 7. Scoperte durante lo sviluppo e correzioni applicate

- **Fonti di notizie.** Due virgole mancanti univano quattro URL in due stringhe non valide, e l'errore veniva nascosto da una gestione generica delle eccezioni. Corrette le virgole e rimosso un duplicato: ora le fonti sono 10.
- **Whisper.** Veniva caricato all'avvio anche in modalità libri e rigenerazione. Ora si carica alla prima trascrizione: la generazione delle slide di un libro passa a circa 9 secondi.
- **Blocco di codice attorno all'articolo.** L'intero articolo racchiuso in un blocco ```` ```markdown ```` generato da Mistral ora viene rimosso. I blocchi di codice interni all'articolo restano intatti.
- **Cartella creata nel posto sbagliato.** La modalità libri creava `output_news/` nella cartella da cui veniva lanciata: ora la crea solo la modalità notizie.
- **Importazione da Excel.**
  - non cancella più gli articoli esistenti e salta quelli già presenti (`--sovrascrivi` per forzare);
  - risolve i propri percorsi dalla posizione del file, quindi scrive sempre nella collection `_articoli/` della radice;
  - trova `code_formatter`.
- **Import di `code_formatter`** corretto anche in `formatta_codice_articoli.py` (output in `_nuovi_articoli/` alla radice, ora ignorato da git) e in `generate_manuals_dark.py`.
- **Prettier.** Riceve esplicitamente `prettier-plugin-java` e gira dalla radice del repository, dove c'è `node_modules`. Verificato con codice Java lanciato da una cartella esterna.
- **Calendario.**
  - le 154 righe ora puntano alla cartella reale: tutte le cartelle esistono;
  - la verifica ha messo in luce una riga segnaposto ("Db: Titolo", 30/09/2026), generata da una riga d'intestazione di un foglio Excel;
  - due post hanno 11 slide, di cui Instagram accetta solo le prime 10.
- **Fine riga del calendario.** La prima versione del salvataggio cambiava il fine riga di tutto il file. È stato allineato all'originale, così un'aggiunta produce una differenza di una sola riga.
- **`publish.py`.** Ora risolve calendario e cartelle dalla radice e ordina correttamente `slide_2` prima di `slide_10`.
  - L'inversione tra controllo delle credenziali e dry-run non è stata applicata, perché riguarda righe che la policy locale sui dati sensibili protegge dalla modifica automatica.
  - Il dry-run richiede quindi ancora le variabili d'ambiente, anche fittizie.
- **Chiavi OpenRouter.**
  - Sostituite con le variabili `OPENROUTER_API_KEY`, oppure `OPENROUTER_API_KEY_CRITIC` e `OPENROUTER_API_KEY_LOGIC`.
  - Senza chiavi lo script lavora solo con Ollama.
  - Le chiavi originali restano nella storia git di un repository pubblico e **vanno revocate** su openrouter.ai.
- **Prompt della mind map.** Resi coerenti (3 categorie per lato, 4–6 punti ciascuna). Il prompt del cheatsheet ora elenca anche i blocchi `text_block` e `tags`, che il template supporta.
- **`mind_map_generator.py`.**
  - accetta `--output-dir`;
  - non cancella più l'intera cartella ma solo i file che genera: il cheatsheet affiancato non viene più perso;
  - produce nomi di file ASCII (per esempio `05_verso_l_unificazione.png`).
- **`table_generator.py`.**
  - valida lo schema prima del rendering. Sul JSON di esempio ha trovato un terzo errore, oltre ai due già noti;
  - il JSON è stato corretto e ora tutte e sei le card vengono rese.

## 8. Riepilogo finale

**Consegnato:**
- menu unico (`python3 script/menu.py`) con 8 sezioni e 28 azioni;
- correzioni ai flussi notizie, Excel, formattazione, libri, mind map, tabelle e calendario;
- calendario riallineato;
- script obsoleti spostati;
- chiavi rimosse dal codice.

**Verifiche eseguite:**
- sintassi e import di tutti i moduli;
- diagnostica completa (tutti i requisiti presenti su questa macchina);
- elenco dei prossimi post e verifica del calendario;
- preparazione reale del post del 28/09/2026 (5 slide e caption);
- aggiunta al calendario su una copia, con differenza di una sola riga;
- tabella riassuntiva e mind map dal menu, con output in una cartella di prova;
- slide di un libro su una copia della scheda;
- formattazione Java con Prettier;
- rimozione del blocco markdown, sia in presenza sia in assenza.

**Non eseguiti**, perché richiedono ore di elaborazione o modificano contenuti pubblicati:
- raccolta reale delle notizie;
- importazione Excel sui dati reali;
- rigenerazione di tutti i caroselli del codice;
- recensione di un libro via LLM.

**Limiti noti:**
- pubblicazione Instagram non automatica (scelta voluta, §3.4);
- infografiche non ancora in formato Instagram nativo (§6);
- Knowledge Mapper ancora in sviluppo (modello non installato, prompt con segnaposto, variabile `logger` non definita in `graph_builder.py`);
- riga segnaposto "Db: Titolo" in calendario, da sostituire o eliminare;
- `_articoli/2026-05-22-algoritmo_definitivo.md` ha layout libro ma si trova tra gli articoli ed è senza autore;
- dry-run di `publish.py` (§7);
- `manuale_script.md`, `INSTAGRAM_SETUP.md` e README descrivono ancora la struttura precedente;
- due workflow di deploy su Pages attivi in parallelo;
- la cartella `script/` non è esclusa dal build Jekyll e viene pubblicata sul sito;
- il commento iniziale di `genera_csv_insta.py` contiene un link di condivisione a una cartella Google Drive.

**File toccati:**
- `script/menu.py` (nuovo)
- `script/devlog/__init__.py`, `app.py`, `core.py`, `azioni.py`, `calendario.py`, `diagnostica.py` (nuovi)
- `script/_obsoleti/README.md` (nuovo) e gli otto script spostati sotto `script/_obsoleti/`
- `script/articoli/genera_notizie.py`
- `script/articoli/excel_to_articoli.py`
- `script/articoli/formatta_codice_articoli.py`
- `script/articoli/generazione_slide/generate_manuals_dark.py`
- `script/articoli/generazione_slide/genera_csv_insta.py`
- `script/articoli/generazione_slide/calendario_instagram.csv`
- `script/code_formatter.py`
- `script/publish.py`
- `script/libri/libri_generator_llm.py`
- `script/mind_map/mind_map_generator.py`
- `script/mind_map/table_generator.py`
- `script/mind_map/algoritmo_cheatsheet.json`
- `.gitignore`
- `CLAUDE.md`
- `docs/strategia-contenuti-e-menu.md` (nuovo)

## 9. Raccolta delle notizie e pubblicazione: regole in vigore

### 9.1 Filtro per data di pubblicazione
- `--date` stabilisce solo la data di sessione (nomi di cartelle e file, data nel front matter) e non filtra nulla: senza filtro le notizie sono quelle presenti in quel momento nelle home page delle fonti.
- `--dopo-ultima` tiene le notizie pubblicate dalla data dell'ultima notizia già online fino a oggi. `--dal AAAA-MM-GG` fa lo stesso con una data scelta a mano. Le due opzioni si escludono a vicenda.
- **Ultima notizia online.** Il riferimento è il ramo `main` su GitHub, da cui GitHub Pages costruisce il sito, aggiornato con un `git fetch` (se la rete manca si usa l'ultimo stato noto). Non si usa la cartella `_articoli/` locale, perché può contenere notizie copiate ma non ancora pubblicate: lo script ne segnala il numero. Scartata anche la lettura del sito pubblicato: l'HTML non distingue le notizie dagli altri articoli, e i permalink dipendono dal titolo.
- **Cos'è una notizia.** Un articolo con `layout: post` e un `link:` alla fonte nel front matter, come lo scrive la generazione. Il solo link non basta: ce l'hanno anche le schede dei libri. Gli articoli con data futura (programmati, non ancora visibili) non contano.
- **Estremo incluso.** Il giorno dell'ultima notizia online è compreso nell'intervallo: le notizie di quel giorno già elaborate restano escluse grazie alla cache delle URL, mentre quelle uscite dopo nello stesso giorno andrebbero perse con un confronto stretto.
- **Data della fonte.** Viene letta dai meta tag di pubblicazione, poi dal JSON-LD (`datePublished`), poi dal primo `<time>` nel corpo dell'articolo. Con un filtro attivo, le notizie senza data vengono scartate: includerle rischierebbe di ripubblicare notizie vecchie.
- **Limite.** Le home page mostrano solo le notizie recenti: con una data minima lontana si ottengono comunque solo le notizie degli ultimi giorni. Per coprire periodi lunghi servirebbero i feed RSS delle fonti.

### 9.2 Ordine di elaborazione e trascrizione dei video
- **Fonti (14).** Restano solo i siti che rispondono a `requests`, hanno link pertinenti in home page e dichiarano la data di pubblicazione negli articoli, necessaria a `--dopo-ultima`. Sono stati verificati con la logica dello script. Aggiunti: blog.python.org, il blog di IntelliJ IDEA, Planet PostgreSQL, le notizie di postgresql.org, Hugging Face, PyTorch, Anthropic News, html.it, Punto Informatico. Tolti: mrw.it (articoli vecchi), inside.java, dev.java e ainews.it (nessuna data), zeusnews.it (pochi link pertinenti). Scartati alla prova: spring.io, nodejs.org, il blog di TypeScript, djangoproject.com, research.google e hwupgrade.it (nessuna data), blogs.oracle.com (risponde 403), foojay.io e github.blog (in home page soprattutto link a pagine di categoria).
- **Selezione dei link.** Gli argomenti di `TARGET_TOPICS` si cercano come parole intere, ammettendo il plurale in -s: come sottostringhe, "ai" veniva trovato in "chain" o "availability". Il prezzo è che le parole composte come "OpenAI" non bastano da sole a selezionare un link. Nelle home page si ignorano i link di menu e barre laterali, e quelli di intestazioni e piè di pagina che non stanno dentro un `<article>`: molti siti mettono il titolo di ogni notizia in un `<header>` dentro la sua scheda.
- I link vengono raccolti senza doppioni e alternando le fonti, partendo ogni volta da un ordine casuale delle fonti: con il limite di 5 notizie per esecuzione, un ordine fisso farebbe vincere sempre le prime dell'elenco.
- Le URL già elaborate vengono saltate senza rigenerare le immagini: la rigenerazione resta compito di `--regenerate`.
- Il filtro anti-pubblicità si applica al testo prima della trascrizione, che è la fase più pesante. Se il testo è troppo breve per giudicare, il controllo si fa dopo, sul testo più la trascrizione.
- I video si cercano solo nel corpo dell'articolo, già ripulito da menu, barre laterali e piè di pagina, e comprendono gli iframe incorporati (anche con caricamento differito e dominio nocookie). Ogni video è ricondotto al suo ID, così le forme diverse dello stesso video non producono doppie trascrizioni.
- Al massimo 2 video per articolo e 20 minuti per video. La durata si controlla prima di scaricare, e vengono scartati le dirette e i video di durata sconosciuta: Whisper gira su CPU su una macchina con poche risorse.
- L'audio va in una cartella temporanea sotto `lavoro/cache/`, rimossa sempre, anche in caso di errore. Non va in `/tmp`, che è in RAM, né nella cartella corrente, dove `deploy.sh` lo avrebbe pubblicato.
- `whisper`, `yt_dlp` e `ollama` si caricano solo quando servono: `--regenerate` e `--libri` funzionano anche senza.

### 9.3 Voce del menu
- La voce Raccolta fonti › Notizie dal web chiede la data di sessione e poi se tenere solo le notizie pubblicate dopo l'ultima già online (risposta predefinita: sì), e passa `--dopo-ultima` di conseguenza.
- La scelta resta modificabile perché, con il filtro attivo, le notizie senza data di pubblicazione vengono scartate: con fonti che non la dichiarano può servire una raccolta senza filtro.

### 9.4 `deploy.sh`
- Si sposta nella radice del repository, quindi funziona da qualunque cartella venga lanciato.
- Si ferma con un errore se il ramo corrente non è `main`, ed esce senza commit se non ci sono modifiche.
- Resta un `git add .` di tutto: il controllo dei file in arrivo lo fa la voce del menu prima di lanciarlo.

### 9.5 Punti aperti
- **Ambiente Python.** Le librerie stanno nel sito utente del `python3` di sistema (`pip install --user`). Con il passaggio di Fedora da Python 3.14 a 3.15 erano rimaste in `~/.local/lib/python3.14`, invisibili al nuovo interprete, e sono state reinstallate per la 3.15. `torch` è nella versione solo CPU (indice `download.pytorch.org/whl/cpu`, da installare prima di `openai-whisper`): la macchina non ha GPU NVIDIA, e la versione predefinita scaricherebbe diversi GB di librerie CUDA. Chromium per Playwright è stato riscaricato: su Fedora Playwright usa la build per Ubuntu, e funziona. A ogni nuovo salto di versione di Python l'operazione va ripetuta.
- Rimandata, perché gli script interessati non sono in uso: su Python 3.15 mancano solo le librerie di alcuni script, e non serve ripristinare tutti i 206 pacchetti di `~/.local/lib/python3.14`. Infografiche (`infografica/`): `streamlit`, `pyvis`, `pdfplumber`, `langchain_community`, `python-louvain`. Trascrizione di video (`video_to_text/`): `faster_whisper`; aggiornamento dei canali YouTube: `feedparser`. Recensioni dei libri (`libri/libri_generator_llm.py`): `openai`. Senza queste librerie le voci del menu corrispondenti si fermano con `ModuleNotFoundError`.
- La trascrizione è stata provata da capo a fondo su un video breve (download, controllo della durata, Whisper, rimozione della cartella temporanea). La raccolta reale delle notizie con generazione via Ollama non è ancora stata eseguita.
