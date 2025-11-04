import logging
from transformers import pipeline
from typing import Optional
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)

class AnalyzerAgent(BaseAgent):
    def __init__(self, model_name: str = "distilbert-base-uncased-finetuned-sst-2-english"):
        super().__init__(name="AnalyzerAgent", model_name=model_name)
        self.pipeline_task = "sentiment-analysis"
        self.analyzer: Optional[pipeline] = None

    async def initialize(self):
        try:
            logger.info(f"[{self.name}] Loading model {self.model_name}")
            self.analyzer = pipeline(self.pipeline_task, model=self.model_name)
            await super().initialize()
        except Exception as e:
            logger.error(f"[{self.name}] Failed to load model: {e}")
            self.analyzer = None

    async def execute(self, context: str):
        """
        Executes the agent’s main logic — here, sentiment/insight analysis.
        """
        async def _analyze():
            if not self.analyzer:
                raise RuntimeError("Analyzer pipeline not loaded.")
            if not context.strip():
                return "No context to analyze."
            truncated = context[:800]
            result = self.analyzer(truncated)
            return result[0]

        return await self._safe_execute(_analyze)
