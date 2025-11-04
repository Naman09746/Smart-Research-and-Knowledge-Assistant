import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

class ReaderAgent:
    """
    ReaderAgent aggregates retrieved chunks into a coherent context block.
    It ensures safe truncation, source traceability, and normalization for downstream tasks.
    """

    def __init__(self, max_context_chars: int = 50_000, snippet_chars: int = 1200):
        self.max_context_chars = max_context_chars
        self.snippet_chars = snippet_chars

    async def create_context(self, retrieved_docs: List[Dict]) -> str:
        if not retrieved_docs:
            logger.warning("ReaderAgent received empty retrieved_docs list.")
            return "No retrieved context found."

        logger.info(f"ReaderAgent: processing {len(retrieved_docs)} retrieved docs.")
        context_parts = []
        total_chars = 0

        for doc in retrieved_docs:
            src = doc.get("source") or doc.get("metadata", {}).get("source", "unknown")
            score = doc.get("score", 0.0)
            text = doc.get("text") or doc.get("content") or ""
            snippet = text.strip()[: self.snippet_chars]
            section = f"--- SOURCE: {src} | SCORE: {score:.4f} ---\n{snippet}\n\n"

            if total_chars + len(section) > self.max_context_chars:
                logger.info("ReaderAgent: Reached context size limit, truncating.")
                break

            context_parts.append(section)
            total_chars += len(section)

        context = "\n".join(context_parts).strip()
        return context or "No usable context was constructed."
