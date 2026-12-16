"""Conexión a la base de datos MySQL mediante Peewee."""

from decouple import config
from peewee import MySQLDatabase

base_datos = MySQLDatabase(
    config('db'),
    host=config('host'),
    port=config('port', cast=int),
    user=config('user'),
    password=config('password'),
    charset='utf8mb4',
)
