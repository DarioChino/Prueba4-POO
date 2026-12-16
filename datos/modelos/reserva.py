"""Modelo de la tabla reservas."""

from peewee import AutoField, CharField, DateTimeField, ForeignKeyField

from datos.modelos.base_modelo import BaseModel
from datos.modelos.paquete import Paquete
from datos.modelos.usuario import Usuario


class Reserva(BaseModel):
    """Reserva de un paquete realizada por un usuario."""

    id = AutoField()
    usuario = ForeignKeyField(Usuario, backref='reservas', on_delete='RESTRICT')
    paquete = ForeignKeyField(Paquete, backref='reservas', on_delete='RESTRICT')
    fecha_reserva = DateTimeField()
    estado = CharField(max_length=20, default='pendiente')

    def esta_activa(self) -> bool:
        """Indica si la reserva sigue pendiente o confirmada."""
        return self.estado in ('pendiente', 'confirmada')

    class Meta:
        table_name = 'reservas'
