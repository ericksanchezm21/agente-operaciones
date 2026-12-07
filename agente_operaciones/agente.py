import json
import logging
import time
import uuid

from groq import Groq

from agente_operaciones.config import Configuracion
from agente_operaciones.errores import ErrorDelModelo, RespuestaInvalida
from agente_operaciones.herramientas import (
    _error,
    cancelar_pedido,
    consultar_producto,
    cotizar_pedido,
    estado_pedido,
    registrar_pedido,
    registrar_prospecto,
)
from agente_operaciones.modelo import llamar_modelo


logger = logging.getLogger("agente.conversacion")


MENSAJE_DE_DISCULPA = (
    "Disculpa, tengo un problema técnico en este momento. Intenta de nuevo en unos minutos."
)
MENSAJE_TRAS_PEDIDO = (
    "Tu pedido quedó registrado, pero no pude enviarte la confirmación completa. "
    "Escríbenos en unos minutos para verificarlo."
)


HERRAMIENTAS = [
    {
        "type": "function",
        "function": {
            "name": "estado_pedido",
            "description": (
                "Consulta el estado de un pedido. Solicita siempre el número de "
                "pedido y el nombre del cliente."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "numero": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "Número del pedido.",
                    },
                    "cliente": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 80,
                        "description": "Nombre del cliente titular del pedido.",
                    },
                },
                "required": ["numero", "cliente"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancelar_pedido",
            "description": (
                "Cancela un pedido registrado. Solicita siempre el número de "
                "pedido y el nombre del cliente."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "numero": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "Número del pedido.",
                    },
                    "cliente": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 80,
                        "description": "Nombre del cliente titular del pedido.",
                    },
                },
                "required": ["numero", "cliente"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_producto",
            "description": (
                "Consulta el catálogo para encontrar un producto por nombre y conocer "
                "su precio y disponibilidad. Úsala cuando el cliente pregunte por un "
                "producto o necesite información antes de hacer un pedido."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {
                        "type": "string",
                        "description": "Nombre o parte del nombre del producto que se desea consultar.",
                    }
                },
                "required": ["nombre"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cotizar_pedido",
            "description": (
                "Calcula el subtotal, descuento y total de un pedido sin registrarlo. "
                "Incluye el nombre del cliente si está disponible para aplicar el "
                "descuento por frecuencia. Úsala cuando pregunte cuánto costaría un "
                "pedido o antes de solicitar su confirmación."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "description": "Productos y cantidades que se desean cotizar.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "producto_id": {
                                    "type": "string",
                                    "description": "Identificador del producto en el catálogo.",
                                },
                                "cantidad": {
                                    "type": "integer",
                                    "description": "Cantidad solicitada del producto.",
                                },
                            },
                            "required": ["producto_id", "cantidad"],
                            "additionalProperties": False,
                        },
                    },
                    "cliente": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 80,
                        "description": "Nombre del cliente, si se conoce.",
                    },
                },
                "required": ["items"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registrar_prospecto",
            "description": (
                "Registra o actualiza un prospecto y lo clasifica según su urgencia "
                "y cantidad estimada de compra."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {
                        "type": "string",
                        "description": "Nombre del prospecto.",
                    },
                    "telefono": {
                        "type": "string",
                        "description": "Teléfono de contacto del prospecto.",
                    },
                    "cantidad_estimada": {
                        "type": "integer",
                        "description": "Cantidad estimada de compra.",
                    },
                    "urgencia": {
                        "type": "string",
                        "enum": ["hoy", "esta semana", "este mes", "explorando"],
                        "description": "Urgencia indicada por el prospecto.",
                    },
                    "empresa": {
                        "type": "string",
                        "description": "Empresa del prospecto, si la proporciona.",
                    },
                },
                "required": [
                    "nombre",
                    "telefono",
                    "cantidad_estimada",
                    "urgencia",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registrar_pedido",
            "description": (
                "Registra un pedido de productos. Úsala únicamente después de que "
                "el cliente haya confirmado explícitamente el pedido."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "cliente": {
                        "type": "string",
                        "description": "Nombre del cliente que realiza el pedido.",
                    },
                    "items": {
                        "type": "array",
                        "description": "Productos y cantidades incluidos en el pedido confirmado.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "producto_id": {
                                    "type": "string",
                                    "description": "Identificador del producto en el catálogo.",
                                },
                                "cantidad": {
                                    "type": "integer",
                                    "description": "Cantidad solicitada del producto.",
                                },
                            },
                            "required": ["producto_id", "cantidad"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["cliente", "items"],
                "additionalProperties": False,
            },
        },
    },
]


def ejecutar(config, nombre, argumentos):
    try:
        if nombre == "consultar_producto":
            return consultar_producto(**argumentos)
        if nombre == "cotizar_pedido":
            return cotizar_pedido(config, **argumentos)
        if nombre == "registrar_prospecto":
            return registrar_prospecto(config, **argumentos)
        if nombre == "registrar_pedido":
            return registrar_pedido(config, **argumentos)
        if nombre == "estado_pedido":
            return estado_pedido(**argumentos)
        if nombre == "cancelar_pedido":
            return cancelar_pedido(**argumentos)
        return _error(f"La herramienta '{nombre}' no existe.")
    except (TypeError, AttributeError) as exc:
        return _error(f"Argumentos incorrectos para '{nombre}': {exc}")


