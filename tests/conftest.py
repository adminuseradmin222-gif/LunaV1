"""Fixtures compartidos de Pytest para Luna Coffe Atelier."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.database import init_db
from src.inventory import add_product


@pytest.fixture()
def empty_db(tmp_path: Path) -> Path:
    """Crea una base de datos SQLite limpia sin datos semilla."""
    db_file = tmp_path / "test_luna_coffe_atelier.db"
    init_db(db_path=db_file, seed=False)
    return db_file


@pytest.fixture()
def sample_db(empty_db: Path) -> Path:
    """Crea una base de datos SQLite con productos controlados para pruebas."""
    add_product("Espresso", "Café Caliente", 8.0, 20, 5, "tazas", db_path=empty_db)
    add_product("Croissant", "Repostería", 10.0, 6, 5, "unidades", db_path=empty_db)
    add_product("Cold Brew", "Café Frío", 12.0, 2, 5, "vasos", db_path=empty_db)
    return empty_db
