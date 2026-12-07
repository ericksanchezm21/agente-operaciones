import json

from agente_operaciones import herramientas, inventario
from agente_operaciones.config import Configuracion


def resumen_del_dia(config: Configuracion) -> dict:
    pedidos_cancelados = [
        pedido for pedido in herramientas.PEDIDOS if pedido["estado"] == "cancelado"
    ]
    pedidos_activos = [
        pedido for pedido in herramientas.PEDIDOS if pedido["estado"] != "cancelado"
    ]
    ventas = sum((float(pedido["total"]) for pedido in pedidos_activos), 0.0)
    descuentos = sum(
        (float(pedido["descuento"]) for pedido in pedidos_activos), 0.0
    )
    prospectos = {"caliente": 0, "tibio": 0, "frio": 0}
    for prospecto in herramientas.PROSPECTOS.values():
        clasificacion = prospecto["clasificacion"]
        if clasificacion in prospectos:
            prospectos[clasificacion] += 1

    return {
        "pedidos": {
            "total": len(herramientas.PEDIDOS),
            "activos": len(pedidos_activos),
            "cancelados": len(pedidos_cancelados),
        },
        "ventas": ventas,
        "descuentos": descuentos,
        "ticket_promedio": round(ventas / len(pedidos_activos), 2) if pedidos_activos else 0.0,
        "stock_bajo": [
            {"producto_id": producto_id, "stock": stock}
            for producto_id, stock in inventario.INVENTARIO.items()
            if stock <= config.stock_bajo
        ],
        "prospectos": prospectos,
    }


def comando_de_operador(config: Configuracion, texto: str) -> str | None:
    if texto.strip().casefold() != "/resumen":
        return None
    return json.dumps(resumen_del_dia(config), ensure_ascii=False, indent=2)
