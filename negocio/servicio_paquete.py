"""Servicio de paquetes con control de acceso y validaciones."""

from datetime import date
from decimal import Decimal

from peewee import IntegrityError

from datos.modelos.destino import Destino
from datos.modelos.paquete import Paquete
from datos.repositorios.repo_destino import RepositorioDestino
from datos.repositorios.repo_paquete import RepositorioPaquete
from negocio.errores import ErrorValidacion
from negocio.servicio_base import ServicioBase
from negocio.sesion import SesionUsuario


class ServicioPaquete(ServicioBase):
    """Operaciones de negocio sobre paquetes."""

    _MAX_NOMBRE = 100

    def __init__(
        self,
        repositorio_paquete: RepositorioPaquete,
        repositorio_destino: RepositorioDestino,
    ) -> None:
        self._repositorio_paquete = repositorio_paquete
        self._repositorio_destino = repositorio_destino

    @staticmethod
    def _validar_datos_paquete(
        nombre: str,
        fecha_inicio: date,
        fecha_fin: date,
        cupos: int,
    ) -> str:
        """Valida las reglas comunes de creación y modificación."""
        nombre = nombre.strip()

        if not nombre:
            raise ErrorValidacion('El nombre del paquete no puede estar vacío.')
        if len(nombre) > ServicioPaquete._MAX_NOMBRE:
            raise ErrorValidacion(
                'El nombre del paquete no puede superar los 100 caracteres.'
            )
        if fecha_fin < fecha_inicio:
            raise ErrorValidacion('La fecha de fin no puede ser anterior a la fecha de inicio.')
        if fecha_inicio < date.today():
            raise ErrorValidacion('La fecha de inicio no puede ser anterior a hoy.')
        if cupos < 0:
            raise ErrorValidacion('Los cupos no pueden ser negativos.')

        return nombre

    def _validar_destinos(self, destinos_ids: list[int]) -> list[Destino]:
        """Exige al menos un destino, sin repetidos, existente y activo."""
        if not destinos_ids:
            raise ErrorValidacion('El paquete debe tener al menos un destino.')
        if len(destinos_ids) != len(set(destinos_ids)):
            raise ErrorValidacion('La lista de destinos contiene ids repetidos.')

        destinos = []
        for id_destino in destinos_ids:
            destino = self._repositorio_destino.obtener(id_destino)
            if destino is None or not destino.activo:
                raise ErrorValidacion('Uno o más destinos no existen o están inactivos.')
            destinos.append(destino)
        return destinos

    def _calcular_costo_total(self, destinos: list[Destino]) -> Decimal:
        """Regla de negocio: el costo del paquete es la suma del costo_base de sus destinos."""
        costo_total = sum(
            (destino.costo_base for destino in destinos), Decimal('0')
        )
        if costo_total <= 0:
            raise ErrorValidacion('El costo total debe ser mayor que 0.')
        return costo_total

    def crear_paquete(
        self,
        sesion: SesionUsuario,
        nombre: str,
        fecha_inicio: date,
        fecha_fin: date,
        cupos: int,
        destinos_ids: list[int],
    ) -> Paquete:
        """Crea un paquete; solo administradores."""
        self._exigir_admin(sesion)
        nombre = self._validar_datos_paquete(nombre, fecha_inicio, fecha_fin, cupos)
        destinos = self._validar_destinos(destinos_ids)
        costo_total = self._calcular_costo_total(destinos)
        return self._repositorio_paquete.crear_paquete(
            nombre, fecha_inicio, fecha_fin, cupos, costo_total, destinos_ids
        )

    def modificar_paquete(
        self,
        sesion: SesionUsuario,
        id_paquete: int,
        nombre: str,
        fecha_inicio: date,
        fecha_fin: date,
        cupos: int,
        destinos_ids: list[int] | None = None,
    ) -> Paquete:
        """Modifica un paquete y recalcula su costo; solo administradores.

        Si se indican destinos_ids, reemplaza los destinos del paquete; si no,
        conserva los actuales para recalcular el costo con sus precios vigentes.
        """
        self._exigir_admin(sesion)
        nombre = self._validar_datos_paquete(nombre, fecha_inicio, fecha_fin, cupos)
        if destinos_ids is None:
            detalle = self._repositorio_paquete.obtener_con_destinos(id_paquete)
            if detalle is None:
                raise ErrorValidacion('El paquete no existe.')
            destinos = detalle[1]
        else:
            destinos = self._validar_destinos(destinos_ids)
        costo_total = self._calcular_costo_total(destinos)
        paquete = self._repositorio_paquete.actualizar_paquete(
            id_paquete, nombre, fecha_inicio, fecha_fin, cupos, costo_total,
            destinos_ids,
        )
        if paquete is None:
            raise ErrorValidacion('El paquete no existe.')
        return paquete

    def recalcular_costo(self, sesion: SesionUsuario, id_paquete: int) -> Paquete:
        """Recalcula y guarda solo el costo_total según los destinos actuales."""
        self._exigir_admin(sesion)
        detalle = self._repositorio_paquete.obtener_con_destinos(id_paquete)
        if detalle is None:
            raise ErrorValidacion('El paquete no existe.')
        paquete, destinos = detalle
        costo_total = self._calcular_costo_total(destinos)
        actualizado = self._repositorio_paquete.actualizar_costo_total(
            paquete.id, costo_total
        )
        if actualizado is None:
            raise ErrorValidacion('El paquete no existe.')
        return actualizado

    def eliminar_paquete(self, sesion: SesionUsuario, id_paquete: int) -> None:
        """Elimina un paquete; solo administradores."""
        self._exigir_admin(sesion)
        try:
            eliminado = self._repositorio_paquete.eliminar(id_paquete)
        except IntegrityError as error:
            raise ErrorValidacion(
                'No se puede eliminar el paquete porque tiene reservas asociadas.'
            ) from error

        if not eliminado:
            raise ErrorValidacion('El paquete no existe.')

    def listar_paquetes(self, sesion: SesionUsuario) -> list[Paquete]:
        """Lista paquetes; los clientes solo ven los que tienen cupos."""
        if sesion.es_admin:
            return self._repositorio_paquete.listar()
        return self._repositorio_paquete.listar_con_cupos()

    def listar_paquetes_con_destinos(
        self, sesion: SesionUsuario
    ) -> list[tuple[Paquete, list[str]]]:
        """Lista paquetes visibles con los nombres de sus destinos en dos consultas."""
        paquetes = self.listar_paquetes(sesion)
        nombres = self._repositorio_paquete.listar_nombres_destinos(
            [paquete.id for paquete in paquetes]
        )
        return [(paquete, nombres.get(paquete.id, [])) for paquete in paquetes]

    def obtener_paquete(
        self, sesion: SesionUsuario, id_paquete: int
    ) -> tuple[Paquete, list[Destino]] | None:
        """Obtiene un paquete con sus destinos para cualquier usuario con sesión."""
        resultado = self._repositorio_paquete.obtener_con_destinos(id_paquete)
        if resultado is None:
            return None
        paquete, destinos = resultado
        if not sesion.es_admin and not paquete.tiene_cupos():
            return None
        return paquete, destinos
