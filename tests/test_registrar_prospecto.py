import json
import logging

import pytest

from agente_operaciones import herramientas
from agente_operaciones.agente import Agente, HERRAMIENTAS
from agente_operaciones.herramientas import registrar_prospecto
from tests.falsos import ClienteFalso, pide, texto


@pytest.fixture(autouse=True)
def prospectos_limpios():
    herramientas.PROSPECTOS.clear()
    yield
    herramientas.PROSPECTOS.clear()


def test_registra_prospecto_con_telefono_normalizado_sin_exponer_datos(config):
    nombre = "Marta Quintero"
    telefono = "+1 (809) 555-0123"

    resultado = json.loads(
        registrar_prospecto(
            config,
            nombre,
            telefono,
            cantidad_estimada=20,
            urgencia="hoy",
        )
    )

    assert resultado == {
        "ok": True,
        "clasificacion": "caliente",
        "actualizado": False,
    }
    assert list(herramientas.PROSPECTOS) == ["8095550123"]
    assert herramientas.PROSPECTOS["8095550123"]["nombre"] == nombre
    assert herramientas.PROSPECTOS["8095550123"]["telefono"] == "8095550123"
    assert nombre not in json.dumps(resultado)
    assert telefono not in json.dumps(resultado)


def test_actualiza_prospecto_con_el_mismo_telefono_normalizado(config):
    registrar_prospecto(
        config,
        "Cliente anterior",
        "809-555-0123",
        cantidad_estimada=2,
        urgencia="explorando",
    )

    resultado = json.loads(
        registrar_prospecto(
            config,
            "Cliente actualizado",
            "+1 (809) 555-0123",
            cantidad_estimada=20,
            urgencia="esta semana",
            empresa="Suministros Norte",
        )
    )

    assert resultado == {
        "ok": True,
        "clasificacion": "caliente",
        "actualizado": True,
    }
    assert len(herramientas.PROSPECTOS) == 1
    assert herramientas.PROSPECTOS["8095550123"]["nombre"] == "Cliente actualizado"
    assert herramientas.PROSPECTOS["8095550123"]["empresa"] == "Suministros Norte"


@pytest.mark.parametrize(
    "datos",
    [
        {
            "nombre": "",
            "telefono": "8095550123",
            "cantidad_estimada": 1,
            "urgencia": "hoy",
        },
        {
            "nombre": "Cliente",
            "telefono": "1234",
            "cantidad_estimada": 1,
            "urgencia": "hoy",
        },
        {
            "nombre": "Cliente",
            "telefono": "8095550123",
            "cantidad_estimada": 0,
            "urgencia": "hoy",
        },
        {
            "nombre": "Cliente",
            "telefono": "8095550123",
            "cantidad_estimada": 1,
            "urgencia": "mañana",
        },
        {
            "nombre": "Cliente",
            "telefono": "8095550123",
            "cantidad_estimada": 1,
            "urgencia": "hoy",
            "empresa": "x" * 81,
        },
    ],
)
def test_datos_invalidos_devuelven_error_y_no_se_guardan(config, datos):
    resultado = json.loads(registrar_prospecto(config, **datos))

    assert "error" in resultado
    assert herramientas.PROSPECTOS == {}


def test_esquema_declara_las_urgencias_permitidas():
    esquema = next(
        herramienta["function"]["parameters"]
        for herramienta in HERRAMIENTAS
        if herramienta["function"]["name"] == "registrar_prospecto"
    )

    assert esquema["properties"]["urgencia"]["enum"] == [
        "hoy",
        "esta semana",
        "este mes",
        "explorando",
    ]


def test_agente_registra_prospecto_con_cliente_falso(config, caplog):
    argumentos = {
        "nombre": "Marta Quintero",
        "telefono": "+1 (809) 555-0123",
        "cantidad_estimada": 20,
        "urgencia": "hoy",
    }
    cliente = ClienteFalso(
        pide("registrar_prospecto", argumentos),
        texto("Prospecto registrado."),
    )
    agente = Agente(config, cliente)
    caplog.set_level(logging.INFO, logger="agente")

    respuesta = agente.responder("Registra este prospecto.")

    respuesta_herramienta = next(
        json.loads(mensaje["content"])
        for mensaje in agente.historial
        if mensaje["role"] == "tool"
    )
    assert respuesta == "Prospecto registrado."
    assert respuesta_herramienta == {
        "ok": True,
        "clasificacion": "caliente",
        "actualizado": False,
    }
    assert "Marta Quintero" not in json.dumps(respuesta_herramienta)
    assert "+1 (809) 555-0123" not in json.dumps(respuesta_herramienta)
    assert herramientas.PROSPECTOS["8095550123"]["clasificacion"] == "caliente"
    evento = next(
        registro
        for registro in caplog.records
        if registro.getMessage() == "prospecto_registrado"
    )
    assert evento.clasificacion == "caliente"
    assert evento.actualizado is False
    assert not hasattr(evento, "nombre")
    assert not hasattr(evento, "telefono")
