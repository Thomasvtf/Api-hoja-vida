from flask import Flask, request, jsonify
from database import conectar_bd
from flask_cors import CORS
from dotenv import load_dotenv
import os
load_dotenv()
from flask_jwt_extended import (JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt)
from werkzeug.security import (generate_password_hash, check_password_hash)
from functools import wraps

app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
if not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("No se encontro la llave JWT")
jwt = JWTManager(app)
CORS(app)

def rol_requerido(rol):
    def decorador(funcion):
        @wraps(funcion)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()

            if claims.get("rol") != rol:
                return jsonify({"mensaje":"No tiene permiso para acceder"}), 403

            return funcion(*args, **kwargs)
        return wrapper
    return decorador

@app.route("/")
def inicio():
    return "Api hoja de vida funcionamiento"

@app.route("/api/registro-usuario", methods=["POST"])
def registro_usuario():
    conec = conectar_bd()
    cursor = conec.cursor()

    datos = request.json
    if not datos:
        return {"Mensaje": "No se enviaron datos"}, 400

    if isinstance(datos.get("correo"), dict):
        sub_diccionario = datos["correo"]
        correo_nuevo = sub_diccionario.get("correo", "").strip()
        nombre = sub_diccionario.get("nombre", "").strip().lower()
        password = sub_diccionario.get("password", "")
    else:
        correo_nuevo = datos.get("correo", "").strip()
        nombre = datos.get("nombre", "").strip().lower()
        password = datos.get("password", "")

    # Validar que ningún campo esté vacío
    campos = {
        "nombre": nombre,
        "correo": correo_nuevo,
        "password": password
    }

    for campo, valor_campo in campos.items():
        if valor_campo is None or str(valor_campo).strip() == "":
            return {"Mensaje": f"El campo '{campo}' no puede estar vacío"}, 400

    # Validar contraseña entre 8 y 15 caracteres
    if not (8 <= len(str(password)) <= 15):
        return {"Mensaje": "La contraseña debe tener entre 8 y 15 caracteres"}, 400

   

    cursor.execute("SELECT correo FROM usuarios WHERE correo = %s", [correo_nuevo])
    busqueda = cursor.fetchone()

    if busqueda:
        cursor.close()
        conec.close()
        return {"Mensaje": "El correo ya existe"}, 400

    password_hash = generate_password_hash(password)
    
    sql = """INSERT INTO usuarios (nombre, correo, password, rol)
             VALUES (%s, %s, %s, 'aprendiz')"""

    cursor.execute(sql, (nombre, correo_nuevo, password_hash))
    conec.commit()

    id_generado = cursor.lastrowid

    cursor.close()
    conec.close()

    return {"Mensaje": "Usuario registrado exitosamente", "id": id_generado}, 201

@app.route("/api/login", methods=["POST"])
def login():
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    datos = request.get_json()
    correo = datos.get("correo", "").strip().lower()
    password = datos.get ("password", "")

    cursor.execute ("""
    SELECT id, nombre, correo, password, rol, estado
    FROM usuarios WHERE correo = %s
    """, (correo,))
    usuario = cursor.fetchone()


    
    if not usuario or not check_password_hash(
        usuario["password"], password
    ):
        return jsonify({"Mensaje":"Correo o contraseña incorrectos"}), 401

    token = create_access_token(
        identity = str(usuario["id"]),
        additional_claims = {"rol": usuario["rol"]}
    )

    cursor.close()
    conec.close()

    return jsonify({
        "mensaje": "Inicio de sesión correcto",
        "token": token,
        "usuario": {
            "id":usuario["id"],
            "nombre":usuario["nombre"],
            "correo":usuario["correo"],
            "rol":usuario["rol"],

        }
    }), 200

@app.route("/probar")
def probar_bd():
    conec = conectar_bd()
    if conec.is_connected():
        conec.close()
        
        return {
            "mensaje":"database conectada"
        }
        
