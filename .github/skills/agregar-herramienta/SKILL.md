---
name: agregar-herramienta
description: Guía para incorporar una herramienta validada, conectada y probada en el agente de operaciones.
---

# Agregar una herramienta

Sigue estos pasos en orden al incorporar una herramienta nueva:

1. Implementa la función en `agente_operaciones/herramientas.py`. Valida los datos entrantes con un modelo de `agente_operaciones/modelos.py`, devuelve texto JSON y representa los errores como `{"error": "mensaje claro"}`.
2. Implementa las reglas de negocio en un módulo propio de `agente_operaciones/`. Obtén los umbrales y demás configuración desde `agente_operaciones/config.py`; no dupliques reglas en la capa de herramientas.
3. Agrega el esquema de la herramienta a `HERRAMIENTAS` en `agente_operaciones/agente.py` y conecta su función en `ejecutar`.
4. Crea pruebas en `tests/` que cubran un caso válido, cada caso inválido y una integración con `ClienteFalso`. Si la herramienta almacena estado, usa una fixture que lo limpie entre pruebas.
5. Incorpora el registro de eventos con `logging` sin exponer claves, mensajes de clientes ni datos personales como nombres o teléfonos.
6. Ejecuta `uv run pytest`, revisa los resultados y realiza un commit con los cambios.
