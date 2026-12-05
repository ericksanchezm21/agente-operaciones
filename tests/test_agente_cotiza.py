import json

from agente_operaciones import herramientas
from agente_operaciones.agente import Agente, SYSTEM_PROMPT
from tests.falsos import ClienteFalso, fallo_de_red, pide, texto


def _resultados_herramienta(agente):
    return [
        json.loads(mensaje["content"])
        for mensaje in agente.historial
        if mensaje["role"] == "tool"
    ]


def test_agente_cotiza_pedido_sin_registrarlo(config):
    items = [
        {"producto_id": "boligrafos-caja", "cantidad": 10},
        {"producto_id": "resma-papel", "cantidad": 5},
    ]
    cliente = ClienteFalso(
        pide("cotizar_pedido", {"items": items}),
        texto("El total cotizado es 95.0."),
    )
    agente = Agente(config, cliente)

    resultado = agente.responder("¿Cuánto cuesta este pedido?")

    cotizacion = _resultados_herramienta(agente)[0]
    assert resultado == "El total cotizado es 95.0."
    assert cotizacion["ok"] is True
    assert cotizacion["total"] == 95.0
    assert herramientas.PEDIDOS == []


def test_error_de_cotizacion_se_devuelve_al_modelo(config):
    cliente = ClienteFalso(
        pide(
            "cotizar_pedido",
            {"items": [{"producto_id": "lapiz-hb", "cantidad": 1}]},
        ),
        texto("No pude cotizar el producto solicitado."),
    )
    agente = Agente(config, cliente)

    agente.responder("¿Cuánto cuesta un lápiz HB?")

    resultados = _resultados_herramienta(agente)
    assert len(resultados) == 1
    assert resultados[0] == {
        "error": "El producto 'lapiz-hb' no existe."
    }
    assert herramientas.PEDIDOS == []


def test_fallo_del_modelo_despues_de_cotizar_restaura_historial(config):
    items = [
        {"producto_id": "boligrafos-caja", "cantidad": 10},
        {"producto_id": "resma-papel", "cantidad": 5},
    ]
    cliente = ClienteFalso(
        pide("cotizar_pedido", {"items": items}),
        fallo_de_red(),
        fallo_de_red(),
        fallo_de_red(),
    )
    agente = Agente(config, cliente, esperar=lambda segundos: None)

    agente.responder("¿Cuánto cuesta este pedido?")

    assert cliente.llamadas == 4
    assert agente.historial == [{"role": "system", "content": SYSTEM_PROMPT}]
    assert herramientas.PEDIDOS == []


def test_agente_registra_los_mismos_productos_cotizados(config):
    items = [
        {"producto_id": "boligrafos-caja", "cantidad": 10},
        {"producto_id": "resma-papel", "cantidad": 5},
    ]
    cliente = ClienteFalso(
        pide("cotizar_pedido", {"items": items}),
        texto("El total es 95.0. ¿Confirmas el pedido?"),
        pide(
            "registrar_pedido",
            {"cliente": "Cliente", "items": items},
        ),
        texto("Pedido registrado."),
    )
    agente = Agente(config, cliente)

    agente.responder("¿Cuánto cuesta este pedido?")
    agente.responder("Sí, confirmo.")

    resultados = _resultados_herramienta(agente)
    assert resultados[0]["total"] == 95.0
    assert resultados[1]["ok"] is True
    assert resultados[1]["total"] == resultados[0]["total"]
    assert herramientas.PEDIDOS[0]["items"] == items
