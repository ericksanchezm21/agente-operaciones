from types import SimpleNamespace

import pytest

from agente_operaciones.errores import (
    ModeloNoDisponible,
    RespuestaInvalida,
    SolicitudRechazada,
)
from agente_operaciones.modelo import llamar_modelo
from tests.falsos import (
    ClienteFalso,
    fallo_de_red,
    fallo_de_tiempo,
    fallo_http,
    texto,
)


def _llamar(cliente, config, esperas, aleatorio=lambda minimo, maximo: 0):
    return llamar_modelo(
        cliente,
        config,
        esperar=esperas.append,
        aleatorio=aleatorio,
        model=config.modelo,
        messages=[],
    )


def test_respuesta_correcta_a_la_primera_no_espera(config):
    respuesta = texto("Correcto")
    cliente = ClienteFalso(respuesta)
    esperas = []

    resultado = _llamar(cliente, config, esperas)

    assert resultado is respuesta
    assert cliente.llamadas == 1
    assert esperas == []


@pytest.mark.parametrize(
    "fallo",
    [
        fallo_de_red,
        fallo_de_tiempo,
        lambda: fallo_http(429),
        lambda: fallo_http(500),
        lambda: fallo_http(503),
    ],
)
def test_fallo_reintentable_se_recupera(config, fallo):
    respuesta = texto("Recuperado")
    cliente = ClienteFalso(fallo(), respuesta)
    esperas = []

    resultado = _llamar(cliente, config, esperas)

    assert resultado is respuesta
    assert cliente.llamadas == 2
    assert esperas == [1.0]


def test_tres_fallos_agotan_intentos_y_aplican_espera_exponencial(config):
    cliente = ClienteFalso(fallo_de_red(), fallo_de_red(), fallo_de_red())
    esperas = []

    with pytest.raises(ModeloNoDisponible):
        _llamar(cliente, config, esperas)

    assert cliente.llamadas == 3
    assert esperas == [1.0, 2.0]


def test_max_intentos_cuatro_realiza_tres_esperas(config):
    config = config.model_copy(update={"max_intentos": 4})
    respuesta = texto("Recuperado")
    cliente = ClienteFalso(
        fallo_de_red(),
        fallo_de_red(),
        fallo_de_red(),
        respuesta,
    )
    esperas = []

    resultado = _llamar(cliente, config, esperas)

    assert resultado is respuesta
    assert cliente.llamadas == 4
    assert esperas == [1.0, 2.0, 4.0]


def test_esperas_respetan_el_maximo_configurado(config):
    config = config.model_copy(
        update={"max_intentos": 4, "espera_base": 10, "espera_maxima": 15}
    )
    respuesta = texto("Recuperado")
    cliente = ClienteFalso(
        fallo_de_red(),
        fallo_de_red(),
        fallo_de_red(),
        respuesta,
    )
    esperas = []

    _llamar(cliente, config, esperas)

    assert esperas == [10.0, 15.0, 15.0]
    assert all(espera <= 15 for espera in esperas)


def test_variacion_aleatoria_se_suma_a_la_espera_base(config):
    cliente = ClienteFalso(fallo_de_red(), texto("Recuperado"))
    esperas = []

    _llamar(
        cliente,
        config,
        esperas,
        aleatorio=lambda minimo, maximo: maximo,
    )

    assert esperas == [1.25]


def test_retry_after_de_429_define_la_espera(config):
    respuesta = texto("Recuperado")
    cliente = ClienteFalso(fallo_http(429, retry_after=3), respuesta)
    esperas = []

    resultado = _llamar(cliente, config, esperas)

    assert resultado is respuesta
    assert cliente.llamadas == 2
    assert esperas == [3.0]


def test_retry_after_mayor_que_el_maximo_no_reintenta(config):
    cliente = ClienteFalso(fallo_http(429, retry_after=60))
    esperas = []

    with pytest.raises(ModeloNoDisponible):
        _llamar(cliente, config, esperas)

    assert cliente.llamadas == 1
    assert esperas == []


@pytest.mark.parametrize("codigo", [400, 401, 403])
def test_error_http_no_reintentable_se_rechaza(config, codigo):
    cliente = ClienteFalso(fallo_http(codigo))
    esperas = []

    with pytest.raises(SolicitudRechazada):
        _llamar(cliente, config, esperas)

    assert cliente.llamadas == 1
    assert esperas == []


def test_respuesta_sin_opciones_es_invalida(config):
    cliente = ClienteFalso(SimpleNamespace(choices=[]))
    esperas = []

    with pytest.raises(RespuestaInvalida):
        _llamar(cliente, config, esperas)

    assert cliente.llamadas == 1
    assert esperas == []
