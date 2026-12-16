"""Contrato común de los repositorios."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar('T')


class RepositorioBase(ABC, Generic[T]):
    """Define las operaciones CRUD que todo repositorio debe implementar."""

    @abstractmethod
    def obtener(self, id_entidad: int) -> T | None:
        """Obtiene una entidad por su id."""

    @abstractmethod
    def listar(self) -> list[T]:
        """Lista todas las entidades."""

    @abstractmethod
    def eliminar(self, id_entidad: int) -> bool:
        """Elimina una entidad y devuelve True si existía."""
