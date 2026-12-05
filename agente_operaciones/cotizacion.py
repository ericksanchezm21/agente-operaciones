from agente_operaciones.config import Configuracion
from agente_operaciones.modelos import ItemPedido

class ErrorDeNegocio(Exception):
    """Una regla del negocio no se cumple. El mensaje es para el cliente."""

    def calcular_cotizacion(config: Configuracion, items: list[ItemPedido]) -> dict:
        """Aplica las reglas del negocio y calcula el precio. No registra nada."""
        raise NotImplementedError