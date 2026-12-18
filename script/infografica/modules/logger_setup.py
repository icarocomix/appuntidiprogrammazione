# modules/logger_setup.py
# Ho centralizzato la configurazione del logging qui invece di
# spargerla in ogni modulo: un solo posto da modificare per
# cambiare formato, livello o destinazione dei log.

import logging
import os
from datetime import datetime


def setup_pipeline_logger(log_dir: str = "logs") -> logging.Logger:
    """
    Cosa: Configura e restituisce il logger principale della pipeline.
    Come: Crea un FileHandler su un file con timestamp nel nome,
          più uno StreamHandler per il terminale.
    Perché: Il timestamp nel nome evita di sovrascrivere i log
            delle sessioni precedenti — ogni run ha il suo file.
    """
    os.makedirs(log_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(log_dir, f"pipeline_{timestamp}.log")

    logger = logging.getLogger("knowledge_mapper")
    logger.setLevel(logging.DEBUG)

    # Evito di aggiungere handler duplicati se il logger
    # viene inizializzato più volte nella stessa sessione Streamlit
    if logger.handlers:
        logger.handlers.clear()

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
        datefmt="%H:%M:%S"
    )

    # Handler su file: cattura tutto, DEBUG incluso
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Handler su terminale: solo INFO e superiori per non intasare
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    logger.info(f"Logger inizializzato. File di log: {log_path}")
    return logger, log_path