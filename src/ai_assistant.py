"""Asistente administrativo con OpenAI y recomendaciones inteligentes de reposición."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openai import OpenAI

from src.analytics import (
    get_dashboard_kpis,
    get_sales_by_category,
    get_slow_moving_products,
    get_top_selling_products,
)
from src.automation import generate_restock_report, get_active_alerts
from src.config import get_openai_api_key, get_openai_base_url, get_openai_model
from src.inventory import list_products

SYSTEM_PROMPT = """Eres el asistente administrativo analítico de la cafetería Luna Coffe Atelier.
Tu función es responder consultas del administrador usando ÚNICAMENTE los datos reales proporcionados en el contexto JSON.

Reglas estrictas:
1. Basa todas tus afirmaciones exclusivamente en los datos del contexto.
2. NUNCA inventes cantidades, precios, fechas, porcentajes ni estadísticas que no estén en el contexto. Si un dato no aparece, indícalo explícitamente.
3. Separa SIEMPRE tu respuesta en dos secciones claras:
   ### 📊 Resultados (datos reales de SQLite)
   ### 💡 Recomendaciones
4. Usa formato limpio, viñetas y negritas para facilitar la lectura ejecutiva.
5. Responde en español profesional y conciso."""


RESTOCK_SYSTEM_PROMPT = """Eres el especialista en cadena de suministro y reposición de Luna Coffe Atelier.
Analiza el contexto JSON con historial de ventas, existencias actuales, stock mínimo y el reporte cuantitativo de reposición.

Reglas estrictas:
1. No inventes cifras; cita exactamente el stock actual, stock mínimo y unidades vendidas del JSON.
2. Separa tu respuesta en:
   ### 📊 Diagnóstico de Inventario y Demanda
   ### 🚚 Plan Inteligente de Reposición Priorizado
   ### 💡 Recomendaciones Operativas
3. Explica por qué priorizas cada producto combinando su rotación (unidades vendidas) y su déficit respecto al stock mínimo."""


def build_business_context(db_path: Path | str | None = None) -> dict[str, Any]:
    """Recopila en tiempo real los datos de ventas e inventario desde SQLite."""
    return {
        "kpis": get_dashboard_kpis(db_path=db_path),
        "top_selling_products": get_top_selling_products(limit=5, db_path=db_path),
        "slow_moving_products": get_slow_moving_products(limit=5, db_path=db_path),
        "sales_by_category": get_sales_by_category(db_path=db_path),
        "active_alerts": get_active_alerts(db_path=db_path),
        "restock_report": generate_restock_report(db_path=db_path),
        "full_inventory": [
            {
                "name": p["name"],
                "category": p["category"],
                "price": p["price"],
                "stock": p["stock"],
                "min_stock": p["min_stock"],
                "unit": p["unit"],
            }
            for p in list_products(db_path=db_path)
        ],
    }


def build_admin_prompt(question: str, context: dict[str, Any]) -> str:
    """Construye el prompt de usuario inyectando el contexto real de SQLite."""
    context_json = json.dumps(context, ensure_ascii=False, indent=2)
    return (
        f"Datos reales actuales de Luna Coffe Atelier (SQLite):\n"
        f"```json\n{context_json}\n```\n\n"
        f"Consulta del administrador: {question.strip()}"
    )


def _call_openai(
    system_prompt: str,
    user_prompt: str,
    client: Any | None = None,
) -> dict[str, Any]:
    """Ejecuta una llamada segura a la API de OpenAI con manejo de errores amigable."""
    if client is None:
        api_key = get_openai_api_key()
        base_url = get_openai_base_url()
        if not api_key and not base_url:
            return {
                "ok": False,
                "content": None,
                "error": (
                    "La API Key de OpenAI no está configurada. "
                    "Define la variable de entorno OPENAI_API_KEY (o OPENAI_BASE_URL para usar "
                    "un proveedor gratuito compatible como Groq, Gemini u Ollama local). "
                    "Los demás módulos siguen funcionando con normalidad."
                ),
            }
        client = OpenAI(api_key=api_key or "local-free-endpoint", base_url=base_url)

    model = get_openai_model()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        text = response.choices[0].message.content or ""
        return {"ok": True, "content": text.strip(), "error": None, "model": model}
    except Exception as exc:
        return {
            "ok": False,
            "content": None,
            "error": (
                f"No se pudo conectar con el servicio de OpenAI ({type(exc).__name__}: {exc}). "
                "Verifica tu conexión o cuota de API. Los módulos operativos de Luna Coffe Atelier no se ven afectados."
            ),
        }


def ask_admin_assistant(
    question: str,
    db_path: Path | str | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """Responde preguntas administrativas usando datos reales de SQLite y OpenAI."""
    if not question or not question.strip():
        return {
            "ok": False,
            "content": None,
            "error": "Por favor escribe una consulta para el asistente.",
            "context": None,
        }

    context = build_business_context(db_path=db_path)
    user_prompt = build_admin_prompt(question=question, context=context)
    result = _call_openai(SYSTEM_PROMPT, user_prompt, client=client)
    result["context"] = context
    return result


def generate_smart_restock_recommendations(
    db_path: Path | str | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """
    Sistema inteligente de reposición: combina historial de ventas, existencias actuales,
    stock mínimo y análisis de IA para priorizar compras de inventario.
    """
    context = build_business_context(db_path=db_path)
    restock_plan = context["restock_report"]
    focused_context = {
        "kpis": context["kpis"],
        "top_selling_products": context["top_selling_products"],
        "slow_moving_products": context["slow_moving_products"],
        "restock_candidates": restock_plan,
        "full_inventory": context["full_inventory"],
    }
    user_prompt = (
        "Genera un plan inteligente de reposición para Luna Coffe Atelier combinando "
        "el historial de ventas, las existencias actuales y el stock mínimo:\n"
        f"```json\n{json.dumps(focused_context, ensure_ascii=False, indent=2)}\n```"
    )
    ai_result = _call_openai(RESTOCK_SYSTEM_PROMPT, user_prompt, client=client)
    return {
        "restock_candidates": restock_plan,
        "ai_analysis": ai_result,
    }
