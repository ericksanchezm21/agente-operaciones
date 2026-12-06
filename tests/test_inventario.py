import json

import pytest

from agente_operaciones import herramientas, inventario
from agente_operaciones.agente import Agente
from agente_operaciones.modelos import ItemPedido
from tests.falsos import ClienteFalso, fallo_de_red, pide, texto


@pytest.fixture(autouse=True)
def inventario_limpio():
    inventario.INVENTARIO.clear()
    inventario.INVENTARIO.update(inventario.INVENTARIO_INICIAL)
    yield
    inventario.INVENTARIO.clear()
    inventario.INVENTARIO.update(inventario.INVENTARIO_INICIAL)


def _items(*lineas):
    return [
        ItemPedido.model_validate({"producto_id": producto_id, "cantidad": cantidad})
        for producto_id, cantidad in lineas
    ]


def test_el_stock_inicial():
    assert inventario.INVENTARIO == {
        "cuaderno-a4": 50,
        "boligrafos-caja": 40,
        "resma-papel": 30,
        "organizador-escritorio": 0,
    }


def test_hay_disponibilidad_hasta_el_stock_exacto_y_no_para_una_unidad_mas():
    assert inventario.faltante(_items(("cuaderno-a4", 50))) is None
    assert inventario.faltante(_items(("cuaderno-a4", 51))) is not None


def test_faltante_acumula_lineas_del_mismo_producto():
    assert inventario.faltante(
        _items(("cuaderno-a4", 25), ("cuaderno-a4", 25))
    ) is None
    assert inventario.faltante(
        _items(("cuaderno-a4", 25), ("cuaderno-a4", 26))
    ) is not None


def test_descontar_y_devolver_actualizan_el_stock():
    items = _items(("cuaderno-a4", 3), ("resma-papel", 2))

    inventario.descontar(items)
    assert inventario.stock_de("cuaderno-a4") == 47
    assert inventario.stock_de("resma-papel") == 28

    inventario.devolver(items)
    assert inventario.stock_de("cuaderno-a4") == 50
    assert inventario.stock_de("resma-papel") == 30


def test_reiniciar_restaura_el_inventario_inicial():
    inventario.descontar(_items(("cuaderno-a4", 3), ("resma-papel", 2)))

    inventario.reiniciar()

    assert inventario.stock_de("cuaderno-a4") == 50
    assert inventario.stock_de("resma-papel") == 30
    assert inventario.stock_de("boligrafos-caja") == 40
    assert inventario.stock_de("organizador-escritorio") == 0


def test_registrar_pedido_descuenta_el_stock(config):
    resultado = json.loads(
        herramientas.registrar_pedido(
            config,
            "Ana",
            [{"producto_id": "cuaderno-a4", "cantidad": 2}],
        )
    )

    assert resultado["ok"] is True
    assert inventario.stock_de("cuaderno-a4") == 48


def test_stock_insuficiente_rechaza_pedido_sin_cambiar_inventario_ni_pedidos(
    config,
):
    config = config.model_copy(
        update={"cantidad_maxima_por_item": 100, "monto_maximo_pedido": 1000}
    )

    resultado = json.loads(
        herramientas.registrar_pedido(
            config,
            "Ana",
            [{"producto_id": "resma-papel", "cantidad": 31}],
        )
    )

    assert "error" in resultado
    assert inventario.stock_de("resma-papel") == 30
    assert herramientas.PEDIDOS == []


def test_una_linea_sin_stock_no_modifica_ninguna_linea_del_pedido(config):
    config = config.model_copy(
        update={"cantidad_maxima_por_item": 100, "monto_maximo_pedido": 1000}
    )

    resultado = json.loads(
        herramientas.registrar_pedido(
            config,
            "Ana",
            [
                {"producto_id": "cuaderno-a4", "cantidad": 2},
                {"producto_id": "resma-papel", "cantidad": 31},
            ],
        )
    )

    assert "error" in resultado
    assert inventario.stock_de("cuaderno-a4") == 50
    assert inventario.stock_de("resma-papel") == 30
    assert herramientas.PEDIDOS == []


def test_regla_de_negocio_incumplida_conserva_el_inventario(config):
    config = config.model_copy(update={"pedido_minimo": 1000})

    resultado = json.loads(
        herramientas.registrar_pedido(
            config,
            "Ana",
            [{"producto_id": "cuaderno-a4", "cantidad": 2}],
        )
    )

    assert "error" in resultado
    assert inventario.stock_de("cuaderno-a4") == 50
    assert herramientas.PEDIDOS == []


def test_fallo_del_modelo_despues_de_registrar_descuenta_stock_una_vez(config):
    cliente = ClienteFalso(
        pide(
            "registrar_pedido",
            {
                "cliente": "Ana",
                "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
            },
        ),
        fallo_de_red(),
        fallo_de_red(),
        fallo_de_red(),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)

    agente.responder("Registra el pedido confirmado de Ana.")

    assert inventario.stock_de("cuaderno-a4") == 48
    assert len(herramientas.PEDIDOS) == 1


def test_reintento_del_modelo_no_duplica_el_descuento_del_pedido(config):
    cliente = ClienteFalso(
        pide(
            "registrar_pedido",
            {
                "cliente": "Ana",
                "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
            },
        ),
        fallo_de_red(),
        texto("Pedido registrado."),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)

    agente.responder("Registra el pedido confirmado de Ana.")

    assert inventario.stock_de("cuaderno-a4") == 48
    assert len(herramientas.PEDIDOS) == 1
