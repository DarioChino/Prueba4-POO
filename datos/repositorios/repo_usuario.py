"""Repositorio de usuarios."""

from datetime import datetime

from datos.modelos.usuario import Usuario
from datos.repositorios.repositorio_base import RepositorioBase


class RepositorioUsuario(RepositorioBase[Usuario]):
    """Acceso a datos de usuarios."""

    def crear_usuario(
        self,
        nombre: str,
        correo: str,
        password_hash: str,
        rol: str = 'cliente',
    ) -> Usuario:
        """Crea un usuario con el hash de contraseña ya calculado."""
        return Usuario.create(
            nombre=nombre,
            correo=correo,
            password_hash=password_hash,
            rol=rol,
            fecha_registro=datetime.now(),
        )

    def obtener(self, id_entidad: int) -> Usuario | None:
        """Obtiene un usuario por su id."""
        return Usuario.get_or_none(Usuario.id == id_entidad)

    def obtener_por_correo(self, correo: str) -> Usuario | None:
        """Obtiene un usuario por su correo."""
        return Usuario.get_or_none(Usuario.correo == correo)

    def listar(self) -> list[Usuario]:
        """Lista los usuarios sin incluir el hash de la contraseña."""
        return list(
            Usuario.select(
                Usuario.id,
                Usuario.nombre,
                Usuario.correo,
                Usuario.rol,
                Usuario.fecha_registro,
            ).order_by(Usuario.nombre)
        )

    def eliminar(self, id_entidad: int) -> bool:
        """Elimina un usuario y devuelve True si existía."""
        return Usuario.delete().where(Usuario.id == id_entidad).execute() > 0
