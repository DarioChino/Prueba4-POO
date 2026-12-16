"""Menú de consola de Viajes Aventura."""

import getpass
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from prettytable import PrettyTable

from auxiliares.datos_app import nombre_app, version_app
from negocio.errores import ErrorAutenticacion, ErrorAutorizacion, ErrorValidacion
from negocio.servicio_destino import ServicioDestino
from negocio.servicio_paquete import ServicioPaquete
from negocio.servicio_reserva import ServicioReserva
from negocio.servicio_usuario import ServicioUsuario
from negocio.sesion import SesionUsuario


class MenuConsola:
    """Menú interactivo; solo conoce los servicios de negocio."""

    def __init__(
        self,
        servicio_usuario: ServicioUsuario,
        servicio_destino: ServicioDestino,
        servicio_paquete: ServicioPaquete,
        servicio_reserva: ServicioReserva,
    ) -> None:
        self._servicio_usuario = servicio_usuario
        self._servicio_destino = servicio_destino
        self._servicio_paquete = servicio_paquete
        self._servicio_reserva = servicio_reserva

    @staticmethod
    def _leer_entero(mensaje: str) -> int | None:
        """Lee un entero; ante un error muestra el mensaje y devuelve None."""
        valor = input(mensaje).strip()
        try:
            return int(valor)
        except ValueError:
            print('Entrada inválida: debe ser un número entero.')
            return None

    @staticmethod
    def _leer_fecha(mensaje: str) -> date | None:
        """Lee una fecha AAAA-MM-DD; ante un error devuelve None."""
        valor = input(mensaje).strip()
        try:
            return datetime.strptime(valor, '%Y-%m-%d').date()
        except ValueError:
            print('Fecha inválida: use el formato AAAA-MM-DD.')
            return None

    @staticmethod
    def _leer_decimal(mensaje: str) -> Decimal | None:
        """Lee un monto decimal finito; ante un error devuelve None."""
        valor = input(mensaje).strip()
        try:
            numero = Decimal(valor)
        except InvalidOperation:
            print('Monto inválido: ingrese un número.')
            return None
        if not numero.is_finite():
            print('Monto inválido: ingrese un número finito.')
            return None
        return numero

    @staticmethod
    def _leer_activo(mensaje: str, por_defecto: bool) -> bool | None:
        """Lee una respuesta s/n; vacío usa el valor por defecto."""
        valor = input(mensaje).strip().lower()
        if not valor:
            return por_defecto
        if valor in ('s', 'si', 'sí'):
            return True
        if valor in ('n', 'no'):
            return False
        print("Respuesta inválida: use 's' o 'n'.")
        return None

    @staticmethod
    def _confirmar(mensaje: str) -> bool:
        """Pide confirmación; solo 's' o 'si' confirman."""
        return input(mensaje).strip().lower() in ('s', 'si', 'sí')

    @staticmethod
    def _leer_descripcion(mensaje: str) -> str | None:
        """Lee una descripción opcional; vacío se guarda como None."""
        valor = input(mensaje).strip()
        return valor or None

    @staticmethod
    def _mostrar_tabla(
        campos: list[str], filas: list[list[object]], titulo: str
    ) -> None:
        """Imprime una tabla o un aviso si no hay datos."""
        print(f'\n--- {titulo} ---')
        if not filas:
            print('No hay registros para mostrar.')
            return

        tabla = PrettyTable()
        tabla.field_names = campos
        for fila in filas:
            tabla.add_row(fila)
        print(tabla)

    def _mostrar_destinos(self, sesion: SesionUsuario) -> None:
        """Lista los destinos visibles según el rol."""
        destinos = self._servicio_destino.listar_destinos(sesion)
        filas = [
            [destino.id, destino.nombre, destino.pais, f'{destino.costo_base:.2f}',
             'Sí' if destino.activo else 'No']
            for destino in destinos
        ]
        self._mostrar_tabla(
            ['ID', 'Nombre', 'País', 'Costo base', 'Activo'], filas, 'Destinos'
        )

    def _mostrar_paquetes(self, sesion: SesionUsuario) -> None:
        """Lista paquetes con sus destinos según el rol, sin consultas por fila."""
        filas = []
        for paquete, destinos in self._servicio_paquete.listar_paquetes_con_destinos(sesion):
            filas.append([
                paquete.id,
                paquete.nombre,
                paquete.fecha_inicio.isoformat(),
                paquete.fecha_fin.isoformat(),
                paquete.cupos,
                f'{paquete.costo_total:.2f}',
                ', '.join(destinos) or '-',
            ])

        self._mostrar_tabla(
            ['ID', 'Nombre', 'Inicio', 'Fin', 'Cupos', 'Costo total', 'Destinos'],
            filas,
            'Paquetes',
        )

    def _mostrar_historial(
        self, sesion: SesionUsuario, usuario_id: int | None = None
    ) -> None:
        """Lista las reservas visibles para la sesión."""
        filas = []
        for reserva in self._servicio_reserva.historial_reservas(sesion, usuario_id):
            fecha = (
                reserva.fecha_reserva.strftime('%Y-%m-%d %H:%M')
                if reserva.fecha_reserva else '-'
            )
            filas.append([
                reserva.id, reserva.usuario_id, reserva.paquete_id,
                fecha, reserva.estado,
            ])

        self._mostrar_tabla(
            ['ID', 'Usuario', 'Paquete', 'Fecha', 'Estado'],
            filas,
            'Historial de reservas',
        )

    @staticmethod
    def _ejecutar(accion: Callable[[], None]) -> None:
        """Ejecuta una acción y muestra los errores de negocio sin cerrar el menú."""
        try:
            accion()
        except (ErrorValidacion, ErrorAutenticacion, ErrorAutorizacion) as error:
            print(f'Error: {error}')

    def _accion_registrarse(self) -> None:
        """Registra un cliente desde la consola."""
        nombre = input('Nombre: ')
        correo = input('Correo: ')
        password = getpass.getpass('Contraseña: ')
        self._servicio_usuario.registrar_usuario(nombre, correo, password)
        print('Usuario registrado correctamente. Ya puede iniciar sesión.')

    def _accion_iniciar_sesion(self) -> None:
        """Inicia sesión y abre el menú según el rol."""
        correo = input('Correo: ')
        password = getpass.getpass('Contraseña: ')
        sesion = self._servicio_usuario.iniciar_sesion(correo, password)
        print(f'\nBienvenido/a, {sesion.nombre}.')

        if sesion.es_admin:
            self._menu_admin(sesion)
        else:
            self._menu_cliente(sesion)

    def _accion_reservar(self, sesion: SesionUsuario) -> None:
        """Reserva un paquete para el usuario de la sesión."""
        id_paquete = self._leer_entero('ID del paquete: ')
        if id_paquete is None:
            return
        reserva = self._servicio_reserva.reservar_paquete(sesion, id_paquete)
        print(f"Reserva {reserva.id} creada en estado '{reserva.estado}'.")

    def _accion_cancelar(self, sesion: SesionUsuario) -> None:
        """Cancela una reserva propia (o cualquiera si es admin)."""
        id_reserva = self._leer_entero('ID de la reserva: ')
        if id_reserva is None:
            return
        if not self._confirmar(f'¿Confirma cancelar la reserva {id_reserva}? (s/n): '):
            print('Operación cancelada.')
            return
        reserva = self._servicio_reserva.cancelar_reserva(sesion, id_reserva)
        print(f'Reserva {reserva.id} cancelada; el cupo fue devuelto.')

    def _accion_crear_destino(self, sesion: SesionUsuario) -> None:
        """Crea un destino desde la consola."""
        nombre = input('Nombre: ')
        pais = input('País: ')
        descripcion = self._leer_descripcion('Descripción (opcional): ')
        costo_base = self._leer_decimal('Costo base: ')
        if costo_base is None:
            return
        activo = self._leer_activo('¿Activo? (s/n) [s]: ', True)
        if activo is None:
            return

        destino = self._servicio_destino.crear_destino(
            sesion, nombre, pais, descripcion, costo_base, activo
        )
        print(f'Destino creado: {destino.nombre} (ID {destino.id}).')

    def _accion_modificar_destino(self, sesion: SesionUsuario) -> None:
        """Modifica un destino desde la consola."""
        id_destino = self._leer_entero('ID del destino: ')
        if id_destino is None:
            return
        nombre = input('Nuevo nombre: ')
        pais = input('Nuevo país: ')
        descripcion = self._leer_descripcion('Nueva descripción (opcional): ')
        costo_base = self._leer_decimal('Nuevo costo base: ')
        if costo_base is None:
            return
        activo = self._leer_activo('¿Activo? (s/n) [s]: ', True)
        if activo is None:
            return

        destino = self._servicio_destino.modificar_destino(
            sesion, id_destino, nombre, pais, descripcion, costo_base, activo
        )
        print(f'Destino actualizado: {destino.nombre}.')

    def _accion_eliminar_destino(self, sesion: SesionUsuario) -> None:
        """Elimina un destino desde la consola."""
        id_destino = self._leer_entero('ID del destino: ')
        if id_destino is None:
            return
        if not self._confirmar(f'¿Confirma eliminar el destino {id_destino}? (s/n): '):
            print('Operación cancelada.')
            return
        self._servicio_destino.eliminar_destino(sesion, id_destino)
        print(f'Destino {id_destino} eliminado.')

    @staticmethod
    def _parsear_ids_destinos(texto_ids: str) -> list[int] | None:
        """Convierte IDs separados por coma en enteros, o devuelve None si hay error."""
        try:
            return [
                int(parte.strip()) for parte in texto_ids.split(',') if parte.strip()
            ]
        except ValueError:
            print('IDs de destinos inválidos.')
            return None

    def _accion_crear_paquete(self, sesion: SesionUsuario) -> None:
        """Crea un paquete con sus destinos desde la consola."""
        nombre = input('Nombre: ')
        fecha_inicio = self._leer_fecha('Fecha de inicio (AAAA-MM-DD): ')
        if fecha_inicio is None:
            return
        fecha_fin = self._leer_fecha('Fecha de fin (AAAA-MM-DD): ')
        if fecha_fin is None:
            return
        cupos = self._leer_entero('Cupos: ')
        if cupos is None:
            return

        destinos_ids = self._parsear_ids_destinos(
            input('IDs de destinos separados por coma: ')
        )
        if destinos_ids is None:
            return

        paquete = self._servicio_paquete.crear_paquete(
            sesion, nombre, fecha_inicio, fecha_fin, cupos, destinos_ids
        )
        print(
            f'Paquete creado: {paquete.nombre} (ID {paquete.id}). '
            f'Costo total calculado: {paquete.costo_total:.2f}'
        )

    def _accion_modificar_paquete(self, sesion: SesionUsuario) -> None:
        """Modifica un paquete y opcionalmente reemplaza sus destinos."""
        id_paquete = self._leer_entero('ID del paquete: ')
        if id_paquete is None:
            return
        nombre = input('Nuevo nombre: ')
        fecha_inicio = self._leer_fecha('Nueva fecha de inicio (AAAA-MM-DD): ')
        if fecha_inicio is None:
            return
        fecha_fin = self._leer_fecha('Nueva fecha de fin (AAAA-MM-DD): ')
        if fecha_fin is None:
            return
        cupos = self._leer_entero('Nuevos cupos: ')
        if cupos is None:
            return

        texto_ids = input(
            'Nuevos IDs de destinos separados por coma (vacío mantiene los actuales): '
        ).strip()
        destinos_ids: list[int] | None = None
        if texto_ids:
            destinos_ids = self._parsear_ids_destinos(texto_ids)
            if destinos_ids is None:
                return

        paquete = self._servicio_paquete.modificar_paquete(
            sesion, id_paquete, nombre, fecha_inicio, fecha_fin, cupos, destinos_ids
        )
        print(
            f'Paquete actualizado: {paquete.nombre}. '
            f'Costo total calculado: {paquete.costo_total:.2f}'
        )

    def _accion_eliminar_paquete(self, sesion: SesionUsuario) -> None:
        """Elimina un paquete desde la consola."""
        id_paquete = self._leer_entero('ID del paquete: ')
        if id_paquete is None:
            return
        if not self._confirmar(f'¿Confirma eliminar el paquete {id_paquete}? (s/n): '):
            print('Operación cancelada.')
            return
        self._servicio_paquete.eliminar_paquete(sesion, id_paquete)
        print(f'Paquete {id_paquete} eliminado.')

    def _accion_historial_usuario(self, sesion: SesionUsuario) -> None:
        """Muestra el historial de otro usuario (solo admin)."""
        id_usuario = self._leer_entero('ID del usuario: ')
        if id_usuario is None:
            return
        self._mostrar_historial(sesion, id_usuario)

    def _menu_cliente(self, sesion: SesionUsuario) -> None:
        """Menú disponible para clientes."""
        while True:
            print('\n--- Menú de cliente ---')
            print('1. Ver destinos')
            print('2. Ver paquetes disponibles')
            print('3. Reservar paquete')
            print('4. Cancelar mi reserva')
            print('5. Ver mi historial')
            print('6. Cerrar sesión')
            opcion = input('Seleccione una opción: ').strip()

            if opcion == '1':
                self._ejecutar(lambda: self._mostrar_destinos(sesion))
            elif opcion == '2':
                self._ejecutar(lambda: self._mostrar_paquetes(sesion))
            elif opcion == '3':
                self._ejecutar(lambda: self._accion_reservar(sesion))
            elif opcion == '4':
                self._ejecutar(lambda: self._accion_cancelar(sesion))
            elif opcion == '5':
                self._ejecutar(lambda: self._mostrar_historial(sesion))
            elif opcion == '6':
                print('Sesión cerrada.')
                break
            else:
                print('Opción inválida.')

    def _menu_destinos(self, sesion: SesionUsuario) -> None:
        """Submenú de gestión de destinos."""
        while True:
            print('\n--- Gestión de destinos ---')
            print('1. Crear destino')
            print('2. Listar destinos')
            print('3. Modificar destino')
            print('4. Eliminar destino')
            print('5. Volver')
            opcion = input('Seleccione una opción: ').strip()

            if opcion == '1':
                self._ejecutar(lambda: self._accion_crear_destino(sesion))
            elif opcion == '2':
                self._ejecutar(lambda: self._mostrar_destinos(sesion))
            elif opcion == '3':
                self._ejecutar(lambda: self._accion_modificar_destino(sesion))
            elif opcion == '4':
                self._ejecutar(lambda: self._accion_eliminar_destino(sesion))
            elif opcion == '5':
                break
            else:
                print('Opción inválida.')

    def _menu_paquetes(self, sesion: SesionUsuario) -> None:
        """Submenú de gestión de paquetes."""
        while True:
            print('\n--- Gestión de paquetes ---')
            print('1. Crear paquete')
            print('2. Listar paquetes')
            print('3. Modificar paquete')
            print('4. Eliminar paquete')
            print('5. Volver')
            opcion = input('Seleccione una opción: ').strip()

            if opcion == '1':
                self._ejecutar(lambda: self._accion_crear_paquete(sesion))
            elif opcion == '2':
                self._ejecutar(lambda: self._mostrar_paquetes(sesion))
            elif opcion == '3':
                self._ejecutar(lambda: self._accion_modificar_paquete(sesion))
            elif opcion == '4':
                self._ejecutar(lambda: self._accion_eliminar_paquete(sesion))
            elif opcion == '5':
                break
            else:
                print('Opción inválida.')

    def _menu_admin(self, sesion: SesionUsuario) -> None:
        """Menú disponible para administradores."""
        while True:
            print('\n--- Menú de administrador ---')
            print('1. Gestionar destinos')
            print('2. Gestionar paquetes')
            print('3. Ver historial de un usuario')
            print('4. Cancelar reserva')
            print('5. Cerrar sesión')
            opcion = input('Seleccione una opción: ').strip()

            if opcion == '1':
                self._menu_destinos(sesion)
            elif opcion == '2':
                self._menu_paquetes(sesion)
            elif opcion == '3':
                self._ejecutar(lambda: self._accion_historial_usuario(sesion))
            elif opcion == '4':
                self._ejecutar(lambda: self._accion_cancelar(sesion))
            elif opcion == '5':
                print('Sesión cerrada.')
                break
            else:
                print('Opción inválida.')

    def cargar_menu(self) -> None:
        """Bucle principal de la aplicación."""
        while True:
            print('=' * 45)
            print(f'{nombre_app} - Versión: {version_app}')
            print('=' * 45)
            print('1. Registrarse')
            print('2. Iniciar sesión')
            print('3. Salir')
            print('=' * 45)
            opcion = input('Seleccione una opción: ').strip()

            if opcion == '1':
                self._ejecutar(self._accion_registrarse)
            elif opcion == '2':
                self._ejecutar(self._accion_iniciar_sesion)
            elif opcion == '3':
                print('Hasta pronto.')
                break
            else:
                print('Opción inválida.')
