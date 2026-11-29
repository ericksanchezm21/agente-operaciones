"""Piezas de mentira para probar al agente sin llamar a Groq."""
import json
from types import SimpleNamespace
import httpx
from groq import (
APIConnectionError,
APIStatusError,
APITimeoutError,
AuthenticationError,
BadRequestError,
InternalServerError,
RateLimitError,
)

class ClienteFalso:
    """Hace de cliente de Groq: devuelve respuestas fijas, en orden.
    Si una de las respuestas es una excepción, la lanza en lugar de devolverla.
    """
    def __init__(self, *respuestas):
        self._respuestas = list(respuestas)
        self.llamadas = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._crear))

    def _crear(self, **kwargs):
        self.llamadas += 1
        if not self._respuestas:
            raise AssertionError("El agente pidió más respuestas de las previstas")
        respuesta = self._respuestas.pop(0)
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

def _respuesta(mensaje):
    return SimpleNamespace(choices=[SimpleNamespace(message=mensaje)])

def texto(contenido):
    """Respuesta del modelo con texto, sin herramientas."""
    return _respuesta(SimpleNamespace(content=contenido, tool_calls=None))

def con_uso(respuesta, entrada, salida):
    """Agrega a una respuesta el conteo de tokens que informa Groq."""
    respuesta.usage = SimpleNamespace(prompt_tokens=entrada, completion_tokens=salida)
    return respuesta

def pide(nombre, argumentos):
    """Respuesta del modelo que pide ejecutar una herramienta."""
    if not isinstance(argumentos, str):
        argumentos = json.dumps(argumentos)
    llamada = SimpleNamespace(
        id="llamada-1", function=SimpleNamespace(name=nombre, arguments=argumentos)
    )
    return _respuesta(SimpleNamespace(content=None, tool_calls=[llamada]))

_PETICION = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")

def fallo_http(codigo, retry_after=None):
    """Error que el SDK de Groq levanta cuando el servicio responde con ese código HTTP."""
    cabeceras = {"retry-after": str(retry_after)} if retry_after is not None else {}
    respuesta = httpx.Response(codigo, headers=cabeceras, request=_PETICION)
    clase = {400: BadRequestError, 401: AuthenticationError, 429: RateLimitError}.get(
        codigo, InternalServerError if codigo >= 500 else APIStatusError
    )
    return clase("fallo simulado", response=respuesta, body=None)

def fallo_de_red():
    return APIConnectionError(request=_PETICION)

def fallo_de_tiempo():
    return APITimeoutError(request=_PETICION)