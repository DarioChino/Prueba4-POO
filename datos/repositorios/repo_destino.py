"""Repositorio de destinos."""

from decimal import Decimal

from datos.modelos.destino import Destino
from datos.repositorios.repositorio_base import RepositorioBase


class RepositorioDestino(RepositorioBase[Destino]):
    """Acceso a datos de destinos."""

    _COLUMNAS_LISTADO = (
        Destino.id,
        Destino.nombre,
        Destino.pais,
        Destino.costo_base,
        Destino.activo,
    )

    def crear_destino(
        self,
        nombre: str,
        pais: str,
        descripcion: str | None,
        costo_base: Decimal,
        activo: bool = True,
    ) -> Destino:
        """Crea un destino y devuelve el registro."""
        return Destino.create(
            nombre=nombre,
            pais=pais,
            descripcion=descripcion,
            costo_base=costo_base,
            activo=activo,
        )

    def obtener(self, id_entidad: int) -> Destino | None:
        """Obtiene un destino por su id."""
        return Destino.get_or_none(Destino.id == id_entidad)

    def listar(self) -> list[Destino]:
        """Lista todos los destinos ordenados por nombre, sin la descripción."""
        return list(
            Destino.select(*self._COLUMNAS_LISTADO).order_by(Destino.nombre)
        )

    def listar_activos(self) -> list[Destino]:
        """Lista los destinos activos ordenados por nombre, sin la descripción."""
        return list(
            Destino.select(*self._COLUMNAS_LISTADO)
            .where(Destino.activo == True)
            .order_by(Destino.nombre)
        )

    def actualizar_destino(
        self,
        id_destino: int,
        nombre: str,
        pais: str,
        descripcion: str | None,
        costo_base: Decimal,
        activo: bool,
    ) -> Destino | None:
        """Actualiza un destino y devuelve el registro, o None si no existe."""
        destino = Destino.get_or_none(Destino.id == id_destino)
        if destino is None:
            return None

        destino.nombre = nombre
        destino.pais = pais
        destino.descripcion = descripcion
        destino.costo_base = costo_base
        destino.activo = activo
        destino.save()
        return destino

    def eliminar(self, id_entidad: int) -> bool:
        """Elimina un destino y devuelve True si existía."""
        return Destino.delete().where(Destino.id == id_entidad).execute() > 0
