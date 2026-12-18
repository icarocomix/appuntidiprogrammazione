"""
pubblica_instagram.py — pubblica un carosello di slide sull'account Instagram
professionale tramite l'API ufficiale di Instagram (Instagram API with Instagram Login).

L'API è gratuita ma non accetta file: vuole un URL pubblico per ogni immagine, in JPEG.
Per questo lo script:
  1. converte le slide in JPEG in lavoro/cache/instagram/<cartella>/;
  2. le carica sul ramo `instagram-media` del repository GitHub (pubblico), senza
     toccare il ramo corrente né la cartella di lavoro;
  3. crea i contenitori del carosello puntando agli URL raw.githubusercontent.com
     del commit appena caricato, attende che Instagram li elabori e pubblica;
  4. registra la pubblicazione in lavoro/stato/instagram_pubblicati.json.

Il token (validità 60 giorni) sta in lavoro/privato/instagram.json, escluso da git, e
viene rinnovato in automatico a ogni pubblicazione se ha più di una settimana.

Uso:
    python3 script/pubblica_instagram.py configura
    python3 script/pubblica_instagram.py verifica
    python3 script/pubblica_instagram.py pubblica <cartella> --caption-file <file> [--dry-run]
"""

import argparse
import getpass
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import percorsi  # noqa: E402

GRAPH_URL = "https://graph.instagram.com"
MEDIA_BRANCH = "instagram-media"
ACCOUNT_ATTESO = "appuntidiunprogrammatore"

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
MAX_SLIDE = 10
MAX_CAPTION = 2200
MAX_HASHTAG = 30
# Limiti dell'API sulle immagini: rapporto larghezza/altezza tra 4:5 e 1.91:1, larghezza
# massima 1440 px (oltre Instagram ridimensiona comunque), JPEG fino a 8 MB.
RAPPORTO_MIN, RAPPORTO_MAX = 4 / 5, 1.91
LARGHEZZA_MAX = 1440
RINNOVO_DOPO = timedelta(days=7)
DURATA_TOKEN = timedelta(days=60)


class ErroreInstagram(Exception):
    pass


# ---------------------------------------------------------------------------
# Configurazione (token e account)
# ---------------------------------------------------------------------------
def configurato() -> bool:
    """Il file cancellato o svuotato vale come "da configurare": è il modo previsto per
    cambiare token senza toccare altro."""
    f = percorsi.INSTAGRAM_CONFIG_JSON
    return f.is_file() and bool(f.read_text(encoding="utf-8").strip())


def _config_da_token(token: str) -> dict:
    info = account(token)
    print(f"✔ Token valido per @{info.get('username')} (id {info.get('user_id')}, tipo {info.get('account_type', '?')}).")
    if info.get("username") != ACCOUNT_ATTESO:
        print(f"⚠ Attenzione: l'account atteso è @{ACCOUNT_ATTESO}.")
    ora = datetime.now()
    config = {
        "access_token": token,
        "user_id": str(info["user_id"]),
        "username": info.get("username"),
        "rinnovato": ora.isoformat(timespec="seconds"),
        "scadenza": (ora + DURATA_TOKEN).date().isoformat(),
    }
    salva_config(config)
    print(f"✔ Salvato in {percorsi.relativo(percorsi.INSTAGRAM_CONFIG_JSON)} (escluso da git): non verrà più chiesto.")
    return config


def carica_config() -> dict:
    if not configurato():
        raise ErroreInstagram("Accesso a Instagram non configurato: lancia prima 'configura' "
                              "(menu: Instagram › Configura l'accesso).")
    testo = percorsi.INSTAGRAM_CONFIG_JSON.read_text(encoding="utf-8").strip()
    try:
        config = json.loads(testo)
    except json.JSONDecodeError:
        # Accetto anche il token incollato a mano nel file, senza JSON: lo verifico e
        # riscrivo il file nel formato completo.
        return _config_da_token(testo)
    if not isinstance(config, dict) or not config.get("access_token") or not config.get("user_id"):
        raise ErroreInstagram(f"{percorsi.relativo(percorsi.INSTAGRAM_CONFIG_JSON)} è incompleto: "
                              "svuotalo o cancellalo e configura di nuovo l'accesso.")
    return config


