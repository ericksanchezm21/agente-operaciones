import json
import sys

import pytest

import main as aplicacion
from agente_operaciones import herramientas, inventario
from agente_operaciones.agente import Agente
from agente_operaciones.reportes import comando_de_operador, resumen_del_dia
from tests.falsos import ClienteFalso, texto


def _registrar_pedido(config, cliente, producto_id, cantidad):
    return json.loads(
        herramientas.registrar_pedido(
            config,
            cliente,
            [{"producto_id": producto_id, "cantidad": cantidad}],
        )
    )


def _registrar_prospecto(config, nombre, telefono, cantidad, urgencia):
    return herramientas.registrar_prospecto(
        config,
        nombre,
        telefono,
        cantidad,
        urgencia,
    )


def test_resumen_omite_ventas_canceladas_y_datos_personales(config):
    _registrar_pedido(config, "Cliente activo", "cuaderno-a4", 3)
    _registrar_pedido(config, "Cliente cancelado", "resma-papel", 19)
    herramientas.cancelar_pedido(2, "Cliente cancelado")
    _registrar_prospecto(config, "Nombre privado", "809-555-0101", 20, "hoy")
    _registrar_prospecto(config, "Otro privado", "809-555-0102", 1, "hoy")
    _registrar_prospecto(
        config, "Tercer privado", "809-555-0103", 1, "explorando"
    )

    resumen = resumen_del_dia(config)

    assert resumen == {
        "pedidos": {"total": 2, "activos": 1, "cancelados": 1},
        "ventas": 13.5,
        "descuentos": 0.0,
        "ticket_promedio": 13.5,
        "stock_bajo": [
            {"producto_id": "organizador-escritorio", "stock": 0}
        ],
        "prospectos": {"caliente": 1, "tibio": 1, "frio": 1},
    }
    texto_resumen = json.dumps(resumen)
    assert "Cliente activo" not in texto_resumen
    assert "Nombre privado" not in texto_resumen
    assert "8095550101" not in texto_resumen


def test_resumen_sin_pedidos_tiene_ticket_promedio_cero(config):
    resumen = resumen_del_dia(config)

    assert resumen["pedidos"] == {"total": 0, "activos": 0, "cancelados": 0}
    assert resumen["ventas"] == 0.0
    assert resumen["descuentos"] == 0.0
    assert resumen["ticket_promedio"] == 0.0


def test_stock_igual_al_umbral_se_incluye(config):
    config = config.model_copy(update={"stock_bajo": 50})

    resumen = resumen_del_dia(config)

    assert resumen["stock_bajo"] == [
        {"producto_id": "cuaderno-a4", "stock": 50},
        {"producto_id": "boligrafos-caja", "stock": 40},
        {"producto_id": "resma-papel", "stock": 30},
        {"producto_id": "organizador-escritorio", "stock": 0},
    ]


def test_comando_resumen_ignora_mayusculas_y_espacios_externos(config):
    respuesta = comando_de_operador(config, "  /ReSuMeN  ")

    assert respuesta is not None
    assert json.loads(respuesta) == resumen_del_dia(config)
    assert '\n  "pedidos"' in respuesta


@pytest.mark.parametrize("texto", ["resumen", "/resumen extra", "/inventario"])
def test_texto_distinto_del_comando_devuelve_none(config, texto):
    assert comando_de_operador(config, texto) is None


def test_main_no_envia_el_comando_resumen_al_agente(config, monkeypatch, capsys):
    cliente = ClienteFalso(texto("Respuesta del modelo"))
    agente = Agente(config, cliente, esperar=lambda s: None)
    entradas = iter(["/RESUMEN", "salir"])
    monkeypatch.setattr(sys, "argv", ["main"])
    monkeypatch.setattr(aplicacion, "configurar_logging", lambda: None)
    monkeypatch.setattr(aplicacion, "cargar_configuracion", lambda: config)
    monkeypatch.setattr(aplicacion, "Agente", lambda configuracion: agente)
    monkeypatch.setattr("builtins.input", lambda prompt: next(entradas))

    aplicacion.main()

    salida = capsys.readouterr().out
    assert cliente.llamadas == 0
    assert '"pedidos"' in salida
    assert "Respuesta del modelo" not in salida
