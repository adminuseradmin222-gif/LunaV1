# Propuesta Inicial del Proyecto — Luna Coffe Atelier

## 1. Nombre del Proyecto
**Luna Coffe Atelier: Plataforma Web Inteligente para la Gestión de Pedidos, Inventario y Análisis Comercial con IA.**

## 2. Descripción de la Empresa
**Luna Coffe Atelier** es una cafetería de especialidad ficticia orientada al consumo urbano, con una oferta diversificada que incluye café caliente, bebidas frías, tés e infusiones y repostería artesanal. Atiende ventas presenciales de alta rotación diaria, por lo que requiere control ágil de pedidos y reposición oportuna de insumos.

## 3. Planteamiento del Problema
Actualmente, Luna Coffe Atelier gestiona el registro de pedidos, el control de existencias y el análisis de ventas mediante procesos manuales. Esta forma de trabajo genera:
- Riesgo de errores en el cálculo de importes y registro de órdenes.
- Desfase entre las ventas reales y el inventario disponible, provocando quiebres de stock imprevistos.
- Falta de alertas tempranas cuando un producto alcanza su umbral mínimo.
- Dificultad para consolidar indicadores de ventas e identificar productos de alta o baja rotación para tomar decisiones oportunas.

## 4. Objetivos

### Objetivo General
Desarrollar un prototipo web funcional que integre la gestión de pedidos, el control automatizado de inventario, el análisis comercial mediante inteligencia artificial, la visualización de datos y prácticas modernas de contenerización e integración continua.

### Objetivos Específicos
1. Implementar una base de datos relacional en **SQLite** para almacenar productos, pedidos, detalles de venta y alertas de inventario.
2. Construir una interfaz web interactiva en **Streamlit** con dashboard administrativo, módulo de pedidos y gestión de inventario.
3. Automatizar el descuento de stock tras cada venta, la detección de productos por debajo del mínimo y la generación de reportes de reposición.
4. Integrar la **API de OpenAI** mediante ingeniería de prompts para responder consultas administrativas y generar recomendaciones inteligentes de reposición basadas en datos reales.
5. Empaquetar la aplicación con **Docker y Docker Compose** garantizando persistencia de datos, y validar el código mediante pruebas con **Pytest** y un pipeline en **GitHub Actions**.

## 5. Tecnologías Seleccionadas
- **Python**: Lenguaje principal de desarrollo modular y lógica de negocio.
- **Streamlit**: Framework para la interfaz web administrativa y visualización.
- **SQLite**: Base de datos ligera y embebida con soporte transaccional ACID.
- **OpenAI API (SDK oficial)**: Análisis comercial en lenguaje natural y recomendaciones inteligentes.
- **Pytest**: Pruebas unitarias y funcionales automatizadas.
- **Docker y Docker Compose**: Contenerización reproducible y persistencia mediante volúmenes.
- **GitHub Actions**: Integración continua (CI) para pruebas y construcción de imagen Docker.

## 6. Solución Propuesta
Se propone una aplicación web modular con cuatro ejes conectados sobre una única base de datos SQLite:
1. **Panel Administrativo (Dashboard)** con métricas clave y gráficos en tiempo real.
2. **Módulo de Pedidos** con validación de stock y descuento atómico de inventario.
3. **Motor de Automatización** que sincroniza alertas y construye reportes de reposición descargables.
4. **Asistente IA y Sistema de Reposición Inteligente** que combina historial de ventas, existencias actuales y stock mínimo para apoyar las decisiones del administrador.
