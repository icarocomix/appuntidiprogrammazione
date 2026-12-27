#!/usr/bin/env python3
"""Genera dati.js per i mock a partire dagli articoli e dai libri reali del blog.

Uso: python3 docs/mock-interfaccia/genera_dati.py [AAAA-MM-GG]
Includo solo i contenuti già pubblicati alla data indicata (default: oggi).
"""
import datetime
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

import yaml
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent.parent
OGGI = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()

# Serie tematica di ogni nota: (id serie, frammenti del titolo). Vince la prima
# corrispondenza. Nel sito vero diventerebbe un campo "serie" del front matter.
SERIE = [
    ("sicurezza", ["SpEL|Restrizione", "SSTI", "Escaping", "CSRF", "sec:authorize", "Argon2", "JWT",
                   "Timing Attacks", "Subresource", "Content Security", "WebCrypto"]),
    ("template", ["Fragment Caching", "th:with", "SpEL Compilation", "Inline JS"]),
    ("moduli", ["Type Conversion", "Validation Binding", "Server-Sent", "Post-Redirect", "ViewResolver"]),
    ("eventi", ["Event Sourcing", "CQRS"]),
    ("architettura", ["Inversion of Control", "Observer", "Monadi"]),
    ("v8", ["De-ottimizzazione", "Off-Main", "Hidden Classes", "Typed Arrays", "Garbage Collection"]),
    ("node", ["Libuv", "Zero-Copy", "Backpressure", "Microtask", "Cluster"]),
    ("tipi", ["Discriminated", "Template Literal", "Conditional Types", "Intl.Segmenter"]),
    ("replica", ["Replica", "Fencing", "Synchronous", "WAL Archiving", "Logical Decoding"]),
    ("spazio", ["pg_stat_bgwriter", "Visibility Map", "Freezing", "Bloat", "Autovacuum", "TOAST", "FSM", "Fillfactor"]),
    ("algoritmi", ["Naive Bayes", "Markov", "Kalman", "algoritmo EM", "PCA"]),
    ("ia-imprese", ["Governo", "Banche", "Proteggo", "ritardo", "crisi", "attacchi basati", "risposta agli incidenti",
                    "agenzie", "Productività", "ARXivar"]),
]

# Sintomo da cui parte chi cerca una soluzione: eccezioni per titolo, poi default di serie.
SINTOMI = [
    ("risorse", ["Observer", "Garbage Collection", "Zero-Copy", "Backpressure", "Cluster", "Typed Arrays", "Logical Decoding",
                 "Cascading", "Bloat", "FSM", "HTMX"]),
    ("guasti", ["Fencing", "Conflict", "WAL Archiving", "Quorum", "Freezing", "Post-Redirect", "Synthetic", "Precedenza",
                "ViewResolver", "Type Conversion", "Discriminated", "Event Sourcing", "Upgrade"]),
    ("lento", ["Synchronous Commit", "Reactive", "Monitoring Replication"]),
]
SINTOMO_SERIE = {"sicurezza": "esposto", "template": "lento", "v8": "lento", "node": "lento", "piani": "lento",
                 "spazio": "lento", "replica": "guasti"}


def cerca(tabella, titolo):
    for chiave, frammenti in tabella:
        for f in frammenti:
            if all(p.lower() in titolo.lower() for p in f.split("|")):
                return chiave
    return None


def riformatta_sql(codice):
    """Rimando a capo l'SQL che negli articoli è collassato su un unico paragrafo."""
    testo = re.sub(r"\s+", " ", codice).strip()
    pezzi = re.findall(r"/\*.*?\*/|(?:'[^']*'|\$\$.*?\$\$|(?!/\*)[^;'])+;?|.", testo)
    righe = []
    for pezzo in (p.strip() for p in pezzi):
        if not pezzo:
            continue
        if pezzo.startswith("/*"):
            if righe:
                righe.append("")
            riga = ""
            for parola in pezzo.split(" "):
                if riga and len(riga) + len(parola) > 74:
                    righe.append(riga)
                    riga = "   " + parola
                else:
                    riga = f"{riga} {parola}" if riga else parola
            righe.append(riga)
        elif "$$" in pezzo:
            righe.append(pezzo)
        else:
            corpo = re.sub(r" (FROM|WHERE|(?:LEFT |INNER )?JOIN|GROUP BY|ORDER BY|HAVING|LIMIT|AND(?! \d))\b",
                           r"\n  \1", pezzo)
            righe.extend(corpo.split("\n"))
    return "\n".join(righe)


