# Informe Técnico Final — Proyecto Luna Coffe Atelier

## 1. Introducción y Planteamiento del Problema
**Luna Coffe Atelier** es una cafetería ficticia enfocada en bebidas de especialidad y repostería artesanal. En su operación diaria enfrentaba procesos manuales para el registro de pedidos, la actualización de existencias y el análisis de ventas. Esto generaba:
- Errores de cálculo en órdenes con múltiples productos.
- Desfases entre ventas reales y stock disponible, ocasionando quiebres de inventario.
- Ausencia de alertas tempranas cuando un insumo o producto alcanzaba su stock mínimo.
- Falta de métricas consolidadas para identificar productos de alta o baja rotación y planificar reposiciones.

Para resolver esta problemática se diseñó e implementó un prototipo web funcional en Python que integra operación comercial, automatización, inteligencia artificial, contenedorización e integración continua.

---

## 2. Objetivos

### Objetivo General
Desarrollar un prototipo web funcional para Luna Coffe Atelier que integre la gestión de pedidos, el control automatizado de inventario, la visualización de indicadores y el análisis comercial con inteligencia artificial, empaquetado con Docker y validado mediante CI.

### Objetivos Específicos
1. Persistir productos, pedidos, detalles de venta y alertas de inventario en **SQLite** con integridad transaccional.
2. Implementar una interfaz administrativa moderna y clara en **Streamlit** con gráficos interactivos.
3. Automatizar el descuento de inventario por cada venta, la detección de stock mínimo y la generación de reportes de reposición.
4. Integrar la **API de OpenAI** mediante ingeniería de prompts para responder consultas administrativas y generar un plan inteligente de reposición basado en datos reales.
5. Garantizar la calidad y reproducibilidad mediante **Pytest**, **Docker / Docker Compose** y **GitHub Actions**.

---

## 3. Tecnologías Seleccionadas y Justificación

| Tecnología | Rol en la solución | Justificación |
|---|---|---|
| **Python 3.12+** | Lenguaje principal | Ecosistema maduro para datos, automatización e integración con APIs de IA. |
| **Streamlit + Plotly** | Interfaz web y dashboard | Permite construir paneles administrativos interactivos y tablas dinámicas en Python puro sin complejidad innecesaria. |
| **SQLite** | Base de datos relacional | Motor embebido, ligero, sin servidor externo y con transacciones ACID ideales para el prototipo. |
| **OpenAI API (SDK oficial)** | Inteligencia artificial | Capacidad de análisis en lenguaje natural y generación de recomendaciones estructuradas sobre datos reales. |
| **Pytest** | Pruebas automatizadas | Sintaxis limpia y fixtures aislados (`tmp_path`) para validar lógica de negocio y consultas SQLite. |
| **Docker y Docker Compose** | Contenedorización | Garantiza ejecución reproducible en cualquier entorno y persistencia de SQLite mediante volúmenes. |
| **GitHub Actions** | Integración Continua (CI) | Automatiza la ejecución de pruebas y la construcción de la imagen Docker en cada `push` o `pull_request`. |

---

## 4. Arquitectura de la Solución

La aplicación sigue una arquitectura modular por capas que separa la presentación, la lógica de negocio, la persistencia y los servicios externos:

```mermaid
flowchart TD
    UI["Interfaz Web (app.py - Streamlit + Plotly)"]
    ORD["Gestión de Pedidos (src/orders.py)"]
    INV["Gestión de Inventario (src/inventory.py)"]
    AUT["Automatización y Alertas (src/automation.py)"]
    ANA["Analítica KPI (src/analytics.py)"]
    AI["Asistente IA y Reposición Inteligente (src/ai_assistant.py)"]
    DB[("Base de Datos SQLite (src/database.py)")]
    OAI["OpenAI API (SDK Oficial)"]

    UI --> ORD
    UI --> INV
    UI --> AUT
    UI --> ANA
    UI --> AI

    ORD --> DB
    ORD --> AUT
    INV --> DB
    INV --> AUT
    AUT --> DB
    ANA --> DB
    AI --> ANA
    AI --> AUT
    AI --> INV
    AI --> OAI
```

