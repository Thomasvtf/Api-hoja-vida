import mysql.connector
import os

def conectar_bd():
    conexion = mysql.connector.connect(
        host = "localhost",
        port = int(os.getenv("DB_PORT", 3307)),
        user = "root",
        password = "",
        database = "hoja_vida"
    )
    
    return conexion