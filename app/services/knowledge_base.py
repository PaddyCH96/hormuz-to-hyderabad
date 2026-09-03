import ast
import pathlib
import re

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from app.models.scenario import ScenarioResult
from config.paths import CHROMA_DIR, KNOWLEDGE_BASE_DIR
from utils.logging import setup_logger

logger = setup_logger("knowledge_base")

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "hormuz_analyst"

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent

STATIC_DOC_SOURCES = [
    PROJECT_ROOT / ".planning" / "codebase" / "ARCHITECTURE.md",
    PROJECT_ROOT / ".planning" / "codebase" / "CONCERNS.md",
    PROJECT_ROOT / ".planning" / "codebase" / "CONVENTIONS.md",
    PROJECT_ROOT / ".planning" / "codebase" / "INTEGRATIONS.md",
    PROJECT_ROOT / ".planning" / "codebase" / "STACK.md",
    PROJECT_ROOT / ".planning" / "codebase" / "STRUCTURE.md",
    PROJECT_ROOT / ".planning" / "codebase" / "TESTING.md",
    PROJECT_ROOT / "PHASE_4_COMPLETION_REPORT.md",
    PROJECT_ROOT / "PHASE_5_COMPLETION_REPORT.md",
    PROJECT_ROOT / "PHASE_6_COMPLETION_REPORT.md",
    PROJECT_ROOT / "FINAL_PROJECT_SUMMARY.md",
    PROJECT_ROOT / "ARCHITECTURE_REVIEW.md",
    PROJECT_ROOT / "ECONOMIC_INTELLIGENCE_REVIEW.md",
    PROJECT_ROOT / "SCENARIO_ENGINE_REVIEW.md",
    PROJECT_ROOT / "ANALYTICS_ENGINE_REVIEW.md",
]

PYTHON_DOCSTRING_SOURCES = [
    PROJECT_ROOT / "app" / "models" / "scenario.py",
    PROJECT_ROOT / "app" / "models" / "sector.py",
    PROJECT_ROOT / "app" / "models" / "analytics.py",
    PROJECT_ROOT / "app" / "models" / "analyst.py",
    PROJECT_ROOT / "app" / "models" / "market_data.py",
    PROJECT_ROOT / "app" / "services" / "scenario_engine.py",
    PROJECT_ROOT / "app" / "services" / "sector_impact_engine.py",
    PROJECT_ROOT / "app" / "services" / "analytics_service.py",
]


