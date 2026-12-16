"""Crea un usuario administrador desde la consola."""

import getpass
import sys
from pathlib import Path

import bcrypt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datos.conexion import base_datos
from datos.repositorios.repo_usuario import RepositorioUsuario
from negocio.errores import ErrorValidacion
from negocio.servicio_usuario import validar_correo, validar_nombre, validar_password


def main() -> None:
    """Solicita los datos, valida la contraseña y guarda solo el hash."""
    nombre = input('Nombre: ').strip()
    correo = input('Correo: ').strip()
    password = getpass.getpass('Contraseña: ')

    try:
        nombre = validar_nombre(nombre)
        correo = validar_correo(correo)
        validar_password(password)
    except ErrorValidacion as error:
        print(f'Error: {error}')
        return

    try:
        base_datos.connect(reuse_if_open=True)
    except Exception:
        print(
            'No se pudo conectar con MySQL. '
            'Verifique que el servidor esté activo y las credenciales del archivo .env.'
        )
        return

    try:
        repositorio_usuario = RepositorioUsuario()
        if repositorio_usuario.obtener_por_correo(correo) is not None:
            print('Error: El correo ya está registrado.')
            return

        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        repositorio_usuario.crear_usuario(nombre, correo, password_hash, rol='admin')
        print('Administrador creado correctamente.')
    finally:
        if not base_datos.is_closed():
            base_datos.close()


if __name__ == '__main__':
    main()
