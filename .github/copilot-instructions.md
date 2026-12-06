# Instrucciones permanentes

- Responde siempre en español y de forma breve.
- Ejecuta el proyecto y sus comandos con `uv run`; agrega dependencias con `uv add`.
- Mantén todo el código en `agente_operaciones/`; `main.py` solo debe iniciar el programa.
- Obtén toda la configuración de `agente_operaciones/config.py`; nunca incluyas claves ni reglas en el código.
- Nunca leas, muestres ni modifiques `.env`.
- Valida con los modelos de `modelos.py` todo dato entrante antes de usarlo.
- Las herramientas devuelven texto JSON; representa los fallos como `{"error": "mensaje claro"}`, no como excepciones.
- Antes de editar, explica qué vas a cambiar; no modifiques lo que ya funciona.
- No modifiques `verificar_semana1.py`.
- Las pruebas viven en `tests/`. Nunca llames a Groq real en una prueba: usa el cliente falso de `tests/falsos.py`.
- Los registros usan `logging`, nunca `print`. Nunca registres claves, mensajes de clientes ni datos personales (nombres, teléfonos).
- Los reintentos solo repiten la llamada al modelo, nunca lo que hizo una herramienta.
- Un cambio de estado (stock, pedidos, prospectos) se aplica solo después de validar todo el pedido, y una herramienta que cambia estado puede ejecutarse dos veces sin dejar el estado doble.
- Ningún dato personal (nombres, teléfonos) sale en reportes ni en respuestas de herramientas que no lo necesiten.