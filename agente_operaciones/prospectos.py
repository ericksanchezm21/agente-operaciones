from agente_operaciones.config import Configuracion
from agente_operaciones.modelos import Prospecto


def calificar_prospecto(config: Configuracion, prospecto: Prospecto) -> str:
    if (
        prospecto.urgencia in ("hoy", "esta semana")
        and prospecto.cantidad_estimada >= config.cantidad_prospecto_caliente
    ):
        return "caliente"
    if prospecto.urgencia == "explorando":
        return "frio"
    return "tibio"
