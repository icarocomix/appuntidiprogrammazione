# modules/pipeline_coordinator.py

import logging
import sys
from pathlib import Path

# percorsi.py sta in script/, due livelli sopra modules/
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import percorsi
from modules.logger_setup import setup_pipeline_logger
from modules.ingest.document_loader import DocumentLoader
from modules.ingest.chunker import SlidingWindowChunker
from modules.extract.triple_extractor import TripleExtractor
from modules.extract.entity_resolver import EntityResolver
from modules.graph.graph_builder import KnowledgeGraphBuilder
from modules.visualization.pyvis_renderer import PyvisRenderer


class PipelineCoordinator:
    def __init__(self, model_name: str = "mistral:7b-instruct-v0.3-q2_K"):
        self.loader = DocumentLoader()
        self.chunker = SlidingWindowChunker()
        self.extractor = TripleExtractor(model_name=model_name)
        self.resolver = EntityResolver()
        self.graph_builder = KnowledgeGraphBuilder()
        self.renderer = PyvisRenderer(output_dir=str(percorsi.KNOWLEDGE_MAP_DIR))

    def run(self, file_path: str, progress_callback=None) -> tuple[str, str]:
        """
        Returns: tupla (html_path, log_path) così Streamlit
                 può offrire il download di entrambi i file.
        """
        logger, log_path = setup_pipeline_logger(log_dir=str(percorsi.LOG_DIR / "knowledge_map"))
        doc_id = Path(file_path).stem

        logger.info("=" * 60)
        logger.info(f"INIZIO PIPELINE — documento: '{doc_id}'")
        logger.info("=" * 60)

        # ── STEP 1: caricamento ──────────────────────────────────
        if progress_callback:
            progress_callback(0.02, "Caricamento documento...")

        raw_text = self.loader.load(file_path)
        logger.info(f"[LOAD] Documento caricato: {len(raw_text)} caratteri")

        # ── STEP 2: chunking ─────────────────────────────────────
        if progress_callback:
            progress_callback(0.06, "Segmentazione in chunk...")

        chunks = list(self.chunker.chunk_document(raw_text, doc_id))
        logger.info(f"[CHUNK] Generati {len(chunks)} chunk")
        logger.info(
            f"[CHUNK] Dimensione media: "
            f"{sum(len(c.text.split()) for c in chunks) // len(chunks)} parole"
        )

        # ── STEP 3: estrazione triple ─────────────────────────────
        all_triples = []
        previous_entities = []
        chunks_with_zero_triples = 0

        for i, chunk in enumerate(chunks):
            chunk.previous_entities_anchor = previous_entities

            if progress_callback:
                pct = 0.08 + (i / len(chunks)) * 0.65
                progress_callback(pct, f"Analisi chunk {i + 1}/{len(chunks)}...")

            logger.debug(
                f"[EXTRACT] Chunk {i + 1}/{len(chunks)} — "
                f"{len(chunk.text.split())} parole — "
                f"anchor: {previous_entities}"
            )

            triples = self.extractor.extract_from_chunk(chunk)

            logger.debug(
                f"[EXTRACT] Chunk {i + 1} → {len(triples)} triple estratte"
            )

            # Log di ogni singola tripla estratta: fondamentale
            # per capire cosa il modello sta producendo davvero
            for t in triples:
                logger.debug(
                    f"[TRIPLE]  {t.get('head','?')} "
                    f"--[{t.get('relation','?')}]--> "
                    f"{t.get('tail','?')} "
                    f"(conf={t.get('confidence','?')})"
                )

            if len(triples) == 0:
                chunks_with_zero_triples += 1
                logger.warning(
                    f"[EXTRACT] Chunk {i + 1} ha prodotto 0 triple. "
                    f"Testo inizio: {chunk.text[:120].strip()!r}"
                )

            all_triples.extend(triples)

            chunk_entities = list(
                {t["head"] for t in triples} | {t["tail"] for t in triples}
            )
            previous_entities = chunk_entities[:self.chunker.anchor_entity_count]

        logger.info(f"[EXTRACT] Totale triple grezze: {len(all_triples)}")
        logger.info(
            f"[EXTRACT] Chunk senza triple: {chunks_with_zero_triples}/{len(chunks)}"
        )

        if not all_triples:
            logger.error(
                "[EXTRACT] Nessuna tripla estratta dall'intero documento. "
                "Il grafo sarà vuoto. Verificare: modello LLM, prompt, "
                "qualità del testo di input."
            )

        # ── STEP 4: risoluzione entità ────────────────────────────
        if progress_callback:
            progress_callback(0.76, "Risoluzione entità...")

        resolved_triples = self.resolver.resolve(all_triples)
        logger.info(
            f"[RESOLVE] {len(all_triples)} triple grezze → "
            f"{len(resolved_triples)} triple dopo deduplicazione"
        )

        # Log entità scartate per auto-loop (head == tail dopo risoluzione)
        discarded = len(all_triples) - len(resolved_triples)
        if discarded > 0:
            logger.info(f"[RESOLVE] {discarded} triple scartate (auto-loop o incomplete)")

        # ── STEP 5: costruzione grafo ─────────────────────────────
        if progress_callback:
            progress_callback(0.84, "Costruzione grafo...")

        self.graph_builder.add_triples(resolved_triples, doc_id)
        g = self.graph_builder.graph

        logger.info(f"[GRAPH] Nodi: {g.number_of_nodes()}")
        logger.info(f"[GRAPH] Archi: {g.number_of_edges()}")

        if g.number_of_nodes() == 0:
            logger.error(
                "[GRAPH] Il grafo è vuoto — nessun nodo inserito. "
                "Causa probabile: tutte le triple sono state scartate "
                "da _filter_low_confidence o da entity_resolver."
            )

        # Log dei 20 nodi con più mention_count: utile per
        # capire quali sono i concetti dominanti del documento
        top_nodes = sorted(
            g.nodes(data=True),
            key=lambda n: n[1].get("mention_count", 0),
            reverse=True
        )[:20]
        logger.info("[GRAPH] Top 20 nodi per frequenza di menzione:")
        for node_name, attrs in top_nodes:
            logger.info(
                f"         {node_name!r:40s} "
                f"mention_count={attrs.get('mention_count', 0)}"
            )

        # ── STEP 6: clustering ────────────────────────────────────
        if progress_callback:
            progress_callback(0.90, "Clustering tematico...")

        partition = self.graph_builder.compute_clusters()
        num_clusters = len(set(partition.values())) if partition else 0
        logger.info(f"[CLUSTER] Cluster individuati: {num_clusters}")

        cluster_summary: dict[int, list] = {}
        for node, cid in partition.items():
            cluster_summary.setdefault(cid, []).append(node)

        for cid, members in sorted(cluster_summary.items()):
            logger.info(
                f"[CLUSTER] Cluster {cid} ({len(members)} nodi): "
                f"{', '.join(members[:8])}"
                f"{'...' if len(members) > 8 else ''}"
            )

        # ── STEP 7: rendering ─────────────────────────────────────
        if progress_callback:
            progress_callback(0.96, "Rendering visualizzazione...")

        html_path = self.renderer.render(g, partition, doc_title=doc_id)
        logger.info(f"[RENDER] HTML salvato in: {html_path}")

        logger.info("=" * 60)
        logger.info("PIPELINE COMPLETATA")
        logger.info("=" * 60)

        if progress_callback:
            progress_callback(1.0, "Completato.")

        return html_path, log_path