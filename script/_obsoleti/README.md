# Script obsoleti

Versioni superate o prove, conservate solo come riferimento. Non vengono richiamate
dal menu (`script/menu.py`) e i percorsi relativi al loro interno non sono più
garantiti dopo lo spostamento. La struttura delle sottocartelle riproduce la
posizione originale.

| File | Sostituito da | Motivo |
|---|---|---|
| `articoli/genera_notizie_pre_libro_slide.py` | `script/articoli/genera_notizie.py` | Versione precedente senza `--libri`, con cache condivisa in conflitto |
| `mind_map/mind_map_generator2.py` (v4.1) | `script/mind_map/mind_map_generator.py` (v5.0) | Stesse funzioni, senza font adattivo e con HTML SVG |
| `mind_map/mind_map_generator3.py` (v4.0) | `script/mind_map/mind_map_generator.py` (v5.0) | Solo PNG, argomenti manuali |
| `libri/libri_generator.py` | `script/libri/libri_generator_llm.py` | Pipeline NLP senza LLM: etichette duplicate e descrizioni prese dalla bibliografia |
| `articoli/generazione_slide/formatter_test.py` | voce Diagnostica del menu | Prova isolata di Prettier su un file inesistente |
| `articoli/generazione_slide/test_pdf.py` | voce Diagnostica del menu | Prova isolata di Playwright |
| `video_to_text/start.py`, `start_fast.py` | `script/video_to_text/video_download_to_text.py` | Liste di link scritte nel codice; ora un URL alla volta dal menu |

`articoli/generazione_slide/copie_excel/` contiene le quattro copie degli Excel che `generate_manuals_dark.py` leggeva dalla propria cartella: erano identiche byte per byte a quelle ora in `lavoro/input/excel/`, che è diventata l'unica copia letta dagli script. Si possono eliminare.
