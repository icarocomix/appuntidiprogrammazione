#!/usr/bin/env bash
# Pubblico il blog: add + commit "nuovi articoli" + push su main.
# Mi sposto nella radice del repository (la cartella di questo script), così il comando
# funziona da qualunque cartella venga lanciato, e mi fermo se non sono su main o se non
# c'è nulla da pubblicare, invece di fare un push di un ramo sbagliato.
set -euo pipefail

cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

RAMO_PUBBLICATO="main"
ramo_corrente="$(git rev-parse --abbrev-ref HEAD)"
if [[ "$ramo_corrente" != "$RAMO_PUBBLICATO" ]]; then
    echo "ERRORE: sei sul ramo '$ramo_corrente'; il sito si pubblica da '$RAMO_PUBBLICATO'. Nessuna modifica inviata." >&2
    exit 1
fi

if [[ -z "$(git status --porcelain)" ]]; then
    echo "Nessuna modifica da pubblicare."
    exit 0
fi

git add .

# Dopo l'add potrebbero non restare modifiche (es. solo file ignorati o permessi invariati).
if git diff --cached --quiet; then
    echo "Nessuna modifica da pubblicare dopo git add."
    exit 0
fi

git commit -m "nuovi articoli"
git push origin "$RAMO_PUBBLICATO"
echo "Pubblicazione inviata: il sito si aggiorna quando termina la CI di GitHub Pages."
