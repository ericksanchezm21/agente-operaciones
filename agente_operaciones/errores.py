class ErrorDelModelo(Exception):
    """Base de todos los fallos al hablar con el modelo."""

class ModeloNoDisponible(ErrorDelModelo):
    """El modelo no respondió: red, tiempo agotado, límite de uso o error del servidor."""

class SolicitudRechazada(ErrorDelModelo):
    """El modelo rechazó la solicitud (clave inválida, solicitud mal formada). Repetirla no sirve."""

class RespuestaInvalida(ErrorDelModelo):
    """El modelo respondió, pero la respuesta no tiene la forma esperada."""