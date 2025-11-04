# services/summarization_service.py
import logging
from typing import List
from transformers import pipeline

logger = logging.getLogger(__name__)

class SummarizationService:
    """
    Summarizes text locally using a Hugging Face transformer model (BART/CNN).
    """

    def __init__(self, model_name: str = "facebook/bart-large-cnn"):
        self.summarizer = pipeline("summarization", model=model_name)
        logger.info(f"SummarizationService using model: {model_name}")

    def summarize(self, documents: List[str]) -> str:
        try:
            text = " ".join(documents)
            summary = self.summarizer(text, max_length=200, min_length=50, do_sample=False)
            return summary[0]["summary_text"].strip()
        except Exception as e:
            logger.error(f"Summarization failed: {str(e)}")
            raise e
