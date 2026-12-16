"""Excepciones propias de la capa de negocio."""


class ErrorValidacion(Exception):
    """Datos de entrada inválidos."""


class ErrorAutenticacion(Exception):
    """Credenciales inválidas."""


class ErrorAutorizacion(Exception):
    """El usuario no tiene permisos para la operación."""
