# Guion de Video de Demostración — Luna Coffe Atelier (Máx. 5 minutos)

**Duración objetivo:** 4:30 – 5:00 minutos  
**Formato:** Grabación de pantalla con narración en vivo.

---

## Escena 1: Introducción y Arquitectura (0:00 – 0:40)
- **Pantalla:** Diapositiva inicial o `README.md` y vista rápida de la estructura de carpetas en VS Code.
- **Narración:**
  > "Hola, somos el equipo de Luna Coffe Atelier. Presentamos nuestro prototipo web para resolver los problemas de registro manual de pedidos, control de inventario y falta de visibilidad comercial en una cafetería. La solución integra Python, Streamlit, SQLite, OpenAI API, Pytest, Docker y GitHub Actions."

## Escena 2: Dashboard Administrativo en Tiempo Real (0:40 – 1:30)
- **Pantalla:** Pestaña `📊 Dashboard` en `http://localhost:8501`.
- **Acciones:** Mostrar los 4 KPIs superiores (Ventas Totales, Pedidos Registrados, Ticket Promedio, Productos con Stock Bajo), las alertas activas, el gráfico de tendencia diaria, el top de productos más vendidos y la tabla de inventario.
- **Narración:**
  > "En el Dashboard vemos indicadores calculados directamente desde SQLite: ventas acumuladas, pedidos, ticket promedio y alertas activas. También observamos los productos de mayor rotación y el estado de cada ítem del inventario."

## Escena 3: Registro de Pedido y Automatización de Inventario (1:30 – 2:45)
- **Pantalla:** Pestaña `🧾 Gestión de Pedidos`.
- **Acciones:**
  1. Seleccionar un producto (ej. *Croissant de Mantequilla* o *Cappuccino Clásico*), agregar cantidad y mostrar el cálculo automático del subtotal y total.
  2. Intentar o explicar la validación de stock insuficiente.
  3. Confirmar el pedido y mostrar el mensaje de éxito.
  4. Ir a `📦 Inventario y Automatización` y mostrar que el stock disminuyó automáticamente y que la alerta de stock bajo se actualizó.
  5. Mostrar la tabla del **Reporte Automatizado de Reposición** y descargar el reporte `.md` o `.csv`.
- **Narración:**
  > "Al registrar un pedido, el sistema valida que exista stock suficiente, calcula el total automáticamente y ejecuta una transacción atómica en SQLite: guarda el pedido, descuenta el inventario y dispara la verificación automática de alertas. Como vemos en Inventario, el stock bajó al instante y el reporte de reposición ya sugiere las unidades a comprar."

## Escena 4: Asistente IA y Reposición Inteligente (2:45 – 3:55)
- **Pantalla:** Pestaña `🤖 Asistente IA y Reposición`.
- **Acciones:**
  1. Hacer clic en la consulta rápida *"¿Cuáles son los productos más vendidos?"* o *"¿Qué productos necesitan reposición?"*.
  2. Mostrar la respuesta estructurada en *Resultados (datos reales)* y *Recomendaciones*, y abrir brevemente el desplegable *"Ver datos reales de SQLite enviados al modelo"*.
  3. Cambiar a la pestaña *"Reposición Inteligente (Innovación)"* y generar la recomendación priorizada.
- **Narración:**
  > "Nuestro asistente utiliza el SDK oficial de OpenAI protegido mediante variables de entorno. Inyectamos en el prompt el contexto real de SQLite para que la IA no invente cifras y separe claramente los datos observados de las recomendaciones. Además, en Reposición Inteligente combinamos historial de ventas, stock actual y stock mínimo para priorizar compras."

## Escena 5: Docker, Pytest y GitHub Actions (3:55 – 4:50)
- **Pantalla:** Terminal ejecutando `pytest -v`, `docker compose up` (o contenedor activo) y pestaña de **Actions** en GitHub.
- **Narración:**
  > "Finalmente, validamos la calidad con Pytest, verificando pedidos, descuentos, rollback por stock insuficiente y alertas. Toda la aplicación corre en Docker con persistencia de SQLite mediante volúmenes, y cada push dispara nuestro pipeline en GitHub Actions que ejecuta Pytest y construye la imagen Docker. Muchas gracias."
