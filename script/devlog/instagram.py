"""
Pubblicazione su Instagram dal menu.

Le slide da pubblicare stanno in cartelle il cui nome inizia con una data
(`AAAA-MM-GG-...`): notizie e articoli in _articoli/, libri in _libri/, notizie non
ancora pubblicate nel blog in lavoro/output/notizie/, caroselli preparati a mano in
lavoro/output/instagram/ e infografiche in lavoro/output/infografiche/. Il menu chiede
la data, propone una caption ricavata dal .md associato e lascia il caricamento a
script/pubblica_instagram.py (API ufficiale di Instagram).
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import core

SCRIPT = core.SCRIPT_DIR / "pubblica_instagram.py"
MAX_SLIDE = 10
MAX_HASHTAG = 30

# Cartelle in cui cerco le slide, in ordine di priorità: se la stessa cartella esiste sia in
# lavoro/output/notizie/ sia in _articoli/ (dopo la pubblicazione nel blog) tengo la seconda.
SORGENTI = [
    ("articolo", core.ARTICOLI_DIR),
    ("libro", core.LIBRI_DIR),
    ("carosello", core.INSTAGRAM_DIR),
    ("infografica", core.INFOGRAFICHE_OUTPUT_DIR),
    ("notizia", core.NOTIZIE_DIR),
]
DATA_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[-_ ]|$)")

TAG_PER_TECH = {
    "java": "#java #springboot #backend",
    "js": "#javascript #nodejs #webdev",
    "javascript": "#javascript #nodejs #webdev",
    "thymeleaf": "#thymeleaf #springboot #frontend",
    "db": "#database #postgresql #sql",
    "ia": "#ai #intelligenzaartificiale #llm",
    "ai": "#ai #intelligenzaartificiale #llm",
}
TAG_LIBRI = "#consiglidilettura #libri #bookstagram"
TAG_UNIVERSALI = "#developers #coding #programming"


@dataclass
class Carosello:
    tipo: str
    cartella: Path
    data: date

    @property
    def slide(self) -> list[Path]:
        return core.images_in(self.cartella)

    @property
    def md(self) -> Path | None:
        """Il .md accanto alla cartella (_articoli/, _libri/) o dentro (lavoro/output/notizie/)."""
        accanto = self.cartella.parent / f"{self.cartella.name}.md"
        if accanto.is_file():
            return accanto
        return next(iter(sorted(self.cartella.glob("*.md"))), None)


def caroselli() -> list[Carosello]:
    trovati, nomi = [], set()
    for tipo, base in SORGENTI:
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            m = DATA_RE.match(d.name)
            if not (m and d.is_dir() and d.name not in nomi and core.images_in(d)):
                continue
            try:
                giorno = date.fromisoformat(m.group(1))
            except ValueError:
                continue
            nomi.add(d.name)
            trovati.append(Carosello(tipo, d, giorno))
    return trovati


# ---------------------------------------------------------------------------
# Caption
# ---------------------------------------------------------------------------
def _front_matter(md: Path) -> dict:
    """Oltre ai campi semplici letti da core.read_front_matter mi servono la sintesi,
    spesso scritta come blocco multiriga (`sintesi: >`), e i tag in forma di lista."""
    campi = core.read_front_matter(md)
    try:
        testo = md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return campi
    fm = re.match(r"^---\s*\n(.*?)\n---", testo, re.DOTALL)
    if not fm:
        return campi
    blocco = re.search(r"^sintesi:\s*[>|]-?\s*\n((?:[ \t]+.*\n?)+)", fm.group(1) + "\n", re.MULTILINE)
    if blocco:
        campi["sintesi"] = " ".join(r.strip() for r in blocco.group(1).splitlines() if r.strip())
    tags = campi.get("tags", "")
    campi["tags_lista"] = [t.strip().strip('"').strip("'") for t in tags.strip("[]").split(",") if t.strip()]
    return campi


def _hashtag(parole: list[str]) -> list[str]:
    out = []
    for p in parole:
        h = core.slugify(p, "")
        if h and not h.isdigit():
            out.append(f"#{h}")
    return out


def caption_proposta(c: Carosello) -> str:
    # Un carosello preparato a mano ha già la sua caption: la uso così com'è
    preparata = c.cartella / "caption.txt"
    if preparata.is_file():
        return preparata.read_text(encoding="utf-8").strip()

    fm = _front_matter(c.md) if c.md else {}
    titolo = fm.get("title") or re.sub(r"[-_]+", " ", DATA_RE.sub("", c.cartella.name)).strip().capitalize()
    righe = [titolo]
    if c.tipo == "libro" and fm.get("autore"):
        righe[0] = f"Consigli di lettura: {titolo} di {fm['autore']}"
    if fm.get("sintesi"):
        righe += ["", fm["sintesi"]]
    if c.tipo in ("articolo", "libro"):
        righe += ["", "L'approfondimento completo è sul blog: link in bio."]

    tech = (fm.get("tech") or "").lower()
    tags = _hashtag(fm.get("tags_lista", []))
    tags += (TAG_LIBRI if c.tipo == "libro" else TAG_PER_TECH.get(tech, "#technews")).split()
    tags += TAG_UNIVERSALI.split()
    unici = list(dict.fromkeys(tags))[:MAX_HASHTAG]  # tolgo i doppioni mantenendo l'ordine
    return "\n".join(righe) + "\n\n" + " ".join(unici)


def _modifica_nell_editor(testo: str) -> str:
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or next(
        (e for e in ("nano", "vim", "vi") if shutil.which(e)), None)
    if not editor:
        core.warn("Nessun editor trovato (imposta EDITOR): scrivi la caption su una riga.")
        return core.ask("Caption", testo)
    with tempfile.NamedTemporaryFile("w+", suffix=".txt", encoding="utf-8", delete=False) as f:
        f.write(testo + "\n")
        percorso = Path(f.name)
    try:
        subprocess.run([*editor.split(), str(percorso)], check=False)
        return percorso.read_text(encoding="utf-8").strip()
    finally:
        percorso.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Azioni del menu
# ---------------------------------------------------------------------------
def _gia_pubblicati() -> dict[str, dict]:
    if not core.INSTAGRAM_PUBBLICATI_JSON.is_file():
        return {}
    try:
        return {v["cartella"]: v for v in json.loads(core.INSTAGRAM_PUBBLICATI_JSON.read_text(encoding="utf-8"))}
    except (json.JSONDecodeError, KeyError, TypeError):
        core.warn(f"{core.rel(core.INSTAGRAM_PUBBLICATI_JSON)} non è leggibile: non posso segnalare i doppioni.")
        return {}


def _etichetta(c: Carosello, pubblicati: dict) -> str:
    stato = core.green(" ✔ già pubblicato") if core.rel(c.cartella) in pubblicati else ""
    return f"[{c.tipo:<11}] {core.rel(c.cartella)} ({len(c.slide)} slide){stato}"


def configurato() -> bool:
    """Stesso criterio di pubblica_instagram.py: file assente o vuoto = da configurare."""
    f = core.INSTAGRAM_CONFIG_JSON
    return f.is_file() and bool(f.read_text(encoding="utf-8").strip())


def pubblica() -> None:
    if not configurato():
        core.warn("Accesso a Instagram non ancora configurato (o file dell'accesso vuoto).")
        if core.confirm("Lo configuro adesso?", True):
            configura()
        if not configurato():
            return

    tutti = caroselli()
    giorno = core.ask_date("Data delle slide da pubblicare", date.today())
    del_giorno = [c for c in tutti if c.data == giorno]
    if not del_giorno:
        core.warn(f"Nessuna cartella di slide con data {giorno.isoformat()}.")
        vicine = sorted({c.data for c in tutti}, key=lambda d: abs((d - giorno).days))[:6]
        if vicine:
            core.info("Date più vicine con slide: " + ", ".join(d.isoformat() for d in sorted(vicine)))
        return

    pubblicati = _gia_pubblicati()
    if len(del_giorno) == 1:
        scelto = del_giorno[0]
        core.info(_etichetta(scelto, pubblicati))
    else:
        scelto = core.choose("Carosello da pubblicare", del_giorno, label=lambda c: _etichetta(c, pubblicati))

    precedente = pubblicati.get(core.rel(scelto.cartella))
    if precedente and not core.confirm(
            f"Già pubblicato il {precedente['pubblicato'][:10]} ({precedente.get('permalink') or precedente['media_id']}): pubblico di nuovo?"):
        return

    slide = scelto.slide
    print(core.bold("\nSlide, nell'ordine del carosello:"))
    for i, s in enumerate(slide[:MAX_SLIDE], start=1):
        print(f"  {i:>2}. {s.name}")
    if len(slide) > MAX_SLIDE:
        core.warn(f"{len(slide)} slide: Instagram ne accetta {MAX_SLIDE}, le ultime {len(slide) - MAX_SLIDE} restano fuori.")

    caption = caption_proposta(scelto)
    while True:
        print(core.bold("\nCaption:\n") + caption + core.dim(f"\n({len(caption)}/2200 caratteri)"))
        if core.confirm("Va bene così?", True):
            break
        caption = _modifica_nell_editor(caption)

    if not core.confirm(f"Pubblico ora {min(len(slide), MAX_SLIDE)} slide su Instagram?"):
        return
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as f:
        f.write(caption)
        file_caption = Path(f.name)
    try:
        core.run_python(SCRIPT, ["pubblica", str(scelto.cartella), "--caption-file", str(file_caption)], cwd=core.REPO_ROOT)
    finally:
        file_caption.unlink(missing_ok=True)


def configura() -> None:
    core.info("Serve un token dell'API di Instagram (gratuito). Procedura una tantum:")
    print("""  1. developers.facebook.com › Le mie app › Crea app (tipo 'Business'); nessun pagamento richiesto.
  2. Nell'app aggiungi il prodotto 'Instagram' › 'Configurazione API con login Instagram'.
  3. 'Genera token di accesso' › Aggiungi account › accedi con @appuntidiunprogrammatore
     e concedi i permessi (instagram_business_basic, instagram_business_content_publish).
  4. Copia il token generato e incollalo qui sotto: viene salvato in lavoro/privato/instagram.json
     e non verrà più chiesto. Per cambiarlo, cancella o svuota quel file.
  L'app può restare in modalità sviluppo: pubblica sul tuo account senza revisione di Meta.""")
    core.run_python(SCRIPT, ["configura"], cwd=core.REPO_ROOT)


def verifica() -> None:
    core.run_python(SCRIPT, ["verifica"], cwd=core.REPO_ROOT)
