from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: SecretStr = Field(min_length=1)
    modelo: str = "openai/gpt-oss-120b"
    cantidad_maxima_por_item: int = Field(default=20, ge=1)
    pedido_minimo: float = Field(default=0, ge=0)
    max_lineas_pedido: int = Field(default=3, ge=1)
    monto_maximo_pedido: float = Field(default=200, gt=0)
    timeout_segundos: float = Field(default=30, gt=0)
    max_intentos: int = Field(default=3, ge=1)
    espera_base: float = Field(default=1.0, ge=0)
    espera_maxima: float = Field(default=20.0, ge=0)
    descuento_nivel_1_desde: float = Field(default=100, gt=0)
    descuento_nivel_1: float = Field(default=0.05, ge=0, le=1)
    descuento_nivel_2_desde: float = Field(default=150, gt=0)
    descuento_nivel_2: float = Field(default=0.10, ge=0, le=1)
    cantidad_prospecto_caliente: int = Field(default=20, ge=1)
    stock_bajo: int = Field(default=10, ge=0)
    pedidos_para_cliente_frecuente: int = Field(default=2, ge=1)
    descuento_cliente_frecuente: float = Field(default=0.03, ge=0, le=1)


def cargar_configuracion() -> Configuracion:
    return Configuracion()
