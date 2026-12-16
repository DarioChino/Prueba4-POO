"""Recalcula el costo_total de los paquetes existentes según sus destinos."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datos.conexion import base_datos
from datos.repositorios.repo_destino import RepositorioDestino
from datos.repositorios.repo_paquete import RepositorioPaquete
from datos.repositorios.repo_usuario import RepositorioUsuario
from negocio.servicio_paquete import ServicioPaquete
from negocio.sesion import SesionUsuario


def main() -> None:
    """Recalcula el costo de cada paquete usando el servicio, sin tocar otros campos."""
    try:
        base_datos.connect(reuse_if_open=True)
    except Exception:
        print(
            'No se pudo conectar con MySQL. '
            'Verifique que el servidor esté activo y las credenciales del archivo .env.'
        )
        return

    try:
        usuario_admin = RepositorioUsuario().obtener_por_correo('admin@viajes.cl')
        if usuario_admin is None:
            print('Primero ejecute scripts/crear_admin.py')
            return
        if not usuario_admin.es_admin():
            print('El usuario admin@viajes.cl no tiene rol de administrador.')
            return

        sesion_admin = SesionUsuario(
            id=usuario_admin.id,
            nombre=usuario_admin.nombre,
            correo=usuario_admin.correo,
            rol=usuario_admin.rol,
        )
        servicio_paquete = ServicioPaquete(RepositorioPaquete(), RepositorioDestino())

        print('== Recálculo de costos de paquetes ==')
        print(f'Admin: {sesion_admin.correo}\n')
        paquetes = servicio_paquete.listar_paquetes(sesion_admin)
        if not paquetes:
            print('No hay paquetes para recalcular.')
            return

        for paquete in paquetes:
            costo_anterior = paquete.costo_total
            actualizado = servicio_paquete.recalcular_costo(sesion_admin, paquete.id)
            print(
                f'{actualizado.nombre}: costo anterior {costo_anterior:.2f} '
                f'-> nuevo {actualizado.costo_total:.2f}'
            )
    finally:
        if not base_datos.is_closed():
            base_datos.close()


if __name__ == '__main__':
    main()
