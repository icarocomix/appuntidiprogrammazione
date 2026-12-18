# Pubblicazione su Instagram con l'API ufficiale

## 1. Obiettivo

Pubblicare sull'account professionale pubblico `@appuntidiunprogrammatore` i caroselli di slide già generati, dopo averli controllati, con una sola voce del menu: si indica la data della cartella delle slide, si conferma la caption e il carosello va online. Vincoli: nessun servizio a pagamento, flusso semplice, niente pianificazione automatica.

Nello stesso intervento viene eliminato tutto ciò che riguardava gli Excel (importazione degli articoli, slide tecniche, calendario lunedì/mercoledì), ormai superato.

## 2. Stato di partenza

- `publish.py` (libreria non ufficiale instagrapi) non aveva mai pubblicato davvero: il menu non lo usava e il workflow CI era disattivato.
- Su GitHub Actions non avrebbe comunque trovato le slide Excel, perché `lavoro/output/` non è versionato.
- A ogni esecuzione rifaceva login e logout senza salvare la sessione: è il comportamento che più facilmente fa scattare verifiche e blocchi dell'account. La 2FA non era gestita.
- Non teneva traccia di cosa era già stato pubblicato e caricava i PNG, mentre Instagram lavora in JPEG.
- Il calendario conteneva una riga segnaposto ("Db: Titolo") proprio alla data corrente.

## 3. Decisioni

### 3.1 API ufficiale invece di instagrapi
Scelta: Instagram API with Instagram Login (Graph API di Meta, pubblicazione di contenuti). È gratuita, è il canale supportato per gli account professionali e non comporta rischi di blocco. L'app Meta può restare in modalità sviluppo, perché pubblica solo sull'account di chi la amministra: non serve la revisione dell'app.

Scartata: instagrapi rinforzato (sessione persistente, gestione della 2FA). Resta un client non ufficiale che simula l'app mobile, con rischio di blocco che si riduce ma non si elimina.

### 3.2 Hosting delle immagini sul ramo `instagram-media` del repository
L'API non accetta file ma solo URL pubblici di immagini JPEG, che Instagram scarica al momento della creazione del post. Il repository è pubblico (condizione del piano gratuito di GitHub Pages), quindi basta caricare le slide su un ramo dedicato e usare gli URL `raw.githubusercontent.com` legati al commit, che non risentono della cache del ramo.

Il caricamento usa i comandi di basso livello di git (indice temporaneo, `hash-object`, `update-index`, `write-tree`, `commit-tree`, push del commit sul ramo remoto). Così non si cambia ramo e non si toccano `main`, l'indice o le modifiche in corso nella cartella di lavoro. Il ramo non attiva i workflow, che filtrano su `main`.

Alternative scartate:
- commit delle immagini su `main` con attesa del build di Pages: sporca la storia del sito, obbliga ad aspettare il deploy e potrebbe includere modifiche non ancora pronte;
- servizi di hosting di immagini esterni (gratuiti ma con account, limiti o conservazione incerta);
- jsDelivr: cache aggressiva e ritardi di aggiornamento.

### 3.3 Nessun calendario, scelta per data della cartella
Le slide vengono generate in cartelle con nome `AAAA-MM-GG-…`. Il menu chiede la data e cerca le cartelle corrispondenti in `_articoli/`, `_libri/`, `lavoro/output/instagram/`, `lavoro/output/infografiche/` e `lavoro/output/notizie/`. A parità di nome vince la prima, così una notizia già pubblicata nel blog usa la copia versionata. Se ci sono più cartelle con la stessa data si sceglie da un elenco; se non ce ne sono, il menu indica le date più vicine che hanno slide.

Il calendario CSV, le sue voci di menu e la pianificazione automatica al venerdì delle notizie sono stati rimossi.

### 3.4 Caption proposta e modificabile
La caption viene ricavata dal `.md` associato alla cartella:
- titolo, con "Consigli di lettura … di <autore>" per i libri;
- sintesi, letta anche quando è scritta come blocco multiriga;
- un rimando al blog ("link in bio"), perché i link nella caption non sono cliccabili;
- hashtag ricavati dai tag del front matter, più quelli della tecnologia e quelli comuni, senza doppioni e fino a 30.

Un `caption.txt` presente nella cartella ha la precedenza. Prima di pubblicare la caption si può modificare nell'editor di sistema.

### 3.5 Durata dell'accesso
L'accesso generato dalla dashboard di Meta dura 60 giorni. Viene salvato in `lavoro/privato/instagram.json` (escluso da git, permessi 600) e rinnovato automaticamente a ogni pubblicazione se ha più di sette giorni: finché si pubblica almeno una volta ogni due mesi non scade mai. Il token si inserisce una sola volta. Per sostituirlo si cancella o si svuota il file: alla pubblicazione successiva il menu lo richiede. In alternativa si può incollare il token nudo direttamente nel file, che viene verificato e riscritto nel formato completo al primo uso. Un token scaduto o revocato (errore 190 dell'API) produce un messaggio con questa stessa indicazione.

