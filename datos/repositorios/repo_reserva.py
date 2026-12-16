"""Repositorio de reservas."""

from datetime import datetime

from datos.modelos.reserva import Reserva
from datos.repositorios.repositorio_base import RepositorioBase


class RepositorioReserva(RepositorioBase[Reserva]):
    """Acceso a datos de reservas."""

    def crear_reserva(
        self,
        usuario_id: int,
        paquete_id: int,
        estado: str = 'pendiente',
    ) -> Reserva:
        """Crea una reserva para un usuario y un paquete."""
        return Reserva.create(
            usuario=usuario_id,
            paquete=paquete_id,
            fecha_reserva=datetime.now(),
            estado=estado,
        )

    def obtener(self, id_entidad: int) -> Reserva | None:
        """Obtiene una reserva por su id."""
        return Reserva.get_or_none(Reserva.id == id_entidad)

    def listar(self) -> list[Reserva]:
        """Lista todas las reservas de la más reciente a la más antigua."""
        return list(Reserva.select().order_by(Reserva.fecha_reserva.desc()))

    def listar_por_usuario(self, usuario_id: int) -> list[Reserva]:
        """Lista el historial de reservas de un usuario, de la más reciente a la más antigua."""
        return list(
            Reserva.select()
            .where(Reserva.usuario == usuario_id)
            .order_by(Reserva.fecha_reserva.desc())
        )

    def eliminar(self, id_entidad: int) -> bool:
        """Elimina una reserva y devuelve True si existía."""
        return Reserva.delete().where(Reserva.id == id_entidad).execute() > 0

    def obtener_para_actualizar(self, id_reserva: int) -> Reserva | None:
        """Lee una reserva con bloqueo de fila; debe usarse dentro de una transacción."""
        return (
            Reserva.select()
            .where(Reserva.id == id_reserva)
            .for_update()
            .first()
        )

    def obtener_activa(self, usuario_id: int, paquete_id: int) -> Reserva | None:
        """Busca una reserva pendiente o confirmada del usuario para el paquete."""
        return (
            Reserva.select()
            .where(
                (Reserva.usuario == usuario_id)
                & (Reserva.paquete == paquete_id)
                & (Reserva.estado.in_(['pendiente', 'confirmada']))
            )
            .first()
        )

    def actualizar_estado(self, id_reserva: int, estado: str) -> Reserva | None:
        """Cambia el estado de una reserva y devuelve el registro, o None si no existe."""
        reserva = Reserva.get_or_none(Reserva.id == id_reserva)
        if reserva is None:
            return None

        reserva.estado = estado
        reserva.save()
        return reserva
