-- Migración para bases de datos creadas antes de agregar el bloqueo persistente
-- de intentos fallidos. La aplicación necesita DML sobre esta tabla.
USE viajes_aventura;

CREATE TABLE IF NOT EXISTS intentos_fallidos (
    correo VARCHAR(100) NOT NULL,
    fallos INTEGER NOT NULL DEFAULT 0,
    bloqueado_hasta DATETIME NULL,

    CONSTRAINT pk_intentos_fallidos PRIMARY KEY (correo)
) ENGINE = InnoDB COMMENT = 'Intentos fallidos de inicio de sesión por correo';
