"""Repositorio de paquetes y su relación con destinos."""

from datetime import date
from decimal import Decimal

from peewee import fn

from datos.conexion import base_datos
from datos.modelos.destino import Destino
from datos.modelos.paquete import Paquete
from datos.modelos.paquete_destino import PaqueteDestino
from datos.repositorios.repositorio_base import RepositorioBase


class RepositorioPaquete(RepositorioBase[Paquete]):
    """Acceso a datos de paquetes."""

    def crear_paquete(
        self,
        nombre: str,
        fecha_inicio: date,
        fecha_fin: date,
        cupos: int,
        costo_total: Decimal,
        destinos_ids: list[int],
    ) -> Paquete:
        """Crea un paquete y sus destinos dentro de una transacción."""
        with base_datos.atomic():
            paquete = Paquete.create(
                nombre=nombre,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                cupos=cupos,
                costo_total=costo_total,
            )
            if destinos_ids:
                PaqueteDestino.insert_many(
                    [
                        {'paquete': paquete.id, 'destino': destino_id}
                        for destino_id in destinos_ids
                    ]
                ).execute()
        return paquete

    def obtener(self, id_entidad: int) -> Paquete | None:
        """Obtiene un paquete por su id, sin sus destinos."""
        return Paquete.get_or_none(Paquete.id == id_entidad)

    def obtener_con_destinos(
        self, id_paquete: int
    ) -> tuple[Paquete, list[Destino]] | None:
        """Obtiene un paquete con sus destinos, o None si no existe."""
        paquete = Paquete.get_or_none(Paquete.id == id_paquete)
        if paquete is None:
            return None

        destinos = list(
            Destino.select()
            .join(PaqueteDestino)
            .where(PaqueteDestino.paquete == id_paquete)
            .order_by(Destino.nombre)
        )
        return paquete, destinos

    def listar(self) -> list[Paquete]:
        """Lista todos los paquetes ordenados por fecha de inicio."""
        return list(Paquete.select().order_by(Paquete.fecha_inicio))

    def listar_con_cupos(self) -> list[Paquete]:
        """Lista los paquetes que aún tienen cupos disponibles."""
        return list(
            Paquete.select()
            .where(Paquete.cupos > 0)
            .order_by(Paquete.fecha_inicio)
        )

    def listar_nombres_destinos(self, paquetes_ids: list[int]) -> dict[int, list[str]]:
        """Devuelve los nombres de los destinos de varios paquetes en una sola consulta."""
        if not paquetes_ids:
            return {}
        filas = (
            PaqueteDestino.select(
                PaqueteDestino.paquete.alias('paquete_id'),
                Destino.nombre.alias('destino_nombre'),
            )
            .join(Destino, on=(PaqueteDestino.destino == Destino.id))
            .where(PaqueteDestino.paquete.in_(paquetes_ids))
            .order_by(Destino.nombre)
            .dicts()
        )
        resultado: dict[int, list[str]] = {}
        for fila in filas:
            resultado.setdefault(fila['paquete_id'], []).append(
                fila['destino_nombre']
            )
        return resultado

    def recalcular_costos_por_destino(self, id_destino: int) -> int:
        """Recalcula el costo_total de los paquetes que incluyen el destino."""
        paquetes_ids = [
            fila.paquete_id
            for fila in PaqueteDestino.select().where(
                PaqueteDestino.destino == id_destino
            )
        ]
        for id_paquete in paquetes_ids:
            total = (
                Destino.select(fn.SUM(Destino.costo_base))
                .join(PaqueteDestino)
                .where(PaqueteDestino.paquete == id_paquete)
                .scalar()
            )
            Paquete.update(costo_total=total).where(
                Paquete.id == id_paquete
            ).execute()
        return len(paquetes_ids)

    def actualizar_paquete(
        self,
        id_paquete: int,
        nombre: str,
        fecha_inicio: date,
        fecha_fin: date,
        cupos: int,
        costo_total: Decimal,
        destinos_ids: list[int] | None = None,
    ) -> Paquete | None:
        """Actualiza un paquete y, si se indican, reemplaza sus destinos."""
        with base_datos.atomic():
            paquete = Paquete.get_or_none(Paquete.id == id_paquete)
            if paquete is None:
                return None

            paquete.nombre = nombre
            paquete.fecha_inicio = fecha_inicio
            paquete.fecha_fin = fecha_fin
            paquete.cupos = cupos
            paquete.costo_total = costo_total
            paquete.save()

            if destinos_ids is not None:
                PaqueteDestino.delete().where(
                    PaqueteDestino.paquete == id_paquete
                ).execute()
                if destinos_ids:
                    PaqueteDestino.insert_many(
                        [
                            {'paquete': id_paquete, 'destino': destino_id}
                            for destino_id in destinos_ids
                        ]
                    ).execute()
        return paquete

    def actualizar_costo_total(
        self, id_paquete: int, costo_total: Decimal
    ) -> Paquete | None:
        """Actualiza solo el costo_total de un paquete y devuelve el registro."""
        paquete = Paquete.get_or_none(Paquete.id == id_paquete)
        if paquete is None:
            return None
        paquete.costo_total = costo_total
        paquete.save(only=[Paquete.costo_total])
        return paquete

    def eliminar(self, id_entidad: int) -> bool:
        """Elimina un paquete y devuelve True si existía."""
        return Paquete.delete().where(Paquete.id == id_entidad).execute() > 0

    def obtener_para_actualizar(self, id_paquete: int) -> Paquete | None:
        """Lee un paquete con bloqueo de fila; debe usarse dentro de una transacción."""
        return (
            Paquete.select()
            .where(Paquete.id == id_paquete)
            .for_update()
            .first()
        )

    def ajustar_cupos(self, id_paquete: int, cantidad: int) -> bool:
        """Suma (positivo) o resta (negativo) cupos de forma atómica."""
        return (
            Paquete.update(cupos=Paquete.cupos + cantidad)
            .where(Paquete.id == id_paquete)
            .execute()
            > 0
        )
