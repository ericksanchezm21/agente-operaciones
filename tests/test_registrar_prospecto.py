import json

import pytest

from agente_operaciones import herramientas
from agente_operaciones.agente import Agente
from agente_operaciones.herramientas import registrar_prospecto
from tests.falsos import ClienteFalso, pide, texto

DATOS = {
    "nombre": "Marta",
    "telefono": "809-555-0147",
    "cantidad_estimada": 30,
    "urgencia": "hoy",
}


def registrar(config, **cambios):
    return json.loads(registrar_prospecto(config, **{**DATOS, **cambios}))


def test_un_prospecto_valido_se_registra_y_se_califica(config):
    resultado = registrar(config)
    assert resultado == {"ok": True, "clasificacion": "caliente", "actualizado": False}
    assert list(herramientas.PROSPECTOS) == ["8095550147"]


def test_el_mismo_telefono_actualiza_en_vez_de_duplicar(config):
    registrar(config)
    resultado = registrar(
        config, telefono="(809) 555 0147", cantidad_estimada=5, urgencia="este mes"
    )
    assert resultado["actualizado"] is True
    assert resultado["clasificacion"] == "tibio"
    assert len(herramientas.PROSPECTOS) == 1
    assert herramientas.PROSPECTOS["8095550147"]["cantidad_estimada"] == 5


@pytest.mark.parametrize(
    "cambios",
    [{"telefono": "123"}, {"urgencia": "mañana"}, {"cantidad_estimada": 0}],
)
def test_un_prospecto_invalido_devuelve_error_y_no_guarda(config, cambios):
    assert "error" in registrar(config, **cambios)
    assert herramientas.PROSPECTOS == {}


def test_la_respuesta_no_repite_datos_personales(config):
    texto_json = registrar_prospecto(config, **DATOS)
    assert "Marta" not in texto_json
    assert "5550147" not in texto_json


def test_el_agente_registra_un_prospecto(config):
    cliente = ClienteFalso(
        pide("registrar_prospecto", DATOS), texto("Anotado, te contactamos")
    )
    agente = Agente(config, cliente, esperar=lambda s: None)
    assert agente.responder("quiero 30 cuadernos hoy") == "Anotado, te contactamos"
    assert len(herramientas.PROSPECTOS) == 1