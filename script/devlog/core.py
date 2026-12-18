"""
Nucleo del menu: percorsi del repository, esecuzione degli script e input da terminale.

I percorsi dei dati (lavoro/input, output, stato, cache) sono definiti una sola volta
in script/percorsi.py, condiviso con gli script; qui aggiungo le cartelle del codice,
così le voci di menu dichiarano solo *cosa* lanciare e *da dove*.
"""

import os
import re
import shlex
import signal
import subprocess
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Percorsi
# ---------------------------------------------------------------------------
# Il menu viene lanciato da script/menu.py, che mette script/ in sys.path
from percorsi import (  # noqa: E402
    ARTICOLI_DIR, INFOGRAFICHE_INPUT_DIR, INFOGRAFICHE_OUTPUT_DIR, INSTAGRAM_CONFIG_JSON,
    INSTAGRAM_DIR, INSTAGRAM_PUBBLICATI_JSON, LIBRI_DIR, LIBRI_OUTPUT_DIR,
    LIBRI_TESTI_DIR, NOTIZIE_DIR, REPO_ROOT, SCRIPT_DIR, TAG_CACHE_JSON,
    TRASCRIZIONI_DIR,
)

# Cartelle del codice
ARTICOLI_SCRIPT_DIR = SCRIPT_DIR / "articoli"
SLIDE_DIR = ARTICOLI_SCRIPT_DIR / "generazione_slide"
LIBRI_SCRIPT_DIR = SCRIPT_DIR / "libri"
MIND_MAP_DIR = SCRIPT_DIR / "mind_map"
VIDEO_DIR = SCRIPT_DIR / "video_to_text"
INFOGRAFICA_APP_DIR = SCRIPT_DIR / "infografica"

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}

# Uso lo stesso interprete che esegue il menu: è quello con tutte le librerie installate.
PYTHON = os.environ.get("DEVLOG_PYTHON", sys.executable)


# ---------------------------------------------------------------------------
# Output colorato (disattivato se l'output non è un terminale o con NO_COLOR)
# ---------------------------------------------------------------------------
_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


def bold(t: str) -> str: return _c("1", t)
def dim(t: str) -> str: return _c("2", t)
def green(t: str) -> str: return _c("32", t)
def yellow(t: str) -> str: return _c("33", t)
def red(t: str) -> str: return _c("31", t)
def cyan(t: str) -> str: return _c("36", t)


def info(msg: str) -> None: print(cyan("ℹ ") + msg)
def ok(msg: str) -> None: print(green("✔ ") + msg)
def warn(msg: str) -> None: print(yellow("⚠ ") + msg)
def error(msg: str) -> None: print(red("✖ ") + msg)


def rel(path: Path) -> str:
    """Percorso leggibile relativo alla radice del repository (se possibile)."""
    try:
        return Path(path).resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


class Annullato(Exception):
    """Sollevata quando l'utente annulla un'operazione durante l'inserimento dei dati."""


# ---------------------------------------------------------------------------
# Input da terminale
# ---------------------------------------------------------------------------
def ask(prompt: str, default: str | None = None, required: bool = True) -> str:
    """Chiedo un valore testuale; invio vuoto = default, 'q' = annulla l'operazione."""
    suffix = f" [{default}]" if default not in (None, "") else ""
    while True:
        try:
            value = input(f"{prompt}{suffix}: ").strip()
        except EOFError:
            raise Annullato()
        if value.lower() == "q":
            raise Annullato()
        if not value and default is not None:
            return default
        if value or not required:
            return value
        warn("Valore obbligatorio (q per annullare).")


