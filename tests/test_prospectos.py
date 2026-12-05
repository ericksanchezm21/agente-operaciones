import pytest
from pydantic import ValidationError

from agente_operaciones.config import Configuracion
from agente_operaciones.modelos import Prospecto
from agente_operaciones.prospectos import calificar_prospecto


@pytest.mark.parametrize(
    ("telefono", "esperado"),
    [
        ("+1 (809) 555-0123", "8095550123"),
        ("809.555.0123", "8095550123"),
    ],
)
def test_normaliza_formatos_telefonicos_validos(telefono, esperado):
    prospecto = Prospecto(
        nombre="Cliente",
        telefono=telefono,
        cantidad_estimada=1,
        urgencia="explorando",
    )

    assert prospecto.telefono == esperado


@pytest.mark.parametrize(
    "telefono",
    [
        "12345",
        "2-809-555-0123",
        "+1 (809) 555-0123 4",
    ],
)
def test_rechaza_formatos_telefonicos_invalidos(telefono):
    with pytest.raises(ValidationError, match="El teléfono debe tener 10 dígitos\\."):
        Prospecto(
            nombre="Cliente",
            telefono=telefono,
            cantidad_estimada=1,
            urgencia="explorando",
        )


def test_rechaza_urgencia_desconocida():
    with pytest.raises(ValidationError):
        Prospecto(
            nombre="Cliente",
            telefono="8095550123",
            cantidad_estimada=1,
            urgencia="mañana",
        )


def test_rechaza_cantidad_estimada_cero():
    with pytest.raises(ValidationError):
        Prospecto(
            nombre="Cliente",
            telefono="8095550123",
            cantidad_estimada=0,
            urgencia="hoy",
        )


@pytest.mark.parametrize(
    ("urgencia", "cantidad_estimada", "esperado"),
    [
        ("hoy", 19, "tibio"),
        ("hoy", 20, "caliente"),
        ("esta semana", 19, "tibio"),
        ("esta semana", 20, "caliente"),
        ("este mes", 19, "tibio"),
        ("este mes", 20, "tibio"),
        ("explorando", 19, "frio"),
        ("explorando", 20, "frio"),
    ],
)
def test_califica_segun_urgencia_y_cantidad(
    config, urgencia, cantidad_estimada, esperado
):
    prospecto = Prospecto(
        nombre="Cliente",
        telefono="8095550123",
        cantidad_estimada=cantidad_estimada,
        urgencia=urgencia,
    )

    resultado = calificar_prospecto(config, prospecto)

    assert resultado == esperado


def test_umbral_de_calificacion_se_obtiene_de_configuracion(config):
    config = config.model_copy(update={"cantidad_prospecto_caliente": 4})
    prospecto = Prospecto(
        nombre="Cliente",
        telefono="8095550123",
        cantidad_estimada=4,
        urgencia="hoy",
    )

    resultado = calificar_prospecto(config, prospecto)

    assert resultado == "caliente"
