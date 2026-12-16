"""Pruebas de integración contra MySQL dentro de transacciones con reversa."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from datos.modelos.usuario import Usuario
from datos.repositorios.repo_destino import RepositorioDestino
from datos.repositorios.repo_intento_fallido import RepositorioIntentoFallido
from datos.repositorios.repo_paquete import RepositorioPaquete
from datos.repositorios.repo_reserva import RepositorioReserva
from datos.repositorios.repo_usuario import RepositorioUsuario
from negocio.errores import ErrorAutenticacion, ErrorAutorizacion, ErrorValidacion
from negocio.servicio_destino import ServicioDestino
from negocio.servicio_paquete import ServicioPaquete
from negocio.servicio_reserva import ServicioReserva
from negocio.servicio_usuario import ServicioUsuario
from negocio.sesion import SesionUsuario


class RelojFalso:
    def __init__(self, ahora: datetime) -> None:
        self.ahora = ahora

    def __call__(self) -> datetime:
        return self.ahora

    def avanzar(self, **kwargs) -> None:
        self.ahora += timedelta(**kwargs)


def sesion_admin() -> SesionUsuario:
    return SesionUsuario(
        id=0, nombre='Admin Prueba', correo='admin@prueba.cl', rol='admin'
    )


def sufijo() -> str:
    return uuid4().hex[:10]


def crear_servicios():
    repo_destino = RepositorioDestino()
    repo_paquete = RepositorioPaquete()
    repo_reserva = RepositorioReserva()
    repo_usuario = RepositorioUsuario()
    repo_intento = RepositorioIntentoFallido()
    return {
        'destino': ServicioDestino(repo_destino, repo_paquete),
        'paquete': ServicioPaquete(repo_paquete, repo_destino),
        'reserva': ServicioReserva(repo_reserva, repo_paquete),
        'usuario': ServicioUsuario(repo_usuario, repo_intento),
        'repo_destino': repo_destino,
        'repo_paquete': repo_paquete,
        'repo_reserva': repo_reserva,
        'repo_usuario': repo_usuario,
        'repo_intento': repo_intento,
    }


def crear_destino(servicios, nombre, costo, activo=True):
    return servicios['destino'].crear_destino(
        sesion_admin(), nombre, 'Chile', 'Descripción de prueba',
        Decimal(costo), activo,
    )


def crear_paquete(servicios, nombre, destinos_ids, cupos=3):
    hoy = date.today()
    return servicios['paquete'].crear_paquete(
        sesion_admin(), nombre, hoy + timedelta(days=1),
        hoy + timedelta(days=5), cupos, destinos_ids,
    )


def test_crud_recalculo_automatico_y_rnf10(bd):
    servicios = crear_servicios()
    token = sufijo()
    destino_uno = crear_destino(servicios, f'Destino A {token}', '100000')
    destino_dos = crear_destino(servicios, f'Destino B {token}', '50000')
    destino_inactivo = crear_destino(
        servicios, f'Destino Inactivo {token}', '70000', activo=False
    )
    paquete = crear_paquete(
        servicios, f'Paquete {token}', [destino_uno.id, destino_dos.id], cupos=3
    )
    assert paquete.costo_total == Decimal('150000.00')

    servicios['destino'].modificar_destino(
        sesion_admin(), destino_uno.id, destino_uno.nombre, 'Chile',
        'Nueva descripción', Decimal('120000'), True,
    )
    assert servicios['repo_paquete'].obtener(paquete.id).costo_total == Decimal(
        '170000.00'
    )

    servicios['destino'].modificar_destino(
        sesion_admin(), destino_inactivo.id, destino_inactivo.nombre, 'Chile',
        None, Decimal('80000'), False,
    )
    assert servicios['repo_paquete'].obtener(paquete.id).costo_total == Decimal(
        '170000.00'
    )

    listado = servicios['paquete'].listar_paquetes_con_destinos(sesion_admin())
    encontrado = [nombres for p, nombres in listado if p.id == paquete.id]
    assert encontrado == [[destino_uno.nombre, destino_dos.nombre]]

    cliente = SesionUsuario(id=1, nombre='Cliente', correo='c@x.cl', rol='cliente')
    ids_visibles = [
        destino.id for destino in servicios['destino'].listar_destinos(cliente)
    ]
    assert destino_uno.id in ids_visibles
    assert destino_inactivo.id not in ids_visibles
    assert servicios['destino'].obtener_destino(cliente, destino_inactivo.id) is None
    assert servicios['destino'].obtener_destino(
        sesion_admin(), destino_inactivo.id
    ) is not None

    paquete_sin_cupos = crear_paquete(
        servicios, f'Paquete Agotado {token}', [destino_uno.id], cupos=0
    )
    ids_paquetes_cliente = [
        p.id for p in servicios['paquete'].listar_paquetes(cliente)
    ]
    assert paquete.id in ids_paquetes_cliente
    assert paquete_sin_cupos.id not in ids_paquetes_cliente
    assert servicios['paquete'].obtener_paquete(
        cliente, paquete_sin_cupos.id
    ) is None


def test_flujo_reserva_cancelacion_historial_y_permisos(bd):
    servicios = crear_servicios()
    token = sufijo()
    destino = crear_destino(servicios, f'Destino {token}', '200000')
    paquete = crear_paquete(servicios, f'Paquete {token}', [destino.id], cupos=2)

    sesion_uno = servicios['usuario'].registrar_usuario(
        'Cliente Uno', f'uno_{token}@viajes.cl', 'ClaveSegura1'
    )
    sesion_dos = servicios['usuario'].registrar_usuario(
        'Cliente Dos', f'dos_{token}@viajes.cl', 'ClaveSegura1'
    )
    sesion_uno = servicios['usuario'].iniciar_sesion(
        f'uno_{token}@viajes.cl', 'ClaveSegura1'
    )
    sesion_dos = servicios['usuario'].iniciar_sesion(
        f'dos_{token}@viajes.cl', 'ClaveSegura1'
    )

    reserva = servicios['reserva'].reservar_paquete(sesion_uno, paquete.id)
    assert reserva.estado == 'pendiente'
    assert servicios['repo_paquete'].obtener(paquete.id).cupos == 1

    with pytest.raises(ErrorValidacion, match='reserva activa'):
        servicios['reserva'].reservar_paquete(sesion_uno, paquete.id)

    reserva_dos = servicios['reserva'].reservar_paquete(sesion_dos, paquete.id)
    assert servicios['repo_paquete'].obtener(paquete.id).cupos == 0
    with pytest.raises(ErrorValidacion, match='no tiene cupos'):
        servicios['reserva'].reservar_paquete(sesion_uno, paquete.id)

    with pytest.raises(ErrorAutorizacion, match='No tiene permiso'):
        servicios['reserva'].cancelar_reserva(sesion_dos, reserva.id)
    with pytest.raises(ErrorAutorizacion, match='No tiene permiso'):
        servicios['reserva'].historial_reservas(sesion_dos, sesion_uno.id)

    historial_admin = servicios['reserva'].historial_reservas(
        sesion_admin(), sesion_uno.id
    )
    assert [r.id for r in historial_admin] == [reserva.id]
    cancelada = servicios['reserva'].cancelar_reserva(sesion_admin(), reserva.id)
    assert cancelada.estado == 'cancelada'
    assert servicios['repo_paquete'].obtener(paquete.id).cupos == 1
    with pytest.raises(ErrorValidacion, match='ya está cancelada'):
        servicios['reserva'].cancelar_reserva(sesion_uno, reserva.id)

    nueva = servicios['reserva'].reservar_paquete(sesion_uno, paquete.id)
    assert nueva.id != reserva.id
    assert nueva.estado == 'pendiente'

    with pytest.raises(ErrorAutorizacion, match='rol de administrador'):
        servicios['destino'].crear_destino(
            sesion_uno, 'Prohibido', 'Chile', None, Decimal('10')
        )
    with pytest.raises(ErrorAutorizacion, match='rol de administrador'):
        servicios['destino'].modificar_destino(
            sesion_uno, destino.id, 'X', 'Chile', None, Decimal('10'), True
        )
    with pytest.raises(ErrorAutorizacion, match='rol de administrador'):
        servicios['destino'].eliminar_destino(sesion_uno, destino.id)
    with pytest.raises(ErrorAutorizacion, match='rol de administrador'):
        servicios['paquete'].crear_paquete(
            sesion_uno, 'X', date.today(), date.today(), 1, [destino.id]
        )
    with pytest.raises(ErrorAutorizacion, match='rol de administrador'):
        servicios['paquete'].eliminar_paquete(sesion_uno, paquete.id)
    assert reserva_dos.estado == 'pendiente'


def test_no_se_puede_eliminar_destino_en_uso_ni_paquete_con_reservas(bd):
    servicios = crear_servicios()
    token = sufijo()
    destino = crear_destino(servicios, f'Destino {token}', '100000')
    paquete = crear_paquete(servicios, f'Paquete {token}', [destino.id], cupos=2)
    sesion = servicios['usuario'].registrar_usuario(
        'Cliente', f'cliente_{token}@viajes.cl', 'ClaveSegura1'
    )
    servicios['reserva'].reservar_paquete(sesion, paquete.id)

    with pytest.raises(ErrorValidacion, match='asociado a uno o más paquetes'):
        servicios['destino'].eliminar_destino(sesion_admin(), destino.id)
    with pytest.raises(ErrorValidacion, match='reservas asociadas'):
        servicios['paquete'].eliminar_paquete(sesion_admin(), paquete.id)
    assert servicios['repo_destino'].obtener(destino.id) is not None
    assert servicios['repo_paquete'].obtener(paquete.id) is not None


def test_bloqueo_de_intentos_persiste_en_mysql(bd):
    repositorio_usuario = RepositorioUsuario()
    repositorio_intento = RepositorioIntentoFallido()
    reloj = RelojFalso(datetime(2026, 12, 16, 10, 0, 0))
    correo = f'bloqueo_{sufijo()}@viajes.cl'

    servicio_uno = ServicioUsuario(repositorio_usuario, repositorio_intento, reloj)
    servicio_uno.registrar_usuario('Persona', correo, 'ClaveSegura1')
    for _ in range(4):
        with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
            servicio_uno.iniciar_sesion(correo, 'Incorrecta1')
    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio_uno.iniciar_sesion(correo, 'Incorrecta1')

    estado = repositorio_intento.obtener(correo)
    assert estado.fallos == 5
    assert estado.bloqueado_hasta == datetime(2026, 12, 16, 10, 5, 0)

    servicio_dos = ServicioUsuario(repositorio_usuario, repositorio_intento, reloj)
    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio_dos.iniciar_sesion(correo, 'ClaveSegura1')

    reloj.avanzar(minutes=5)
    sesion = servicio_dos.iniciar_sesion(correo, 'ClaveSegura1')
    assert sesion.correo == correo
    assert repositorio_intento.obtener(correo) is None


def test_inyeccion_sql_y_datos_literales(bd):
    servicios = crear_servicios()
    token = sufijo()
    correo = f'sql_{token}@viajes.cl'
    servicios['usuario'].registrar_usuario('Persona', correo, 'ClaveSegura1')

    with pytest.raises(ErrorAutenticacion):
        servicios['usuario'].iniciar_sesion("' OR '1'='1", "' OR '1'='1")
    with pytest.raises(ErrorAutenticacion):
        servicios['usuario'].iniciar_sesion(f"{correo}' --", 'ClaveSegura1')
    assert servicios['usuario'].iniciar_sesion(correo, 'ClaveSegura1').correo == correo

    nombre_malicioso = f"O'Higgins; DROP TABLE usuarios; -- {token}"
    destino = crear_destino(servicios, nombre_malicioso, '100000')
    assert destino.nombre == nombre_malicioso
    assert servicios['repo_destino'].obtener(destino.id).nombre == nombre_malicioso
    assert Usuario.select().count() >= 1