@app.route("/api/registro-hoja-vida/<int:id>", methods = ["POST"])
def registro_hoja_vida(id):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json
    
     # Limpieza de datos (El código que añadimos antes)
    if isinstance(datos.get("correo"), dict):
        sub_diccionario = datos["correo"]
        correo_nuevo = sub_diccionario.get("correo")
        nombre = sub_diccionario.get("nombre")
        edad = sub_diccionario.get("edad")
        ciudad = sub_diccionario.get("ciudad")
        programa = sub_diccionario.get("programa")
        ficha = sub_diccionario.get("ficha")
        jornada = sub_diccionario.get("jornada")
        fotografia = sub_diccionario.get("foto")
    else:
        correo_nuevo = datos.get("correo")
        nombre = datos.get("nombre")
        edad = datos.get("edad")
        ciudad = datos.get("ciudad")
        programa = datos.get("programa")
        ficha = datos.get("ficha")
        jornada = datos.get("jornada")
        fotografia = datos.get("fotografia")
    
    #Consultar si el correo ya existe
    cursor.execute("SELECT correo FROM hojas_vida WHERE correo = %s", [correo_nuevo])
    busqueda = cursor.fetchone()

    cursor.execute("SELECT id FROM usuarios WHERE id = %s", (id,))
    existe = cursor.fetchone()
    
    if existe is None:
        cursor.close()
        conec.close()
        return {"Mensaje":"Id no existe"}, 404
    
    if busqueda:
        cursor.close()
        conec.close()
        

        return {"Mensaje":"El correo ya existe"}
        
    sql = """INSERT INTO hojas_vida (nombre, edad, ciudad, correo, fotografia, programa, ficha, jornada, usuario_id) 
             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
    valor = (
        nombre,
        edad,
        ciudad,
        correo_nuevo,
        fotografia,
        programa,
        ficha,
        jornada,
        id
    )
    
    cursor.execute(sql,valor)
    conec.commit()
    
    #Manejo del id de la hoja de vida
    id_generado = cursor.lastrowid
    
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Hoja de vida creada","id": id_generado}

@app.route("/api/hojas-vida/<int:id>", methods=["GET"])
@jwt_required()
def obtener_hojasvidaid(id):
    
    conec = conectar_bd()
    cursor = conec.cursor(dictionary = True)
    
    cursor.execute("SELECT * FROM hojas_vida WHERE id = %s", (id,))
    
    datos = cursor.fetchone()
    
    
    cursor.close()
    conec.close()
    
    #Qué pasa cuando es nulo
    if datos is None:
        return{"mensaje":"No se encontro la hoja de vida"}
    else:
        return datos
        

@app.route("/api/hojas-vida", methods = ["GET"])
@rol_requerido("reclutador")
@jwt_required()
def obtener_hojasvida():
    #return{
    #    "mensaje":"Listado de hojas de vida"
    #}
    conec = conectar_bd()
    cursor = conec.cursor()
    
    cursor.execute("SELECT * FROM hojas_vida")
    listado = cursor.fetchall()
            
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Listado de hojas de vida", "":listado }

#Eliminar hoja de vida
@app.route("/api/eliminar-hoja-vida/<int:id>", methods = ["DELETE"])
@jwt_required()
def eliminar_hoja_vida(id):
    usuario_id = int(get_jwt_identity())
    rol = get_jwt().get("rol")

    if rol != "aprendiz":
        return jsonify({
            "mensaje":"No tienes permiso para eliminar las hojas de vida"
        }), 403

    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT id FROM hojas_vida WHERE id = %s and usuario_id = %s", (id, usuario_id))
    
        datos = cursor.fetchone()
    
        if datos is None:
            cursor.close()
            conec.close()
            return{"Mensaje":"El id no existe"}
        else:
            cursor.execute("DELETE FROM hojas_vida WHERE id = %s and usuario_id = %s", (id, usuario_id))
        
            conec.commit()
            
            cursor.close()
            conec.close()
            
            return {"Mensaje":"Registro eliminado"}, 200
    
    except Exception:
        conec.rollback()
        raise

    finally:
        cursor.close()
        conec.close()
    
#Actualizar hoja de vida
@app.route("/api/actualizar-hoja-vida/<int:id>", methods = ["PUT"])
@jwt_required()
def actualizar_hoja_vida(id):
    datos = request.json
    conec = conectar_bd()
    cursor = conec.cursor(buffered = True)
    
    buscar = """SELECT id FROM hojas_vida WHERE id = %s"""
    cursor.execute(buscar,(id,))

    result = cursor.fetchone()
    
    if result is None:
        cursor.close()
        conec.close()
        return {"Mensaje":"No se encontro la hoja de vida"}, 404
    
    #Validar correo
    sql = """SELECT id FROM hojas_vida WHERE correo = %s and id != %s"""
    cursor.execute(sql, (datos["correo"], id))
    resul = cursor.fetchone()
    
    if resul is not None:
        cursor.close()
        conec.close()
        return{"Mensaje":"El correo ya esta en uso."}, 400

    #Actualizar hoja vida
    sql1 = """UPDATE hojas_vida SET nombre = %s, edad = %s, ciudad = %s, correo = %s, fotografia = %s, programa = %s, ficha = %s, jornada = %s WHERE id = %s"""
    valor = (
            datos ["nombre"],
            datos ["edad"],
            datos ["ciudad"],
            datos ["correo"],
            datos.get("fotografia"),
            datos ["programa"],
            datos ["ficha"],
            datos ["jornada"],
            id
        )

    cursor.execute(sql1,valor)
    conec.commit()
    
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Hoja de vida actualizada","id": id}, 200


#----------------------------------------------#
#                    ESTUDIOS                  #
#----------------------------------------------#

#Registro estudios
@app.route("/api/registro-estudios/<int:id>", methods = ["POST"])
@jwt_required()
def registro_estudios(id):
    conec = conectar_bd()
    cursor = conec.cursor(buffered = True)
    datos = request.json

    if isinstance(datos.get("nivel"), dict):
        sub_diccionario = datos["nivel"]
        nivel = sub_diccionario.get("nivel")
        institucion = sub_diccionario.get("institucion")
        titulo = sub_diccionario.get("titulo")
        anio_graduacion = sub_diccionario.get("anio_graduacion")
    else:
        nivel = datos.get("nivel")
        institucion = datos.get("institucion")
        titulo = datos.get("titulo")
        anio_graduacion = datos.get("anio_graduacion")

    #Verificar si existe el id de hoja de vida
    cursor.execute("SELECT id FROM hojas_vida WHERE id = %s", (id,))
    existe = cursor.fetchone()
    
    if existe is None:
        cursor.close()
        conec.close()
        return {"Mensaje":"Id no existe"}, 404

    sql = """INSERT INTO estudios (hoja_vida_id, nivel, institucion, titulo, anio_graduacion) VALUES (%s, %s, %s, %s, %s)"""
    valor = (
        id,
        nivel,
        institucion,
        titulo,
        anio_graduacion,
    )
    
    cursor.execute(sql,valor)
    conec.commit()
    
    #Manejo del id de la hoja de vida
    id_generado = cursor.lastrowid
    
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Estudo creado","id": id_generado}, 201

#Consultar estudios de una hoja de vida
@app.route("/api/estudios-hoja-vida/<int:id>", methods = ["GET"])
@jwt_required()
def estudios_hoja_vida(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True) 
        
    sql = """
        SELECT h.id AS hoja_vida_id, h.nombre, e.id AS estudio_id, 
               e.nivel, e.institucion, e.titulo, e.anio_graduacion 
        FROM hojas_vida h 
        LEFT JOIN estudios e ON h.id = e.hoja_vida_id 
        WHERE h.id = %s
    """
    cursor.execute(sql, (id,))
    datos = cursor.fetchall()
    
    cursor.close()
    conec.close()
    
    if not datos:
        return {"Mensaje": "No se encontro la hoja de vida"}, 404
        
    if datos[0]['estudio_id'] is None:
        return {"Mensaje": "El id no tiene estudios"}, 200 
        
    return {"estudios": datos}, 200


#Consultar un estudio especifico.
@app.route("/api/consultar-estudio/<int:id>", methods = ["GET"])

def consultar_estudio(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    
    sql = """SELECT * FROM estudios WHERE id = %s"""
    
    cursor.execute(sql, (id,))
    datos = cursor.fetchone()
    
    cursor.close()
    conec.close()
    
    if datos is None:
        return {"Mensaje":"No se encontraron estudios"}, 200
    
    return {"estudios":datos}

# Actualizar estudio
@app.route("/api/actualizar-estudio/<int:id>", methods = ["PUT"])
@jwt_required()
def actualizar_estudio(id):
    datos = request.json
    conec = conectar_bd()
    cursor = conec.cursor(buffered = True)
    
    buscar = """SELECT id FROM estudios WHERE id = %s"""
    cursor.execute(buscar,(id,))

    result = cursor.fetchone()
    
    if result is None:
        cursor.close()
        conec.close()
        return {"Mensaje":"No se encontro estudios"}, 404

    #Actualizar estudios
    sql = """UPDATE estudios SET nivel = %s, institucion = %s, titulo = %s, anio_graduacion = %s WHERE id = %s"""
    valor = (
            datos ["nivel"],
            datos ["institucion"],
            datos ["titulo"],
            datos ["anio_graduacion"],
            id
        )

    cursor.execute(sql,valor)
    conec.commit()
    
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Estudios actualizada","id": id}, 200
    
#Eliminar estudio
@app.route("/api/eliminar-estudio/<int:id>", methods = ["DELETE"])
@jwt_required()
def eliminar_estudio(id):
    conec = conectar_bd()
    cursor = conec.cursor()
    
    cursor.execute("SELECT id FROM estudios WHERE id = %s", (id,))
    
    datos = cursor.fetchone()
    
    if datos is None:
        cursor.close()
        conec.close()
        return{"Mensaje":"El id no existe"}, 404
    else:
        cursor.execute("DELETE FROM estudios WHERE id = %s", (id,))
     
        conec.commit()
        
        cursor.close()
        conec.close()
        
        return {"Mensaje":"Estudio eliminado"}
    
    
#------------------------------------------------------#
#                    Experiencias                      #
#------------------------------------------------------#

#Registro experiencias
@app.route("/api/registro-experiencia/<int:id>", methods = ["POST"])

def registro_experiencia(id):
    conec = conectar_bd()
    cursor = conec.cursor(buffered = True)
    datos = request.json

    #Verificar si existe el id de hoja de vida
    cursor.execute("SELECT id FROM hojas_vida WHERE id = %s", (id,))
    existe = cursor.fetchone()
    
    if existe is None:
        cursor.close()
        conec.close()
        return {"Mensaje":"Id no existe"}, 404

    lista_experiencias = datos.get("experiencias", [])

    sql = """INSERT INTO experiencias (hoja_vida_id, empresa, cargo, tiempo, funciones) VALUES (%s, %s, %s, %s, %s)"""
    
    for exp in lista_experiencias:
        if isinstance(exp, dict):
            valores_exp = (
                id,
                exp.get("empresa"),                                          
                exp.get("cargo"),                                          
                exp.get("tiempo"),                                          
                exp.get("funciones"),                                          
            )
    
            cursor.execute(sql,valores_exp)

    conec.commit()
    
    #Manejo del id de la hoja de vida
    id_generado = cursor.lastrowid
    
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Experiencia creada","id": id_generado}, 201

#Consultar experiencias de una hoja de vida
@app.route("/api/experiencias-hoja-vida/<int:id>", methods = ["GET"])
@jwt_required()
def experiencia_hoja_vida(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True) 
        
    sql = """
        SELECT h.id AS hoja_vida_id, h.nombre, e.id AS experiencia_id, 
               e.empresa, e.cargo, e.tiempo, e.funciones 
        FROM hojas_vida h 
        LEFT JOIN experiencias e ON h.id = e.hoja_vida_id 
        WHERE h.id = %s
    """
    cursor.execute(sql, (id,))
    datos = cursor.fetchall()
    
    cursor.close()
    conec.close()
    
    if not datos:
        return {"Mensaje": "No se encontro la hoja de vida"}, 404
        
    if datos[0]['experiencia_id'] is None:
        return {"Mensaje": "El id no tiene experiencias"}, 200 
        
    return {"estudios": datos}, 200

#Consultar una experiencia especifica.
@app.route("/api/consultar-experiencia/<int:id>", methods = ["GET"])
@jwt_required()
def consultar_experiencia(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    
    sql = """SELECT * FROM experiencias WHERE id = %s"""
    
    cursor.execute(sql, (id,))
    datos = cursor.fetchone()
    
    cursor.close()
    conec.close()
    
    if datos is None:
        return {"Mensaje":"No se encontraron experiencias"}, 200
    
    return {"Experiencias":datos}

# Actualizar experiencia
@app.route("/api/actualizar-experiencia/<int:id>", methods = ["PUT"])
@jwt_required()
def actualizar_experiencia(id):
    datos = request.json
    conec = conectar_bd()
    cursor = conec.cursor(buffered = True)
    
    buscar = """SELECT id FROM experiencias WHERE id = %s"""
    cursor.execute(buscar,(id,))

    result = cursor.fetchone()
    
    if result is None:
        cursor.close()
        conec.close()
        return {"Mensaje":"No se encontro experiencias"}, 404

    #Actualizar experiencia
    sql = """UPDATE experiencias SET empresa = %s, cargo = %s, tiempo = %s, funciones = %s WHERE id = %s"""
    valor = (
            datos ["empresa"],
            datos ["cargo"],
            datos ["tiempo"],
            datos ["funciones"],
            id
        )

    cursor.execute(sql,valor)
    conec.commit()
    
    cursor.close()
    conec.close()
    
    return {"Mensaje":"Experiencias actualizada","id": id}, 200


#--------------------------------------------#
#                Habilidades                 #
#--------------------------------------------#

#Registro de habilidades
@app.route("/api/registro-habilidad/<int:id>", methods = ["POST"])
@jwt_required()
def registro_habilidades(id):
    conec = conectar_bd()
    cursor = conec.cursor()

    datos = request.json


    sql = """SELECT id FROM experiencias WHERE id = %s"""
    cursor.execute(sql, (id,))

    result = cursor.fetchone()

    if result is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "No se encontró la experiencia"}, 404

    lista_habilidades = datos.get("habilidades", [])

    sql = """INSERT INTO habilidades (experiencias_id, nombre) VALUES (%s, %s)"""

    for habilidades in lista_habilidades:
        if isinstance(habilidades, dict):
            nombre_h = habilidades.get("nombre")
        else:
            nombre_h = habilidades
            
        if nombre_h:
            cursor.execute(sql,(id, nombre_h))

    conec.commit()

    cursor.close()
    conec.close()

    id_generado = cursor.lastrowid

    return {"Mensaje": "Habilidad registrada", "id": id_generado}, 200

#Consultar habilidades de una experiencia
@app.route("/api/habilidades-experiencia/<int:id>", methods = ["GET"])
@jwt_required()
def habilidades_experiencia(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    sql = """SELECT h.id AS habilidad_id, h.nombre, e.id AS experiencia_id, e.empresa, e.cargo
             FROM habilidades h
             LEFT JOIN experiencias e ON h.experiencias_id = e.id
             WHERE e.id = %s"""

    cursor.execute(sql, (id,))
    datos = cursor.fetchall()

    cursor.close()
    conec.close()

    if not datos:
        return {"Mensaje": "No se encontraron habilidades para la experiencia"}, 404

    return {"habilidades": datos}, 200

#consultar una habilidad especifica
@app.route("/api/consultar-habilidad/<int:id>", methods = ["GET"])
@jwt_required()
def consultar_habilidad(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    sql = """SELECT * FROM habilidades WHERE id = %s"""

    cursor.execute(sql, (id,))
    datos = cursor.fetchone()

    cursor.close()
    conec.close()

    if datos is None:
        return {"Mensaje": "No se encontró la habilidad"}, 404

    return {"habilidad": datos}, 200

#Actualizar habilidad
@app.route("/api/actualizar-habilidad/<int:id>", methods = ["PUT"])
@jwt_required()
def actualizar_habilidad(id):
    datos = request.json
    conec = conectar_bd()
    cursor = conec.cursor(buffered=True)

    buscar = """SELECT id FROM habilidades WHERE id = %s"""
    cursor.execute(buscar, (id,))

    result = cursor.fetchone()

    if result is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "No se encontró la habilidad"}, 404

    # Actualizar habilidad
    sql = """UPDATE habilidades SET nombre = %s WHERE id = %s"""
    valor = (
        datos["nombre"],
        id
    )

    cursor.execute(sql, valor)
    conec.commit()

    cursor.close()
    conec.close()

    return {"Mensaje": "Habilidad actualizada", "id": id}, 200

#Eliminar habilidad
@app.route("/api/eliminar-habilidad/<int:id>", methods=["DELETE"])
@jwt_required()
def eliminar_habilidad(id):
    conec = conectar_bd()
    cursor = conec.cursor()

    cursor.execute("SELECT id FROM habilidades WHERE id = %s", (id,))

    datos = cursor.fetchone()

    if datos is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "El id no existe"}, 404
    else:
        cursor.execute("DELETE FROM habilidades WHERE id = %s", (id,))

        conec.commit()

        cursor.close()
        conec.close()

        return {"Mensaje": "Habilidad eliminada"}

#------------------------------------------------------#
#                     Cursos                           #
#------------------------------------------------------#

#Registro cursos
@app.route("/api/registro-curso/<int:id>", methods=["POST"])
@jwt_required()
def registro_curso(id):
    conec = conectar_bd()
    cursor = conec.cursor(buffered=True)
    datos = request.json

    # Verificar si existe el id de hoja de vida
    cursor.execute("SELECT id FROM hojas_vida WHERE id = %s", (id,))
    existe = cursor.fetchone()

    if existe is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "Id no existe"}, 404

    lista_cursos = datos.get("cursos", [])

    sql = """INSERT INTO cursos (hoja_vida_id, nombre) VALUES (%s, %s)"""
    
    for cursos in lista_cursos:
        if isinstance(cursos, dict):
            nombre = cursos.get("nombre")
        else:
            nombre = cursos
            
        if nombre:
            cursor.execute(sql,(id, nombre))

    conec.commit()

    # Manejo del id del curso
    id_generado = cursor.lastrowid

    cursor.close()
    conec.close()

    return {"Mensaje": "Curso creado", "id": id_generado}, 201

#Consultar cursos de una hoja de vida
@app.route("/api/cursos-hoja-vida/<int:id>", methods=["GET"])
@jwt_required()
def cursos_hoja_vida(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    sql = """SELECT c.id AS curso_id, c.nombre, h.id AS hoja_vida_id, h.nombre AS nombre_hoja_vida
             FROM cursos c
             LEFT JOIN hojas_vida h ON c.hoja_vida_id = h.id
             WHERE h.id = %s"""

    cursor.execute(sql, (id,))
    datos = cursor.fetchall()

    cursor.close()
    conec.close()

    if not datos:
        return {"Mensaje": "No se encontraron cursos para la hoja de vida"}, 404

    return {"cursos": datos}, 200

#Consultar un curso especifico
@app.route("/api/consultar-curso/<int:id>", methods=["GET"])
@jwt_required()
def consultar_curso(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    sql = """SELECT * FROM cursos WHERE id = %s"""

    cursor.execute(sql, (id,))
    datos = cursor.fetchone()

    cursor.close()
    conec.close()

    if datos is None:
        return {"Mensaje": "No se encontró el curso"}, 404

    return {"curso": datos}, 200

#Actualizar curso
@app.route("/api/actualizar-curso/<int:id>", methods=["PUT"])
@jwt_required()
def actualizar_curso(id):
    datos = request.json
    conec = conectar_bd()
    cursor = conec.cursor(buffered=True)

    buscar = """SELECT id FROM cursos WHERE id = %s"""
    cursor.execute(buscar, (id,))

    result = cursor.fetchone()

    if result is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "No se encontró el curso"}, 404

    # Actualizar curso
    sql = """UPDATE cursos SET nombre = %s WHERE id = %s"""
    valor = (
        datos["nombre"],
        id
    )

    cursor.execute(sql, valor)
    conec.commit()

    cursor.close()
    conec.close()

    return {"Mensaje": "Curso actualizado", "id": id}, 200
#Eliminar curso
@app.route("/api/eliminar-curso/<int:id>", methods=["DELETE"])
@jwt_required()
def eliminar_curso(id):
    conec = conectar_bd()
    cursor = conec.cursor()

    cursor.execute("SELECT id FROM cursos WHERE id = %s", (id,))

    datos = cursor.fetchone()

    if datos is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "El id no existe"}, 404
    else:
        cursor.execute("DELETE FROM cursos WHERE id = %s", (id,))

        conec.commit()

        cursor.close()
        conec.close()

        return {"Mensaje": "Curso eliminado"}, 200

#------------------------------------------------------#
#                Hoja de vida completa                 #
#------------------------------------------------------#
@app.route("/api/hoja-vida-completa/<int:id>", methods=["GET"])
@jwt_required()
def hoja_vida_completa(id):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    # Consultar la hoja de vida
    cursor.execute("SELECT * FROM hojas_vida WHERE id = %s", (id,))
    hoja_vida = cursor.fetchone()

    if hoja_vida is None:
        cursor.close()
        conec.close()
        return {"Mensaje": "No se encontró la hoja de vida"}, 404

    # Consultar estudios
    cursor.execute("SELECT * FROM estudios WHERE hoja_vida_id = %s", (id,))
    estudios = cursor.fetchall()

    # Consultar experiencias
    cursor.execute("SELECT * FROM experiencias WHERE hoja_vida_id = %s", (id,))
    experiencias = cursor.fetchall()

    # Consultar habilidades para cada experiencia
    for experiencia in experiencias:
        cursor.execute("SELECT * FROM habilidades WHERE experiencias_id = %s", (experiencia['id'],))
        experiencia['habilidades'] = cursor.fetchall()

    # Consultar cursos
    cursor.execute("SELECT * FROM cursos WHERE hoja_vida_id = %s", (id,))
    cursos = cursor.fetchall()

    cursor.close()
    conec.close()

    return {
        "hoja_vida": hoja_vida,
        "estudios": estudios,
        "experiencias": experiencias,
        "cursos": cursos
    }, 200

if __name__ == '__main__':
    app.run(debug = True)