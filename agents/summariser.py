import logging
from transformers import pipeline, Pipeline
from typing import Optional

logger = logging.getLogger(__name__)

class SummarizerAgent:
    """
    SummarizerAgent condenses large context text into concise summaries
    using free Hugging Face models (BART, Pegasus, T5, etc.).
    """

    def __init__(self, model_name: str = "facebook/bart-large-cnn", max_length: int = 200, min_length: int = 60):
        self.model_name = model_name
        self.max_length = max_length
        self.min_length = min_length
        self.summarizer: Optional[Pipeline] = None
        self._initialize_pipeline()

    def _initialize_pipeline(self):
        try:
            logger.info(f"Initializing Summarizer pipeline using {self.model_name}")
            self.summarizer = pipeline("summarization", model=self.model_name)
        except Exception as e:
            logger.error(f"SummarizerAgent failed to load model '{self.model_name}': {e}")
            self.summarizer = None

    async def summarize(self, context: str) -> str:
        if not self.summarizer:
            return "Summarizer unavailable — model not loaded properly."

        if not context or len(context.strip()) == 0:
            return "No context provided for summarization."

        try:
            truncated = context[:2500]
            summary = self.summarizer(
                truncated,
                max_length=self.max_length,
                min_length=self.min_length,
                do_sample=False
            )
            return summary[0]["summary_text"].strip()
        except Exception as e:
            logger.exception("Summarization failed.")
            return f"Summarization error: {str(e)}"