def salva_config(config: dict) -> None:
    # Scrivo il token con permessi 600 in una cartella 700: è una credenziale e non
    # deve essere leggibile da altri utenti della macchina.
    percorsi.PRIVATO_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(percorsi.PRIVATO_DIR, 0o700)
    tmp = percorsi.INSTAGRAM_CONFIG_JSON.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    tmp.replace(percorsi.INSTAGRAM_CONFIG_JSON)


# ---------------------------------------------------------------------------
# Chiamate all'API
# ---------------------------------------------------------------------------
def _api(metodo: str, percorso: str, token: str, **params) -> dict:
    """Chiamo l'API passando il token come parametro; in caso di errore riporto il
    messaggio di Instagram, che di solito spiega esattamente cosa non va."""
    params["access_token"] = token
    dati = urllib.parse.urlencode(params).encode()
    url = f"{GRAPH_URL}/{percorso.lstrip('/')}"
    if metodo == "GET":
        req = urllib.request.Request(f"{url}?{dati.decode()}")
    else:
        req = urllib.request.Request(url, data=dati, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "replace")
        try:
            err = json.loads(corpo).get("error", {})
            msg = err.get("error_user_msg") or err.get("message") or corpo
            codice = f" (codice {err.get('code')}{'/' + str(err['error_subcode']) if err.get('error_subcode') else ''})"
        except (json.JSONDecodeError, AttributeError):
            msg, codice = corpo[:500], ""
        # Codice 190 = token scaduto o revocato: indico come sostituirlo
        if '(codice 190' in codice:
            msg += (f" — token non più valido: svuota o cancella {percorsi.relativo(percorsi.INSTAGRAM_CONFIG_JSON)} "
                    "e rigenera il token dalla dashboard Meta (menu: Instagram › Configura l'accesso).")
        # Non includo mai l'URL della richiesta nel messaggio: con GET conterrebbe il token
        raise ErroreInstagram(f"{percorso.split('?')[0]}: HTTP {e.code}{codice}: {msg}") from None
    except urllib.error.URLError as e:
        raise ErroreInstagram(f"Instagram non raggiungibile: {e.reason}") from None


def account(token: str) -> dict:
    return _api("GET", "me", token, fields="user_id,username,account_type")


def rinnova_token(config: dict, forza: bool = False) -> dict:
    """Rinnovo il token long-lived se ha più di una settimana: ogni rinnovo riparte da
    60 giorni, quindi basta pubblicare almeno una volta ogni due mesi per non scadere."""
    rinnovato = datetime.fromisoformat(config.get("rinnovato", "1970-01-01T00:00:00"))
    if not forza and datetime.now() - rinnovato < RINNOVO_DOPO:
        return config
    try:
        res = _api("GET", "refresh_access_token", config["access_token"], grant_type="ig_refresh_token")
    except ErroreInstagram as e:
        # Un token con meno di 24 ore non si può rinnovare: non è un problema, resta valido
        scadenza = config.get("scadenza", "?")
        print(f"⚠ Rinnovo del token non riuscito ({e}). Scadenza stimata: {scadenza}.")
        return config
    ora = datetime.now()
    config["access_token"] = res["access_token"]
    config["rinnovato"] = ora.isoformat(timespec="seconds")
    config["scadenza"] = (ora + timedelta(seconds=int(res.get("expires_in", DURATA_TOKEN.total_seconds())))).date().isoformat()
    salva_config(config)
    print(f"✔ Token rinnovato, nuova scadenza: {config['scadenza']}.")
    return config


