"""Shared absolute paths resolved from the project root."""
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


def abs_path(*parts: str) -> str:
    return os.path.abspath(os.path.join(PROJECT_ROOT, *parts))


CHROMA_DIR = abs_path("chroma_db")
UPLOAD_DIR = abs_path("uploads")
DATABASE_URL = f"sqlite+aiosqlite:///{abs_path('documents.db').replace(os.sep, '/')}"
