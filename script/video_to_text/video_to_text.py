import os
import sys
import argparse
from pathlib import Path
from tqdm import tqdm
from yt_dlp import YoutubeDL
from faster_whisper import WhisperModel

# percorsi.py sta in script/, un livello sopra questa cartella
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import percorsi

# Inizializzo il modello una sola volta all'avvio dello script.
# La configurazione è ottimizzata per CPU come richiesto.
model_size = "medium"
model = WhisperModel(
    model_size,
    device="cpu",
    compute_type="int8",
    cpu_threads=8,
    num_workers=4
)

def trascrivi_file(file_path, output_filename=None):
    if not os.path.exists(file_path):
        print(f"Errore: Il file {file_path} non esiste.")
        return

    if not output_filename:
        output_filename = os.path.splitext(os.path.basename(file_path))[0] + ".txt"
    # Le trascrizioni vanno sempre in lavoro/output/trascrizioni/, qualunque sia la cartella corrente
    percorsi.TRASCRIZIONI_DIR.mkdir(parents=True, exist_ok=True)
    output_filename = str(percorsi.TRASCRIZIONI_DIR / os.path.basename(output_filename))

    print(f"Inizio trascrizione: {file_path}")
    
    # 1. Otteniamo le informazioni sul file per sapere quanto è lungo
    # Nota: model.transcribe può restituire un oggetto info se non iterato subito
    segments, info = model.transcribe(
        file_path,
        beam_size=5,
        language="it",
        vad_filter=True
    )
    
    # info.duration ci dice esattamente quanto dura l'audio (in secondi)
    print(f"Durata audio stimata: {info.duration / 60:.2f} minuti")

    # 2. Inizializziamo la barra di progressione
    # total=info.duration ci permette di vedere la % basata sul tempo reale
    pbar = tqdm(total=int(info.duration), unit="sec", desc="Progressione trascrizione")

    with open(output_filename, "w", encoding="utf-8") as f:
        for segment in segments:
            # Scriviamo il testo
            f.write(f"[{segment.start:.2f}s] {segment.text.strip()}\n")
            f.flush() # Assicuriamo la scrittura su disco
            
            # 3. Aggiorniamo la barra basandoci sul tempo di fine del segmento corrente
            pbar.update(int(segment.end - segment.start))
            
    pbar.close()
    print(f"\nTrascrizione completata: {output_filename}")

def scarica_e_trascrivi(url):
    """
    Gestisce il download dell'audio e la successiva trascrizione.
    """
    temp_audio = f"temp_audio_{os.getpid()}.mp3"
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': 'temp_download',
        'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '128'}],
        'quiet': True
    }

    try:
        print(f"Download in corso da: {url}...")
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        # Dopo il download, trascrivo il file appena creato
        trascrivi_file("temp_download.mp3", output_filename="trascrizione_online.txt")
        
    finally:
        if os.path.exists(temp_audio):
            os.remove(temp_audio)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tool per trascrizione video (Locale o URL).")
    parser.add_argument("input", help="Percorso del file locale oppure URL del video")
    
    args = parser.parse_args()
    
    # Logica decisionale: se l'input inizia per http, scarico, altrimenti trascrivo il file.
    if args.input.lower().startswith("http"):
        scarica_e_trascrivi(args.input)
    else:
        trascrivi_file(args.input)