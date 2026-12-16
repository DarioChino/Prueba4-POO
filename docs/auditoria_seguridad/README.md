# Evidencia de pruebas y auditoría de seguridad

Fecha de ejecución: 16 de diciembre de 2026. Entorno: Python 3.11.9, MySQL 9.1.0.

## Pruebas automatizadas

- Comando: `python -m pytest`
- Resultado: 41 pruebas aprobadas, 0 fallidas (`pytest_despues.txt`).
- Cobertura de la suite: reglas de usuarios y contraseñas, bloqueo persistente de
  intentos fallidos, validaciones de destinos, paquetes y menú, CRUD contra MySQL
  dentro de transacciones con reversa, recálculo automático de costos, permisos por
  rol (RNF-03), borrado restringido por claves foráneas, inyección SQL y
  persistencia del bloqueo entre instancias del servicio.

## Bandit (análisis estático)

- Comando: `python -m bandit -r app.py auxiliares datos negocio presentacion scripts -f txt`
- Antes: 0 hallazgos en 1577 líneas (`bandit_antes.txt`).
- Después: 0 hallazgos en 1755 líneas (`bandit_despues.txt`, `bandit_despues.json`).
- Sin líneas omitidas con `#nosec`.

## pip-audit (vulnerabilidades en dependencias)

- Comando: `python -m pip_audit -r requirements.txt`
- Antes: sin vulnerabilidades conocidas (`pip_audit_antes.txt`).
- Después: sin vulnerabilidades conocidas (`pip_audit_despues.txt`,
  `pip_audit_despues.json`).

## Permisos de MySQL verificados

El usuario `viajes_app@localhost` solo tiene `SELECT, INSERT, UPDATE, DELETE`
sobre `viajes_aventura.*`; se comprobó que un `CREATE TABLE` es rechazado con
`CREATE command denied`.
