"""Pruebas unitarias de validaciones de destino, paquete y menú."""

from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from negocio.errores import ErrorValidacion
from negocio.servicio_destino import ServicioDestino
from negocio.servicio_paquete import ServicioPaquete
from presentacion.menu import MenuConsola


class RepositorioDestinoFalso:
    def __init__(self, destinos):
        self.destinos = destinos

    def obtener(self, id_entidad):
        return self.destinos.get(id_entidad)


def test_destino_valido_normaliza_campos():
    resultado = ServicioDestino._validar_destino(
        '  Torres del Paine ', ' Chile ', '  Lagos y glaciares  ', Decimal('180000')
    )
    assert resultado == ('Torres del Paine', 'Chile', 'Lagos y glaciares')
    assert ServicioDestino._validar_destino(
        'Destino', 'Chile', '   ', Decimal('10')
    ) == ('Destino', 'Chile', None)


@pytest.mark.parametrize(
    ('nombre', 'pais', 'descripcion', 'costo', 'mensaje'),
    [
        ('   ', 'Chile', None, Decimal('10'), 'nombre del destino'),
        ('x' * 101, 'Chile', None, Decimal('10'), '100 caracteres'),
        ('Destino', '  ', None, Decimal('10'), 'país del destino'),
        ('Destino', 'x' * 61, None, Decimal('10'), '60 caracteres'),
        ('Destino', 'Chile', 'x' * 501, Decimal('10'), '500 caracteres'),
        ('Destino', 'Chile', None, Decimal('0'), 'mayor que 0'),
        ('Destino', 'Chile', None, Decimal('-5'), 'mayor que 0'),
        ('Destino', 'Chile', None, Decimal('NaN'), 'finito'),
        ('Destino', 'Chile', None, Decimal('Infinity'), 'finito'),
        ('Destino', 'Chile', None, Decimal('-Infinity'), 'finito'),
        ('Destino', 'Chile', None, Decimal('100000000'), '99999999.99'),
    ],
)
def test_destino_rechaza_datos_invalidos(nombre, pais, descripcion, costo, mensaje):
    with pytest.raises(ErrorValidacion, match=mensaje):
        ServicioDestino._validar_destino(nombre, pais, descripcion, costo)


def test_paquete_valida_nombre_fechas_y_cupos():
    hoy = date.today()
    assert ServicioPaquete._validar_datos_paquete(
        '  Chile Andino ', hoy + timedelta(days=1), hoy + timedelta(days=5), 10
    ) == 'Chile Andino'

    with pytest.raises(ErrorValidacion, match='nombre del paquete'):
        ServicioPaquete._validar_datos_paquete('  ', hoy, hoy, 1)
    with pytest.raises(ErrorValidacion, match='100 caracteres'):
        ServicioPaquete._validar_datos_paquete('x' * 101, hoy, hoy, 1)
    with pytest.raises(ErrorValidacion, match='fecha de fin'):
        ServicioPaquete._validar_datos_paquete(
            'Paquete', hoy + timedelta(days=2), hoy + timedelta(days=1), 1
        )
    with pytest.raises(ErrorValidacion, match='fecha de inicio'):
        ServicioPaquete._validar_datos_paquete(
            'Paquete', hoy - timedelta(days=1), hoy + timedelta(days=1), 1
        )
    with pytest.raises(ErrorValidacion, match='negativos'):
        ServicioPaquete._validar_datos_paquete('Paquete', hoy, hoy, -1)


def test_paquete_valida_destinos_y_calcula_costo():
    activo = SimpleNamespace(activo=True, costo_base=Decimal('100.50'))
    otro = SimpleNamespace(activo=True, costo_base=Decimal('50.25'))
    inactivo = SimpleNamespace(activo=False, costo_base=Decimal('10'))
    repositorio_destino = RepositorioDestinoFalso(
        {1: activo, 2: otro, 3: inactivo}
    )
    servicio = ServicioPaquete(SimpleNamespace(), repositorio_destino)

    destinos = servicio._validar_destinos([1, 2])
    assert servicio._calcular_costo_total(destinos) == Decimal('150.75')

    with pytest.raises(ErrorValidacion, match='al menos un destino'):
        servicio._validar_destinos([])
    with pytest.raises(ErrorValidacion, match='repetidos'):
        servicio._validar_destinos([1, 1])
    with pytest.raises(ErrorValidacion, match='no existen o están inactivos'):
        servicio._validar_destinos([1, 3])
    with pytest.raises(ErrorValidacion, match='no existen o están inactivos'):
        servicio._validar_destinos([1, 99])
    with pytest.raises(ErrorValidacion, match='mayor que 0'):
        servicio._calcular_costo_total([SimpleNamespace(costo_base=Decimal('0'))])


