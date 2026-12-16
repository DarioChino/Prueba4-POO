-- Principio de mínimo privilegio: la aplicación solo necesita leer y escribir
-- datos, nunca crear, alterar ni eliminar el esquema. Por eso este usuario
-- recibe únicamente SELECT, INSERT, UPDATE y DELETE sobre viajes_aventura.*.
-- Antes de ejecutar, reemplace 'CAMBIAR_CLAVE' por una clave real y segura.
CREATE USER 'viajes_app'@'localhost' IDENTIFIED BY 'CAMBIAR_CLAVE';

GRANT SELECT, INSERT, UPDATE, DELETE ON viajes_aventura.* TO 'viajes_app'@'localhost';
