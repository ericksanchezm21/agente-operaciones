"""Simula una caída de Groq y muestra el rastro que deja en los registros.
No llama a Groq: usa el cliente falso de las pruebas. Las esperas se omiten.
"""

from agente_operaciones.agente import Agente
from agente_operaciones.config import Configuracion
from agente_operaciones.registro import configurar_logging
from tests.falsos import ClienteFalso, fallo_de_red, fallo_http, texto

configurar_logging()
config = Configuracion(groq_api_key="prueba", _env_file=None)

cliente = ClienteFalso(
    fallo_http(429, retry_after=2), # mensaje 1: límite de uso, pasajero
    texto("Hola, ¿en qué te ayudo?"),
    fallo_de_red(), # mensaje 2: Groq cae y no vuelve
    fallo_de_red(),
    fallo_de_red(),
)

agente = Agente(
    config, cliente, conversacion_id="demo0001", esperar=lambda segundos: None
)

for mensaje in ("hola", "necesito dos cuadernos"):
    print(f"\nCliente: {mensaje}")
    print(f"Agente: {agente.responder(mensaje)}")