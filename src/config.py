"""Configuración centralizada de Luna Coffe Atelier mediante variables de entorno."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def get_db_path() -> Path:
    """Devuelve la ruta al archivo SQLite, asegurando que su carpeta exista."""
    raw_path = os.getenv("DB_PATH", str(BASE_DIR / "data" / "luna_coffe_atelier.db"))
    db_path = Path(raw_path)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


def get_openai_api_key() -> str | None:
    """Obtiene la API Key de OpenAI desde variables de entorno."""
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key or key == "sk-tu-api-key-aqui":
        return None
    return key


def get_openai_model() -> str:
    """Obtiene el modelo de OpenAI configurado."""
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"


def get_openai_base_url() -> str | None:
    """Obtiene un endpoint compatible con OpenAI (ej. Groq, Gemini u Ollama local)."""
    url = os.getenv("OPENAI_BASE_URL", "").strip()
    return url or None
