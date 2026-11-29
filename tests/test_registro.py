import json
import logging

from pydantic import SecretStr

from agente_operaciones.agente import Agente
from agente_operaciones.registro import CAMPOS, FormatoJson
from tests.falsos import ClienteFalso, con_uso, fallo_http, pide, texto


def _registros_agente(caplog):
    return [
        registro
        for registro in caplog.records
        if registro.name == "agente" or registro.name.startswith("agente.")
    ]


def test_registros_de_herramienta_incluyen_ids_de_contexto(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    conversacion_id = "conv-123"
    cliente = ClienteFalso(
        pide("consultar_producto", {"nombre": "cuaderno"}),
        texto("Consulta completada."),
    )
    agente = Agente(
        config,
        cliente,
        conversacion_id=conversacion_id,
        esperar=lambda segundos: None,
    )

    agente.responder("Consulta un cuaderno.")

    registros = _registros_agente(caplog)
    assert registros
    assert all(registro.conversacion_id == conversacion_id for registro in registros)
    assert all(registro.mensaje_id == 1 for registro in registros)


def test_mensajes_consecutivos_incrementan_mensaje_id(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    agente = Agente(
        config,
        ClienteFalso(texto("Primera respuesta."), texto("Segunda respuesta.")),
        conversacion_id="conv-456",
        esperar=lambda segundos: None,
    )

    agente.responder("Primer mensaje.")
    agente.responder("Segundo mensaje.")

    mensaje_ids = {
        registro.mensaje_id
        for registro in _registros_agente(caplog)
        if hasattr(registro, "mensaje_id")
    }
    assert mensaje_ids == {1, 2}


def test_registro_llamada_modelo_incluye_tokens_y_latencia(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    agente = Agente(
        config,
        ClienteFalso(con_uso(texto("Respuesta."), 120, 30)),
        esperar=lambda segundos: None,
    )

    agente.responder("Dame una respuesta.")

    registro = next(
        registro
        for registro in _registros_agente(caplog)
        if registro.name == "agente.modelo"
        and registro.getMessage() == "llamada_modelo"
    )
    assert registro.tokens_entrada == 120
    assert registro.tokens_salida == 30
    assert registro.latencia_ms >= 0


def test_reintento_429_registra_espera_y_codigo(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    agente = Agente(
        config,
        ClienteFalso(fallo_http(429, retry_after=2), texto("Respuesta.")),
        esperar=lambda segundos: None,
    )

    agente.responder("Dame una respuesta.")

    registro = next(
        registro
        for registro in _registros_agente(caplog)
        if registro.name == "agente.modelo"
        and registro.getMessage() == "reintento"
    )
    assert registro.levelno == logging.WARNING
    assert registro.intento == 1
    assert registro.codigo == 429
    assert registro.espera_s >= 2


def test_formato_json_no_expone_clave_ni_datos_del_cliente(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    clave = "gsk_clave_muy_secreta"
    mensaje = "Soy Ana Pérez, mi teléfono es 809-555-0100"
    config = config.model_copy(update={"groq_api_key": SecretStr(clave)})
    agente = Agente(
        config,
        ClienteFalso(texto("Respuesta segura.")),
        conversacion_id="conv-789",
        esperar=lambda segundos: None,
    )

    agente.responder(mensaje)

    registros_formateados = [
        FormatoJson().format(registro) for registro in _registros_agente(caplog)
    ]
    assert registros_formateados
    assert all(clave not in registro for registro in registros_formateados)
    assert all("Ana Pérez" not in registro for registro in registros_formateados)
    assert all("809-555-0100" not in registro for registro in registros_formateados)


def test_formato_json_conserva_campos_permitidos_y_descarta_otros(caplog):
    caplog.set_level(logging.INFO, logger="agente")
    registro = logging.LogRecord(
        "agente.modelo",
        logging.INFO,
        __file__,
        1,
        "llamada_modelo",
        (),
        None,
    )
    registro.conversacion_id = "conv-abc"
    registro.no_permitido = "dato privado"

    salida = json.loads(FormatoJson().format(registro))

    assert salida["conversacion_id"] == "conv-abc"
    assert "no_permitido" not in salida
    assert set(salida).issubset({"hora", "nivel", "evento", *CAMPOS})
