import json
from agente_operaciones.catalogo import CATALOGO
from agente_operaciones.config import Configuracion
from agente_operaciones.cotizacion import ErrorDeNegocio, calcular_cotizacion
from agente_operaciones.modelos import Pedido, SolicitudDeCotizacion
from pydantic import ValidationError


PEDIDOS: list[dict] = []


def _resultado(datos: dict) -> str:
    return json.dumps(datos, ensure_ascii=False)


def _error(mensaje: str) -> str:
    return json.dumps({"error": mensaje}, ensure_ascii=False)


def _mensaje_validacion(exc: ValidationError) -> str:
    error = exc.errors(include_url=False)[0]
    campo = ".".join(str(parte) for parte in error["loc"])
    return f"Campo '{campo}': {error['msg']}"


def consultar_producto(nombre: str) -> str:
    """Busca un producto por nombre y devuelve su precio y disponibilidad."""
    buscado = nombre.strip().lower()
    if not buscado:
        return _error("Falta el nombre del producto.")
    for producto in CATALOGO.values():
        if buscado in producto.nombre.lower():
            return _resultado(producto.model_dump())
    return _error(f"No existe un producto parecido a '{nombre}'. Favor de solicitar otro producto.")


def registrar_pedido(config: Configuracion, cliente: str, items: list[dict]) -> str:
    """Valida y registra un pedido, o devuelve el primer error encontrado."""
    try:
        pedido = Pedido.model_validate({"cliente": cliente, "items": items})
    except ValidationError as exc:
        return _error(_mensaje_validacion(exc))

    try:
        cotizacion = calcular_cotizacion(config, pedido.items)
    except ErrorDeNegocio as exc:
        return _error(str(exc))

    numero = len(PEDIDOS) + 1
    PEDIDOS.append(
        {
            "numero": numero,
            "cliente": pedido.cliente,
            "items": [item.model_dump() for item in pedido.items],
            "subtotal": cotizacion["subtotal"],
            "descuento": cotizacion["descuento"],
            "total": cotizacion["total"],
            "estado": "registrado",
        }
    )
    return _resultado(
        {
            "ok": True,
            "pedido": numero,
            "total": cotizacion["total"],
            "descuento": cotizacion["descuento"],
        }
    )


def cotizar_pedido(config: Configuracion, items: list[dict]) -> str:
    """Valida y cotiza un pedido sin registrarlo."""
    try:
        solicitud = SolicitudDeCotizacion.model_validate({"items": items})
    except ValidationError as exc:
        return _error(_mensaje_validacion(exc))

    try:
        cotizacion = calcular_cotizacion(config, solicitud.items)
    except ErrorDeNegocio as exc:
        return _error(str(exc))

    return _resultado({"ok": True, **cotizacion})