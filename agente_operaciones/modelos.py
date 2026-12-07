import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Producto(BaseModel):
    id: str
    nombre: str
    precio: float = Field(gt=0)
    disponible: bool = True


class ItemPedido(BaseModel):
    producto_id: str = Field(min_length=1)
    cantidad: int = Field(ge=1)


class Pedido(BaseModel):
    cliente: str = Field(min_length=1, max_length=80)
    items: list[ItemPedido] = Field(min_length=1)


class SolicitudDeCotizacion(BaseModel):
    items: list[ItemPedido] = Field(min_length=1)
    cliente: str | None = Field(default=None, min_length=1, max_length=80)

    @field_validator("cliente", mode="before")
    @classmethod
    def normalizar_cliente(cls, cliente: object) -> object:
        return cliente.strip() if isinstance(cliente, str) else cliente


class ConsultaDePedido(BaseModel):
    numero: int = Field(ge=1)
    cliente: str = Field(min_length=1, max_length=80)

    @field_validator("cliente", mode="before")
    @classmethod
    def normalizar_cliente(cls, cliente: object) -> object:
        return cliente.strip() if isinstance(cliente, str) else cliente


class Prospecto(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    telefono: str
    cantidad_estimada: int = Field(ge=1)
    urgencia: Literal["hoy", "esta semana", "este mes", "explorando"]
    empresa: str | None = Field(default=None, max_length=80)

    @field_validator("telefono")
    @classmethod
    def normalizar_telefono(cls, telefono: str) -> str:
        digitos = re.sub(r"[^0-9]", "", telefono)
        if len(digitos) == 11 and digitos.startswith("1"):
            digitos = digitos[1:]
        if len(digitos) != 10:
            raise ValueError("El teléfono debe tener 10 dígitos.")
        return digitos
