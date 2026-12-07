import json
import logging

from agente_operaciones.catalogo import CATALOGO
from agente_operaciones.config import Configuracion
from agente_operaciones.cotizacion import ErrorDeNegocio, calcular_cotizacion
from agente_operaciones.inventario import descontar, devolver, faltante
from agente_operaciones.modelos import (
    ConsultaDePedido,
    ItemPedido,
    Pedido,
    Prospecto,
    SolicitudDeCotizacion,
)
from agente_operaciones.prospectos import calificar_prospecto
from pydantic import ValidationError


PEDIDOS: list[dict] = []
PROSPECTOS: dict[str, dict] = {}
logger = logging.getLogger("agente")


def _resultado(datos: dict) -> str:
    return json.dumps(datos, ensure_ascii=False)


def _error(mensaje: str) -> str:
    return json.dumps({"error": mensaje}, ensure_ascii=False)


def _mensaje_validacion(exc: ValidationError) -> str:
    error = exc.errors(include_url=False)[0]
    campo = ".".join(str(parte) for parte in error["loc"])
    return f"Campo '{campo}': {error['msg']}"


def _buscar_pedido(consulta: ConsultaDePedido) -> dict | None:
    cliente_buscado = consulta.cliente.casefold()
    for pedido in PEDIDOS:
        cliente_guardado = pedido["cliente"]
        if (
            pedido["numero"] == consulta.numero
            and cliente_guardado.strip().casefold() == cliente_buscado
        ):
            return pedido
    return None


def _es_cliente_frecuente(config: Configuracion, cliente: str) -> bool:
    cliente_buscado = cliente.strip().casefold()
    pedidos_previos = sum(
        pedido["estado"] != "cancelado"
        and pedido["cliente"].strip().casefold() == cliente_buscado
        for pedido in PEDIDOS
    )
    return pedidos_previos >= config.pedidos_para_cliente_frecuente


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

    cliente_frecuente = _es_cliente_frecuente(config, pedido.cliente)
    try:
        cotizacion = calcular_cotizacion(
            config,
            pedido.items,
            cliente_frecuente=cliente_frecuente,
        )
    except ErrorDeNegocio as exc:
        return _error(str(exc))

    mensaje_faltante = faltante(pedido.items)
    if mensaje_faltante is not None:
        return _error(mensaje_faltante)

    descontar(pedido.items)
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


def estado_pedido(numero: int, cliente: str) -> str:
    """Consulta el estado de un pedido que pertenece al cliente indicado."""
    try:
        consulta = ConsultaDePedido.model_validate(
            {"numero": numero, "cliente": cliente}
        )
    except ValidationError as exc:
        return _error(_mensaje_validacion(exc))

    pedido = _buscar_pedido(consulta)
    if pedido is None:
        return _error(
            "No encuentro un pedido con ese número a nombre de ese cliente."
        )

    logger.info(
        "pedido_consultado",
        extra={"numero_pedido": consulta.numero, "estado": pedido["estado"]},
    )
    return _resultado(
        {
            "ok": True,
            "pedido": pedido["numero"],
            "estado": pedido["estado"],
            "total": pedido["total"],
        }
    )


def cancelar_pedido(numero: int, cliente: str) -> str:
    """Cancela un pedido registrado y devuelve sus unidades al inventario."""
    try:
        consulta = ConsultaDePedido.model_validate(
            {"numero": numero, "cliente": cliente}
        )
    except ValidationError as exc:
        return _error(_mensaje_validacion(exc))

    pedido = _buscar_pedido(consulta)
    if pedido is None:
        return _error(
            "No encuentro un pedido con ese número a nombre de ese cliente."
        )

    if pedido["estado"] == "cancelado":
        logger.info(
            "pedido_ya_cancelado",
            extra={"numero_pedido": consulta.numero},
        )
        return _resultado(
            {
                "ok": True,
                "pedido": pedido["numero"],
                "estado": pedido["estado"],
                "ya_estaba_cancelado": True,
            }
        )

    if pedido["estado"] != "registrado":
        return _error(
            f"El pedido ya no se puede cancelar porque está '{pedido['estado']}'."
        )

    items = [ItemPedido.model_validate(item) for item in pedido["items"]]
    devolver(items)
    pedido["estado"] = "cancelado"
    logger.info(
        "pedido_cancelado",
        extra={"numero_pedido": consulta.numero},
    )
    return _resultado(
        {
            "ok": True,
            "pedido": pedido["numero"],
            "estado": pedido["estado"],
        }
    )


def cotizar_pedido(
    config: Configuracion,
    items: list[dict],
    cliente: str | None = None,
) -> str:
    """Valida y cotiza un pedido sin registrarlo."""
    try:
        solicitud = SolicitudDeCotizacion.model_validate(
            {"items": items, "cliente": cliente}
        )
    except ValidationError as exc:
        return _error(_mensaje_validacion(exc))

    cliente_frecuente = (
        _es_cliente_frecuente(config, solicitud.cliente)
        if solicitud.cliente is not None
        else False
    )
    try:
        cotizacion = calcular_cotizacion(
            config,
            solicitud.items,
            cliente_frecuente=cliente_frecuente,
        )
    except ErrorDeNegocio as exc:
        return _error(str(exc))

    return _resultado({"ok": True, **cotizacion})


def registrar_prospecto(
    config: Configuracion,
    nombre: str,
    telefono: str,
    cantidad_estimada: int,
    urgencia: str,
    empresa: str | None = None,
) -> str:
    """Valida, clasifica y registra un prospecto sin exponer sus datos personales."""
    try:
        prospecto = Prospecto.model_validate(
            {
                "nombre": nombre,
                "telefono": telefono,
                "cantidad_estimada": cantidad_estimada,
                "urgencia": urgencia,
                "empresa": empresa,
            }
        )
    except ValidationError as exc:
        return _error(_mensaje_validacion(exc))

    clasificacion = calificar_prospecto(config, prospecto)
    actualizado = prospecto.telefono in PROSPECTOS
    PROSPECTOS[prospecto.telefono] = {
        **prospecto.model_dump(),
        "clasificacion": clasificacion,
    }

    logger.info(
        "prospecto_registrado",
        extra={"clasificacion": clasificacion, "actualizado": actualizado},
    )
    return _resultado(
        {
            "ok": True,
            "clasificacion": clasificacion,
            "actualizado": actualizado,
        }
    )