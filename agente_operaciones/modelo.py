import logging
import random
import time

from groq import APIConnectionError, APIStatusError, InternalServerError, RateLimitError

from agente_operaciones.errores import (
    ModeloNoDisponible,
    RespuestaInvalida,
    SolicitudRechazada,
)
from agente_operaciones.registro import CAMPOS


RECUPERABLES = (APIConnectionError, RateLimitError, InternalServerError)
logger = logging.getLogger("agente.modelo")


def llamar_modelo(
    cliente,
    config,
    *,
    esperar=time.sleep,
    aleatorio=random.uniform,
    contexto=None,
    **solicitud,
):
    contexto = (
        {}
        if contexto is None
        else {campo: valor for campo, valor in contexto.items() if campo in CAMPOS}
    )

    for intento in range(1, config.max_intentos + 1):
        inicio = time.perf_counter()
        try:
            respuesta = cliente.chat.completions.create(**solicitud)
        except RECUPERABLES as error:
            codigo = getattr(error, "status_code", None)
            if intento == config.max_intentos:
                logger.error(
                    "modelo_no_disponible",
                    extra={
                        **contexto,
                        "intento": intento,
                        "codigo": codigo,
                        "error": type(error).__name__,
                    },
                )
                raise ModeloNoDisponible(
                    f"El modelo no estuvo disponible después de {config.max_intentos} intentos."
                ) from error

            cabeceras = getattr(getattr(error, "response", None), "headers", {})
            retry_after = cabeceras.get("retry-after")
            try:
                retry_after = float(retry_after) if retry_after is not None else None
            except ValueError as error_cabecera:
                fallo = ModeloNoDisponible(
                    "El modelo devolvió una cabecera retry-after inválida."
                )
                logger.error(
                    "modelo_no_disponible",
                    extra={
                        **contexto,
                        "intento": intento,
                        "codigo": codigo,
                        "error": type(fallo).__name__,
                    },
                )
                raise fallo from error_cabecera

            if retry_after is not None and retry_after > config.espera_maxima:
                logger.error(
                    "modelo_pide_esperar_demasiado",
                    extra={
                        **contexto,
                        "intento": intento,
                        "codigo": codigo,
                        "espera_s": retry_after,
                        "error": type(error).__name__,
                    },
                )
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
            logger.warning(
                "reintento",
                extra={
                    **contexto,
                    "intento": intento,
                    "codigo": codigo,
                    "espera_s": espera_reintento,
                    "error": type(error).__name__,
                },
            )
            esperar(espera_reintento)
            continue
        except APIStatusError as error:
            logger.error(
                "solicitud_rechazada",
                extra={
                    **contexto,
                    "intento": intento,
                    "codigo": error.status_code,
                    "error": type(error).__name__,
                },
            )
            raise SolicitudRechazada(
                f"El modelo rechazó la solicitud (HTTP {error.status_code})."
            ) from error

        latencia_ms = (time.perf_counter() - inicio) * 1000
        extra = {
            **contexto,
            "intento": intento,
            "latencia_ms": latencia_ms,
        }
        uso = getattr(respuesta, "usage", None)
        if uso is not None:
            tokens_entrada = getattr(uso, "prompt_tokens", None)
            tokens_salida = getattr(uso, "completion_tokens", None)
            if tokens_entrada is not None:
                extra["tokens_entrada"] = tokens_entrada
            if tokens_salida is not None:
                extra["tokens_salida"] = tokens_salida
        logger.info("llamada_modelo", extra=extra)

        if not getattr(respuesta, "choices", None):
            error = RespuestaInvalida(
                "El modelo devolvió una respuesta sin opciones."
            )
            logger.error(
                "respuesta_invalida",
                extra={
                    **contexto,
                    "intento": intento,
                    "error": type(error).__name__,
                },
            )
            raise error
        return respuesta

    error = ModeloNoDisponible(
        f"El modelo no estuvo disponible después de {config.max_intentos} intentos."
    )
    logger.error(
        "modelo_no_disponible",
        extra={"error": type(error).__name__, **contexto},
    )
    raise error