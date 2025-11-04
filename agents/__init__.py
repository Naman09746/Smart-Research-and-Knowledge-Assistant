"""
AI Agent Package
----------------
This package defines modular AI agents (Reader, Analyzer, Summarizer, Reporter)
that work together under OrchestratorAgent supervision.

Each agent focuses on a single responsibility, making the system maintainable,
secure, and extensible for future tasks (retrieval-augmented generation, etc.).
"""
from .reader import ReaderAgent
from .analyzer import AnalyzerAgent
from .summarizer import SummarizerAgent
from .reporter import ReporterAgent
from .orchestrator import OrchestratorAgent

__all__ = [
    "ReaderAgent",
    "AnalyzerAgent",
    "SummarizerAgent",
    "ReporterAgent",
    "OrchestratorAgent",
]
