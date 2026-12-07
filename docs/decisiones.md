## Descuento de cliente frecuente

### Contexto
Suministros Norte necesita premiar a los clientes recurrentes mediante un descuento adicional, acumulable al descuento por volumen.

### Decisión
La identificación del cliente frecuente se realiza en `herramientas.py`, debido a que este módulo tiene acceso al historial de pedidos almacenado en `PEDIDOS`. El cálculo del descuento se centraliza en `cotizacion.py`, mientras que los parámetros de frecuencia y porcentaje se mantienen en `config.py`.

### Alternativas descartadas
Implementar el cálculo del descuento por separado en las funciones de cotización y registro, o delegar esta regla al modelo de inteligencia artificial.

### Consecuencias
Se evita duplicar la lógica de negocio, se garantiza la consistencia entre cotización y registro, y se permite modificar las condiciones del descuento sin alterar el código. Además, la regla es determinista y puede verificarse mediante pruebas automatizadas.