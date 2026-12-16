"""Carga datos de demostración sin duplicar los ya existentes."""

import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datos.conexion import base_datos
from datos.modelos.usuario import Usuario
from datos.repositorios.repo_destino import RepositorioDestino
from datos.repositorios.repo_intento_fallido import RepositorioIntentoFallido
from datos.repositorios.repo_paquete import RepositorioPaquete
from datos.repositorios.repo_reserva import RepositorioReserva
from datos.repositorios.repo_usuario import RepositorioUsuario
from negocio.servicio_destino import ServicioDestino
from negocio.servicio_paquete import ServicioPaquete
from negocio.servicio_reserva import ServicioReserva
from negocio.servicio_usuario import ServicioUsuario
from negocio.sesion import SesionUsuario

CONTRASENA_DEMO = 'Dario1234'

DESTINOS_DEMO = (
    (
        'Torres del Paine', 'Chile',
        'Glaciares, lagos y montañas de la Patagonia chilena.', '180000', True,
    ),
    (
        'San Pedro de Atacama', 'Chile',
        'Desierto, géiseres y cielos nocturnos del norte de Chile.', '150000', True,
    ),
    (
        'Isla de Pascua', 'Chile',
        'Moáis y cultura polinésica en medio del Pacífico.', '450000', False,
    ),
    (
        'Machu Picchu', 'Perú',
        'Ciudadela inca y valle sagrado en los Andes peruanos.', '380000', True,
    ),
    (
        'Salar de Uyuni', 'Bolivia',
        'El mayor desierto de sal del mundo y paisajes altiplánicos.', '250000', True,
    ),
    (
        'Cataratas del Iguazú', 'Argentina',
        'Cataratas, selva subtropical y frontera con Brasil.', '320000', True,
    ),
)

PAQUETES_DEMO = (
    (
        'Chile Andino', 15, 22, 12,
        ('Torres del Paine', 'San Pedro de Atacama'),
    ),
    (
        'Ruta Andina', 30, 40, 8,
        ('Machu Picchu', 'Salar de Uyuni'),
    ),
    (
        'Norte y Altiplano', 20, 28, 1,
        ('San Pedro de Atacama', 'Salar de Uyuni'),
    ),
    (
        'Iguazú y Patagonia', 45, 55, 0,
        ('Cataratas del Iguazú', 'Torres del Paine'),
    ),
    (
        'Sudamérica Total', 60, 75, 20,
        ('Torres del Paine', 'San Pedro de Atacama', 'Machu Picchu',
         'Salar de Uyuni', 'Cataratas del Iguazú'),
    ),
)

CLIENTES_DEMO = (
    ('Dario Uno', 'dario1@viajes.cl'),
    ('Dario Dos', 'dario2@viajes.cl'),
    ('Dario Tres', 'dario3@viajes.cl'),
)

RESERVAS_DEMO = (
    ('dario1@viajes.cl', 'Chile Andino', False),
    ('dario2@viajes.cl', 'Ruta Andina', False),
    ('dario2@viajes.cl', 'Sudamérica Total', True),
    ('dario3@viajes.cl', 'Norte y Altiplano', False),
)


def _sesion_de(usuario: Usuario) -> SesionUsuario:
    """Construye una sesión sin exponer el hash del usuario."""
    return SesionUsuario(
        id=usuario.id,
        nombre=usuario.nombre,
        correo=usuario.correo,
        rol=usuario.rol,
    )


def _listado(items: list[str]) -> str:
    """Formatea una lista o indica que está vacía."""
    return ', '.join(items) if items else 'ninguno'


def _resumen(titulo: str, creados: list[str], omitidos: list[str]) -> None:
    """Imprime lo creado y lo omitido de una categoría."""
    print(f'{titulo} creados ({len(creados)}): {_listado(creados)}')
    print(f'{titulo} omitidos ({len(omitidos)}): {_listado(omitidos)}')


