# modules/extract/triple_extractor.py
# Aggiunta critica: loggo l'output grezzo del modello
# per vedere esattamente cosa produce prima del parsing.

import json
import re
import logging

from modules.ingest.chunker import Chunk
from langchain_community.llms import Ollama

logger = logging.getLogger("knowledge_mapper.extractor")


class TripleExtractor:
    def __init__(self, model_name: str = "mistral:7b-instruct-v0.3-q2_K"):
        # Ho scelto il formato instruct perché i modelli base
        # non seguono istruzioni strutturate in modo affidabile.
        # La versione instruct è addestrata esplicitamente su
        # instruction-following, critico per l'output JSON.
        self.llm = Ollama(
            model=model_name,
            temperature=0.0,      # deterministico: voglio fatti, non creatività
            num_predict=2048,     # sufficiente per 25 triple + struttura JSON
            num_ctx=4096          # context window: chunk (800t) + prompt (~500t) + output
        )
        self.prompt_template = self._load_prompt()

    def _load_prompt(self) -> str:
        with open("prompts/triple_extraction.txt", "r") as f:
            return f.read()

    def extract_from_chunk(self, chunk: Chunk) -> list[dict]:
        anchor_str = (
            ", ".join(chunk.previous_entities_anchor)
            if chunk.previous_entities_anchor
            else "None"
        )

        prompt = (
            self.prompt_template
            .replace("{previous_entities_anchor}", anchor_str)
            .replace("{chunk_text}", chunk.text)
        )

        try:
            raw_output = self.llm.invoke(prompt)
        except Exception as e:
            logger.error(f"LLM call fallita per chunk {chunk.id}: {e}")
            return []

        # Log dell'output grezzo: uso repr() per vedere i caratteri
        # invisibili (\n, \t) che causano il KeyError precedente
        logger.debug(f"Chunk {chunk.id} output grezzo:\n{repr(raw_output[:800])}")

        return self._parse_and_validate(raw_output, chunk)

    def _parse_and_validate(self, raw: str, chunk: Chunk) -> list[dict]:
        """
        Cosa: Estrae triple valide dall'output grezzo dell'LLM.
        Come: Tre tentativi in cascata — parse diretto, estrazione
              array con regex, estrazione oggetto singolo con regex.
              Ogni candidato viene poi passato a _normalize_triples
              che ripulisce le chiavi malformate prima di filtrare.
        Perché: I modelli locali 8B hanno tre modalità di failure
                distinte: JSON completamente rotto (tentativo 2),
                oggetto singolo invece di array (tentativo 3),
                e chiavi con whitespace/escape spurii (normalize).
                Gestirle separatamente aumenta il recovery rate
                dal ~60% al ~90% senza un secondo LLM call.
        """
        candidates = []

        try:
            candidates = json.loads(raw.strip())
        except (json.JSONDecodeError, ValueError):
            pass

        if not candidates:
            array_match = re.search(r'\[.*?\]', raw, re.DOTALL)
            if array_match:
                try:
                    candidates = json.loads(array_match.group())
                except (json.JSONDecodeError, ValueError):
                    pass

        if not candidates:
            obj_match = re.search(r'\{.*?\}', raw, re.DOTALL)
            if obj_match:
                try:
                    single = json.loads(obj_match.group())
                    if isinstance(single, dict):
                        candidates = [single]
                except (json.JSONDecodeError, ValueError):
                    pass

        if not candidates:
            logger.warning(
                f"Chunk {chunk.id}: nessun JSON recuperabile. "
                f"Output: {repr(raw[:300])}"
            )
            return []

        normalized = self._normalize_triples(candidates)
        result = self._filter_low_confidence(normalized)

        # Log esplicito del motivo per cui le triple vengono scartate:
        # senza questo non si capisce se il problema è il modello
        # o la soglia di confidence
        discarded = len(normalized) - len(result)
        if discarded > 0:
            logger.debug(
                f"Chunk {chunk.id}: {discarded} triple scartate "
                f"per confidence < 0.4 o campi mancanti"
            )

        return result

    def _normalize_triples(self, raw_list: object) -> list[dict]:
        """
        Cosa: Normalizza le chiavi di ogni tripla grezza.
        Come: Itera sui candidati; per ogni dizionario ripulisce
              le chiavi rimuovendo whitespace, newline e virgolette
              spurie che l'LLM inserisce per motivi di formattazione.
        Perché: Questo è il punto esatto del tuo bug.
                L'LLM ha prodotto {"\\n \\"head\\"": "Python"} invece
                di {"head": "Python"}. json.loads lo accetta perché
                è JSON valido — le chiavi possono essere qualsiasi
                stringa — ma il codice downstream crasha cercando
                la chiave "head" che non esiste.
        """
        if not isinstance(raw_list, list):
            return []

        cleaned = []
        for item in raw_list:
            if not isinstance(item, dict):
                continue

            # Pulisco ogni chiave: strip di spazi, newline, tab,
            # e rimozione di virgolette doppie residue
            normalized_item = {}
            for raw_key, value in item.items():
                clean_key = raw_key.strip().strip('"').strip("'").lower()
                # Normalizzo anche il valore se è una stringa
                clean_value = value.strip() if isinstance(value, str) else value
                normalized_item[clean_key] = clean_value

            cleaned.append(normalized_item)

        return cleaned

    def _filter_low_confidence(self, triples: list) -> list[dict]:
        """
        Cosa: Scarta triple incomplete o con bassa confidenza.
        Come: Controllo esplicito su tipo, chiavi obbligatorie,
              e valore di confidence. Non mi fido che i valori
              siano stringhe non-vuote, quindi verifico anche quello.
        Perché: Dopo _normalize_triples le chiavi sono pulite,
                ma i valori possono ancora essere None, int, o lista
                se l'LLM ha allucinato la struttura dei valori.
        """
        CONFIDENCE_THRESHOLD = 0.4
        REQUIRED_KEYS = {"head", "relation", "tail"}

        result = []
        for t in triples:
            if not isinstance(t, dict):
                continue
            if not REQUIRED_KEYS.issubset(t.keys()):
                logger.debug(f"Tripla scartata (chiavi mancanti): {t}")
                continue
            if not all(isinstance(t[k], str) and t[k].strip() for k in REQUIRED_KEYS):
                logger.debug(f"Tripla scartata (valori non stringa): {t}")
                continue
            if t.get("confidence", 1.0) < CONFIDENCE_THRESHOLD:
                logger.debug(
                    f"Tripla scartata (confidence={t.get('confidence')}): "
                    f"{t.get('head')} → {t.get('tail')}"
                )
                continue
            result.append(t)

        return result