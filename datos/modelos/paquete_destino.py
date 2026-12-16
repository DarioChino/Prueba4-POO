"""Modelo de la tabla intermedia paquete_destino."""

from peewee import CompositeKey, ForeignKeyField

from datos.modelos.base_modelo import BaseModel
from datos.modelos.destino import Destino
from datos.modelos.paquete import Paquete


class PaqueteDestino(BaseModel):
    """Relación entre un paquete y sus destinos."""

    paquete = ForeignKeyField(Paquete, backref='paquete_destinos', on_delete='CASCADE')
    destino = ForeignKeyField(Destino, backref='paquete_destinos', on_delete='RESTRICT')

    class Meta:
        table_name = 'paquete_destino'
        primary_key = CompositeKey('paquete', 'destino')
