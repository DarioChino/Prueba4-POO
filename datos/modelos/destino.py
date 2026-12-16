"""Modelo de la tabla destinos."""

from peewee import AutoField, BooleanField, CharField, DecimalField, TextField

from datos.modelos.base_modelo import BaseModel


class Destino(BaseModel):
    """Destino turístico ofrecido por la agencia."""

    id = AutoField()
    nombre = CharField(max_length=100)
    pais = CharField(max_length=60)
    descripcion = TextField(null=True)
    costo_base = DecimalField(max_digits=10, decimal_places=2)
    activo = BooleanField(default=True)

    class Meta:
        table_name = 'destinos'