def blocco_codice(lingua, codice):
    if lingua == "sql":
        codice = riformatta_sql(codice)
    try:
        lexer = get_lexer_by_name(lingua or "text")
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    corpo = highlight(codice, lexer, HtmlFormatter(nowrap=True))
    return f'<div class="codice" data-lingua="{html.escape(lingua or "testo")}"><pre tabindex="0"><code>{corpo}</code></pre></div>'


def in_linea(t):
    t = html.escape(t, quote=False)
    tenuti = []

    def tieni(m):
        tenuti.append(f"<code>{m[1]}</code>")
        return f"\0{len(tenuti) - 1}\0"

    t = re.sub(r"`([^`]+)`", tieni, t)
    t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return re.sub(r"\0(\d+)\0", lambda m: tenuti[int(m[1])], t)


def markdown(testo):
    """Convertitore minimo: copre i costrutti realmente usati negli articoli."""
    blocchi = []

    def fence(m):
        blocchi.append(blocco_codice(m[1].lower(), m[2]))
        return f"\n\n\1{len(blocchi) - 1}\1\n\n"

    testo = re.sub(r"^[ \t]*```(\w*)[^\n]*\n(.*?)^[ \t]*```[ \t]*$", fence, testo, flags=re.S | re.M)
    out, paragrafo, lista = [], [], None

    def chiudi():
        nonlocal lista
        if paragrafo:
            out.append(f"<p>{in_linea(' '.join(paragrafo))}</p>")
            paragrafo.clear()
        if lista:
            out.append(f"</{lista}>")
            lista = None

    for riga in testo.split("\n"):
        s = riga.strip()
        if not s:
            if paragrafo:
                chiudi()
            continue
        if m := re.fullmatch(r"\x01(\d+)\x01", s):
            chiudi()
            out.append(blocchi[int(m[1])])
        elif m := re.match(r"(#{1,6})\s+(.*)", s):
            chiudi()
            livello = min(max(len(m[1]), 2), 4)
            out.append(f"<h{livello}>{in_linea(m[2].strip('*# '))}</h{livello}>")
        elif re.fullmatch(r"[-*_]{3,}", s):
            chiudi()
        elif m := re.match(r"(?:([-*+])|\d+[.)])\s+(.*)", s):
            tipo = "ul" if m[1] else "ol"
            if paragrafo or lista != tipo:
                chiudi()
                out.append(f"<{tipo}>")
                lista = tipo
            out.append(f"<li>{in_linea(m[2])}</li>")
        elif s.startswith(">"):
            chiudi()
            out.append(f"<blockquote>{in_linea(s.lstrip('> '))}</blockquote>")
        else:
            if lista:
                chiudi()
            paragrafo.append(s)
    chiudi()
    return "\n".join(out)


def campo(corpo, regex):
    m = re.search(regex, corpo, re.S | re.M)
    return re.sub(r"\s+", " ", m[1]).strip() if m else ""


def leggi(percorso):
    m = re.match(r"---\s*\n(.*?)\n---\s*\n?(.*)", percorso.read_text(encoding="utf8"), re.S)
    try:
        meta = yaml.safe_load(m[1])
    except yaml.YAMLError:
        # Front matter non valido (sintesi non indentata): recupero i campi riga per riga.
        meta = {k: v.strip().strip('"') for k, v in re.findall(r"^(layout|title|date|tech):\s*(.+)$", m[1], re.M)}
        meta["sintesi"] = campo(m[1], r"^sintesi: >\n(.*?)(?=^date:)")
        print("front matter non valido:", percorso.name)
    return meta, m[2]


