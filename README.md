# ☕ Luna Coffe Atelier — Sistema Inteligente de Gestión Comercial e Inventario

Prototipo funcional desarrollado para la gestión integral de una cafetería moderna (**Luna Coffe Atelier**), integrando **Python**, **Streamlit**, **SQLite**, **OpenAI API**, **Pytest**, **Docker / Docker Compose** y **GitHub Actions**.

---

## 🎯 Funcionalidades Principales

1. **Dashboard Administrativo (`📊 Dashboard`)**:
   - Indicadores en tiempo real desde SQLite: Ventas Totales, Pedidos Registrados, Ticket Promedio y Productos con Stock Bajo.
   - Gráficos interactivos con Plotly: tendencia de ventas diarias, top productos más vendidos e ingresos por categoría.
   - Tabla del estado actual del inventario y panel de alertas activas.
2. **Gestión de Pedidos (`🧾 Gestión de Pedidos`)**:
   - Carrito interactivo con selección de productos, cantidades y cálculo automático de subtotales y total.
   - Validación de stock disponible y transacciones atómicas en SQLite.
   - Descuento automático de inventario al confirmar cada venta e historial con detalle de pedidos.
3. **Inventario y Automatización (`📦 Inventario y Automatización`)**:
   - Consulta, filtrado por categoría/stock bajo, reposición rápida y registro de nuevos productos.
   - **Automatización real**: tras cada venta o ajuste de stock se evalúa el inventario, se generan alertas (`BAJO` / `CRÍTICO`), se resuelven alertas previas al reponer y se genera un reporte de reposición descargable (`.md` y `.csv`).
4. **Asistente IA y Reposición Inteligente (`🤖 Asistente IA y Reposición`)**:
   - Integración oficial con **OpenAI SDK** usando variables de entorno (`OPENAI_API_KEY`).
   - Prompt Engineering con inyección de contexto real de SQLite, diferenciando resultados observados de recomendaciones y evitando datos inventados.
   - **Sistema Inteligente de Reposición (Innovación)**: combina rotación histórica de ventas, stock actual, stock mínimo y análisis de IA para priorizar qué productos reponer.
   - Manejo seguro de errores si la API Key no está configurada o el servicio no está disponible, sin afectar los demás módulos.

---

## 📁 Estructura del Proyecto

```text
├── .github/workflows/ci.yml       # Pipeline CI (Pytest + Docker build)
├── .streamlit/config.toml         # Tema visual de Luna Coffe Atelier
├── docs/                          # Entregables académicos
│   ├── 01_propuesta_inicial.md
│   ├── 02_informe_tecnico.md
│   ├── 03_guion_video.md
│   └── 04_presentacion_diapositivas.md
├── src/
│   ├── config.py                  # Variables de entorno y rutas
│   ├── database.py                # Esquema SQLite y datos semilla
│   ├── inventory.py               # Gestión de productos y existencias
│   ├── orders.py                  # Registro atómico de pedidos
│   ├── automation.py              # Alertas automáticas y reporte de reposición
│   ├── analytics.py               # Consultas KPI y gráficos
│   └── ai_assistant.py            # OpenAI SDK, prompts y reposición inteligente
├── tests/                         # Suite de pruebas Pytest
├── app.py                         # Interfaz web Streamlit
├── Dockerfile                     # Imagen de contenedor
├── docker-compose.yml             # Orquestación con volumen persistente
├── requirements.txt               # Dependencias Python
└── .env.example                   # Plantilla de variables de entorno
```

---

## ⚙️ Instalación y Ejecución Local (Windows / Linux / macOS)

### 1. Clonar el repositorio y crear entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configurar variables de entorno

Copia `.env.example` como `.env` y agrega tu clave de OpenAI (opcional para operar pedidos/inventario, necesaria para el Asistente IA):

```powershell
Copy-Item .env.example .env
```

Contenido de `.env`:
```env
OPENAI_API_KEY=sk-tu-api-key-aqui
OPENAI_MODEL=gpt-4o-mini
DB_PATH=data/luna_coffe_atelier.db
```

> ⚠️ **Seguridad:** Nunca subas el archivo `.env` ni credenciales reales a GitHub.

### 3. Ejecutar la aplicación

```powershell
streamlit run app.py
```

Abre en tu navegador: `http://localhost:8501`

---

## 🧪 Ejecución de Pruebas Automatizadas (Pytest)

```powershell
pytest -v
```

Las pruebas verifican registro de pedidos, cálculo de importes, descuento y rollback por stock insuficiente, generación/resolución automática de alertas, consultas analíticas en SQLite y manejo de prompts/errores de OpenAI.

---

## 🐳 Ejecución con Docker y Docker Compose

Asegúrate de tener **Docker Desktop** iniciado y ejecuta:

```powershell
docker compose up --build
```

- La aplicación estará disponible en `http://localhost:8501`.
- La base de datos SQLite se persiste en `./data/luna_coffe_atelier.db` mediante el volumen `./data:/app/data`.
- Para detener el contenedor:

```powershell
docker compose down
```

---

## 🔄 Integración Continua (GitHub Actions)

El archivo `.github/workflows/ci.yml` se ejecuta automáticamente en cada `push` o `pull_request` hacia `main` o `master`:

1. Descarga el código (`actions/checkout@v4`).
2. Configura Python 3.12 (`actions/setup-python@v5`).
3. Instala dependencias desde `requirements.txt`.
4. Ejecuta `pytest -v` (si alguna prueba falla, el pipeline se detiene y reporta el error).
5. Construye la imagen Docker (`docker build -t luna-coffe-atelier:ci .`).