class KnowledgeBase:
    """Manages ChromaDB-backed document indexing and retrieval for the Analyst."""

    def __init__(self) -> None:
        CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        KNOWLEDGE_BASE_DIR.mkdir(parents=True, exist_ok=True)

        try:
            self._client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB client: {e}")
            raise ImportError("ChromaDB initialization failed. Install with: pip install chromadb") from e

        try:
            self._embedding_fn = SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
        except Exception as e:
            logger.error(f"Failed to load sentence-transformers model '{EMBEDDING_MODEL}': {e}")
            raise ImportError(
                f"sentence-transformers model '{EMBEDDING_MODEL}' failed to load. "
                "Install with: pip install sentence-transformers"
            ) from e

        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self._embedding_fn,
            metadata={"description": "Hormuz to Hyderabad Analyst RAG knowledge base"},
        )
        logger.info(f"KnowledgeBase initialized. Collection: {COLLECTION_NAME}")

    def index_static_documents(self) -> int:
        """
        Index all static documents one time.

        Sources:
        1. .planning/codebase/*.md (7 files)
        2. Phase completion reports: PHASE_4/5/6_COMPLETION_REPORT.md
        3. Final project summary: FINAL_PROJECT_SUMMARY.md
        4. Architecture reviews: ARCHITECTURE_REVIEW.md, ECONOMIC_INTELLIGENCE_REVIEW.md,
           SCENARIO_ENGINE_REVIEW.md, ANALYTICS_ENGINE_REVIEW.md
        5. app/models/*.py docstrings
        6. app/services/scenario_engine.py docstrings
        7. app/services/sector_impact_engine.py docstrings
        8. app/services/analytics_service.py docstrings

        Returns count of chunks indexed.
        """
        stats = self.get_stats()
        if stats["doc_count"] > 0:
            logger.info(f"Static docs already indexed ({stats['doc_count']} chunks). Skipping.")
            return stats["doc_count"]

        chunks: list[str] = []
        metadatas: list[dict] = []
        chunk_ids: list[str] = []

        for doc_path in STATIC_DOC_SOURCES:
            if doc_path.exists():
                text = doc_path.read_text(encoding="utf-8")
                doc_chunks = self._chunk_text(text)
                for idx, chunk in enumerate(doc_chunks):
                    chunks.append(chunk)
                    metadatas.append({
                        "source": "static_doc",
                        "source_file": str(doc_path.name),
                        "section": str(doc_path.parent.name) if doc_path.parent.name != "hormuz-to-hyderabad" else "root",
                        "chunk_index": idx,
                    })
                    chunk_ids.append(f"static_{doc_path.stem}_{idx}")
                logger.debug(f"Indexed {doc_path.name}: {len(doc_chunks)} chunks")
            else:
                logger.warning(f"Static doc not found: {doc_path}")

        for py_path in PYTHON_DOCSTRING_SOURCES:
            if py_path.exists():
                docstrings = self._read_py_docstrings(py_path)
                for name, docstring in docstrings:
                    if not docstring:
                        continue
                    text = f"{name}\n\n{docstring}"
                    doc_chunks = self._chunk_text(text)
                    for idx, chunk in enumerate(doc_chunks):
                        chunks.append(chunk)
                        metadatas.append({
                            "source": "python_docstring",
                            "source_file": str(py_path.relative_to(PROJECT_ROOT)),
                            "section": name,
                            "chunk_index": idx,
                        })
                        chunk_ids.append(f"pydoc_{py_path.stem}_{name}_{idx}")
                    logger.debug(f"Indexed docstring {py_path.stem}.{name}: {len(doc_chunks)} chunks")
            else:
                logger.warning(f"Python source not found: {py_path}")

        if chunks:
            self._collection.add(ids=chunk_ids, documents=chunks, metadatas=metadatas)
            logger.info(f"Indexed {len(chunks)} static document chunks")

        return len(chunks)

    def index_scenario_result(self, result: ScenarioResult, scenario_name: str) -> None:
        """
        Index a scenario result after each run.

        Serializes the result into text chunks covering:
        - Scenario name, description, inputs
        - Forecast table (all 4 horizons)
        - Sector forecasts (all 18 sectors)
        - Top propagation chains
        - Recommendations
        """
        timestamp = result.generated_at.isoformat()
        source = "scenario_run"

        text_parts: list[str] = []
        metadatas: list[dict] = []
        chunk_ids: list[str] = []

        text_parts.append(f"Scenario: {result.name}\n{result.description}")
        text_parts.append(f"Inputs: Oil=${result.inputs.oil_price}, USD/INR={result.inputs.usd_inr}, "
                         f"Inflation={result.inputs.inflation}%, FII={result.inputs.fii_flow}Cr, "
                         f"War days={result.inputs.war_duration_days}, "
                         f"Shipping disruption={result.inputs.shipping_disruption:.0%}, "
                         f"Supply chain severity={result.inputs.supply_chain_severity:.0%}")

        for forecast in result.forecasts:
            text_parts.append(
                f"Forecast {forecast.horizon.value}: "
                f"Macro risk={forecast.macro_risk_score}, Oil={forecast.oil_risk}, "
                f"Currency={forecast.currency_risk}, Inflation={forecast.inflation_risk}, "
                f"FII={forecast.fii_risk}, Stability score={forecast.economic_stability_score}, "
                f"Avg sector exposure={forecast.avg_sector_exposure}%, "
                f"High risk sectors={forecast.high_risk_sector_count}, "
                f"Date={forecast.projection_date.strftime('%Y-%m-%d')}"
            )

        for sf in result.sector_forecasts:
            text_parts.append(
                f"Sector {sf.sector_name}: baseline={sf.baseline_score}, "
                f"simulated={sf.simulated_score}, delta={sf.delta}, "
                f"direction_change={sf.direction_change}, "
                f"risk_level_change={sf.risk_level_change}"
            )

        if result.propagation and result.propagation.chains:
            text_parts.append(f"Impact propagation: max_depth={result.propagation.max_depth_reached}, "
                              f"total_propagations={result.propagation.total_propagations}")
            for chain in result.propagation.chains[:10]:
                text_parts.append(
                    f"Propagation: {' -> '.join(chain.path)} "
                    f"(score={chain.propagated_score}, depth={chain.depth})"
                )

        text_parts.append(f"Economic stability: {result.economic_stability}")
        text_parts.append(f"Overall confidence: {result.overall_confidence}%")

        full_text = "\n\n".join(text_parts)
        text_chunks = self._chunk_text(full_text)

        for idx, chunk in enumerate(text_chunks):
            chunk_id = f"scenario_{scenario_name}_{timestamp}_{idx}"
            text_parts[idx] = chunk
            metadatas.append({
                "source": source,
                "scenario_name": scenario_name,
                "timestamp": timestamp,
                "chunk_index": idx,
            })
            chunk_ids.append(chunk_id)

        if text_chunks:
            self._collection.add(ids=chunk_ids, documents=text_chunks, metadatas=metadatas)
            logger.info(f"Indexed scenario '{scenario_name}' ({len(text_chunks)} chunks)")

    def search(self, query: str, n_results: int = 5) -> list[dict]:
        """
        Semantic search. Embed query, retrieve top n_results chunks.

        Returns list of dicts: {content, source, score}
        """
        results = self._collection.query(query_texts=[query], n_results=n_results)

        search_results: list[dict] = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] and results["metadatas"][0] else {}
                distance = results["distances"][0][i] if results["distances"] and results["distances"][0] else None
                score = 1.0 - distance if distance is not None else None

                source = metadata.get("source", "unknown")
                if source == "scenario_run":
                    source_desc = f"scenario:{metadata.get('scenario_name', 'unknown')}"
                elif source == "python_docstring":
                    source_desc = f"code:{metadata.get('section', metadata.get('source_file', 'unknown'))}"
                else:
                    source_desc = f"doc:{metadata.get('source_file', metadata.get('source', 'unknown'))}"

                search_results.append({
                    "content": doc,
                    "source": source_desc,
                    "score": score,
                })

        return search_results

    def get_stats(self) -> dict:
        """Return collection stats: doc_count, last_indexed, collection_name"""
        try:
            count = self._collection.count()
            return {
                "doc_count": count,
                "last_indexed": None,
                "collection_name": COLLECTION_NAME,
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"doc_count": 0, "last_indexed": None, "collection_name": COLLECTION_NAME}

    def clear_scenario_results(self) -> None:
        """Remove all scenario-result indexed chunks (keep static docs)."""
        try:
            result = self._collection.get(where={"source": "scenario_run"})
            if result and result.get("ids"):
                self._collection.delete(ids=result["ids"])
                logger.info(f"Cleared {len(result['ids'])} scenario result chunks")
            else:
                logger.info("No scenario result chunks to clear")
        except Exception as e:
            logger.error(f"Failed to clear scenario results: {e}")

    @staticmethod
    def _chunk_text(text: str, max_chars: int = 500, overlap: int = 50) -> list[str]:
        """
        Split text into overlapping chunks of approximately max_chars length.
        Tries to split on sentence boundaries when possible.
        """
        if not text or len(text) <= max_chars:
            return [text] if text else []

        chunks: list[str] = []
        sentences: list[str] = []

        sentence_endings = re.compile(r"(?<=[.!?])\s+")
        for part in sentence_endings.split(text):
            if part.strip():
                sentences.append(part.strip())

        current_chunk = ""
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 1 <= max_chars:
                current_chunk = (current_chunk + " " + sentence).strip() if current_chunk else sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                    if overlap > 0 and len(current_chunk) > overlap:
                        overlap_text = current_chunk[-overlap:]
                        current_chunk = overlap_text + " " + sentence
                    else:
                        current_chunk = sentence
                else:
                    chunks.append(sentence[:max_chars])
                    current_chunk = sentence[-overlap:] if len(sentence) > overlap else sentence

        if current_chunk and (not chunks or current_chunk != chunks[-1]):
            chunks.append(current_chunk)

        return chunks

    @staticmethod
    def _read_py_docstrings(module_path: pathlib.Path) -> list[tuple[str, str]]:
        """
        Read a Python module's public class/function docstrings as (name, docstring) pairs.
        Uses AST parsing for accurate extraction.
        """
        results: list[tuple[str, str]] = []
        try:
            source = module_path.read_text(encoding="utf-8")
            tree = ast.parse(source)

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    docstring = ast.get_docstring(node)
                    if docstring:
                        class_info = f"Class {node.name}"
                        field_descs = []
                        for item in node.body:
                            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                                field_name = item.target.id
                                if item.annotation:
                                    annotation = ast.get_source_segment(source, item.annotation) or ""
                                    field_descs.append(f"  {field_name}: {annotation}")
                            elif isinstance(item, ast.Assign):
                                for target in item.targets:
                                    if isinstance(target, ast.Name):
                                        field_descs.append(f"  {target.id}")
                        if field_descs:
                            docstring = f"{docstring}\n\nFields:\n" + "\n".join(field_descs[:10])
                        results.append((class_info, docstring))

                    for method in node.body:
                        if isinstance(method, ast.FunctionDef) and not method.name.startswith("_"):
                            method_doc = ast.get_docstring(method)
                            if method_doc:
                                sig_parts = [method.name]
                                if method.args.args:
                                    params = [arg.arg for arg in method.args.args if arg.arg != "self"]
                                    sig_parts.append(", ".join(params))
                                results.append((f"Method {node.name}.{method.name}", method_doc))

                elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                    docstring = ast.get_docstring(node)
                    if docstring:
                        sig_parts = [node.name]
                        if node.args.args:
                            params = [arg.arg for arg in node.args.args if arg.arg != "self"]
                            sig_parts.append(", ".join(params))
                        results.append((f"Function {node.name}", docstring))

        except Exception as e:
            logger.warning(f"Failed to parse {module_path}: {e}")

        return results
