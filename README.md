# Viajes Aventura

Aplicación de consola para gestionar destinos, paquetes y reservas de viajes,
con usuarios clientes y administradores (Python + Peewee + MySQL).
Versión 2.0: autenticación con hash bcrypt, bloqueo persistente de intentos
fallidos, validaciones de negocio, transacciones con bloqueo de fila y suite
de pruebas automatizadas.

## Requisitos

- Python 3.11 o superior
- MySQL 8 o superior (por ejemplo, WAMP)

## Instalación

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Para ejecutar las pruebas y las herramientas de auditoría:

```powershell
pip install -r requirements-dev.txt
```

## Configuración

Copie `.env.example` como `.env` y complete las credenciales de MySQL:

```
db=viajes_aventura
host=localhost
port=3306
user=viajes_app
password=su_clave
```

El archivo `.env` está en `.gitignore` y no debe compartirse ni versionarse.

## Base de datos

Ejecute primero el esquema y luego el usuario restringido de MySQL (cambie
antes `CAMBIAR_CLAVE` en el archivo):

```powershell
mysql -u root -p < datos/sql/2026.12.15_04.19_DDL_viajes_aventura.sql
mysql -u root -p < datos/sql/2026.12.16_05.36_DDL_usuario_app.sql
```

El esquema incluye la tabla `intentos_fallidos`. Si la base de datos se creó
antes del 16 de diciembre de 2026, aplique la migración (como `root`):

```powershell
mysql -u root -p < datos/sql/2026.12.16_10.00_DDL_intentos_fallidos.sql
```

Luego use en `.env` el usuario `viajes_app` con la clave aleatoria elegida.
Ese usuario solo tiene permisos `SELECT, INSERT, UPDATE, DELETE` sobre
`viajes_aventura.*`; no puede crear ni modificar tablas.

## Datos de demostración

```powershell
python scripts/cargar_datos_demo.py
```

El script no duplica registros existentes y crea usuarios, destinos, paquetes
y reservas de ejemplo. La cuenta de cliente demo es solo para pruebas locales.

Si cambia el costo base de un destino desde la aplicación, el costo total de
los paquetes que lo incluyen se recalcula automáticamente en la misma
transacción. Para recalcular paquetes existentes de forma manual:

```powershell
python scripts/recalcular_costos.py
```

## Crear un administrador

```powershell
python scripts/crear_admin.py
```

El registro público solo crea clientes; el rol `admin` se otorga únicamente
con este script.

## Iniciar la aplicación

```powershell
python app.py
```

La cancelación de una reserva exige confirmación (`s/n`). Tras cinco intentos
fallidos de inicio de sesión, la cuenta (o el correo ingresado) queda bloqueada
durante cinco minutos; el bloqueo se guarda en MySQL y se mantiene aunque se
reinicie la aplicación.

## Pruebas y auditoría

```powershell
python -m pytest
python -m bandit -r app.py auxiliares datos negocio presentacion scripts
python -m pip_audit -r requirements.txt
```

Las pruebas de integración usan la base de datos real dentro de transacciones
que se revierten al terminar, por lo que no dejan datos de prueba. La evidencia
de la última ejecución está en `docs/auditoria_seguridad/`.

## Documentación

- `docs/Documentacion_Viajes_Aventura.pdf` y `.docx`: informe técnico del sistema.
- `docs/diagramas/`: diagramas BPMN 2.0, casos de uso UML, clases UML y
  arquitectura.

## Autor

Darío Candia Jiménez.