def main():
    note = []
    for percorso in sorted([*RADICE.glob("_articoli/*.md"), *RADICE.glob("_libri/*.md")]):
        meta, corpo = leggi(percorso)
        data = str(meta["date"])[:10]
        if data > OGGI:
            continue
        titolo = str(meta["title"]).strip()
        problema = campo(corpo, r"\*\*Problema:\*\*(.*?)(?=\n\s*\n|\*\*Perché)")
        libro = meta["layout"] == "libro"
        tipo = "libro" if libro else "nota" if problema else "articolo"
        tech = str(meta.get("tech", "")).lower()
        etichette = [str(t).lower() for t in meta.get("tags") or []]
        if libro:
            serie = "libri-ia" if "algoritmo" in titolo.lower() else (
                "design" if re.search("UX|Design", titolo) else "creativita")
            area = "libri"
        else:
            serie = cerca(SERIE, titolo)
            area = "ia" if serie == "algoritmi" or tech in ("ia", "default", "statistica") else (
                "javascript" if tech in ("javascript", "js") else
                "sql" if tech == "sql" else
                "ia" if tech == "postgresql" else "java")
            if not serie:
                serie = {"java": "componenti" if problema else "novita-java", "sql": "piani", "ia": "novita-ia"}[area]
        sintomo = None
        if problema:
            sintomo = cerca(SINTOMI, titolo) if serie != "sicurezza" else None
            sintomo = sintomo or SINTOMO_SERIE.get(serie, "manutenzione")
        slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^\d{4}-\d\d-\d\d-", "", percorso.stem).lower()).strip("-")
        resto = corpo
        if problema:
            resto = re.split(r"^## Esempio Implementativo.*$", corpo, maxsplit=1, flags=re.M)[-1]
        cartella = percorso.with_suffix("")
        slide = []
        if libro:
            if not cartella.is_dir():
                cartella = next(iter(RADICE.glob(f"_libri/{data}*/")), cartella)
            slide = sorted((p.name for p in cartella.glob("*.png")), key=lambda n: int(re.search(r"\d+", n)[0]))
            slide = [f"../../_libri/{cartella.name}/{n}" for n in slide]
        note.append({
            "slug": slug, "titolo": titolo, "data": data, "tipo": tipo, "area": area, "serie": serie, "sintomo": sintomo,
            "sintesi": re.sub(r"\s+", " ", str(meta.get("sintesi") or "")).strip(),
            "problema": problema, "perche": campo(corpo, r"\*\*Perché:\*\*(.*?)(?=\n\s*\n|^##)"),
            "esigenza": campo(corpo, r"## Esigenza Reale\s*\n(.*?)(?=^##)") if problema else "",
            "tag": etichette, "pdf": f"../../assets/pdf/{meta['pdf_file']}" if meta.get("pdf_file") else "",
            "link": meta.get("link") or "", "copertina": meta.get("link_img") or "", "autore": meta.get("autore") or "",
            "slide": slide, "corpo": markdown(resto),
        })
    note.sort(key=lambda n: (n["data"], n["slug"]))
    # Slug ripetuti in date diverse: aggiungo la data, così ogni indirizzo è univoco.
    visti = set()
    for n in note:
        if n["slug"] in visti:
            n["slug"] += f"-{n['data']}"
        visti.add(n["slug"])
    # I PDF dichiarati ma assenti in assets/pdf/ non li propongo: sarebbero link rotti.
    mancanti = [n for n in note if n["pdf"] and not (QUI / n["pdf"]).exists()]
    for n in mancanti:
        n["pdf"] = ""
    dati = json.dumps({"oggi": OGGI, "note": note}, ensure_ascii=False).replace("</", "<\\/")
    (QUI / "dati.js").write_text(f"window.DATI = {dati};\n", encoding="utf8")
    print(len(note), "contenuti", (QUI / "dati.js").stat().st_size // 1024, "KB")
    for k in ("tipo", "area", "serie", "sintomo"):
        print(k, dict(Counter(n[k] for n in note)))
    print("PDF dichiarati ma assenti:", len(mancanti), [n["slug"] for n in mancanti])


if __name__ == "__main__":
    main()
