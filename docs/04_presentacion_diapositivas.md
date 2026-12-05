# Estructura de Presentación Final — Luna Coffe Atelier

**Duración sugerida:** 8 a 10 minutos + preguntas.

---

## Diapositiva 1: Portada
- **Título:** Luna Coffe Atelier — Gestión Comercial, Inventario Automatizado e IA
- **Subtítulo:** Proyecto Final — Herramientas de Desarrollo Profesional TIC
- **Integrantes / Fecha**

## Diapositiva 2: Planteamiento del Problema
- Cafetería con gestión manual de pedidos, inventario y ventas.
- Consecuencias: errores de cálculo, quiebres de stock sin aviso previo y decisiones comerciales sin datos.

## Diapositiva 3: Objetivos del Proyecto
- **General:** Prototipo web funcional que integre operación, automatización, IA y DevOps.
- **Específicos:** Persistencia en SQLite, interfaz en Streamlit, alertas automáticas, análisis con OpenAI, pruebas con Pytest, contenedores Docker y CI con GitHub Actions.

## Diapositiva 4: Solución Propuesta
- Flujo integrado: Pedido -> Validación de Stock -> Transacción SQLite -> Descuento + Alerta Automática -> Dashboard + Asistente IA.

## Diapositiva 5: Arquitectura y Tecnologías
- Diagrama de capas:
  - Presentación: Streamlit + Plotly
  - Lógica de Negocio: Python modular (`orders`, `inventory`, `automation`, `analytics`, `ai_assistant`)
  - Datos: SQLite con volumen persistente
  - IA: OpenAI API (`gpt-4o-mini`)
  - Calidad y DevOps: Pytest, Docker, Docker Compose, GitHub Actions

## Diapositiva 6: Automatización e Innovación
- Sincronización automática de alertas (`CRÍTICO` / `BAJO` / resuelta).
- **Elemento diferenciador:** Sistema Inteligente de Reposición que cruza rotación histórica de ventas + stock actual + stock mínimo + análisis IA.

## Diapositiva 7: Inteligencia Artificial y Prompt Engineering
- Protección de `OPENAI_API_KEY` con variables de entorno.
- Inyección de contexto JSON real de SQLite.
- Reglas de prompt: separación estricta entre *Resultados reales* y *Recomendaciones*, cero alucinación de cifras y manejo resiliente de errores.

## Diapositiva 8: Docker, Pruebas y CI/CD
- `Dockerfile` + `docker-compose.yml` con volumen `./data:/app/data`.
- Suite `pytest` cubriendo pedidos, atomicidad, alertas, analítica y prompts.
- Pipeline GitHub Actions (`push` / `pull_request` -> `pytest -v` -> `docker build`).

## Diapositiva 9: Demostración en Vivo y Resultados
- Resumen de pruebas aprobadas y captura del Dashboard / Pedidos / Asistente IA.
- Demostración en vivo de un pedido que dispara una alerta de stock bajo.

## Diapositiva 10: Conclusiones y Trabajo Futuro
- Integración efectiva de ejes tecnológicos en una solución mantenible.
- Mejoras futuras: autenticación por roles, lector de código de barras y pronóstico temporal de demanda.