def cargar_datos() -> None:
    """Crea los datos de demostración que falten."""
    repositorio_usuario = RepositorioUsuario()
    repositorio_destino = RepositorioDestino()
    repositorio_paquete = RepositorioPaquete()
    repositorio_reserva = RepositorioReserva()

    usuario_admin = repositorio_usuario.obtener_por_correo('admin@viajes.cl')
    if usuario_admin is None:
        print('Primero ejecute scripts/crear_admin.py')
        return
    if not usuario_admin.es_admin():
        print('El usuario admin@viajes.cl no tiene rol de administrador.')
        return

    sesion_admin = _sesion_de(usuario_admin)
    servicio_usuario = ServicioUsuario(
        repositorio_usuario, RepositorioIntentoFallido()
    )
    servicio_destino = ServicioDestino(repositorio_destino, repositorio_paquete)
    servicio_paquete = ServicioPaquete(repositorio_paquete, repositorio_destino)
    servicio_reserva = ServicioReserva(repositorio_reserva, repositorio_paquete)

    destinos_creados: list[str] = []
    destinos_omitidos: list[str] = []
    paquetes_creados: list[str] = []
    paquetes_omitidos: list[str] = []
    clientes_creados: list[str] = []
    clientes_omitidos: list[str] = []
    reservas_creadas: list[str] = []
    reservas_omitidas: list[str] = []

    print('== Carga de datos de demostración ==')
    print(f'Admin: {sesion_admin.correo}\n')

    destinos = {destino.nombre: destino for destino in repositorio_destino.listar()}
    for nombre, pais, descripcion, costo, activo in DESTINOS_DEMO:
        if nombre in destinos:
            destinos_omitidos.append(nombre)
            continue
        destino = servicio_destino.crear_destino(
            sesion_admin,
            nombre,
            pais,
            descripcion,
            Decimal(costo),
            activo,
        )
        destinos[nombre] = destino
        destinos_creados.append(nombre)

    paquetes = {paquete.nombre: paquete for paquete in repositorio_paquete.listar()}
    hoy = date.today()
    for nombre, dias_inicio, dias_fin, cupos, nombres_destinos in PAQUETES_DEMO:
        if nombre in paquetes:
            paquetes_omitidos.append(nombre)
            continue
        paquete = servicio_paquete.crear_paquete(
            sesion_admin,
            nombre,
            hoy + timedelta(days=dias_inicio),
            hoy + timedelta(days=dias_fin),
            cupos,
            [destinos[destino].id for destino in nombres_destinos],
        )
        paquetes[nombre] = paquete
        paquetes_creados.append(f'{nombre} ({cupos} cupos)')

    clientes: dict[str, SesionUsuario] = {}
    for nombre, correo in CLIENTES_DEMO:
        usuario = repositorio_usuario.obtener_por_correo(correo)
        if usuario is not None:
            clientes[correo] = _sesion_de(usuario)
            clientes_omitidos.append(correo)
            continue
        clientes[correo] = servicio_usuario.registrar_usuario(
            nombre, correo, CONTRASENA_DEMO
        )
        clientes_creados.append(correo)

    for correo, nombre_paquete, cancelar in RESERVAS_DEMO:
        sesion_cliente = clientes[correo]
        paquete = paquetes[nombre_paquete]
        existentes = repositorio_reserva.listar_por_usuario(sesion_cliente.id)
        if any(reserva.paquete_id == paquete.id for reserva in existentes):
            reservas_omitidas.append(f'{correo} -> {nombre_paquete}')
            continue

        agota_cupo = paquete.cupos == 1
        reserva = servicio_reserva.reservar_paquete(sesion_cliente, paquete.id)
        if cancelar:
            servicio_reserva.cancelar_reserva(sesion_cliente, reserva.id)
            reservas_creadas.append(f'{correo} -> {nombre_paquete} (cancelada)')
        elif agota_cupo:
            reservas_creadas.append(
                f'{correo} -> {nombre_paquete} (pendiente, agota el último cupo)'
            )
        else:
            reservas_creadas.append(f'{correo} -> {nombre_paquete} (pendiente)')

    _resumen('Destinos', destinos_creados, destinos_omitidos)
    _resumen('Paquetes', paquetes_creados, paquetes_omitidos)
    _resumen('Clientes', clientes_creados, clientes_omitidos)
    _resumen('Reservas', reservas_creadas, reservas_omitidas)

    print('\nUsuarios de demostración (solo de prueba):')
    for _, correo in CLIENTES_DEMO:
        print(f'  {correo} / {CONTRASENA_DEMO}')


def main() -> None:
    """Conecta, carga los datos y cierra la conexión."""
    try:
        base_datos.connect(reuse_if_open=True)
    except Exception:
        print(
            'No se pudo conectar con MySQL. '
            'Verifique que el servidor esté activo y las credenciales del archivo .env.'
        )
        return

    try:
        cargar_datos()
    finally:
        if not base_datos.is_closed():
            base_datos.close()


if __name__ == '__main__':
    main()
