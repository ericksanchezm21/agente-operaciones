import argparse
import json

from pydantic import ValidationError

from agente_operaciones.agente import Agente
from agente_operaciones.config import cargar_configuracion
from agente_operaciones.diagnostico import diagnostico
from agente_operaciones.registro import configurar_logging
from agente_operaciones.reportes import comando_de_operador


def main() -> None:
    configurar_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("--salud", action="store_true")
    argumentos = parser.parse_args()

    try:
        config = cargar_configuracion()
        if argumentos.salud:
            print(
                json.dumps(
                    diagnostico(config),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        agente = Agente(config)
    except (ValidationError, AttributeError, TypeError, ValueError):
        print(
            "No se pudo iniciar el agente porque falta o es inválido un dato de "
            "configuración. Verifica la configuración e inténtalo de nuevo."
        )
        return

    print("Suministros Norte: ¡Hola! ¿En qué puedo ayudarte? Escribe 'salir' para terminar.")
    while True:
        try:
            mensaje = input("Tú: ")
        except EOFError:
            print("\nHasta luego.")
            return
        if mensaje.strip().lower() == "salir":
            print("Hasta luego.")
            return
        respuesta_operador = comando_de_operador(config, mensaje)
        if respuesta_operador is not None:
            print(f"Agente: {respuesta_operador}")
            continue
        print(f"Agente: {agente.responder(mensaje)}")


if __name__ == "__main__":
    main()
