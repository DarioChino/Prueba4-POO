"""Punto de entrada de Viajes Aventura."""

from datos.conexion import base_datos
from datos.repositorios.repo_destino import RepositorioDestino
from datos.repositorios.repo_intento_fallido import RepositorioIntentoFallido
from datos.repositorios.repo_paquete import RepositorioPaquete
from datos.repositorios.repo_reserva import RepositorioReserva
from datos.repositorios.repo_usuario import RepositorioUsuario
from negocio.servicio_destino import ServicioDestino
from negocio.servicio_paquete import ServicioPaquete
from negocio.servicio_reserva import ServicioReserva
from negocio.servicio_usuario import ServicioUsuario
from presentacion.menu import MenuConsola


def main() -> None:
    """Comprueba la conexión y arranca el menú de consola."""
    try:
        base_datos.connect(reuse_if_open=True)
    except Exception:
        print(
            'No se pudo conectar con MySQL. '
            'Verifique que el servidor esté activo y las credenciales del archivo .env.'
        )
        return

    repositorio_destino = RepositorioDestino()
    repositorio_paquete = RepositorioPaquete()
    menu = MenuConsola(
        servicio_usuario=ServicioUsuario(
            RepositorioUsuario(), RepositorioIntentoFallido()
        ),
        servicio_destino=ServicioDestino(
            repositorio_destino, repositorio_paquete
        ),
        servicio_paquete=ServicioPaquete(
            repositorio_paquete, repositorio_destino
        ),
        servicio_reserva=ServicioReserva(
            RepositorioReserva(), repositorio_paquete
        ),
    )

    try:
        try:
            menu.cargar_menu()
        except (KeyboardInterrupt, EOFError):
            print('\nEntrada interrumpida. Hasta pronto.')
    finally:
        if not base_datos.is_closed():
            base_datos.close()


if __name__ == '__main__':
    main()