### 3.6 Articoli nati dagli Excel mantenuti
Gli articoli del blog generati dagli Excel (layout `code`, programmati fino a settembre 2027) restano: sono contenuti del sito, non strumenti. Vengono eliminati solo gli script, i file `.xlsx`, le slide Excel generate e il calendario.

## 4. Architettura

- `script/devlog/instagram.py` (menu, solo libreria standard): ricerca delle cartelle per data, controllo dei doppioni sul registro, anteprima dell'ordine delle slide, proposta e modifica della caption, conferma finale.
- `script/pubblica_instagram.py` (Pillow per la conversione): tre comandi.
  - `configura`: verifica l'accesso sull'account e lo salva.
  - `verifica`: mostra l'account collegato, la quota delle ultime 24 ore e la scadenza.
  - `pubblica`: converte in JPEG, controlla le proporzioni, carica sul ramo, attende che gli URL siano raggiungibili, crea i contenitori delle singole slide e del carosello, attende che siano pronti, pubblica e registra l'esito. Una sola slide diventa un post singolo. Con `--dry-run` si ferma dopo la conversione.
- Stato: `lavoro/stato/instagram_pubblicati.json` (cartella, data, id del media, permalink, numero di slide).
- Menu, sezione 5: 5.1 Pubblica le slide di una data, 5.2 Configura l'accesso, 5.3 Verifica l'accesso.

### Configurazione una tantum (gratuita)
1. developers.facebook.com › crea un'app di tipo Business.
2. Aggiungi il prodotto Instagram › Configurazione API con login Instagram.
3. Genera il token di accesso aggiungendo l'account `@appuntidiunprogrammatore`, con i permessi `instagram_business_basic` e `instagram_business_content_publish`.
4. Nel menu, 5.2: incolla il token.

## 5. Scoperte durante lo sviluppo

- Le slide attuali sono tutte PNG RGB 1080×1080, già compatibili con le proporzioni ammesse (da 4:5 a 1.91:1). Le tabelle riassuntive, larghe 1080 e con altezza variabile, possono non esserlo: la pubblicazione le rifiuta con un messaggio esplicito invece di lasciarle ritagliare da Instagram.
- Le cartelle delle infografiche in `lavoro/output/infografiche/` non hanno la data nel nome: per pubblicarle vanno rinominate o copiate in `lavoro/output/instagram/<data>_<nome>/`.
- Più cartelle possono avere la stessa data (cinque notizie generate nella stessa sessione): la scelta da elenco è necessaria.
- Nella prova del caricamento su git, i percorsi relativi delle slide venivano risolti rispetto alla radice del repository e non alla cartella corrente. Sono stati resi assoluti.

## 6. Riepilogo finale

Consegnato:
- voce di menu per la pubblicazione per data;
- script di pubblicazione con l'API ufficiale;
- registro delle pubblicazioni;
- rimozione di tutta la parte Excel e del calendario.

Verifiche svolte:
- compilazione di tutti i moduli;
- ricerca delle cartelle sui dati reali (160 caroselli trovati);
- caption proposte per un articolo, un libro e un articolo tecnico;
- `--dry-run` su un libro con 10 slide (conversione e ordine `slide_1`…`slide_10` corretti);
- caricamento git simulato senza push (albero e commit corretti, `main` intatto);
- percorso del menu fino alla conferma finale.

Non ancora verificati, perché serve l'accesso reale all'account:
- push sul ramo `instagram-media`;
- chiamate all'API e pubblicazione effettiva.

Limiti noti:
- massimo 10 slide per carosello (le successive vengono escluse, con avviso);
- quota Instagram di 100 pubblicazioni via API ogni 24 ore;
- se l'accesso scade (più di 60 giorni senza pubblicare) va rigenerato dalla dashboard;
- le immagini restano sul ramo `instagram-media` anche dopo la pubblicazione.

File toccati:
- `script/pubblica_instagram.py` (nuovo)
- `script/devlog/instagram.py` (nuovo)
- `script/devlog/app.py`, `script/devlog/azioni.py`, `script/devlog/core.py`, `script/devlog/diagnostica.py`, `script/menu.py`, `script/percorsi.py`
- `.gitignore`, `CLAUDE.md`
- eliminati: `script/publish.py`, `script/devlog/calendario.py`, `script/articoli/excel_to_articoli.py`, `script/articoli/generazione_slide/generate_manuals_dark.py`, `script/articoli/generazione_slide/genera_csv_insta.py`, `lavoro/input/excel/`, `lavoro/stato/calendario_instagram.csv`, `lavoro/output/slide_excel/`, `lavoro/cache/codice_excel/`
