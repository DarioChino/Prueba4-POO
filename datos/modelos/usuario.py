"""Modelo de la tabla usuarios."""

from peewee import AutoField, CharField, DateTimeField

from datos.modelos.base_modelo import BaseModel


class Usuario(BaseModel):
    """Usuario registrado en la aplicación."""

    id = AutoField()
    nombre = CharField(max_length=100)
    correo = CharField(max_length=100, unique=True)
    password_hash = CharField(max_length=255)
    rol = CharField(max_length=20, default='cliente')
    fecha_registro = DateTimeField()

    def es_admin(self) -> bool:
        """Indica si el usuario tiene rol de administrador."""
        return self.rol == 'admin'

    class Meta:
        table_name = 'usuarios'
