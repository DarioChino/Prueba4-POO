CREATE DATABASE IF NOT EXISTS viajes_aventura
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE viajes_aventura;

CREATE TABLE usuarios (
    id INTEGER AUTO_INCREMENT,
    nombre VARCHAR(100) NOT NULL,
    correo VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(20) NOT NULL DEFAULT 'cliente',
    fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_usuarios PRIMARY KEY (id),
    CONSTRAINT uk_usuarios_correo UNIQUE (correo)
) ENGINE = InnoDB COMMENT = 'Usuarios del sistema y sus credenciales de acceso';

CREATE TABLE destinos (
    id INTEGER AUTO_INCREMENT,
    nombre VARCHAR(100) NOT NULL,
    pais VARCHAR(60) NOT NULL,
    descripcion TEXT NULL,
    costo_base DECIMAL(10, 2) NOT NULL,
    activo TINYINT(1) NOT NULL DEFAULT 1,

    CONSTRAINT pk_destinos PRIMARY KEY (id)
) ENGINE = InnoDB COMMENT = 'Destinos turísticos disponibles';

CREATE TABLE paquetes (
    id INTEGER AUTO_INCREMENT,
    nombre VARCHAR(100) NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    cupos INTEGER NOT NULL,
    costo_total DECIMAL(10, 2) NOT NULL,

    CONSTRAINT pk_paquetes PRIMARY KEY (id)
) ENGINE = InnoDB COMMENT = 'Paquetes de viaje ofrecidos';

CREATE TABLE paquete_destino (
    paquete_id INTEGER NOT NULL,
    destino_id INTEGER NOT NULL,

    CONSTRAINT pk_paquete_destino PRIMARY KEY (paquete_id, destino_id),
    CONSTRAINT fk_paquete_destino_paquetes FOREIGN KEY (paquete_id) REFERENCES paquetes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_paquete_destino_destinos FOREIGN KEY (destino_id) REFERENCES destinos(id)
        ON DELETE RESTRICT
) ENGINE = InnoDB COMMENT = 'Relación entre paquetes y sus destinos';

CREATE TABLE reservas (
    id INTEGER AUTO_INCREMENT,
    usuario_id INTEGER NOT NULL,
    paquete_id INTEGER NOT NULL,
    fecha_reserva DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado VARCHAR(20) NOT NULL DEFAULT 'pendiente',

    CONSTRAINT pk_reservas PRIMARY KEY (id),
    CONSTRAINT fk_reservas_usuarios FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_reservas_paquetes FOREIGN KEY (paquete_id) REFERENCES paquetes(id)
        ON DELETE RESTRICT
) ENGINE = InnoDB COMMENT = 'Reservas de paquetes realizadas por usuarios';

CREATE TABLE intentos_fallidos (
    correo VARCHAR(100) NOT NULL,
    fallos INTEGER NOT NULL DEFAULT 0,
    bloqueado_hasta DATETIME NULL,

    CONSTRAINT pk_intentos_fallidos PRIMARY KEY (correo)
) ENGINE = InnoDB COMMENT = 'Intentos fallidos de inicio de sesión por correo';
