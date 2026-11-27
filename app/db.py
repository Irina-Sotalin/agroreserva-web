"""Conexión a PostgreSQL para AgroReserva.

Las credenciales se leen de variables de entorno. Cada integrante las define
en un archivo .env en la raíz del repositorio (que no se sube a GitHub).
Ver SETUP.md para las instrucciones.
"""
import os
from contextlib import closing

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

# Carga el archivo .env de la raíz del repositorio si existe.
load_dotenv()


def get_conn():
    """Abre una conexion nueva a PostgreSQL con los valores de las variables DB."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "agroreserva"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASS", ""),
    )


def consultar(sql, params=None):
    """Ejecuta un SELECT y devuelve una lista de diccionarios."""
    with closing(get_conn()) as conn:
        with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def ejecutar(sql, params=None):
    """Ejecuta un INSERT, UPDATE o DELETE y confirma la transacción."""
    with closing(get_conn()) as conn:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
