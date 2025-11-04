# app/routers/__init__.py
"""
Router package: exports API router objects for inclusion in main.py.
"""
from .upload import router as upload
from .query import router as query
from .compare import router as compare
from .auth import router as auth

__all__ = ["upload", "query", "compare", "auth"]
