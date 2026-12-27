#!/usr/bin/env python3
"""Prepara per il sito le slide dei libri.

Le slide originali (_libri/<libro>/slide_N.png) sono pesanti e Jekyll le
pubblicherebbe tutte nella radice con lo stesso nome. Le converto in JPEG in
assets/img/libri/<libro>/NN.jpg, dove il layout del libro le trova da solo.
Rigenero solo quelle nuove o modificate.

Uso: python3 script/libri/slide_sito.py
"""
import re
from pathlib import Path

from PIL import Image

RADICE = Path(__file__).resolve().parents[2]
LATO = 800


def main():
    create = 0
    for cartella in sorted(p for p in (RADICE / "_libri").iterdir() if p.is_dir()):
        destinazione = RADICE / "assets/img/libri" / cartella.name.replace(" ", "-")
        for slide in cartella.glob("*.png"):
            numero = re.search(r"\d+", slide.stem)
            if not numero:
                continue
            jpg = destinazione / f"{int(numero[0]):02d}.jpg"
            if jpg.exists() and jpg.stat().st_mtime >= slide.stat().st_mtime:
                continue
            destinazione.mkdir(parents=True, exist_ok=True)
            with Image.open(slide) as immagine:
                immagine = immagine.convert("RGB")
                immagine.thumbnail((LATO, LATO))
                immagine.save(jpg, quality=82, optimize=True, progressive=True)
            create += 1
    print(f"Slide create o aggiornate: {create}")


if __name__ == "__main__":
    main()
