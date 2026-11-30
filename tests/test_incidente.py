from agente_operaciones import herramientas
from agente_operaciones.agente import (
    Agente,
    MENSAJE_DE_DISCULPA,
    MENSAJE_TRAS_PEDIDO,
)
from tests.falsos import ClienteFalso, pide, texto


def test_respuesta_sin_texto(config):
    cliente = ClienteFalso(texto(None))
    agente = Agente(config, cliente, esperar=lambda segundos: None)

    resultado = agente.responder("Hola.")

    assert resultado == MENSAJE_DE_DISCULPA


def test_respuesta_sin_texto_tras_registrar_pedido(config):
    cliente = ClienteFalso(
        pide(
            "registrar_pedido",
            {
                "cliente": "Ana",
                "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
            },
        ),
        texto(None),
    )
    agente = Agente(config, cliente, esperar=lambda segundos: None)

    resultado = agente.responder("Registra el pedido confirmado de Ana.")

    assert len(herramientas.PEDIDOS) == 1
    assert resultado == MENSAJE_TRAS_PEDIDO