---

## 5. Desarrollo de los Componentes

- **`src/config.py`**: Carga variables de entorno (`OPENAI_API_KEY`, `OPENAI_MODEL`, `DB_PATH`) usando `python-dotenv`, evitando credenciales embebidas en el código.
- **`src/database.py`**: Define el esquema relacional (`products`, `orders`, `order_items`, `inventory_alerts`) con claves foráneas habilitadas (`PRAGMA foreign_keys = ON`) y carga un catálogo realista de 12 productos y 14 pedidos iniciales cuando la base está vacía.
- **`src/inventory.py`**: Implementa listado con filtros, consulta por ID, registro de nuevos productos, ajuste absoluto de stock y reposición incremental.
- **`src/orders.py`**: Consolida ítems duplicados en un pedido, calcula subtotales y totales, valida que exista stock suficiente y ejecuta el registro de la orden junto con el descuento de inventario dentro de una única transacción atómica en SQLite. Si algún producto no tiene stock suficiente, lanza `InsufficientStockError` y revierte toda la operación.
- **`src/analytics.py`**: Calcula KPIs en tiempo real (ventas totales, pedidos registrados, ticket promedio, productos con stock bajo), ventas diarias, ingresos por categoría, top productos más vendidos y productos de menor movimiento.
- **`app.py`**: Integra los módulos anteriores en 4 secciones navegables: *Dashboard*, *Gestión de Pedidos*, *Inventario y Automatización* y *Asistente IA y Reposición*.

---

## 6. Implementación de Automatización e Inteligencia Artificial

### Automatización Real (`src/automation.py`)
Cada vez que se confirma un pedido (`create_order`) o se modifica el stock (`update_product_stock`, `restock_product`), se ejecuta automáticamente `sync_inventory_alerts()`:
1. Evalúa todos los productos en SQLite frente a su `min_stock`.
2. Crea o actualiza alertas activas en `inventory_alerts` con nivel `CRÍTICO` (stock = 0) o `BAJO` (stock <= mínimo).
3. Resuelve automáticamente las alertas (`is_active = 0`, registrando `resolved_at`) cuando el producto es repuesto por encima del mínimo.
4. Genera el **Reporte Automatizado de Reposición** (`generate_restock_report`) exportable en Markdown y CSV.

### Inteligencia Artificial, Prompt Engineering e Innovación (`src/ai_assistant.py`)
- **Contexto real**: `build_business_context()` consulta SQLite en tiempo real e inyecta KPIs, top vendidos, menor movimiento, ventas por categoría, alertas activas e inventario completo en formato JSON dentro del prompt.
- **Diseño del prompt**: El `SYSTEM_PROMPT` exige responder únicamente con los datos del JSON, prohíbe inventar cifras y obliga a separar la salida en **Resultados (datos reales de SQLite)** y **Recomendaciones**.
- **Manejo de fallos**: Si `OPENAI_API_KEY` no está definida o ocurre un error de red/API, `_call_openai()` devuelve un mensaje claro sin interrumpir el resto del sistema.
- **Innovación (Reposición Inteligente)**: `generate_smart_restock_recommendations()` combina historial de ventas (`total_sold`), stock actual, stock mínimo y análisis de OpenAI para priorizar qué productos reponer primero y justificar la cantidad sugerida.

---

## 7. Implementación de Docker y CI/CD

- **`Dockerfile`**: Basado en `python:3.12-slim`, instala `requirements.txt`, copia `src/`, `.streamlit/` y `app.py`, expone el puerto `8501` e incluye `HEALTHCHECK` sobre `/_stcore/health`.
- **`docker-compose.yml`**: Levanta el servicio `luna-coffe-atelier` mapeando `8501:8501`, configurando variables de entorno y montando el volumen `./data:/app/data` para persistir la base de datos SQLite entre reinicios.
- **GitHub Actions (`.github/workflows/ci.yml`)**: Se activa en `push` y `pull_request` sobre `main` y `master`, descarga el código, configura Python 3.12, instala dependencias, ejecuta `pytest -v` y construye la imagen Docker (`docker build -t luna-coffe-atelier:ci .`). Si cualquier prueba falla, el pipeline se detiene y reporta el error. *(Nota: el flujo valida pruebas y construcción de imagen Docker; no realiza despliegue automático a un servidor remoto).*

