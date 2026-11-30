# Incidente: el cliente confirmó y no recibió respuesta

## Qué pasó
El modelo devolvió una respuesta sin contenido textual después de que el agente registrara exitosamente el pedido del cliente. El agente no identificó esta respuesta vacía como un fallo del modelo, por lo que no proporcionó ningún mensaje de confirmación al cliente.

## Cómo se vio


En la conversación c7f2a9d1, correspondiente al mensaje_id: 3, el registro de las 10:15:08 muestra el evento herramienta_ejecutada, con herramienta: registrar_pedido y resultado_ok: true, confirmando que el pedido fue registrado correctamente.

Línea anómala: el registro de las 10:15:09, correspondiente al evento llamada_modelo, presenta tokens_salida: 0 y nivel INFO. Esto indica que el modelo no generó contenido de salida y que dicha situación no fue identificada como un fallo.

## Qué sintió el cliente
El cliente confirmó su pedido, pero no recibió ninguna respuesta del agente que le permitiera conocer el resultado de la operación. Esto pudo generarle incertidumbre y llevarlo a consultar nuevamente o intentar registrar el mismo pedido, aunque este ya se encontraba registrado correctamente.

## Qué se cambió
Se modificó agente_operaciones/agente.py para detectar respuestas finales del modelo sin contenido textual y tratarlas como un fallo mediante la excepción RespuestaInvalida.

Se reutilizó el mecanismo existente de manejo de excepciones para proporcionar al cliente un mensaje de disculpa cuando no se haya registrado un pedido, o un mensaje que confirme que su pedido fue registrado correctamente, aunque no se haya podido enviar la confirmación completa.

Además, se incorporaron dos pruebas automatizadas en tests/test_incidente.py para reproducir el fallo y validar su corrección, garantizando que el cliente reciba una respuesta y que no se generen pedidos duplicados.