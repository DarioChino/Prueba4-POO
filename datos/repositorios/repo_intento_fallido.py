"""Repositorio de intentos fallidos de inicio de sesión."""

from datetime import datetime

from datos.modelos.intento_fallido import IntentoFallido


class RepositorioIntentoFallido:
    """Acceso al estado de bloqueo de inicio de sesión por correo."""

    def obtener(self, correo: str) -> IntentoFallido | None:
        """Devuelve el estado guardado del correo, o None si no tiene fallos."""
        return IntentoFallido.get_or_none(IntentoFallido.correo == correo)

    def guardar_fallo(
        self, correo: str, fallos: int, bloqueado_hasta: datetime | None
    ) -> IntentoFallido:
        """Guarda el total de fallos y, si corresponde, el fin del bloqueo."""
        intento = self.obtener(correo)
        if intento is None:
            return IntentoFallido.create(
                correo=correo,
                fallos=fallos,
                bloqueado_hasta=bloqueado_hasta,
            )
        intento.fallos = fallos
        intento.bloqueado_hasta = bloqueado_hasta
        intento.save()
        return intento

    def reiniciar(self, correo: str) -> None:
        """Borra el estado del correo tras un inicio correcto o un bloqueo vencido."""
        IntentoFallido.delete().where(IntentoFallido.correo == correo).execute()
