import json

import pytest

from agente_operaciones import herramientas, inventario


ITEMS_20 = [
    {"producto_id": "boligrafos-caja", "cantidad": 2},
    {"producto_id": "resma-papel", "cantidad": 1},
]
ITEMS_100 = [
    {"producto_id": "boligrafos-caja", "cantidad": 10},
    {"producto_id": "resma-papel", "cantidad": 5},
]


def _registrar_pedido(config, cliente, items):
    assert all(
        inventario.stock_de(item["producto_id"]) >= item["cantidad"]
        for item in items
    )
    resultado = json.loads(herramientas.registrar_pedido(config, cliente, items))
    assert resultado["ok"] is True
    assert resultado["pedido"] == len(herramientas.PEDIDOS)
    return resultado


def _preparar_dos_pedidos_de_20(config, cliente="Ana"):
    resultados = [
        _registrar_pedido(config, cliente, ITEMS_20),
        _registrar_pedido(config, cliente, ITEMS_20),
    ]
    for resultado in resultados:
        assert resultado["descuento"] == pytest.approx(0.00)
        assert resultado["total"] == pytest.approx(20.00)


def test_los_dos_primeros_pedidos_no_reciben_descuento_frecuente(config):
    primer_pedido = _registrar_pedido(config, "Ana", ITEMS_20)
    segundo_pedido = _registrar_pedido(config, "Ana", ITEMS_20)

    assert primer_pedido["descuento"] == pytest.approx(0.00)
    assert primer_pedido["total"] == pytest.approx(20.00)
    assert segundo_pedido["descuento"] == pytest.approx(0.00)
    assert segundo_pedido["total"] == pytest.approx(20.00)


def test_el_tercer_pedido_de_20_recibe_el_descuento_frecuente(config):
    _preparar_dos_pedidos_de_20(config)

    tercer_pedido = _registrar_pedido(config, "Ana", ITEMS_20)

    assert tercer_pedido["descuento"] == pytest.approx(0.60)
    assert tercer_pedido["total"] == pytest.approx(19.40)


def test_el_descuento_frecuente_se_acumula_al_descuento_por_volumen(config):
    _preparar_dos_pedidos_de_20(config)

    pedido = _registrar_pedido(config, "Ana", ITEMS_100)

    assert pedido["descuento"] == pytest.approx(8.00)
    assert pedido["total"] == pytest.approx(92.00)


def test_los_pedidos_cancelados_no_cuentan_para_la_frecuencia(config):
    _preparar_dos_pedidos_de_20(config)
    cancelacion = json.loads(herramientas.cancelar_pedido(1, "Ana"))
    assert cancelacion["estado"] == "cancelado"

    pedido = _registrar_pedido(config, "Ana", ITEMS_20)

    assert pedido["descuento"] == pytest.approx(0.00)
    assert pedido["total"] == pytest.approx(20.00)


def test_la_frecuencia_ignora_mayusculas_y_espacios_externos(config):
    _preparar_dos_pedidos_de_20(config)

    pedido = _registrar_pedido(config, "  aNA  ", ITEMS_20)

    assert pedido["descuento"] == pytest.approx(0.60)
    assert pedido["total"] == pytest.approx(19.40)


def test_cotizar_con_cliente_coincide_con_el_registro_y_sin_cliente_no(
    config,
):
    _preparar_dos_pedidos_de_20(config)

    cotizacion_identificada = json.loads(
        herramientas.cotizar_pedido(config, ITEMS_100, cliente="Ana")
    )
    cotizacion_sin_cliente = json.loads(
        herramientas.cotizar_pedido(config, ITEMS_100, cliente=None)
    )
    pedido = _registrar_pedido(config, "Ana", ITEMS_100)

    assert cotizacion_identificada["total"] == pytest.approx(92.00)
    assert cotizacion_sin_cliente["total"] == pytest.approx(95.00)
    assert cotizacion_identificada["total"] == pytest.approx(pedido["total"])


def test_cambiar_umbral_y_porcentaje_modifica_el_descuento(config):
    config_umbral = config.model_copy(
        update={"pedidos_para_cliente_frecuente": 3}
    )
    _preparar_dos_pedidos_de_20(config_umbral)
    pedido_sin_frecuencia = _registrar_pedido(
        config_umbral, "Ana", ITEMS_20
    )

    config_descuento = config.model_copy(
        update={"descuento_cliente_frecuente": 0.05}
    )
    _preparar_dos_pedidos_de_20(config_descuento, cliente="Bea")
    pedido_con_descuento_modificado = _registrar_pedido(
        config_descuento, "Bea", ITEMS_20
    )

    assert pedido_sin_frecuencia["descuento"] == pytest.approx(0.00)
    assert pedido_sin_frecuencia["total"] == pytest.approx(20.00)
    assert pedido_con_descuento_modificado["descuento"] == pytest.approx(1.00)
    assert pedido_con_descuento_modificado["total"] == pytest.approx(19.00)