def attendi_contenitore(container_id: str, token: str, timeout: int = 180) -> None:
    """Instagram scarica ed elabora le immagini in modo asincrono: pubblico solo quando
    il contenitore è FINISHED, altrimenti media_publish fallisce."""
    inizio = time.monotonic()
    while True:
        stato = _api("GET", container_id, token, fields="status_code,status").get("status_code")
        if stato in ("FINISHED", "PUBLISHED"):
            return
        if stato in ("ERROR", "EXPIRED"):
            raise ErroreInstagram(f"Instagram ha rifiutato il contenitore {container_id} (stato {stato}).")
        if time.monotonic() - inizio > timeout:
            raise ErroreInstagram(f"Il contenitore {container_id} non è pronto dopo {timeout} s (stato {stato}).")
        time.sleep(3)


# ---------------------------------------------------------------------------
# Preparazione delle slide
# ---------------------------------------------------------------------------
def _natural_key(p: Path):
    nums = re.findall(r"\d+", p.stem)
    return (int(nums[-1]), p.name) if nums else (float("inf"), p.name)


def slide_della_cartella(cartella: Path) -> list[Path]:
    return sorted((p for p in cartella.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT), key=_natural_key)


def slug(testo: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def converti_in_jpeg(slide: list[Path], dest: Path) -> list[Path]:
    """Converto le slide in JPEG (l'unico formato accettato dall'API) e controllo il
    rapporto d'aspetto prima di caricare qualcosa, così un errore emerge subito."""
    from PIL import Image

    if dest.exists():
        for vecchio in dest.glob("*.jpg"):
            vecchio.unlink()
    dest.mkdir(parents=True, exist_ok=True)
    out, rapporti = [], set()
    for i, src in enumerate(slide, start=1):
        with Image.open(src) as img:
            w, h = img.size
            rapporto = w / h
            if not RAPPORTO_MIN - 0.01 <= rapporto <= RAPPORTO_MAX + 0.01:
                raise ErroreInstagram(
                    f"{src.name} è {w}x{h}: Instagram accetta solo rapporti tra 4:5 (verticale) e 1.91:1 "
                    "(orizzontale). Ritaglia o dividi l'immagine.")
            rapporti.add(round(rapporto, 2))
            # Appiattisco la trasparenza su bianco: il JPEG non ha canale alfa
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                sfondo = Image.new("RGB", img.size, (255, 255, 255))
                sfondo.paste(img, mask=img.split()[-1])
                img = sfondo
            else:
                img = img.convert("RGB")
            if w > LARGHEZZA_MAX:
                img = img.resize((LARGHEZZA_MAX, round(h * LARGHEZZA_MAX / w)), Image.LANCZOS)
            jpg = dest / f"{i:02d}.jpg"
            img.save(jpg, "JPEG", quality=92, optimize=True, progressive=True)
        if jpg.stat().st_size > 8 * 1024 * 1024:
            raise ErroreInstagram(f"{src.name} convertita supera gli 8 MB consentiti.")
        out.append(jpg)
    if len(rapporti) > 1:
        print("⚠ Le slide hanno proporzioni diverse: Instagram le ritaglierà tutte come la prima.")
    return out


# ---------------------------------------------------------------------------
# Caricamento delle immagini sul ramo instagram-media
# ---------------------------------------------------------------------------
def _git(*args: str, env: dict | None = None, input_text: str | None = None) -> str:
    res = subprocess.run(["git", *args], cwd=percorsi.REPO_ROOT, capture_output=True, text=True,
                         env={**os.environ, **(env or {})}, input=input_text)
    if res.returncode != 0:
        raise ErroreInstagram(f"git {args[0]} non riuscito: {res.stderr.strip()}")
    return res.stdout.strip()


def repo_github() -> str:
    """Ricavo owner/repo dal remote origin (SSH o HTTPS)."""
    url = _git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        raise ErroreInstagram(f"Il remote origin non è un repository GitHub: {url}")
    return f"{m.group(1)}/{m.group(2)}"


def carica_su_github(jpeg: list[Path], sottocartella: str) -> list[str]:
    """Aggiungo le immagini al ramo instagram-media con i comandi di basso livello di git
    (indice temporaneo + commit-tree): non cambio ramo, non tocco la cartella di lavoro
    né l'indice, e quindi non interferisco con le modifiche in corso su main.
    Restituisco gli URL raw legati al commit, che non risentono della cache del ramo."""
    ref_remoto = f"refs/remotes/origin/{MEDIA_BRANCH}"
    # Se il ramo non esiste ancora sul remote il fetch fallisce: parto da un albero vuoto
    try:
        _git("fetch", "--quiet", "origin", f"+refs/heads/{MEDIA_BRANCH}:{ref_remoto}")
        genitore = _git("rev-parse", "--verify", "--quiet", ref_remoto)
    except ErroreInstagram:
        genitore = ""

    with tempfile.TemporaryDirectory() as tmp:
        env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
        if genitore:
            _git("read-tree", genitore, env=env)
        else:
            _git("read-tree", "--empty", env=env)
        percorsi_remoti = []
        for img in jpeg:
            blob = _git("hash-object", "-w", str(img.resolve()))
            dest = f"{sottocartella}/{img.name}"
            _git("update-index", "--add", "--cacheinfo", f"100644,{blob},{dest}", env=env)
            percorsi_remoti.append(dest)
        albero = _git("write-tree", env=env)
        args = ["commit-tree", albero, "-m", f"Slide Instagram: {sottocartella}"]
        if genitore:
            args[2:2] = ["-p", genitore]
        commit = _git(*args)

    print(f"Invio {len(jpeg)} immagini sul ramo {MEDIA_BRANCH}…")
    _git("push", "--quiet", "origin", f"{commit}:refs/heads/{MEDIA_BRANCH}")
    _git("update-ref", ref_remoto, commit)
    base = f"https://raw.githubusercontent.com/{repo_github()}/{commit}"
    return [f"{base}/{urllib.parse.quote(p)}" for p in percorsi_remoti]


def attendi_url(urls: list[str], timeout: int = 60) -> None:
    """Verifico che GitHub serva davvero le immagini prima di passarle a Instagram,
    che altrimenti risponde con un errore generico sul download del media."""
    for url in urls:
        inizio = time.monotonic()
        while True:
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
                    if r.status == 200:
                        break
            except urllib.error.URLError:
                pass
            if time.monotonic() - inizio > timeout:
                raise ErroreInstagram(f"Immagine non raggiungibile dopo {timeout} s: {url} "
                                      "(il repository è pubblico?)")
            time.sleep(3)


# ---------------------------------------------------------------------------
# Registro delle pubblicazioni
# ---------------------------------------------------------------------------
def carica_registro() -> list[dict]:
    if not percorsi.INSTAGRAM_PUBBLICATI_JSON.is_file():
        return []
    return json.loads(percorsi.INSTAGRAM_PUBBLICATI_JSON.read_text(encoding="utf-8"))


def registra(voce: dict) -> None:
    registro = carica_registro()
    registro.append(voce)
    percorsi.INSTAGRAM_PUBBLICATI_JSON.parent.mkdir(parents=True, exist_ok=True)
    percorsi.INSTAGRAM_PUBBLICATI_JSON.write_text(json.dumps(registro, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Comandi
# ---------------------------------------------------------------------------
def cmd_configura(_args) -> None:
    print("Incolla il token generato nella dashboard dell'app Meta\n"
          "(Instagram › Configurazione API con login Instagram › Genera token).")
    token = getpass.getpass("Token (non viene mostrato): ").strip()
    if not token:
        raise ErroreInstagram("Nessun token inserito.")
    _config_da_token(token)


def cmd_verifica(_args) -> None:
    config = carica_config()
    info = account(config["access_token"])
    limite = _api("GET", f"{config['user_id']}/content_publishing_limit", config["access_token"],
                  fields="quota_usage,config")
    uso = (limite.get("data") or [{}])[0]
    massimo = uso.get("config", {}).get("quota_total", "?")
    print(f"✔ Collegato a @{info.get('username')} ({info.get('account_type', '?')}).")
    print(f"  Pubblicazioni nelle ultime 24 ore: {uso.get('quota_usage', '?')}/{massimo}")
    print(f"  Scadenza stimata del token: {config.get('scadenza', '?')} (si rinnova da solo a ogni pubblicazione)")


def cmd_pubblica(args) -> None:
    cartella = Path(args.cartella).resolve()
    if not cartella.is_dir():
        raise ErroreInstagram(f"Cartella non trovata: {cartella}")
    caption = Path(args.caption_file).read_text(encoding="utf-8").strip()
    if len(caption) > MAX_CAPTION:
        raise ErroreInstagram(f"Caption di {len(caption)} caratteri: il massimo è {MAX_CAPTION}.")
    if len(re.findall(r"(?<!\w)#\w", caption)) > MAX_HASHTAG:
        raise ErroreInstagram(f"La caption ha più di {MAX_HASHTAG} hashtag: Instagram la rifiuterebbe.")

    slide = slide_della_cartella(cartella)
    if not slide:
        raise ErroreInstagram(f"Nessuna immagine in {cartella}")
    if len(slide) > MAX_SLIDE:
        print(f"⚠ {len(slide)} slide: un carosello ne accetta al massimo {MAX_SLIDE}, uso le prime {MAX_SLIDE}.")
        slide = slide[:MAX_SLIDE]

    nome = slug(cartella.name)
    jpeg = converti_in_jpeg(slide, percorsi.CACHE_INSTAGRAM_DIR / nome)
    print(f"✔ {len(jpeg)} slide convertite in JPEG in {percorsi.relativo(jpeg[0].parent)}")

    if args.dry_run:
        print("\n=== PROVA: nessun caricamento e nessuna pubblicazione ===")
        print(f"Ramo {MEDIA_BRANCH}, cartella {nome}/: {', '.join(j.name for j in jpeg)}")
        print(f"Caption ({len(caption)} caratteri):\n{caption}")
        return

    config = rinnova_token(carica_config())
    token, ig_id = config["access_token"], config["user_id"]

    urls = carica_su_github(jpeg, nome)
    attendi_url(urls)
    print("✔ Immagini online. Creo il post su Instagram…")

    if len(urls) == 1:
        contenitore = _api("POST", f"{ig_id}/media", token, image_url=urls[0], caption=caption)["id"]
    else:
        figli = []
        for i, url in enumerate(urls, start=1):
            figli.append(_api("POST", f"{ig_id}/media", token, image_url=url, is_carousel_item="true")["id"])
            print(f"  slide {i}/{len(urls)} ricevuta")
        for figlio in figli:
            attendi_contenitore(figlio, token)
        contenitore = _api("POST", f"{ig_id}/media", token, media_type="CAROUSEL",
                           children=",".join(figli), caption=caption)["id"]
    attendi_contenitore(contenitore, token)
    media_id = _api("POST", f"{ig_id}/media_publish", token, creation_id=contenitore)["id"]

    # Il permalink serve solo come comodità: se la lettura fallisce il post è comunque pubblicato
    try:
        permalink = _api("GET", media_id, token, fields="permalink").get("permalink", "")
    except ErroreInstagram:
        permalink = ""
    registra({
        "cartella": percorsi.relativo(cartella),
        "pubblicato": datetime.now().isoformat(timespec="seconds"),
        "media_id": media_id,
        "permalink": permalink,
        "slide": len(urls),
    })
    print(f"✔ Pubblicato su @{config.get('username')}: {permalink or media_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pubblicazione di caroselli su Instagram (API ufficiale).")
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("configura", help="salva il token dell'API e verifica l'account").set_defaults(func=cmd_configura)
    sub.add_parser("verifica", help="controlla token, account e quota giornaliera").set_defaults(func=cmd_verifica)
    p = sub.add_parser("pubblica", help="pubblica le slide di una cartella")
    p.add_argument("cartella")
    p.add_argument("--caption-file", required=True, help="file di testo con caption e hashtag")
    p.add_argument("--dry-run", action="store_true", help="converte e controlla le slide senza pubblicare")
    p.set_defaults(func=cmd_pubblica)
    args = parser.parse_args()
    try:
        args.func(args)
    except ErroreInstagram as e:
        print(f"✖ {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
