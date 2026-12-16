"""Base común de los servicios de negocio."""

from negocio.errores import ErrorAutorizacion
from negocio.sesion import SesionUsuario


class ServicioBase:
    """Comportamiento compartido por los servicios."""

    def _exigir_admin(self, sesion: SesionUsuario) -> None:
        """Rechaza la operación si la sesión no es de administrador."""
        if not sesion.es_admin:
            raise ErrorAutorizacion('Se requiere rol de administrador.')
