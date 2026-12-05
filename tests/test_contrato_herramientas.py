import json

import pytest

from agente_operaciones.agente import HERRAMIENTAS, ejecutar


@pytest.mark.parametrize(
    "definicion",
    HERRAMIENTAS,
    ids=lambda definicion: definicion["function"]["name"],
)
def test_herramienta_cumple_el_contrato_de_esquema(definicion):
    assert definicion["type"] == "function"

    funcion = definicion["function"]
    assert isinstance(funcion["name"], str)
    assert funcion["name"]
    assert isinstance(funcion["description"], str)
    assert funcion["description"]

    parametros = funcion["parameters"]
    assert isinstance(parametros, dict)
    assert isinstance(parametros["properties"], dict)
    assert isinstance(parametros["required"], list)
    assert set(parametros["required"]).issubset(parametros["properties"])


@pytest.mark.parametrize(
    "definicion",
    HERRAMIENTAS,
    ids=lambda definicion: definicion["function"]["name"],
)
def test_herramienta_esta_conectada_y_devuelve_error_sin_argumentos(
    config, definicion
):
    resultado = ejecutar(config, definicion["function"]["name"], {})

    assert isinstance(resultado, str)
    assert "error" in json.loads(resultado)
