# AI Sales & Operations Assistant

## Propósito

Asistente de ventas y operaciones para Suministros Norte, una tienda de papelería y
artículos de oficina. Atiende consultas de productos, cotiza y registra pedidos,
gestiona prospectos y permite consultar o cancelar pedidos. El agente usa Groq para
entender las solicitudes; las reglas de negocio y los cambios de inventario se
procesan en la aplicación.

## Herramientas

| Herramienta | Función |
| --- | --- |
| `consultar_producto` | Busca un producto del catálogo y devuelve su precio y disponibilidad. |
| `cotizar_pedido` | Calcula subtotal, descuentos y total sin registrar el pedido ni cambiar el inventario. Si se proporciona el cliente, puede aplicar el descuento por frecuencia. |
| `registrar_pedido` | Registra un pedido confirmado, aplica las reglas de negocio y descuenta el inventario solo si hay stock suficiente. |
| `registrar_prospecto` | Registra un prospecto y lo clasifica como caliente, tibio o frío. |
| `estado_pedido` | Consulta el estado y total de un pedido usando su número y el nombre del cliente. |
| `cancelar_pedido` | Cancela un pedido registrado y devuelve sus unidades al inventario. Una cancelación repetida no devuelve el stock otra vez. |

El agente debe cotizar antes de registrar un pedido y solicitar la confirmación
explícita del cliente. Las consultas y cancelaciones requieren el número de pedido y
el nombre del cliente.

## Descuentos e inventario

Los descuentos se configuran en `Configuracion`. De forma predeterminada, el
descuento por volumen es del 5 % desde 100.00 y del 10 % desde 150.00. Un cliente
con al menos dos pedidos previos no cancelados recibe además un 3 % de descuento
por frecuencia. Los porcentajes se acumulan; los pedidos cancelados no cuentan para
la frecuencia.

El inventario inicial contiene 50 cuadernos A4, 40 cajas de bolígrafos, 30 resmas de
papel y 0 organizadores de escritorio. Los pedidos y prospectos, el inventario y el
historial de conversación se mantienen en memoria; no se usa una base de datos. El
estado se pierde al cerrar el proceso y el inventario vuelve a sus cantidades
iniciales al iniciar de nuevo.

## Comando de operador

En la consola interactiva, `/resumen` muestra un resumen JSON de los pedidos,
ventas, descuentos, ticket promedio, productos con stock bajo y prospectos por
clasificación. Acepta mayúsculas y espacios en los extremos. Se procesa localmente
antes de invocar el agente y no se envía al modelo. El resumen no incluye nombres
ni teléfonos.

## Configuración

Se requiere Python 3.14 o superior y [`uv`](https://docs.astral.sh/uv/). Configura
`GROQ_API_KEY` en el entorno o en el archivo `.env` local, que no debe incluirse en
el control de versiones.

En PowerShell, configura la clave para la sesión actual:

```powershell
$env:GROQ_API_KEY = "TU_CLAVE_DE_GROQ"
```

Instala las dependencias del proyecto desde la raíz:

```powershell
uv sync
```

## Ejecución

Inicia el asistente en la consola:

```powershell
uv run python main.py
```

Escribe `salir` para terminar la conversación.

## Pruebas

Ejecuta la suite automatizada:

```powershell
uv run pytest
```
