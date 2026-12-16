"""Servicio de reservas: creación, cancelación e historial."""

from datetime import date

from datos.conexion import base_datos
from datos.modelos.reserva import Reserva
from datos.repositorios.repo_paquete import RepositorioPaquete
from datos.repositorios.repo_reserva import RepositorioReserva
from negocio.errores import ErrorAutenticacion, ErrorAutorizacion, ErrorValidacion
from negocio.servicio_base import ServicioBase
from negocio.sesion import SesionUsuario

_MENSAJE_SIN_PERMISO = 'No tiene permiso para acceder a esta reserva.'


class ServicioReserva(ServicioBase):
    """Operaciones de negocio sobre reservas."""

    def __init__(
        self,
        repositorio_reserva: RepositorioReserva,
        repositorio_paquete: RepositorioPaquete,
    ) -> None:
        self._repositorio_reserva = repositorio_reserva
        self._repositorio_paquete = repositorio_paquete

    @staticmethod
    def _usuario_id(sesion: SesionUsuario) -> int:
        """Obtiene el id de la sesión o rechaza una sesión inválida."""
        if not isinstance(sesion.id, int):
            raise ErrorAutenticacion('Sesión inválida.')
        return sesion.id

    def reservar_paquete(
        self, sesion: SesionUsuario, paquete_id: int
    ) -> Reserva:
        """Reserva un cupo del paquete para el usuario de la sesión."""
        usuario_id = self._usuario_id(sesion)

        with base_datos.atomic():
            paquete = self._repositorio_paquete.obtener_para_actualizar(paquete_id)
            if paquete is None:
                raise ErrorValidacion('El paquete no existe.')
            if not paquete.tiene_cupos():
                raise ErrorValidacion('El paquete no tiene cupos disponibles.')
            if paquete.fecha_inicio < date.today():
                raise ErrorValidacion('El paquete ya comenzó; no se puede reservar.')

            if self._repositorio_reserva.obtener_activa(
                usuario_id, paquete_id
            ) is not None:
                raise ErrorValidacion('Ya tienes una reserva activa para este paquete.')

            self._repositorio_paquete.ajustar_cupos(paquete_id, -1)
            return self._repositorio_reserva.crear_reserva(
                usuario_id, paquete_id, 'pendiente'
            )

    def cancelar_reserva(
        self, sesion: SesionUsuario, reserva_id: int
    ) -> Reserva:
        """Cancela una reserva del propio usuario o de cualquier usuario si es admin."""
        usuario_id = self._usuario_id(sesion)

        with base_datos.atomic():
            reserva = self._repositorio_reserva.obtener_para_actualizar(reserva_id)
            if reserva is None:
                raise ErrorValidacion('La reserva no existe.')

            if not sesion.es_admin and reserva.usuario_id != usuario_id:
                raise ErrorAutorizacion(_MENSAJE_SIN_PERMISO)

            if not reserva.esta_activa():
                raise ErrorValidacion('La reserva ya está cancelada.')

            if self._repositorio_paquete.obtener_para_actualizar(
                reserva.paquete_id
            ) is None:
                raise ErrorValidacion('El paquete asociado no existe.')

            self._repositorio_paquete.ajustar_cupos(reserva.paquete_id, 1)
            return self._repositorio_reserva.actualizar_estado(
                reserva_id, 'cancelada'
            )

    def historial_reservas(
        self, sesion: SesionUsuario, usuario_id: int | None = None
    ) -> list[Reserva]:
        """Devuelve el historial propio; un admin puede consultar el de otro usuario."""
        usuario_sesion = self._usuario_id(sesion)

        if sesion.es_admin:
            objetivo = usuario_id if usuario_id is not None else usuario_sesion
        else:
            if usuario_id is not None and usuario_id != usuario_sesion:
                raise ErrorAutorizacion(_MENSAJE_SIN_PERMISO)
            objetivo = usuario_sesion

        return self._repositorio_reserva.listar_por_usuario(objetivo)
