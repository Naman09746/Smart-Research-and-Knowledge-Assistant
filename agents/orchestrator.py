import logging
import time
from typing import List, Dict, Any

from .reader import ReaderAgent
from .analyzer import AnalyzerAgent
from .summarizer import SummarizerAgent
from .reporter import ReporterAgent

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Orchestrator: Manages the entire multi-agent reasoning flow
    Reader → Analyzer → Summarizer → Reporter.
    
    Ensures structured async execution, timing, and graceful fallbacks.
    """

    def __init__(self):
        # Each agent is modular and replaceable
        self.reader = ReaderAgent()
        self.analyzer = AnalyzerAgent()
        self.summarizer = SummarizerAgent()
        self.reporter = ReporterAgent()

        # Track version / model metadata
        self.model_version = "huggingface/mistralai-Mistral-7B-Instruct"

    async def initialize_all(self):
        """
        Initialize agents that require model loading or resource preparation.
        Useful when starting the app to preload Hugging Face models.
        """
        try:
            await self.analyzer.initialize()
            await self.summarizer.initialize()
            logger.info("✅ Orchestrator: All agents initialized successfully.")
        except Exception as exc:
            logger.exception(f"Failed to initialize agents: {exc}")
            raise RuntimeError("Agent initialization failed.") from exc

    async def run_pipeline(self, query: str, retrieved_docs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Executes the entire pipeline with tracing and timing.
        Each step is async-safe and includes fallback on partial failures.
        """
        pipeline_start = time.time()
        logger.info("🚀 Starting AI Orchestrator pipeline")

        result = {
            "model_version": self.model_version,
            "answer": "",
            "stages": {},
        }

        try:
            # ---------------------- STEP 1: Reader ----------------------
            reader_start = time.time()
            reader_output = await self.reader._safe_execute(self.reader.create_context, retrieved_docs)
            context = reader_output.get("result", "")
            result["stages"]["reader"] = {
                "duration": round(time.time() - reader_start, 3),
                "context_chars": len(context),
            }

            if not context or "No context available" in context:
                logger.warning("ReaderAgent: No usable context found.")
                result["answer"] = "Insufficient context to generate a meaningful response."
                return result

            # ---------------------- STEP 2: Analyzer ----------------------
            analyzer_start = time.time()
            analyzer_output = await self.analyzer.execute(context)
            analysis_text = analyzer_output.get("result", "Analysis unavailable.")
            result["stages"]["analyzer"] = {
                "duration": round(time.time() - analyzer_start, 3),
                "summary": analysis_text[:300],
            }

            # ---------------------- STEP 3: Summarizer ----------------------
            summarizer_start = time.time()
            summarizer_output = await self.summarizer.execute(context)
            summary_text = summarizer_output.get("result", "Summary unavailable.")
            result["stages"]["summarizer"] = {
                "duration": round(time.time() - summarizer_start, 3),
                "summary": summary_text[:300],
            }

            # ---------------------- STEP 4: Reporter ----------------------
            reporter_start = time.time()
            reporter_output = await self.reporter._safe_execute(
                self.reporter.generate_report, analysis_text, summary_text, query
            )
            final_answer = reporter_output.get("result", "").strip()
            result["stages"]["reporter"] = {
                "duration": round(time.time() - reporter_start, 3),
            }

            result["answer"] = (
                final_answer
                or f"Summary:\n{summary_text}\n\nAnalysis:\n{analysis_text}"
            )

        except Exception as exc:
            logger.exception("❌ Orchestrator pipeline failure: %s", exc)
            result["answer"] = "Internal orchestration error occurred. Please try again."

        finally:
            result["total_duration"] = round(time.time() - pipeline_start, 3)
            logger.info(f"✅ Pipeline completed in {result['total_duration']}s")

        return result