SYSTEM_PROMPT = (
    "Eres el agente de operaciones de Suministros Norte. Mantén un tono amable y "
    "profesional. Utiliza las herramientas para consultar precios y disponibilidad "
    "en el catálogo, registrar pedidos, consultar su estado y cancelarlos. No "
    "inventes productos, precios, disponibilidad, descuentos ni datos de pedidos. "
    "Antes de registrar un pedido, usa cotizar_pedido, comunica el total al cliente "
    "y solicita su confirmación explícita de ese total. Al cotizar, incluye el "
    "nombre del cliente si está disponible para aplicar el descuento por frecuencia. "
    "Para consultar o cancelar un pedido, solicita siempre el número de pedido y "
    "el nombre del cliente; no intentes la operación si falta cualquiera de esos "
    "datos."
)


class Agente:
    def __init__(
        self,
        config: Configuracion,
        cliente: Groq | None = None,
        *,
        esperar=time.sleep,
        conversacion_id: str | None = None,
    ):
        self.config = config
        self.conversacion_id = (
            conversacion_id if conversacion_id is not None else uuid.uuid4().hex[:8]
        )
        self._mensaje_numero = 0
        self.cliente = (
            cliente
            if cliente is not None
            else Groq(
                api_key=config.groq_api_key.get_secret_value(),
                timeout=config.timeout_segundos,
                max_retries=0,
            )
        )
        self.esperar = esperar
        self.historial = [{"role": "system", "content": SYSTEM_PROMPT}]

    def _llamar(self, contexto, **solicitud):
        return llamar_modelo(
            self.cliente,
            self.config,
            esperar=self.esperar,
            contexto=contexto,
            model=self.config.modelo,
            messages=self.historial,
            **solicitud,
        )

    def responder(self, mensaje: str) -> str:
        self._mensaje_numero += 1
        contexto = {
            "conversacion_id": self.conversacion_id,
            "mensaje_id": self._mensaje_numero,
        }
        logger.info("mensaje_recibido", extra=contexto)
        historial_anterior = self.historial.copy()
        pedido_registrado = False
        self.historial.append({"role": "user", "content": mensaje})
        llamadas_herramienta = 0

        try:
            while True:
                respuesta = self._llamar(
                    contexto=contexto,
                    tools=HERRAMIENTAS,
                    tool_choice="auto" if llamadas_herramienta < 2 else "none",
                )
                mensaje_agente = respuesta.choices[0].message
                llamadas = mensaje_agente.tool_calls or []

                if not llamadas:
                    contenido = mensaje_agente.content
                    if not isinstance(contenido, str) or not contenido.strip():
                        raise RespuestaInvalida(
                            "El modelo devolvió una respuesta final sin texto."
                        )
                    self.historial.append({"role": "assistant", "content": contenido})
                    return contenido

                restantes = 2 - llamadas_herramienta
                if restantes <= 0:
                    contenido = mensaje_agente.content or (
                        "No puedo realizar más consultas de herramientas en esta respuesta."
                    )
                    self.historial.append({"role": "assistant", "content": contenido})
                    return contenido

                llamadas = llamadas[:restantes]
                mensaje_historial = {
                    "role": "assistant",
                    "content": mensaje_agente.content,
                    "tool_calls": [
                        {
                            "id": llamada.id,
                            "type": "function",
                            "function": {
                                "name": llamada.function.name,
                                "arguments": llamada.function.arguments,
                            },
                        }
                        for llamada in llamadas
                    ],
                }
                self.historial.append(mensaje_historial)

                for llamada in llamadas:
                    nombre = llamada.function.name
                    try:
                        argumentos = json.loads(llamada.function.arguments)
                    except (json.JSONDecodeError, TypeError) as exc:
                        resultado = _error(f"Argumentos de herramienta ilegibles: {exc}")
                    else:
                        resultado = ejecutar(self.config, nombre, argumentos)
                        if nombre == "registrar_pedido":
                            pedido_registrado = pedido_registrado or (
                                json.loads(resultado).get("ok") is True
                            )

                    campos_resultado = {}
                    try:
                        datos_resultado = json.loads(resultado)
                    except (json.JSONDecodeError, TypeError):
                        resultado_ok = False
                    else:
                        resultado_ok = (
                            isinstance(datos_resultado, dict)
                            and "error" not in datos_resultado
                            and datos_resultado.get("ok", True) is True
                        )
                        if isinstance(datos_resultado, dict):
                            campos_resultado = {
                                campo: datos_resultado[campo]
                                for campo in ("clasificacion", "pedido", "estado")
                                if campo in datos_resultado
                            }
                    logger.info(
                        "herramienta_ejecutada",
                        extra={
                            **contexto,
                            "herramienta": nombre,
                            "resultado_ok": resultado_ok,
                            **campos_resultado,
                        },
                    )
                    self.historial.append(
                        {
                            "role": "tool",
                            "tool_call_id": llamada.id,
                            "content": resultado,
                        }
                    )
                    llamadas_herramienta += 1
        except ErrorDelModelo as error:
            logger.error(
                "respuesta_degradada",
                extra={**contexto, "error": type(error).__name__},
            )
            if pedido_registrado:
                self.historial.append(
                    {"role": "assistant", "content": MENSAJE_TRAS_PEDIDO}
                )
                return MENSAJE_TRAS_PEDIDO

            self.historial[:] = historial_anterior
            return MENSAJE_DE_DISCULPA
