"""Modelo de la tabla paquetes."""

from peewee import AutoField, CharField, DateField, DecimalField, IntegerField

from datos.modelos.base_modelo import BaseModel


class Paquete(BaseModel):
    """Paquete de viaje con fechas, cupos y costo total."""

    id = AutoField()
    nombre = CharField(max_length=100)
    fecha_inicio = DateField()
    fecha_fin = DateField()
    cupos = IntegerField()
    costo_total = DecimalField(max_digits=10, decimal_places=2)

    def tiene_cupos(self) -> bool:
        """Indica si quedan cupos disponibles."""
        return self.cupos > 0

    class Meta:
        table_name = 'paquetes'
