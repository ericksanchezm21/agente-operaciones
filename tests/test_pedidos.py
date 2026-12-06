import json

import pytest

from agente_operaciones import herramientas, inventario
from agente_operaciones.agente import Agente
from tests.falsos import ClienteFalso, pide, texto


MENSAJE_PEDIDO_NO_ENCONTRADO = (
    "No encuentro un pedido con ese número a nombre de ese cliente."
)


def _registrar_pedido(config, cantidad=2):
    resultado = json.loads(
        herramientas.registrar_pedido(
            config,
            "Ana",
            [{"producto_id": "cuaderno-a4", "cantidad": cantidad}],
        )
    )
    assert resultado["ok"] is True
    return resultado


def test_consultar_estado_del_pedido_propio(config):
    _registrar_pedido(config)

    resultado = json.loads(herramientas.estado_pedido(1, "Ana"))

    assert resultado == {
        "ok": True,
        "pedido": 1,
        "estado": "registrado",
        "total": 9.0,
    }


def test_pedido_ajeno_e_inexistente_devuelven_el_mismo_error(config):
    _registrar_pedido(config)

    error_cliente_ajeno = json.loads(herramientas.estado_pedido(1, "Bea"))["error"]
    error_inexistente = json.loads(herramientas.estado_pedido(99, "Ana"))["error"]

    assert error_cliente_ajeno == error_inexistente == MENSAJE_PEDIDO_NO_ENCONTRADO


def test_buscar_pedido_ignora_mayusculas_y_espacios_externos(config):
    _registrar_pedido(config)

    resultado = json.loads(herramientas.estado_pedido(1, "  aNA  "))

    assert resultado["ok"] is True
    assert resultado["pedido"] == 1


def test_cancelar_pedido_devuelve_el_stock(config):
    _registrar_pedido(config)
    assert inventario.stock_de("cuaderno-a4") == 48

    resultado = json.loads(herramientas.cancelar_pedido(1, "Ana"))

    assert resultado["ok"] is True
    assert resultado["estado"] == "cancelado"
    assert inventario.stock_de("cuaderno-a4") == 50


def test_cancelar_repetidamente_no_devuelve_stock_ni_cambia_el_estado(config):
    _registrar_pedido(config, cantidad=3)
    herramientas.cancelar_pedido(1, "Ana")
    stock_despues_de_cancelar = inventario.stock_de("cuaderno-a4")

    resultado = json.loads(herramientas.cancelar_pedido(1, "Ana"))

    assert resultado["ok"] is True
    assert resultado["ya_estaba_cancelado"] is True
    assert herramientas.PEDIDOS[0]["estado"] == "cancelado"
    assert stock_despues_de_cancelar == 50
    assert inventario.stock_de("cuaderno-a4") == stock_despues_de_cancelar


@pytest.mark.parametrize("estado", ["enviado", "entregado"])
def test_no_se_puede_cancelar_un_pedido_en_otro_estado(config, estado):
    _registrar_pedido(config)
    herramientas.PEDIDOS[0]["estado"] = estado

    resultado = json.loads(herramientas.cancelar_pedido(1, "Ana"))

    assert resultado == {
        "error": f"El pedido ya no se puede cancelar porque está '{estado}'."
    }
    assert herramientas.PEDIDOS[0]["estado"] == estado
    assert inventario.stock_de("cuaderno-a4") == 48


def test_no_se_puede_cancelar_un_pedido_de_otro_cliente(config):
    _registrar_pedido(config)

    resultado = json.loads(herramientas.cancelar_pedido(1, "Bea"))

    assert resultado == {"error": MENSAJE_PEDIDO_NO_ENCONTRADO}
    assert herramientas.PEDIDOS[0]["estado"] == "registrado"
    assert inventario.stock_de("cuaderno-a4") == 48


def test_no_se_puede_cancelar_un_pedido_inexistente(config):
    resultado = json.loads(herramientas.cancelar_pedido(99, "Ana"))

    assert resultado == {"error": MENSAJE_PEDIDO_NO_ENCONTRADO}
    assert herramientas.PEDIDOS == []
    assert inventario.stock_de("cuaderno-a4") == 50


def test_agente_registra_y_luego_cancela_un_pedido(config):
    cliente = ClienteFalso(
        pide(
            "registrar_pedido",
            {
                "cliente": "Ana",
                "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
            },
        ),
        texto("Pedido registrado."),
        pide("cancelar_pedido", {"numero": 1, "cliente": "Ana"}),
        texto("Pedido cancelado."),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)

    respuesta_registro = agente.responder("Registra el pedido confirmado de Ana.")
    stock_tras_registrar = inventario.stock_de("cuaderno-a4")
    respuesta_cancelacion = agente.responder(
        "Cancela el pedido 1 a nombre de Ana."
    )

    assert respuesta_registro == "Pedido registrado."
    assert stock_tras_registrar == 48
    assert respuesta_cancelacion == "Pedido cancelado."
    assert inventario.stock_de("cuaderno-a4") == 50
    assert herramientas.PEDIDOS[0]["estado"] == "cancelado"
    assert cliente.llamadas == 4
