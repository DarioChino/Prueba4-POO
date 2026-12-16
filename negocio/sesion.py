"""Sesión autenticada del sistema."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SesionUsuario:
    """Datos mínimos del usuario autenticado; nunca incluye el hash."""

    id: int
    nombre: str
    correo: str
    rol: str

    @property
    def es_admin(self) -> bool:
        """Indica si la sesión tiene rol de administrador."""
        return self.rol == 'admin'
