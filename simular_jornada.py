"""Simula una jornada completa del asistente y muestra su rastro y su resumen.

No llama a Groq: usa el cliente falso de las pruebas. Las esperas se omiten.
"""

from agente_operaciones.agente import Agente
from agente_operaciones.config import Configuracion
from agente_operaciones.registro import configurar_logging
from agente_operaciones.reportes import comando_de_operador
from tests.falsos import ClienteFalso, fallo_de_red, pide, texto

configurar_logging()
config = Configuracion(groq_api_key="prueba", _env_file=None, pedido_minimo=5)


def conversacion(identificador, cliente, *mensajes):
    agente = Agente(
        config, cliente, conversacion_id=identificador, esperar=lambda segundos: None
    )
    for mensaje in mensajes:
        print(f"\n[{identificador}] Cliente: {mensaje}")
        print(f"[{identificador}] Agente: {agente.responder(mensaje)}")


PEDIDO_DE_ANA = {
    "items": [
        {"producto_id": "boligrafos-caja", "cantidad": 10},
        {"producto_id": "resma-papel", "cantidad": 5},
    ]
}

conversacion(
    "marta001",
    ClienteFalso(
        pide(
            "registrar_prospecto",
            {
                "nombre": "Marta",
                "telefono": "809-555-0147",
                "cantidad_estimada": 40,
                "urgencia": "esta semana",
            },
        ),
        texto("Anotado, te contactamos."),
    ),
    "necesito 40 cuadernos para esta semana",
)
conversacion(
    "ana0002",
    ClienteFalso(
        pide("cotizar_pedido", PEDIDO_DE_ANA),
        texto("Serían 95.00. ¿Confirmas?"),
        pide("registrar_pedido", {"cliente": "Ana", **PEDIDO_DE_ANA}),
        texto("Pedido 1 registrado."),
        pide("cancelar_pedido", {"numero": 1, "cliente": "Ana"}),
        texto("Pedido cancelado."),
    ),
    "¿cuánto cuestan 10 cajas de bolígrafos y 5 resmas?",
    "sí, confirmo",
    "mejor cancélalo",
)
conversacion(
    "luis003",
    ClienteFalso(
        pide(
            "registrar_pedido",
            {"cliente": "Luis", "items": [{"producto_id": "cuaderno-a4", "cantidad": 3}]},
        ),
        fallo_de_red(), # Groq cae justo después de registrar
        fallo_de_red(),
        fallo_de_red(),
    ),
    "quiero 3 cuadernos",
)

print("\n=== RESUMEN DEL DÍA ===")
print(comando_de_operador(config, "/resumen"))