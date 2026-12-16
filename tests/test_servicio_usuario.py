"""Pruebas unitarias de ServicioUsuario con repositorios y reloj simulados."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import bcrypt
import pytest

from negocio.errores import ErrorAutenticacion, ErrorValidacion
from negocio.servicio_usuario import ServicioUsuario


class RepositorioUsuarioFalso:
    """Repositorio en memoria con la misma interfaz que RepositorioUsuario."""

    def __init__(self) -> None:
        self.usuarios: dict[str, SimpleNamespace] = {}
        self._siguiente_id = 1

    def crear_usuario(self, nombre, correo, password_hash, rol='cliente'):
        usuario = SimpleNamespace(
            id=self._siguiente_id,
            nombre=nombre,
            correo=correo,
            password_hash=password_hash,
            rol=rol,
        )
        self._siguiente_id += 1
        self.usuarios[correo] = usuario
        return usuario

    def obtener_por_correo(self, correo):
        return self.usuarios.get(correo)


class RepositorioIntentoFalso:
    """Estado de intentos fallidos en memoria."""

    def __init__(self) -> None:
        self.estados: dict[str, tuple[int, datetime | None]] = {}

    def obtener(self, correo):
        estado = self.estados.get(correo)
        if estado is None:
            return None
        return SimpleNamespace(
            correo=correo, fallos=estado[0], bloqueado_hasta=estado[1]
        )

    def guardar_fallo(self, correo, fallos, bloqueado_hasta):
        self.estados[correo] = (fallos, bloqueado_hasta)

    def reiniciar(self, correo):
        self.estados.pop(correo, None)


class RelojFalso:
    """Reloj controlable por las pruebas."""

    def __init__(self, ahora: datetime) -> None:
        self.ahora = ahora

    def __call__(self) -> datetime:
        return self.ahora

    def avanzar(self, **kwargs) -> None:
        self.ahora += timedelta(**kwargs)


def crear_servicio(reloj=None):
    repositorio_usuario = RepositorioUsuarioFalso()
    repositorio_intento = RepositorioIntentoFalso()
    reloj = reloj or RelojFalso(datetime(2026, 12, 16, 10, 0, 0))
    servicio = ServicioUsuario(repositorio_usuario, repositorio_intento, reloj)
    return servicio, repositorio_usuario, repositorio_intento, reloj


def test_registro_guarda_hash_y_devuelve_sesion_sin_hash():
    servicio, repositorio, _, _ = crear_servicio()
    sesion = servicio.registrar_usuario(
        '  Darío Prueba  ', '  Dario.Prueba@Viajes.CL ', 'ClaveSegura1'
    )

    assert sesion.correo == 'dario.prueba@viajes.cl'
    assert sesion.nombre == 'Darío Prueba'
    assert sesion.rol == 'cliente'
    assert not hasattr(sesion, 'password_hash')
    usuario = repositorio.obtener_por_correo('dario.prueba@viajes.cl')
    assert usuario.password_hash != 'ClaveSegura1'
    assert usuario.password_hash.startswith('$2')
    assert bcrypt.checkpw(b'ClaveSegura1', usuario.password_hash.encode('utf-8'))


@pytest.mark.parametrize(
    'correo',
    ['sin-arroba', 'a@b', 'con espacio@x.cl', 'a' * 96 + '@x.cl', ''],
)
def test_registro_rechaza_correo_invalido(correo):
    servicio, _, _, _ = crear_servicio()
    with pytest.raises(ErrorValidacion, match='formato válido'):
        servicio.registrar_usuario('Nombre', correo, 'ClaveSegura1')


def test_registro_rechaza_nombre_vacio_o_demasiado_largo():
    servicio, _, _, _ = crear_servicio()
    with pytest.raises(ErrorValidacion, match='vacío'):
        servicio.registrar_usuario('   ', 'a@b.cl', 'ClaveSegura1')
    with pytest.raises(ErrorValidacion, match='100 caracteres'):
        servicio.registrar_usuario('x' * 101, 'a@b.cl', 'ClaveSegura1')


@pytest.mark.parametrize(
    ('password', 'mensaje'),
    [
        ('Corta1', 'al menos 8 caracteres'),
        ('sinmayuscula1', 'al menos 8 caracteres'),
        ('SINMINUSCULA1', 'al menos 8 caracteres'),
        ('SinNumeros', 'al menos 8 caracteres'),
        ('A1' * 40, '72 bytes'),
    ],
)
def test_registro_rechaza_password_invalida(password, mensaje):
    servicio, _, _, _ = crear_servicio()
    with pytest.raises(ErrorValidacion, match=mensaje):
        servicio.registrar_usuario('Nombre', 'a@b.cl', password)


def test_registro_rechaza_correo_duplicado_normalizado():
    servicio, _, _, _ = crear_servicio()
    servicio.registrar_usuario('Uno', 'persona@viajes.cl', 'ClaveSegura1')
    with pytest.raises(ErrorValidacion, match='ya está registrado'):
        servicio.registrar_usuario('Dos', ' PERSONA@viajes.cl ', 'ClaveSegura1')


def test_login_correcto_devuelve_sesion():
    servicio, _, _, _ = crear_servicio()
    servicio.registrar_usuario('Persona', 'persona@viajes.cl', 'ClaveSegura1')
    sesion = servicio.iniciar_sesion(' Persona@Viajes.CL ', 'ClaveSegura1')
    assert sesion.correo == 'persona@viajes.cl'
    assert sesion.nombre == 'Persona'
    assert sesion.rol == 'cliente'


def test_login_inexistente_y_password_incorrecta_dan_el_mismo_mensaje():
    servicio, _, repositorio_intento, _ = crear_servicio()
    servicio.registrar_usuario('Persona', 'persona@viajes.cl', 'ClaveSegura1')

    with pytest.raises(ErrorAutenticacion) as error_inexistente:
        servicio.iniciar_sesion('nadie@viajes.cl', 'ClaveSegura1')
    with pytest.raises(ErrorAutenticacion) as error_password:
        servicio.iniciar_sesion('persona@viajes.cl', 'ClaveIncorrecta1')

    assert str(error_inexistente.value) == 'Credenciales inválidas'
    assert str(error_password.value) == 'Credenciales inválidas'
    assert repositorio_intento.obtener('nadie@viajes.cl').fallos == 1
    assert repositorio_intento.obtener('persona@viajes.cl').fallos == 1


def test_bloqueo_tras_cinco_fallos_y_desbloqueo_al_vencer():
    reloj = RelojFalso(datetime(2026, 12, 16, 10, 0, 0))
    servicio, _, repositorio_intento, _ = crear_servicio(reloj)
    servicio.registrar_usuario('Persona', 'persona@viajes.cl', 'ClaveSegura1')

    for _ in range(4):
        with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
            servicio.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')

    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')

    estado = repositorio_intento.obtener('persona@viajes.cl')
    assert estado.fallos == 5
    assert estado.bloqueado_hasta == reloj.ahora + timedelta(minutes=5)

    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio.iniciar_sesion('persona@viajes.cl', 'ClaveSegura1')

    reloj.avanzar(minutes=4, seconds=59)
    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio.iniciar_sesion('persona@viajes.cl', 'ClaveSegura1')

    reloj.avanzar(seconds=1)
    sesion = servicio.iniciar_sesion('persona@viajes.cl', 'ClaveSegura1')
    assert sesion.correo == 'persona@viajes.cl'
    assert repositorio_intento.obtener('persona@viajes.cl') is None


def test_login_correcto_reinicia_el_contador():
    servicio, _, repositorio_intento, _ = crear_servicio()
    servicio.registrar_usuario('Persona', 'persona@viajes.cl', 'ClaveSegura1')

    for _ in range(3):
        with pytest.raises(ErrorAutenticacion):
            servicio.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')
    servicio.iniciar_sesion('persona@viajes.cl', 'ClaveSegura1')
    assert repositorio_intento.obtener('persona@viajes.cl') is None

    for _ in range(4):
        with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
            servicio.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')


def test_correo_inexistente_tambien_se_bloquea():
    servicio, _, repositorio_intento, _ = crear_servicio()
    for _ in range(4):
        with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
            servicio.iniciar_sesion('nadie@viajes.cl', 'Incorrecta1')
    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio.iniciar_sesion('nadie@viajes.cl', 'Incorrecta1')
    assert repositorio_intento.obtener('nadie@viajes.cl').bloqueado_hasta is not None


def test_password_de_mas_de_72_bytes_no_rompe_el_login():
    servicio, _, _, _ = crear_servicio()
    servicio.registrar_usuario('Persona', 'persona@viajes.cl', 'ClaveSegura1')
    with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
        servicio.iniciar_sesion('persona@viajes.cl', 'A1' * 40)
    with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
        servicio.iniciar_sesion('nadie@viajes.cl', 'A1' * 40)


def test_los_intentos_persisten_entre_instancias_del_servicio():
    repositorio_usuario = RepositorioUsuarioFalso()
    repositorio_intento = RepositorioIntentoFalso()
    reloj = RelojFalso(datetime(2026, 12, 16, 10, 0, 0))
    servicio_uno = ServicioUsuario(repositorio_usuario, repositorio_intento, reloj)
    servicio_uno.registrar_usuario('Persona', 'persona@viajes.cl', 'ClaveSegura1')

    for _ in range(3):
        with pytest.raises(ErrorAutenticacion):
            servicio_uno.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')

    servicio_dos = ServicioUsuario(repositorio_usuario, repositorio_intento, reloj)
    with pytest.raises(ErrorAutenticacion, match='Credenciales inválidas'):
        servicio_dos.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')
    with pytest.raises(ErrorAutenticacion, match='Demasiados intentos fallidos'):
        servicio_dos.iniciar_sesion('persona@viajes.cl', 'Incorrecta1')