def confirm(prompt: str, default: bool = False) -> bool:
    hint = "S/n" if default else "s/N"
    while True:
        try:
            value = input(f"{prompt} [{hint}]: ").strip().lower()
        except EOFError:
            raise Annullato()
        if not value:
            return default
        if value in ("s", "si", "sì", "y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        if value == "q":
            raise Annullato()


def ask_date(prompt: str, default: date | None = None) -> date:
    default = default or date.today()
    while True:
        value = ask(f"{prompt} (AAAA-MM-GG)", default.isoformat())
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            warn("Formato data non valido.")


def choose(prompt: str, options: list, label=str, allow_filter: bool = True):
    """Mostro un elenco numerato e restituisco l'elemento scelto.

    Con molte voci (es. 333 articoli) un elenco completo è illeggibile: scrivendo
    del testo invece di un numero filtro le voci che lo contengono."""
    if not options:
        raise Annullato()
    shown = list(options)
    while True:
        print()
        limit = 40
        for i, opt in enumerate(shown[:limit], start=1):
            print(f"  {bold(str(i).rjust(3))}  {label(opt)}")
        if len(shown) > limit:
            print(dim(f"  … altre {len(shown) - limit} voci: scrivi del testo per filtrare"))
        hint = "numero" + (", testo per filtrare" if allow_filter else "") + ", q per annullare"
        try:
            value = input(f"{prompt} ({hint}): ").strip()
        except EOFError:
            raise Annullato()
        if value.lower() == "q":
            raise Annullato()
        if value.isdigit() and 1 <= int(value) <= min(len(shown), limit):
            return shown[int(value) - 1]
        if allow_filter and value:
            filtered = [o for o in options if value.lower() in label(o).lower()]
            if filtered:
                shown = filtered
                continue
            warn(f"Nessuna voce contiene '{value}'.")
            shown = list(options)
            continue
        warn("Scelta non valida.")


def pause() -> None:
    try:
        input(dim("\nInvio per tornare al menu… "))
    except EOFError:
        pass


# ---------------------------------------------------------------------------
# Esecuzione dei comandi
# ---------------------------------------------------------------------------
def _env_with_pythonpath(extra: dict | None) -> dict:
    env = os.environ.copy()
    # Aggiungo script/ al PYTHONPATH: diversi script importano code_formatter.py
    # che vive lì, indipendentemente dalla loro cartella.
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(SCRIPT_DIR), env.get("PYTHONPATH", "")) if p)
    env.setdefault("PYTHONUNBUFFERED", "1")
    if extra:
        env.update(extra)
    return env


def run(cmd: list, cwd: Path, env: dict | None = None) -> int:
    """Eseguo un comando mostrando cosa lancio e da dove; Ctrl+C interrompe il
    comando ma non il menu."""
    printable = " ".join(shlex.quote(str(c)) for c in cmd)
    print(dim(f"\n$ (cd {rel(cwd)}) {printable}\n"))
    try:
        proc = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd), env=_env_with_pythonpath(env))
    except FileNotFoundError as e:
        error(f"Comando non trovato: {e.filename}")
        return 127
    try:
        code = proc.wait()
    except KeyboardInterrupt:
        # Inoltro l'interruzione al processo figlio e gli lascio il tempo di chiudersi
        # (Playwright e Streamlit devono chiudere i propri sottoprocessi).
        proc.send_signal(signal.SIGINT)
        try:
            code = proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            code = proc.wait()
        warn("Interrotto dall'utente.")
        return code
    if code == 0:
        ok("Completato.")
    else:
        error(f"Il comando è terminato con codice {code}.")
    return code


def run_python(script: Path, args: list | None = None, cwd: Path | None = None, env: dict | None = None) -> int:
    if not script.exists():
        error(f"Script non trovato: {rel(script)}")
        return 1
    return run([PYTHON, script, *(args or [])], cwd=cwd or script.parent, env=env)


def capture(cmd: list, cwd: Path | None = None, timeout: int = 15) -> tuple[int, str]:
    """Eseguo un comando breve catturandone l'output (per la diagnostica)."""
    try:
        res = subprocess.run([str(c) for c in cmd], cwd=str(cwd or REPO_ROOT), capture_output=True,
                             text=True, timeout=timeout)
        return res.returncode, (res.stdout + res.stderr).rstrip()  # niente strip a sinistra: git status usa le colonne iniziali
    except FileNotFoundError:
        return 127, "non trovato"
    except subprocess.TimeoutExpired:
        return 124, "timeout"


# ---------------------------------------------------------------------------
# Utilità su file e testi
# ---------------------------------------------------------------------------
def slugify(text: str, sep: str = "-") -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", sep, ascii_text.lower()).strip(sep)


def natural_key(path: Path):
    """Chiave di ordinamento per l'ultimo numero nel nome: 2.png < 10.png, slide_2 < slide_10."""
    nums = re.findall(r"\d+", path.stem)
    return (int(nums[-1]), path.name) if nums else (float("inf"), path.name)


def images_in(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT), key=natural_key)


def read_front_matter(md_path: Path) -> dict:
    """Leggo i campi semplici 'chiave: valore' del front matter YAML.

    Mi bastano titolo, data, tech e autore: evito una dipendenza da PyYAML e non
    fallisco sui front matter scritti a mano con valori multiriga (sintesi: >)."""
    fields = {}
    try:
        text = md_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return fields
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return fields
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if kv and kv.group(2) not in (">", "|", ">-", "|-"):
            fields[kv.group(1)] = kv.group(2).strip().strip('"').strip("'")
    return fields
