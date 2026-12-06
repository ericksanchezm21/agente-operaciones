import json
from agente_operaciones import config, herramientas
from agente_operaciones.herramientas import registrar_pedido

def registrar(config, producto, cantidad):
    items = [{"producto_id": producto, "cantidad": cantidad}]
    return json.loads(registrar_pedido(config, "Ana", items))

def test_el_total_conserva_los_decimales(config):
    assert registrar(config, "cuaderno-a4", 3)["total"] == 13.5

def test_el_numero_de_pedido_empieza_en_uno_y_sube(config):
    assert registrar(config, "resma-papel", 1)["pedido"] == 1
    assert registrar(config, "resma-papel", 1)["pedido"] == 2

def test_un_producto_inexistente_se_rechaza_aunque_haya_otros_validos(config):
    items = [
    {"producto_id": "resma-papel", "cantidad": 1},
    {"producto_id": "unicornio", "cantidad": 1},
    ]
    assert "error" in json.loads(registrar_pedido(config, "Ana", items))

def test_dos_renglones_del_mismo_producto_cuentan_como_uno(config):
    config = config.model_copy(update={"max_lineas_pedido": 1})
    items = [
    {"producto_id": "cuaderno-a4", "cantidad": 1},
    {"producto_id": "cuaderno-a4", "cantidad": 1},
    ]
    assert json.loads(registrar_pedido(config, "Ana", items))["ok"] is True

def test_el_pedido_guardado_conserva_cliente_productos_y_total(config):
    registrar(config, "boligrafos-caja", 2)
    guardado = herramientas.PEDIDOS[0]
    assert guardado["cliente"] == "Ana"
    assert guardado["items"] == [{"producto_id": "boligrafos-caja", "cantidad": 2}]
    assert guardado["total"] == 12.0