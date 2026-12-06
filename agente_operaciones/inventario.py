from agente_operaciones.catalogo import CATALOGO
from agente_operaciones.modelos import ItemPedido

INVENTARIO_INICIAL = {
    "cuaderno-a4": 50,
    "boligrafos-caja": 40,
    "resma-papel": 30,
    "organizador-escritorio": 0,
}
INVENTARIO: dict[str, int] = dict(INVENTARIO_INICIAL)


def _cantidades_por_producto(items: list[ItemPedido]) -> dict[str, int]:
    cantidades: dict[str, int] = {}
    for item in items:
        cantidades[item.producto_id] = (
            cantidades.get(item.producto_id, 0) + item.cantidad
        )
    return cantidades


def reiniciar() -> None:
    """Vuelve el inventario a sus cantidades iniciales."""
    INVENTARIO.clear()
    INVENTARIO.update(INVENTARIO_INICIAL)


def stock_de(producto_id: str) -> int:
    """Cuántas unidades quedan de un producto."""
    return INVENTARIO.get(producto_id, 0)


def faltante(items: list[ItemPedido]) -> str | None:
    """Devuelve un mensaje si algún producto no alcanza, o None si hay stock para todo."""
    for producto_id, cantidad_solicitada in _cantidades_por_producto(items).items():
        disponible = stock_de(producto_id)
        if cantidad_solicitada > disponible:
            producto = CATALOGO.get(producto_id)
            nombre = producto.nombre if producto is not None else producto_id
            return f"Solo quedan {disponible} unidades de '{nombre}'."
    return None


def descontar(items: list[ItemPedido]) -> None:
    """Resta del stock lo que pide el pedido."""
    for producto_id, cantidad in _cantidades_por_producto(items).items():
        INVENTARIO[producto_id] -= cantidad


def devolver(items: list[ItemPedido]) -> None:
    """Suma al stock lo que tenía un pedido cancelado."""
    for producto_id, cantidad in _cantidades_por_producto(items).items():
        INVENTARIO[producto_id] += cantidad