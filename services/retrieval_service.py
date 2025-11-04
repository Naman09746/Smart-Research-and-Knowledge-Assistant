# services/retrieval_service.py
import logging
from typing import List, Dict
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

logger = logging.getLogger(__name__)

class RetrievalService:
    """
    Retrieves most relevant documents using local embeddings (no API cost).
    """

    def __init__(self, vector_store_path: str = "vector_store/faiss_index"):
        self.vector_store_path = vector_store_path
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.vector_store = self._load_vector_store()

    def _load_vector_store(self):
        try:
            return FAISS.load_local(self.vector_store_path, self.embeddings, allow_dangerous_deserialization=True)
        except Exception as e:
            logger.error(f"FAISS load error: {str(e)}")
            raise RuntimeError("Vector store not found or corrupted.")

    def retrieve_relevant_docs(self, query: str, top_k: int = 5) -> List[Dict[str, str]]:
        try:
            docs = self.vector_store.similarity_search(query, k=top_k)
            return [{"content": doc.page_content, "metadata": doc.metadata} for doc in docs]
        except Exception as e:
            logger.error(f"Retrieval error: {str(e)}")
            raise e
