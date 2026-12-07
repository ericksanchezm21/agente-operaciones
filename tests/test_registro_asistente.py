import json
import logging

from agente_operaciones import herramientas
from agente_operaciones.agente import Agente
from agente_operaciones.registro import CAMPOS, FormatoJson
from tests.falsos import ClienteFalso, pide, texto


def _registros_agente(caplog):
    return [
        registro
        for registro in caplog.records
        if registro.name == "agente" or registro.name.startswith("agente.")
    ]


def _registro_herramienta(caplog, nombre):
    return next(
        registro
        for registro in _registros_agente(caplog)
        if registro.getMessage() == "herramienta_ejecutada"
        and registro.herramienta == nombre
    )


def test_registrar_prospecto_registra_clasificacion_sin_datos_personales(
    config, caplog
):
    caplog.set_level(logging.INFO, logger="agente")
    cliente = ClienteFalso(
        pide(
            "registrar_prospecto",
            {
                "nombre": "Nombre Privado",
                "telefono": "809-555-0101",
                "cantidad_estimada": 20,
                "urgencia": "hoy",
            },
        ),
        texto("Prospecto registrado."),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)

    agente.responder("Registra este prospecto.")

    registro = _registro_herramienta(caplog, "registrar_prospecto")
    serializado = FormatoJson().format(registro)
    assert registro.clasificacion == "caliente"
    assert "Nombre Privado" not in serializado
    assert "809-555-0101" not in serializado


def test_registrar_pedido_registra_su_numero(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    cliente = ClienteFalso(
        pide(
            "registrar_pedido",
            {
                "cliente": "Nombre Privado",
                "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
            },
        ),
        texto("Pedido registrado."),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)

    agente.responder("Registra mi pedido confirmado.")

    registro = _registro_herramienta(caplog, "registrar_pedido")
    assert registro.pedido == 1


def test_cancelar_pedido_registra_el_estado(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    herramientas.registrar_pedido(
        config,
        "Ana",
        [{"producto_id": "cuaderno-a4", "cantidad": 2}],
    )
    cliente = ClienteFalso(
        pide("cancelar_pedido", {"numero": 1, "cliente": "Ana"}),
        texto("Pedido cancelado."),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)

    agente.responder("Cancela mi pedido.")

    registro = _registro_herramienta(caplog, "cancelar_pedido")
    assert registro.estado == "cancelado"


def test_registros_de_la_conversacion_no_incluyen_datos_personales_ni_mensajes(
    config, caplog
):
    caplog.set_level(logging.INFO, logger="agente")
    cliente = ClienteFalso(
        pide(
            "registrar_prospecto",
            {
                "nombre": "Nombre Jornada",
                "telefono": "809-555-0199",
                "cantidad_estimada": 20,
                "urgencia": "hoy",
            },
        ),
        texto("Anotado."),
        pide(
            "registrar_pedido",
            {
                "cliente": "Nombre Jornada",
                "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
            },
        ),
        texto("Pedido listo."),
    )
    agente = Agente(config, cliente, esperar=lambda s: None)
    mensaje_privado = (
        "Nombre Jornada, teléfono 809-555-0199; texto secreto de la jornada."
    )

    agente.responder(mensaje_privado)
    agente.responder("Texto secreto adicional del cliente.")

    registros = [
        FormatoJson().format(registro) for registro in _registros_agente(caplog)
    ]
    texto_registros = "\n".join(registros)
    assert registros
    assert "Nombre Jornada" not in texto_registros
    assert "809-555-0199" not in texto_registros
    assert "texto secreto de la jornada" not in texto_registros
    assert "Texto secreto adicional del cliente" not in texto_registros


def test_todos_los_registros_incluyen_ids_de_contexto(config, caplog):
    caplog.set_level(logging.INFO, logger="agente")
    conversacion_id = "conversacion-123"
    agente = Agente(
        config,
        ClienteFalso(
            pide("consultar_producto", {"nombre": "cuaderno"}),
            texto("Consulta completada."),
            pide(
                "cotizar_pedido",
                {
                    "items": [
                        {"producto_id": "cuaderno-a4", "cantidad": 2}
                    ],
                    "cliente": "Cliente Contexto",
                },
            ),
            texto("Cotización completada."),
            pide(
                "registrar_pedido",
                {
                    "cliente": "Cliente Contexto",
                    "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}],
                },
            ),
            texto("Pedido registrado."),
            pide(
                "registrar_prospecto",
                {
                    "nombre": "Prospecto Contexto",
                    "telefono": "809-555-0198",
                    "cantidad_estimada": 20,
                    "urgencia": "hoy",
                },
            ),
            texto("Prospecto registrado."),
            pide(
                "estado_pedido",
                {"numero": 1, "cliente": "Cliente Contexto"},
            ),
            texto("Estado consultado."),
            pide(
                "cancelar_pedido",
                {"numero": 1, "cliente": "Cliente Contexto"},
            ),
            texto("Pedido cancelado."),
        ),
        conversacion_id=conversacion_id,
        esperar=lambda s: None,
    )

    for mensaje in (
        "Consulta un cuaderno.",
        "Cotiza dos cuadernos.",
        "Registra el pedido confirmado.",
        "Registra un prospecto.",
        "Consulta el pedido.",
        "Cancela el pedido.",
    ):
        agente.responder(mensaje)

    registros = _registros_agente(caplog)
    eventos_herramienta = [
        registro
        for registro in registros
        if registro.getMessage() == "herramienta_ejecutada"
    ]
    nombres_esperados = [
        "consultar_producto",
        "cotizar_pedido",
        "registrar_pedido",
        "registrar_prospecto",
        "estado_pedido",
        "cancelar_pedido",
    ]
    assert [registro.herramienta for registro in eventos_herramienta] == (
        nombres_esperados
    )
    assert all(registro.resultado_ok is True for registro in eventos_herramienta)
    assert len(eventos_herramienta) == len(nombres_esperados)
    mensaje_esperado = 0
    registros_sin_contexto_correcto = []
    for registro in registros:
        if registro.getMessage() == "mensaje_recibido":
            mensaje_esperado += 1
        if (
            getattr(registro, "conversacion_id", None) != conversacion_id
            or getattr(registro, "mensaje_id", None) != mensaje_esperado
        ):
            registros_sin_contexto_correcto.append(
                (
                    registro.getMessage(),
                    getattr(registro, "conversacion_id", None),
                    getattr(registro, "mensaje_id", None),
                    mensaje_esperado,
                )
            )
    assert registros_sin_contexto_correcto == []
    for mensaje_id, nombre in enumerate(nombres_esperados, start=1):
        registros_del_mensaje = [
            registro
            for registro in registros
            if getattr(registro, "mensaje_id", None) == mensaje_id
        ]
        assert any(
            registro.getMessage() == "herramienta_ejecutada"
            and registro.herramienta == nombre
            for registro in registros_del_mensaje
        )


def test_formato_json_permite_clasificacion_y_descarta_telefono(caplog):
    caplog.set_level(logging.INFO, logger="agente")
    registro = logging.LogRecord(
        "agente",
        logging.INFO,
        __file__,
        1,
        "herramienta_ejecutada",
        (),
        None,
    )
    registro.clasificacion = "caliente"
    registro.telefono = "809-555-0101"

    salida = json.loads(FormatoJson().format(registro))

    assert salida["clasificacion"] == "caliente"
    assert "telefono" not in salida
    assert "clasificacion" in CAMPOS
    assert "telefono" not in CAMPOS
