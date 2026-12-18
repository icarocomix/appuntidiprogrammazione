#!/usr/bin/env python3
"""
Menu del progetto DevLog: raccoglie in un unico punto tutti gli script del blog
(notizie, articoli, libri, infografiche, pubblicazione su Instagram e del sito).

Uso (da qualunque cartella):
    python3 script/menu.py
    python3 script/menu.py --debug     # mostra lo stack trace degli errori imprevisti
"""

import sys
from pathlib import Path

# Rendo importabile il pacchetto devlog anche lanciando il file da un'altra cartella
sys.path.insert(0, str(Path(__file__).resolve().parent))

from devlog.app import main  # noqa: E402

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
