from agente_operaciones.catalogo import CATALOGO
from agente_operaciones.config import Configuracion


def diagnostico(config: Configuracion) -> dict[str, bool | str | int]:
    clave_configurada = bool(config.groq_api_key.get_secret_value())
    productos_disponibles = sum(
        producto.disponible for producto in CATALOGO.values()
    )
    return {
        "ok": clave_configurada and productos_disponibles > 0,
        "modelo": config.modelo,
        "clave_configurada": clave_configurada,
        "productos": len(CATALOGO),
        "productos_disponibles": productos_disponibles,
        "max_intentos": config.max_intentos,
    }
