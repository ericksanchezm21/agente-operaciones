import pytest

from agente_operaciones import herramientas, inventario
from agente_operaciones.config import Configuracion

@pytest.fixture
def config():
    """Configuración de prueba: no lee el .env y no necesita una clave real."""
    return Configuracion(groq_api_key="prueba", _env_file=None, pedido_minimo=5)

@pytest.fixture(autouse=True)
def pedidos_limpios():
    """Cada prueba empieza con la lista de pedidos vacía."""
    herramientas.PEDIDOS.clear()
    yield
    herramientas.PEDIDOS.clear()

@pytest.fixture(autouse=True)
def prospectos_limpios():
    """Cada prueba empieza sin prospectos registrados."""
    herramientas.PROSPECTOS.clear()
    yield
    herramientas.PROSPECTOS.clear()

@pytest.fixture(autouse=True)
def inventario_limpio():
    """Cada prueba empieza con el inventario inicial."""
    inventario.reiniciar()
    yield
    inventario.reiniciar()