---

## 8. Resultados Esperados y Resultados Obtenidos

| Aspecto | Resultado Esperado | Resultado Obtenido |
|---|---|---|
| Operación de pedidos e inventario | Registro con cálculo automático y descuento de stock | Implementado con transacciones atómicas y validación de stock insuficiente. |
| Automatización | Alertas y reportes actualizados tras cada venta | Implementado con sincronización automática de `inventory_alerts` y exportación `.md`/`.csv`. |
| IA y Prompt Engineering | Consultas administrativas y reposición inteligente sin alucinaciones | Implementado con OpenAI SDK, contexto JSON real de SQLite y manejo seguro de errores. |
| Pruebas automatizadas | Cobertura de lógica crítica y flujos de usuario | **15 de 15 pruebas aprobadas** con `pytest -v` en 18.66 s (incluyendo pruebas de interfaz `AppTest`). |
| Aplicación web | Arranque estable de Streamlit | Verificado localmente con respuesta `200 ok` en `/_stcore/health`. |

---

## 9. Pruebas Realizadas

Ejecución real mediante `pytest -v` sobre bases de datos SQLite temporales aisladas (`tmp_path`) y cliente OpenAI simulado para pruebas deterministas:

- `tests/test_orders_and_inventory.py`:
  - `test_calculate_order_total` — **PASSED**
  - `test_create_order_and_deduct_inventory` — **PASSED**
  - `test_create_order_insufficient_stock_rolls_back` — **PASSED**
  - `test_restock_product_increases_stock` — **PASSED**
- `tests/test_automation_and_analytics.py`:
  - `test_alerts_generated_and_resolved_automatically` — **PASSED**
  - `test_restock_report_and_markdown` — **PASSED**
  - `test_database_seed_and_analytics_queries` — **PASSED**
- `tests/test_ai_assistant.py`:
  - `test_prompt_includes_real_sqlite_data` — **PASSED**
  - `test_ask_admin_assistant_with_mock_client` — **PASSED**
  - `test_ask_admin_assistant_handles_missing_api_key` — **PASSED**
  - `test_smart_restock_recommendations` — **PASSED**
- `tests/test_user_flows_ui.py` (pruebas de usuario sobre Streamlit `AppTest`):
  - `test_user_flow_dashboard` — **PASSED**
  - `test_user_flow_create_order_from_ui` — **PASSED**
  - `test_user_flow_inventory_and_automation` — **PASSED**
  - `test_user_flow_ai_assistant_graceful_without_key` — **PASSED**

**Resumen:** `15 passed in 18.66s`.

---

## 10. Capturas de Pantalla y Evidencias

Para completar la entrega académica, adjuntar las capturas obtenidas tras ejecutar la aplicación (`streamlit run app.py` o `docker compose up --build`):
1. **Dashboard administrativo** mostrando KPIs, gráficos y alertas activas.
2. **Gestión de pedidos** registrando una venta y validando el cálculo del total.
3. **Inventario y automatización** mostrando el stock descontado y el reporte de reposición.
4. **Asistente IA y Reposición Inteligente** respondiendo una consulta con datos reales de SQLite.
5. **Terminal / Docker Desktop** mostrando `pytest -v` y el contenedor en ejecución.
6. **GitHub Actions** mostrando la ejecución del workflow `Luna Coffe Atelier CI`.

---

## 11. Conclusiones

El prototipo **Luna Coffe Atelier** demuestra cómo integrar de forma práctica y mantenible la gestión operativa (pedidos e inventario en SQLite), la automatización de alertas, el análisis comercial con inteligencia artificial (OpenAI API) y prácticas modernas de ingeniería de software (Pytest, Docker y GitHub Actions). La arquitectura modular facilita futuras extensiones como autenticación por roles, integración con impresoras de tickets o pronóstico de demanda multi-sucursal.
