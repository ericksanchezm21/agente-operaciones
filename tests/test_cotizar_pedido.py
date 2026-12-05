import json

import pytest

from agente_operaciones import herramientas
from agente_operaciones.herramientas import cotizar_pedido, registrar_pedido


def test_cotizar_devuelve_detalle_sin_registrar(config):
    items = [
        {"producto_id": "cuaderno-a4", "cantidad": 2},
        {"producto_id": "resma-papel", "cantidad": 1},
    ]

    resultado = json.loads(cotizar_pedido(config, items))

    assert resultado == {
        "ok": True,
        "lineas": [
            {
                "producto_id": "cuaderno-a4",
                "nombre": "Cuaderno A4",
                "cantidad": 2,
                "precio": 4.5,
                "importe": 9.0,
            },
            {
                "producto_id": "resma-papel",
                "nombre": "Resma de papel",
                "cantidad": 1,
                "precio": 8.0,
                "importe": 8.0,
            },
        ],
        "subtotal": 17.0,
        "descuento_pct": 0.0,
        "descuento": 0.0,
        "total": 17.0,
    }
    assert herramientas.PEDIDOS == []


@pytest.mark.parametrize(
    "items",
    [
        pytest.param([], id="lista-vacia"),
        pytest.param(
            [{"producto_id": "cuaderno-a4", "cantidad": 0}],
            id="cantidad-cero",
        ),
        pytest.param(
            [{"producto_id": "lapiz-hb", "cantidad": 1}],
            id="producto-inexistente",
        ),
        pytest.param(
            [{"producto_id": "cuaderno-a4", "cantidad": 21}],
            id="cantidad-sobre-el-limite",
        ),
        pytest.param(
            [{"producto_id": "cuaderno-a4", "cantidad": 1}],
            id="subtotal-bajo-el-minimo",
        ),
    ],
)
def test_cotizar_rechaza_entradas_invalidas_sin_registrar(config, items):
    resultado = json.loads(cotizar_pedido(config, items))

    assert "error" in resultado
    assert herramientas.PEDIDOS == []


@pytest.mark.parametrize(
    ("items", "descuento_esperado", "total_esperado"),
    [
        (
            [
                {"producto_id": "boligrafos-caja", "cantidad": 10},
                {"producto_id": "resma-papel", "cantidad": 5},
            ],
            5.0,
            95.0,
        ),
        (
            [
                {"producto_id": "boligrafos-caja", "cantidad": 10},
                {"producto_id": "cuaderno-a4", "cantidad": 20},
            ],
            15.0,
            135.0,
        ),
        (
            [
                {"producto_id": "boligrafos-caja", "cantidad": 8},
                {"producto_id": "resma-papel", "cantidad": 19},
            ],
            20.0,
            180.0,
        ),
    ],
)
def test_cotizacion_coincide_con_pedido_registrado(
    config, items, descuento_esperado, total_esperado
):
    cotizacion = json.loads(cotizar_pedido(config, items))

    assert cotizacion["ok"] is True
    assert herramientas.PEDIDOS == []

    respuesta_registro = json.loads(registrar_pedido(config, "Cliente", items))
    pedido_guardado = herramientas.PEDIDOS[-1]

    assert cotizacion["descuento"] == pytest.approx(descuento_esperado)
    assert cotizacion["total"] == pytest.approx(total_esperado)
    assert cotizacion["descuento"] == pytest.approx(respuesta_registro["descuento"])
    assert cotizacion["total"] == pytest.approx(respuesta_registro["total"])
    assert cotizacion["descuento"] == pytest.approx(pedido_guardado["descuento"])
    assert cotizacion["total"] == pytest.approx(pedido_guardado["total"])


def test_pedido_guardado_incluye_importes_y_estado(config):
    items = [
        {"producto_id": "boligrafos-caja", "cantidad": 10},
        {"producto_id": "resma-papel", "cantidad": 5},
    ]

    registrar_pedido(config, "Cliente", items)

    pedido = herramientas.PEDIDOS[0]
    assert set(pedido) == {
        "numero",
        "cliente",
        "items",
        "subtotal",
        "descuento",
        "total",
        "estado",
    }
    assert pedido["numero"] == 1
    assert pedido["subtotal"] == pytest.approx(100.0)
    assert pedido["descuento"] == pytest.approx(5.0)
    assert pedido["total"] == pytest.approx(95.0)
    assert pedido["estado"] == "registrado"
