import random
import time

from groq import APIConnectionError, APIStatusError, InternalServerError, RateLimitError

from agente_operaciones.errores import (
    ModeloNoDisponible,
    RespuestaInvalida,
    SolicitudRechazada,
)


RECUPERABLES = (APIConnectionError, RateLimitError, InternalServerError)


def llamar_modelo(
    cliente,
    config,
    *,
    esperar=time.sleep,
    aleatorio=random.uniform,
    **solicitud,
):
    for intento in range(1, config.max_intentos + 1):
        try:
            respuesta = cliente.chat.completions.create(**solicitud)
        except RECUPERABLES as error:
            if intento == config.max_intentos:
                raise ModeloNoDisponible(
                    f"El modelo no estuvo disponible después de {config.max_intentos} intentos."
                ) from error

            cabeceras = getattr(getattr(error, "response", None), "headers", {})
            retry_after = cabeceras.get("retry-after")
            try:
                retry_after = float(retry_after) if retry_after is not None else None
            except ValueError as error_cabecera:
                raise ModeloNoDisponible(
                    "El modelo devolvió una cabecera retry-after inválida."
                ) from error_cabecera

            if retry_after is not None and retry_after > config.espera_maxima:
                raise ModeloNoDisponible(
                    "El tiempo indicado por retry-after supera el máximo permitido."
                ) from error

            espera_base = min(
                config.espera_base * 2 ** (intento - 1),
                config.espera_maxima,
            )
            espera_reintento = max(espera_base, retry_after or 0)
            variacion = aleatorio(0, espera_reintento * 0.25)
            espera_reintento = min(
                espera_reintento + variacion,
                config.espera_maxima,
            )
            esperar(espera_reintento)
            continue
        except APIStatusError as error:
            raise SolicitudRechazada(
                f"El modelo rechazó la solicitud (HTTP {error.status_code})."
            ) from error

        if not getattr(respuesta, "choices", None):
            raise RespuestaInvalida("El modelo devolvió una respuesta sin opciones.")
        return respuesta

    raise ModeloNoDisponible(
        f"El modelo no estuvo disponible después de {config.max_intentos} intentos."
    )