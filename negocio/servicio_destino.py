"""Servicio de destinos con control de acceso y validaciones."""

from decimal import Decimal

from peewee import IntegrityError

from datos.conexion import base_datos
from datos.modelos.destino import Destino
from datos.repositorios.repo_destino import RepositorioDestino
from datos.repositorios.repo_paquete import RepositorioPaquete
from negocio.errores import ErrorValidacion
from negocio.servicio_base import ServicioBase
from negocio.sesion import SesionUsuario

_MAX_NOMBRE = 100
_MAX_PAIS = 60
_MAX_DESCRIPCION = 500
_MAX_COSTO = Decimal('99999999.99')


class ServicioDestino(ServicioBase):
    """Operaciones de negocio sobre destinos."""

    def __init__(
        self,
        repositorio_destino: RepositorioDestino,
        repositorio_paquete: RepositorioPaquete,
    ) -> None:
        self._repositorio_destino = repositorio_destino
        self._repositorio_paquete = repositorio_paquete

    @staticmethod
    def _validar_destino(
        nombre: str,
        pais: str,
        descripcion: str | None,
        costo_base: Decimal,
    ) -> tuple[str, str, str | None]:
        """Valida y normaliza los datos del destino; el costo debe ser finito y positivo."""
        nombre = nombre.strip()
        pais = pais.strip()
        if descripcion is not None:
            descripcion = descripcion.strip() or None

        if not nombre:
            raise ErrorValidacion('El nombre del destino no puede estar vacío.')
        if len(nombre) > _MAX_NOMBRE:
            raise ErrorValidacion(
                f'El nombre del destino no puede superar los {_MAX_NOMBRE} caracteres.'
            )
        if not pais:
            raise ErrorValidacion('El país del destino no puede estar vacío.')
        if len(pais) > _MAX_PAIS:
            raise ErrorValidacion(
                f'El país no puede superar los {_MAX_PAIS} caracteres.'
            )
        if descripcion is not None and len(descripcion) > _MAX_DESCRIPCION:
            raise ErrorValidacion(
                f'La descripción no puede superar los {_MAX_DESCRIPCION} caracteres.'
            )
        if not costo_base.is_finite() or costo_base <= 0:
            raise ErrorValidacion('El costo base debe ser un número finito mayor que 0.')
        if costo_base > _MAX_COSTO:
            raise ErrorValidacion('El costo base no puede superar 99999999.99.')

        return nombre, pais, descripcion

    def crear_destino(
        self,
        sesion: SesionUsuario,
        nombre: str,
        pais: str,
        descripcion: str | None,
        costo_base: Decimal,
        activo: bool = True,
    ) -> Destino:
        """Crea un destino; solo administradores."""
        self._exigir_admin(sesion)
        nombre, pais, descripcion = self._validar_destino(
            nombre, pais, descripcion, costo_base
        )
        return self._repositorio_destino.crear_destino(
            nombre, pais, descripcion, costo_base, activo
        )

    def modificar_destino(
        self,
        sesion: SesionUsuario,
        id_destino: int,
        nombre: str,
        pais: str,
        descripcion: str | None,
        costo_base: Decimal,
        activo: bool,
    ) -> Destino:
        """Modifica un destino y recalcula el costo de los paquetes que lo incluyen."""
        self._exigir_admin(sesion)
        nombre, pais, descripcion = self._validar_destino(
            nombre, pais, descripcion, costo_base
        )
        with base_datos.atomic():
            destino = self._repositorio_destino.actualizar_destino(
                id_destino, nombre, pais, descripcion, costo_base, activo
            )
            if destino is None:
                raise ErrorValidacion('El destino no existe.')
            self._repositorio_paquete.recalcular_costos_por_destino(id_destino)
        return destino

    def eliminar_destino(self, sesion: SesionUsuario, id_destino: int) -> None:
        """Elimina un destino; solo administradores."""
        self._exigir_admin(sesion)
        try:
            eliminado = self._repositorio_destino.eliminar(id_destino)
        except IntegrityError as error:
            raise ErrorValidacion(
                'No se puede eliminar el destino porque está asociado a uno o más paquetes.'
            ) from error

        if not eliminado:
            raise ErrorValidacion('El destino no existe.')

    def listar_destinos(self, sesion: SesionUsuario) -> list[Destino]:
        """Lista destinos; los clientes solo ven los activos."""
        if sesion.es_admin:
            return self._repositorio_destino.listar()
        return self._repositorio_destino.listar_activos()

    def obtener_destino(
        self, sesion: SesionUsuario, id_destino: int
    ) -> Destino | None:
        """Obtiene un destino para cualquier usuario con sesión."""
        destino = self._repositorio_destino.obtener(id_destino)
        if destino is not None and not sesion.es_admin and not destino.activo:
            return None
        return destino
