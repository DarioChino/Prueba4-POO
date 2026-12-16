"""Configuración común de las pruebas."""

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from datos.conexion import base_datos


class _RollbackPrueba(Exception):
    """Señal interna para deshacer la transacción de una prueba de integración."""


@pytest.fixture
def bd():
    """Abre MySQL dentro de una transacción y la deshace al terminar la prueba."""
    base_datos.connect(reuse_if_open=True)
    try:
        with base_datos.atomic():
            yield base_datos
            raise _RollbackPrueba
    except _RollbackPrueba:
        pass
    finally:
        if not base_datos.is_closed():
            base_datos.close()
