from agente_operaciones.catalogo import CATALOGO
from agente_operaciones.config import Configuracion
from agente_operaciones.modelos import ItemPedido


class ErrorDeNegocio(Exception):
    """Una regla del negocio no se cumple. El mensaje es para el cliente."""


def _porcentaje_descuento(config: Configuracion, subtotal: float) -> float:
    if subtotal >= config.descuento_nivel_2_desde:
        return config.descuento_nivel_2
    if subtotal >= config.descuento_nivel_1_desde:
        return config.descuento_nivel_1
    return 0.0


def calcular_cotizacion(
    config: Configuracion,
    items: list[ItemPedido],
    *,
    cliente_frecuente: bool = False,
) -> dict:
    """Aplica las reglas del negocio y calcula el precio. No registra nada."""
    productos_distintos = {item.producto_id for item in items}
    if len(productos_distintos) > config.max_lineas_pedido:
        raise ErrorDeNegocio(
            "El pedido excede el límite configurado para productos distintos "
            f"({config.max_lineas_pedido})."
        )

    lineas = []
    subtotal = 0.0
    for indice, item in enumerate(items):
        producto = CATALOGO.get(item.producto_id)
        if producto is None:
            raise ErrorDeNegocio(
                f"El producto '{item.producto_id}' no existe."
            )
        if not producto.disponible:
            raise ErrorDeNegocio(
                f"El producto '{item.producto_id}' no está disponible."
            )
        if item.cantidad > config.cantidad_maxima_por_item:
            raise ErrorDeNegocio(
                f"El campo 'items.{indice}.cantidad' supera "
                f"el máximo de {config.cantidad_maxima_por_item}."
            )

        importe = producto.precio * item.cantidad
        subtotal += importe
        lineas.append(
            {
                "producto_id": item.producto_id,
                "nombre": producto.nombre,
                "cantidad": item.cantidad,
                "precio": producto.precio,
                "importe": importe,
            }
        )

    if subtotal < config.pedido_minimo:
        raise ErrorDeNegocio(
            f"El total del pedido ({subtotal}) es inferior al mínimo de "
            f"{config.pedido_minimo}."
        )
    if subtotal > config.monto_maximo_pedido:
        raise ErrorDeNegocio(
            f"El total del pedido ({subtotal}) supera el máximo de "
            f"{config.monto_maximo_pedido}."
        )

    descuento_pct = _porcentaje_descuento(config, subtotal)
    if cliente_frecuente:
        descuento_pct += config.descuento_cliente_frecuente
    descuento = round(subtotal * descuento_pct, 2)
    total = round(subtotal - descuento, 2)
    return {
        "lineas": lineas,
        "subtotal": subtotal,
        "descuento_pct": descuento_pct,
        "descuento": descuento,
        "total": total,
    }