#!/usr/bin/env bash
# Scarico le notizie nuove e ne genero articoli e slide in lavoro/output/notizie/.
#
#   ./scarica_articoli.sh                     notizie uscite dopo l'ultima già online (--dopo-ultima)
#   ./scarica_articoli.sh --date 2026-12-28   come sopra, con un'altra data nei nomi dei file
#   ./scarica_articoli.sh --dal 2026-12-19    notizie uscite dal giorno indicato
#   ./scarica_articoli.sh --help              tutte le opzioni di genera_notizie.py
#
# Non pubblico nulla: per portare le notizie nel blog servono il menu (voce 2.1) e deploy.sh.
set -euo pipefail

# Mi sposto nella radice del repository, così il comando funziona da qualunque cartella.
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

# Aggiungo --dopo-ultima solo se non è già stato scelto un altro filtro o un'altra modalità:
# genera_notizie.py non accetta --dal e --dopo-ultima insieme.
filtro=(--dopo-ultima)
for arg in "$@"; do
    case "$arg" in
        --dopo-ultima|--dal|--dal=*|--regenerate|--fix-frontmatter|--libri|--libri=*|-h|--help)
            filtro=() ;;
    esac
done

exec python3 script/articoli/genera_notizie.py "${filtro[@]}" "$@"
