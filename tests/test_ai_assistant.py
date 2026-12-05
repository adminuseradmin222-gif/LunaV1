"""Pruebas del asistente IA y sistema inteligente de reposición."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from src.ai_assistant import (
    ask_admin_assistant,
    build_admin_prompt,
    build_business_context,
    generate_smart_restock_recommendations,
)


class _FakeCompletions:
    def __init__(self, reply_text: str) -> None:
        self._reply_text = reply_text

    def create(self, **kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self._reply_text))]
        )


class _FakeOpenAIClient:
    def __init__(self, reply_text: str) -> None:
        self.chat = SimpleNamespace(completions=_FakeCompletions(reply_text))


def test_prompt_includes_real_sqlite_data(sample_db: Path) -> None:
    context = build_business_context(db_path=sample_db)
    prompt = build_admin_prompt("¿Qué productos necesitan reposición?", context)
    assert "Cold Brew" in prompt
    assert "kpis" in prompt
    assert "¿Qué productos necesitan reposición?" in prompt


def test_ask_admin_assistant_with_mock_client(sample_db: Path) -> None:
    fake_client = _FakeOpenAIClient("### 📊 Resultados\nCold Brew tiene 2 vasos.\n### 💡 Recomendaciones\nReponer Cold Brew.")
    res = ask_admin_assistant(
        "¿Qué productos necesitan reposición?",
        db_path=sample_db,
        client=fake_client,
    )
    assert res["ok"] is True
    assert "Cold Brew" in res["content"]


def test_ask_admin_assistant_handles_missing_api_key(sample_db: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    res = ask_admin_assistant("¿Cuáles son los productos más vendidos?", db_path=sample_db)
    assert res["ok"] is False
    assert "OPENAI_API_KEY" in res["error"]


def test_smart_restock_recommendations(sample_db: Path) -> None:
    fake_client = _FakeOpenAIClient("### 🚚 Plan Inteligente de Reposición Priorizado\n1. Cold Brew.")
    res = generate_smart_restock_recommendations(db_path=sample_db, client=fake_client)
    assert len(res["restock_candidates"]) == 1
    assert res["restock_candidates"][0]["name"] == "Cold Brew"
    assert res["ai_analysis"]["ok"] is True
