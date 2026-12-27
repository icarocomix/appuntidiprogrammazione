# Interfaccia del sito

Dal dicembre 2026 il sito usa l'interfaccia **«Linee»**: una mappa in cui ogni tecnologia è una linea e ogni serie di note una stazione. Il layout precedente è in `docs/interfaccia-precedente/`, con le istruzioni per ripristinarlo. I prototipi da cui è nata la scelta sono in `docs/mock-interfaccia/`. La cartella `docs/` non viene pubblicata.

## Decisioni in vigore

- **Serie esplicita**: ogni nota, anche programmata, ha il campo `serie` nel front matter con la chiave di un file di `_serie/`. Scartata la deduzione dai titoli, buona solo per i prototipi. Le notizie generate ricevono la serie dalla tecnologia; se il campo manca vale quella predefinita in `_config.yml`.
- **La mappa cresce da sola**: una stazione, e il tratto di linea che dipende da lei, compare solo quando ha almeno una nota pubblicata. Le stazioni per le note del 2027 sono già disposte.
- **Solo Liquid, niente plugin**: il gem `github-pages` lavora in modalità sicura e ignorerebbe plugin personalizzati.
- **Indirizzi invariati**: tutte le pagine già online mantengono il loro indirizzo. Due articoli che erano irraggiungibili, perché condividevano il nome con un altro, ne hanno ora uno proprio (campo `permalink`).
- **Pubblicazione programmata invariata**: conta solo il giorno, valutato durante il build. Tolto il controllo aggiuntivo in JavaScript, che non poteva mai intervenire: una copia vecchia della pagina contiene meno note, non di più.
- **Ricerca** su titolo, problema o sintesi, etichette, autore e serie, con un indice scaricato alla prima ricerca. Il corpo delle note resta fuori per tenerlo leggero.
- **Note tecniche**: il problema apre la pagina, seguito da obiettivo, scelta ed esempio. Se le sezioni non hanno i titoli attesi la nota viene mostrata così com'è.
- **Note già lette** ricordate solo nel browser di chi legge.
- **PDF** mostrato solo se il file esiste in `assets/pdf/`.
- **Slide dei libri** in `assets/img/libri/`, convertite in JPEG: quelle dentro `_libri/` verrebbero pubblicate tutte nella radice con lo stesso nome, sovrascrivendosi.
- **Contrasti**: testi almeno 4,5:1, elementi grafici necessari almeno 3:1, in entrambi i temi. Il giallo JavaScript è scurito nel tema chiaro per questo motivo.
- **Alternative scartate**: «Diagnosi» (ricerca per sintomo), «Quaderno» (ordine di data) e una griglia di schede con filtro per tag.

## Punti aperti

- Le slide in `_libri/` e `_articoli/` continuano a essere pubblicate anche nella radice del sito, dove non servono.
