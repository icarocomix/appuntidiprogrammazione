---
layout: post
title: "Introduzione alla segmentazione del testo internazionale con Intl.Segmenter in JavaScript"
sintesi: >
  Il post introduce la libreria JavaScript Intl.Segmenter per la segmentazione di testi a livello di parole, caratteri o frasi basata sulla lingua locale. Esegue l'elaborazione di testi internazionalizzati complessi e semplifica le comparazioni tra testi in lingue diverse.
date: 2026-09-29 12:00:00
tech: "js"
serie: "tipi"
tags: ["javascript", "segmentazione", "lingue non-latin", "intelligenza artificiale"]
link: "https://developer.mozilla.org/en-US/blog/javascript-intl-segmenter-i18n/"
---
## Introduzione alla segmentazione del testo internazionale con Intl.Segmenter in JavaScript

L'ultima generazione di browser ha introdotto un'ottimale ergonomia per la segmentazione del testo locale sensibile grazie al supporto della libreria JavaScript `Intl.Segmenter`. Questa funzionalità è particolarmente utile per gestire le lingue non-Latin, dove i metodi di manipolazione standard dei stringhe saranno inaffidabili.

## Funzionamento

`Intl.Segmenter` consente di segmentare un testo a livello di singole parole, caratteri o frasi basandosi sulla lingua locale del testo. Questo riduce enormemente le complessità delle attività come il conteggio di parole, spaziatura e confronto di stringhe, oltre a rendere più facile l'elaborazione di testi internazionalizzati complessi.

## Utilizzo

Per utilizzare `Intl.Segmenter`, è necessario passare un oggetto `options` contenente due parametri: la lingua locale (in formato BCP 47) e il livello di granularità da utilizzare: "word" per parole, "character" per singoli caratteri o "sentence" per frasi.

```javascript
const text = 'こんにちは、世界！'; // Esempio di testo giapponese
const jaSegmenter = new Intl.Segmenter('ja-JP', { granularity: 'word' });
const segments = jaSegmenter.segment(text);
```

Dopo aver segmentato il testo, è possibile filtrare solo le sezioni che rappresentano le parole usando la proprietà `isWordLike`. In questo modo, è possibile contare i caratteri e conoscere l'insieme delle parole che compongono un testo.

```javascript
const words = Array.from(segments)
.filter((item) => item.isWordLike)
.map((item) => item.value);
```

## Vantaggi e implicazioni pratiche

L'utilizzo di `Intl.Segmenter` ha molteplici vantaggi: la gestione delle parole, la spaziatura, il confronto di stringhe e la elaborazione di testi internazionalizzati complessi diventa più facile. Inoltre, consente di semplificare le comparazioni tra testi in lingue diverse, consentendo di concentrarsi sull'algoritmo senza dover occuparsi della manipolazione dei caratteri specifiche delle varie lingue.

## Conclusioni

Il supporto di `Intl.Segmenter` rappresenta un passo avanti nella gestione del testo locale sensibile in JavaScript e semplifica la vita ai sviluppatori che lavorano su applicazioni o pagine con contenuti multi-lingue. Se hai domande o se hai notato qualcosa di mancante, non esitare a [contattarci](mailto:developerrelations@google.com).

Spero che questo post abbia reso il mondo del testo internazionalizzato più facile e divertente da gestire!

---

Fonte originale: https://developer.mozilla.org/en-US/blog/javascript-intl-segmenter-i18n/