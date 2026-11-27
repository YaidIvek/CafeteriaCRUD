"""
conexion.py
-----------
Proyecto Final: Sistema de Gestión de Cafetería "Café Aurora"

Este módulo concentra TODA la configuración de la conexión a MySQL para que
el resto de los scripts sólo tengan que hacer:   from conexion import Con, Cur, engine

Se exponen tres objetos:
    Con    -> conexión de mysql.connector (para INSERT / UPDATE / DELETE / SELECT)
    Cur    -> cursor de la conexión anterior
    engine -> motor de SQLAlchemy (lo necesita pandas.read_sql para los análisis)
"""
import os
from urllib.parse import quote_plus

import mysql.connector as mc
from sqlalchemy import create_engine

# ---------------------------------------------------------------------------
# CONFIGURACIÓN  (cámbiala según tu instalación de MySQL)
# También puedes definirla con variables de entorno: CAFE_HOST, CAFE_PORT,
# CAFE_USER y CAFE_PASSWORD, así no queda la contraseña escrita en el código.
# ---------------------------------------------------------------------------
HOST = os.getenv("CAFE_HOST", "localhost")
PORT = int(os.getenv("CAFE_PORT", "3307"))          # en los ejercicios de clase se usó 3307
USER = os.getenv("CAFE_USER", "root")
PASSWORD = os.getenv("CAFE_PASSWORD", "transforme13")
DATABASE = "bd_cafeteria"

# Conexión principal.
# autocommit=True -> cada instrucción se confirma sola; así nunca vemos datos
# "viejos" por una transacción abierta. Para la venta (varias instrucciones que
# deben guardarse todas o ninguna) se abre una transacción manual con
# Con.start_transaction() y se cierra con Con.commit() o Con.rollback().
Con = mc.connect(
    host="localhost",
    port=3307,
    user="root",
    password="transforme13",
    database="bd_cafeteria",
    autocommit=True,
)

# buffered=True evita el error "Unread result found" si una consulta
# no se lee completa antes de ejecutar la siguiente.
Cur = Con.cursor(buffered=True)

# Motor de SQLAlchemy para pandas (quote_plus protege caracteres especiales
# de la contraseña como @ o #).
engine = create_engine(
    f"mysql+mysqlconnector://{USER}:{quote_plus(PASSWORD)}@{HOST}:{PORT}/{DATABASE}"
)
