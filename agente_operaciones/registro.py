import json
import logging
import sys


CAMPOS = (
    "conversacion_id",
    "mensaje_id",
    "herramienta",
    "resultado_ok",
    "clasificacion",
    "pedido",
    "estado",
    "intento",
    "espera_s",
    "latencia_ms",
    "tokens_entrada",
    "tokens_salida",
    "codigo",
    "error",
)


class FormatoJson(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        datos = {
            "hora": self.formatTime(record, "%H:%M:%S"),
            "nivel": record.levelname,
            "evento": record.getMessage(),
        }
        datos.update(
            (campo, record.__dict__[campo])
            for campo in CAMPOS
            if campo in record.__dict__
        )
        return json.dumps(datos, ensure_ascii=False)


def configurar_logging(nivel=logging.INFO):
    logger = logging.getLogger("agente")
    logger.setLevel(nivel)
    logger.propagate = False

    manejador = next(
        (
            existente
            for existente in logger.handlers
            if getattr(existente, "_formato_json_agente", False)
        ),
        None,
    )
    if manejador is None:
        manejador = logging.StreamHandler(sys.stdout)
        manejador._formato_json_agente = True
        logger.addHandler(manejador)
    else:
        manejador.setStream(sys.stdout)

    manejador.setFormatter(FormatoJson())
    return logger
