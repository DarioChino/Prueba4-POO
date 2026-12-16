"""Servicio de usuarios: registro y autenticación."""

import re
from collections.abc import Callable
from datetime import datetime, timedelta

import bcrypt

from datos.modelos.usuario import Usuario
from datos.repositorios.repo_intento_fallido import RepositorioIntentoFallido
from datos.repositorios.repo_usuario import RepositorioUsuario
from negocio.errores import ErrorAutenticacion, ErrorValidacion
from negocio.servicio_base import ServicioBase
from negocio.sesion import SesionUsuario

_PATRON_CORREO = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
_MAX_NOMBRE = 100
_MAX_CORREO = 100
_MAX_BYTES_PASSWORD = 72


def validar_nombre(nombre: str) -> str:
    """Limpia y valida el nombre; devuelve el nombre normalizado."""
    nombre = nombre.strip()
    if not nombre:
        raise ErrorValidacion('El nombre no puede estar vacío.')
    if len(nombre) > _MAX_NOMBRE:
        raise ErrorValidacion(
            f'El nombre no puede superar los {_MAX_NOMBRE} caracteres.'
        )
    return nombre


def validar_correo(correo: str) -> str:
    """Normaliza el correo y valida su formato; devuelve el correo normalizado."""
    correo = correo.strip().lower()
    if not correo or len(correo) > _MAX_CORREO or not _PATRON_CORREO.match(correo):
        raise ErrorValidacion('El correo no tiene un formato válido.')
    return correo


def validar_password(password: str) -> None:
    """Exige entre 8 y 72 bytes, con mayúscula, minúscula y número."""
    if len(password.encode('utf-8')) > _MAX_BYTES_PASSWORD:
        raise ErrorValidacion(
            'La contraseña no puede superar los 72 bytes.'
        )
    if (
        len(password) < 8
        or not re.search(r'[A-Z]', password)
        or not re.search(r'[a-z]', password)
        or not re.search(r'\d', password)
    ):
        raise ErrorValidacion(
            'La contraseña debe tener al menos 8 caracteres, '
            'una mayúscula, una minúscula y un número.'
        )


class ServicioUsuario(ServicioBase):
    """Registro e inicio de sesión de usuarios."""

    MAX_INTENTOS_FALLIDOS = 5
    MINUTOS_BLOQUEO = 5
    _MENSAJE_CREDENCIALES = 'Credenciales inválidas'
    _MENSAJE_DEMASIADOS = 'Demasiados intentos fallidos. Intente más tarde.'
    _hash_ficticio: bytes | None = None

    def __init__(
        self,
        repositorio_usuario: RepositorioUsuario,
        repositorio_intento: RepositorioIntentoFallido,
        reloj: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._repositorio_usuario = repositorio_usuario
        self._repositorio_intento = repositorio_intento
        self._reloj = reloj
        self._hash_ficticio = self._obtener_hash_ficticio()

    @classmethod
    def _obtener_hash_ficticio(cls) -> bytes:
        """Devuelve un hash bcrypt de relleno creado una sola vez."""
        if cls._hash_ficticio is None:
            cls._hash_ficticio = bcrypt.hashpw(b'hash-ficticio', bcrypt.gensalt())
        return cls._hash_ficticio

    @staticmethod
    def _coincide_password(password: str, password_hash: str | bytes) -> bool:
        """Compara la contraseña con el hash sin lanzar error si supera 72 bytes."""
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > _MAX_BYTES_PASSWORD:
            return False
        hash_bytes = (
            password_hash.encode('utf-8')
            if isinstance(password_hash, str)
            else password_hash
        )
        return bcrypt.checkpw(password_bytes, hash_bytes)

    def _esta_bloqueado(self, correo: str) -> bool:
        """Indica si el correo sigue bloqueado; limpia el estado si ya venció."""
        intento = self._repositorio_intento.obtener(correo)
        if intento is None or intento.bloqueado_hasta is None:
            return False
        if self._reloj() < intento.bloqueado_hasta:
            return True
        self._repositorio_intento.reiniciar(correo)
        return False

    def _registrar_fallo(self, correo: str) -> None:
        """Suma un fallo al correo y lo bloquea al alcanzar el máximo."""
        intento = self._repositorio_intento.obtener(correo)
        fallos = (intento.fallos if intento is not None else 0) + 1
        hasta = None
        if fallos >= self.MAX_INTENTOS_FALLIDOS:
            hasta = self._reloj() + timedelta(minutes=self.MINUTOS_BLOQUEO)
        self._repositorio_intento.guardar_fallo(correo, fallos, hasta)
        if hasta is not None:
            raise ErrorAutenticacion(self._MENSAJE_DEMASIADOS)

    @staticmethod
    def _sesion_desde(usuario: Usuario) -> SesionUsuario:
        """Construye la sesión sin exponer el hash de la contraseña."""
        return SesionUsuario(
            id=usuario.id,
            nombre=usuario.nombre,
            correo=usuario.correo,
            rol=usuario.rol,
        )

    def registrar_usuario(
        self, nombre: str, correo: str, password: str
    ) -> SesionUsuario:
        """Registra un usuario cliente y devuelve sus datos públicos."""
        nombre = validar_nombre(nombre)
        correo = validar_correo(correo)
        validar_password(password)

        if self._repositorio_usuario.obtener_por_correo(correo) is not None:
            raise ErrorValidacion('El correo ya está registrado.')

        password_hash = bcrypt.hashpw(
            password.encode('utf-8'), bcrypt.gensalt()
        ).decode('utf-8')
        usuario = self._repositorio_usuario.crear_usuario(
            nombre, correo, password_hash, rol='cliente'
        )
        return self._sesion_desde(usuario)

    def iniciar_sesion(self, correo: str, password: str) -> SesionUsuario:
        """Valida las credenciales y devuelve la sesión del usuario."""
        correo = correo.strip().lower()
        if self._esta_bloqueado(correo):
            raise ErrorAutenticacion(self._MENSAJE_DEMASIADOS)

        usuario = self._repositorio_usuario.obtener_por_correo(correo)
        if usuario is None:
            self._coincide_password(password, self._hash_ficticio)
            self._registrar_fallo(correo)
            raise ErrorAutenticacion(self._MENSAJE_CREDENCIALES)

        if not self._coincide_password(password, usuario.password_hash):
            self._registrar_fallo(correo)
            raise ErrorAutenticacion(self._MENSAJE_CREDENCIALES)

        self._repositorio_intento.reiniciar(correo)
        return self._sesion_desde(usuario)
