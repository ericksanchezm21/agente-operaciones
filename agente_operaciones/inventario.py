from agente_operaciones.modelos import ItemPedido

INVENTARIO_INICIAL = {
    "cuaderno-a4": 50,
    "boligrafos-caja": 40,
    "resma-papel": 30,
    "organizador-escritorio": 0,
}
INVENTARIO: dict[str, int] = dict(INVENTARIO_INICIAL)

def reiniciar() -> None:
    """Vuelve el inventario a sus cantidades iniciales."""
    raise NotImplementedError

def stock_de(producto_id: str) -> int:
    """Cuántas unidades quedan de un producto."""
    raise NotImplementedError

def faltante(items: list[ItemPedido]) -> str | None:
    """Devuelve un mensaje si algún producto no alcanza, o None si hay stock para todo."""
    raise NotImplementedError

def descontar(items: list[ItemPedido]) -> None:
    """Resta del stock lo que pide el pedido."""
    raise NotImplementedError

def devolver(items: list[ItemPedido]) -> None:
    """Suma al stock lo que tenía un pedido cancelado."""
    raise NotImplementedError