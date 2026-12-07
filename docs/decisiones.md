# Decisiones del proyecto

## Centralización del cálculo de cotizaciones

**Decisión.** Utilizar una única función, `calcular_cotizacion`, para calcular los importes y descuentos tanto en la cotización como en el registro de pedidos.

**Por qué.** Evita duplicar la lógica de negocio y garantiza la consistencia entre los importes cotizados y registrados.

## Resumen del día como comando de operador

**Decisión.** Implementar `/resumen` como un comando de operador independiente de las herramientas del asistente.

**Por qué.** Permite consultar las estadísticas operativas sin depender del modelo de inteligencia artificial ni consumir solicitudes a la API.

## Privacidad en la consulta de pedidos

**Decisión.** Devolver el mismo mensaje de error cuando un pedido no existe o pertenece a otro cliente.

**Por qué.** Evita revelar información sobre la existencia de pedidos pertenecientes a terceros.

## Control integral del inventario

**Decisión.** Validar la disponibilidad de todos los productos de un pedido antes de descontar las cantidades del inventario.

**Por qué.** Evita modificaciones parciales del inventario cuando alguno de los productos solicitados no dispone de existencias suficientes.

## Descuento de cliente frecuente

**Decisión.** Determinar la frecuencia del cliente en `herramientas.py`, centralizar el cálculo del descuento en `cotizacion.py` y mantener sus parámetros en `config.py`.

**Por qué.** Separa la gestión del historial de pedidos del cálculo de importes, evita duplicar reglas de negocio y permite modificar las condiciones del descuento mediante la configuración.