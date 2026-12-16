"""Modelo base compartido por todas las entidades."""

from peewee import Model

from datos.conexion import base_datos


class BaseModel(Model):
    """Modelo del que heredan las tablas del sistema."""

    class Meta:
        database = base_datos