def test_menu_lee_decimales_finitos(monkeypatch):
    monkeypatch.setattr('builtins.input', lambda _: ' 1250.50 ')
    assert MenuConsola._leer_decimal('Monto: ') == Decimal('1250.50')

    for entrada in ('abc', 'NaN', 'Infinity', '-Infinity', 'sNaN'):
        monkeypatch.setattr('builtins.input', lambda _, valor=entrada: valor)
        assert MenuConsola._leer_decimal('Monto: ') is None


def test_menu_confirma_antes_de_cancelar_reserva(monkeypatch, capsys):
    class ServicioReservaFalso:
        def __init__(self):
            self.canceladas = []

        def cancelar_reserva(self, sesion, reserva_id):
            self.canceladas.append(reserva_id)
            return SimpleNamespace(id=reserva_id, estado='cancelada')

    servicio = ServicioReservaFalso()
    menu = MenuConsola(
        servicio_usuario=SimpleNamespace(),
        servicio_destino=SimpleNamespace(),
        servicio_paquete=SimpleNamespace(),
        servicio_reserva=servicio,
    )

    respuestas = iter(['7', 'n'])
    monkeypatch.setattr('builtins.input', lambda _: next(respuestas))
    menu._accion_cancelar(SimpleNamespace())
    assert servicio.canceladas == []
    assert 'Operación cancelada.' in capsys.readouterr().out

    respuestas = iter(['7', 's'])
    monkeypatch.setattr('builtins.input', lambda _: next(respuestas))
    menu._accion_cancelar(SimpleNamespace())
    assert servicio.canceladas == [7]


def test_menu_admin_permite_cancelar_reserva(monkeypatch):
    class ServicioReservaFalso:
        def __init__(self):
            self.canceladas = []

        def cancelar_reserva(self, sesion, reserva_id):
            self.canceladas.append(reserva_id)
            return SimpleNamespace(id=reserva_id, estado='cancelada')

    servicio = ServicioReservaFalso()
    menu = MenuConsola(
        servicio_usuario=SimpleNamespace(),
        servicio_destino=SimpleNamespace(),
        servicio_paquete=SimpleNamespace(),
        servicio_reserva=servicio,
    )

    respuestas = iter(['4', '12', 's', '5'])
    monkeypatch.setattr('builtins.input', lambda _: next(respuestas))
    menu._menu_admin(SimpleNamespace(es_admin=True))
    assert servicio.canceladas == [12]


def test_menu_modificar_paquete_conserva_o_cambia_destinos(monkeypatch):
    class ServicioPaqueteFalso:
        def __init__(self):
            self.llamadas = []

        def modificar_paquete(
            self, sesion, id_paquete, nombre, fecha_inicio, fecha_fin, cupos, destinos_ids=None
        ):
            self.llamadas.append((id_paquete, nombre, fecha_inicio, fecha_fin, cupos, destinos_ids))
            return SimpleNamespace(nombre=nombre, costo_total=Decimal('100000'))

    servicio = ServicioPaqueteFalso()
    menu = MenuConsola(
        servicio_usuario=SimpleNamespace(),
        servicio_destino=SimpleNamespace(),
        servicio_paquete=servicio,
        servicio_reserva=SimpleNamespace(),
    )

    respuestas = iter(['3', 'Ruta Sur', '2026-12-20', '2026-12-25', '5', ''])
    monkeypatch.setattr('builtins.input', lambda _: next(respuestas))
    menu._accion_modificar_paquete(SimpleNamespace(es_admin=True))

    respuestas = iter(['3', 'Ruta Norte', '2026-12-21', '2026-12-26', '8', '1, 2'])
    monkeypatch.setattr('builtins.input', lambda _: next(respuestas))
    menu._accion_modificar_paquete(SimpleNamespace(es_admin=True))

    assert servicio.llamadas[0][-1] is None
    assert servicio.llamadas[1][-1] == [1, 2]
