# services/ingestion_service.py
import os
import logging
from typing import Dict
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

logger = logging.getLogger(__name__)

class IngestionService:
    """
    Handles ingestion, preprocessing, and embedding of uploaded documents using local models.
    """

    def __init__(self, vector_store_path: str = "vector_store/faiss_index"):
        self.vector_store_path = vector_store_path
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        os.makedirs(os.path.dirname(vector_store_path), exist_ok=True)
        logger.info(f"IngestionService initialized with path: {vector_store_path}")

    def process_and_store(self, text: str, metadata: Dict[str, str]) -> str:
        try:
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            chunks = text_splitter.split_text(text)
            logger.info(f"Created {len(chunks)} text chunks")

            vector_store = FAISS.from_texts(chunks, self.embeddings, metadatas=[metadata]*len(chunks))
            vector_store.save_local(self.vector_store_path)
            logger.info("FAISS embeddings saved successfully")

            return f"Stored {len(chunks)} chunks successfully."
        except Exception as e:
            logger.error(f"Error in ingestion: {str(e)}")
            raise e
