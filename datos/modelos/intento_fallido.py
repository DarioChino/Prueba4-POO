"""Modelo de la tabla intentos_fallidos."""

from peewee import CharField, DateTimeField, IntegerField

from datos.modelos.base_modelo import BaseModel


class IntentoFallido(BaseModel):
    """Estado persistente de los intentos fallidos por correo."""

    correo = CharField(max_length=100, primary_key=True)
    fallos = IntegerField(default=0)
    bloqueado_hasta = DateTimeField(null=True, default=None)

    class Meta:
        table_name = 'intentos_fallidos'
