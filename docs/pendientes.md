# Pendientes del proyecto

## Limitaciones de hoy

- Los pedidos, prospectos y movimientos del inventario se gestionan en memoria, por lo que los cambios realizados se pierden al cerrar el programa.
- El asistente depende de la disponibilidad del servicio de Groq para procesar las solicitudes en lenguaje natural.
- La interacción con el asistente se realiza mediante la terminal, sin una interfaz gráfica.
- La consulta y cancelación de pedidos se realizan mediante el número de pedido y el nombre del cliente, sin un mecanismo formal de autenticación.

## Lo que sigue

- Implementar una base de datos para garantizar la persistencia de los pedidos, prospectos e inventario.
- Desarrollar una API que permita integrar el asistente con otras aplicaciones.
- Implementar mecanismos de autenticación y autorización para proteger la información de los clientes.
- Ampliar los reportes operativos mediante indicadores históricos de ventas, inventario y comportamiento de los clientes.