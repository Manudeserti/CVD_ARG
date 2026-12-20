from fastapi import APIRouter, HTTPException, Response, status, Depends
from database.database import cursor_db, get_db_connection, error_interno
from routers.transaccion_router import SE_PUEDE_RECLAMAR
from schemas.usuario_schema import UsuarioCreate, UsuarioResponse, UsuarioLogin, UsuarioDatos, CambioPassword, Confirmacion
from utils.security import hash_password, verify_password, crear_token_acceso, get_usuario_actual, poner_cookie_sesion, borrar_cookie_sesion

router = APIRouter(
    prefix="/api/usuarios",
    tags=["Usuarios"]
)

# Contra la prueba de contraseñas por fuerza bruta: el bloqueo es temporal, nunca permanente
MAX_INTENTOS_LOGIN = 5
MINUTOS_BLOQUEO = 15

# --- ENDPOINT POST (Registro) ---
@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def registrar_usuario(usuario: UsuarioCreate):
    """
    Registra un nuevo usuario en la plataforma. 
    La contraseña se encripta automáticamente con bcrypt.
    """
    conexion = None
    cursor = None
    
    try:
        conexion = get_db_connection()
        cursor = conexion.cursor()
        
        # 1. Encriptamos la contraseña en texto plano que nos manda Pydantic
        hashed_pwd = hash_password(usuario.password)
        
        # 2. Preparamos el INSERT
        insert_query = """
            INSERT INTO usuarios (email, nombre, apellido, password_hash, telefono, acepto_privacidad_en)
            VALUES (%s, %s, %s, %s, %s, now())
            RETURNING id, email, nombre, apellido, telefono, rol, fecha_registro;
        """
        
        # 3. Ejecutamos enviando la clave ya encriptada
        cursor.execute(insert_query, (
            usuario.email, 
            usuario.nombre,
            usuario.apellido, 
            hashed_pwd, 
            usuario.telefono
        ))
        
        nuevo_usuario = cursor.fetchone()
        conexion.commit()
        
        # 4. Devolvemos los datos en un diccionario que coincide con nuestro UsuarioResponse
        return {
            "id": nuevo_usuario[0],
            "email": nuevo_usuario[1],
            "nombre": nuevo_usuario[2],
            "apellido": nuevo_usuario[3],
            "telefono": nuevo_usuario[4],
            "rol": nuevo_usuario[5],
            "fecha_registro": nuevo_usuario[6]
        }
        
    except Exception as e:
        if conexion:
            conexion.rollback()
            
        # Si el error menciona "unique constraint", es porque el mail ya existe
        if "unique constraint" in str(e).lower() or "UniqueViolation" in str(type(e).__name__):
            raise HTTPException(status_code=400, detail="Este correo electrónico ya está registrado.")
            
        raise error_interno("Error al registrar usuario")
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()


# --- ENDPOINT POST (Login) ---
@router.post("/login", status_code=status.HTTP_200_OK)
def login_usuario(credenciales: UsuarioLogin, response: Response):
    """
    Verifica las credenciales y, si son válidas, guarda el token JWT en la cookie de sesión.
    El token no va en el cuerpo de la respuesta, para que JavaScript nunca lo vea.
    """
    conexion = None
    cursor = None
    
    try:
        conexion = get_db_connection()
        cursor = conexion.cursor()
        
        # FOR UPDATE: dos intentos simultáneos no pueden pisarse el contador
        query = """
            SELECT id, email, nombre, apellido, password_hash, rol, bloqueado_hasta > now()
            FROM usuarios WHERE email = %s FOR UPDATE;
        """
        cursor.execute(query, (credenciales.email,))
        usuario_db = cursor.fetchone()
        
        if not usuario_db:
            raise HTTPException(status_code=401, detail="Credenciales incorrectas")

        # Mientras dure el bloqueo ni siquiera se prueba la contraseña
        if usuario_db[6]:
            raise HTTPException(
                status_code=429,
                detail=f"Demasiados intentos fallidos. Probá de nuevo en {MINUTOS_BLOQUEO} minutos."
            )
            
        hash_guardado = usuario_db[4]
        clave_correcta = verify_password(credenciales.password, hash_guardado)
        
        if not clave_correcta:
            # Al llegar al máximo se bloquea por un rato y el contador vuelve a cero
            cursor.execute("""
                UPDATE usuarios SET
                    intentos_fallidos = CASE WHEN intentos_fallidos + 1 >= %(max)s THEN 0 ELSE intentos_fallidos + 1 END,
                    bloqueado_hasta = CASE WHEN intentos_fallidos + 1 >= %(max)s
                                           THEN now() + make_interval(mins => %(mins)s) ELSE bloqueado_hasta END
                WHERE id = %(id)s;
            """, {"max": MAX_INTENTOS_LOGIN, "mins": MINUTOS_BLOQUEO, "id": usuario_db[0]})
            conexion.commit()
            raise HTTPException(status_code=401, detail="Credenciales incorrectas")

        cursor.execute(
            "UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id = %s;",
            (usuario_db[0],)
        )
        conexion.commit()
            
        # 1. Elegimos qué datos queremos "guardar" adentro del token
        token_data = {
            "sub": credenciales.email,
            "id": str(usuario_db[0]),
            "rol": usuario_db[5]
        }
        
        # 2. Fabricamos el token
        token = crear_token_acceso(token_data)
        
        # 3. Lo guardamos en la cookie y devolvemos solo los datos para mostrar
        poner_cookie_sesion(response, token)
        return {
            "usuario": {
                "id": usuario_db[0],
                "nombre": usuario_db[2],
                "apellido": usuario_db[3],
                "rol": usuario_db[5]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise error_interno("Error interno del servidor")
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()


# --- ENDPOINT POST (Cierre de sesión) ---
@router.post("/logout", status_code=status.HTTP_200_OK)
def logout_usuario(response: Response):
    """
    Borra la cookie de sesión. JavaScript no puede borrarla por su cuenta porque es httpOnly.
    """
    borrar_cookie_sesion(response)
    return {"ok": True}


# --- ENDPOINT GET (Perfil Privado) ---
@router.get("/mi-perfil", status_code=status.HTTP_200_OK)
def ver_perfil_privado(usuario_actual: dict = Depends(get_usuario_actual)):
    """
    Ruta protegida. Solo se puede acceder con un Token JWT válido.
    """
    # Como el token solo guarda sub (email), id y rol, no hace falta tocar nada acá.
    return {
        "status": "success",
        "message": "¡Lograste pasar el control de seguridad!",
        "datos_del_token": usuario_actual
    }


# --- Mi cuenta ---
def _exigir_password(cursor, usuario_id, password: str) -> None:
    """Las acciones sensibles de la cuenta piden de nuevo la contraseña: una sesión abierta en otro celular no alcanza."""
    cursor.execute("SELECT password_hash FROM usuarios WHERE id = %s AND borrado_en IS NULL FOR UPDATE;", (str(usuario_id),))
    fila = cursor.fetchone()
    if not fila or not verify_password(password, fila[0]):
        raise HTTPException(status_code=400, detail="La contraseña no es correcta.")


@router.get("/mi-cuenta", status_code=status.HTTP_200_OK)
def ver_mi_cuenta(usuario_actual: dict = Depends(get_usuario_actual)):
    """Los datos de la cuenta, para mostrarlos y modificarlos."""
    with cursor_db("Error al obtener la cuenta") as cursor:
        cursor.execute("SELECT email, nombre, apellido, telefono FROM usuarios WHERE id = %s AND borrado_en IS NULL;", (usuario_actual["id"],))
        fila = cursor.fetchone()
    if not fila:
        raise HTTPException(status_code=404, detail="La cuenta no existe.")
    return {"email": fila[0], "nombre": fila[1], "apellido": fila[2], "telefono": fila[3]}


@router.put("/mi-cuenta", status_code=status.HTTP_200_OK)
def modificar_mi_cuenta(datos: UsuarioDatos, usuario_actual: dict = Depends(get_usuario_actual)):
    """Cambia el nombre, el apellido y el teléfono. El correo no se cambia: identifica la cuenta."""
    with cursor_db("Error al modificar la cuenta") as cursor:
        cursor.execute("""
            UPDATE usuarios SET nombre = %s, apellido = %s, telefono = %s
            WHERE id = %s AND borrado_en IS NULL RETURNING id, nombre, apellido, rol;
        """, (datos.nombre, datos.apellido, datos.telefono or None, usuario_actual["id"]))
        fila = cursor.fetchone()
    if not fila:
        raise HTTPException(status_code=404, detail="La cuenta no existe.")
    return {"usuario": {"id": fila[0], "nombre": fila[1], "apellido": fila[2], "rol": fila[3]}}


@router.post("/mi-cuenta/password", status_code=status.HTTP_200_OK)
def cambiar_password(datos: CambioPassword, usuario_actual: dict = Depends(get_usuario_actual)):
    with cursor_db("Error al cambiar la contraseña") as cursor:
        _exigir_password(cursor, usuario_actual["id"], datos.actual)
        cursor.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s;", (hash_password(datos.nueva), usuario_actual["id"]))
    return {"ok": True}


@router.post("/mi-cuenta/borrar", status_code=status.HTTP_200_OK)
def borrar_mi_cuenta(datos: Confirmacion, response: Response, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    Borra la cuenta (Ley 25.326, derecho de supresión). No se puede con una operación o un reclamo en curso.
    Las operaciones cerradas se conservan para el registro de pagos y de reclamos, así que la fila del usuario
    no se elimina: se anonimiza. Sus artículos salen del catálogo y su cuenta de Mercado Pago se desvincula.
    """
    if usuario_actual.get("rol") == "admin":
        raise HTTPException(status_code=403, detail="La cuenta de administrador no se borra desde acá.")
    uid = usuario_actual["id"]
    with cursor_db("Error al borrar la cuenta") as cursor:
        _exigir_password(cursor, uid, datos.password)
        cursor.execute(f"""
            SELECT 1 FROM transacciones_escrow t
            WHERE (t.comprador_id = %(u)s OR t.vendedor_id = %(u)s)
              AND (t.estado_pago IN ('pendiente', 'confirmado', 'en_reclamo') OR {SE_PUEDE_RECLAMAR})
            LIMIT 1;
        """, {"u": uid})
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Tenés una operación o un reclamo en curso. Podés borrar la cuenta cuando se cierre.")
        cursor.execute("""
            UPDATE publicaciones SET estado = 'baja'
            WHERE vendedor_id = %s AND estado IN ('disponible', 'pausada', 'borrador', 'pendiente_colegio');
        """, (uid,))
        cursor.execute("UPDATE solicitudes_institucion SET estado = 'rechazada' WHERE solicitante_id = %s AND estado = 'pendiente';", (uid,))
        cursor.execute("DELETE FROM cuentas_mp WHERE usuario_id = %s;", (uid,))
        # '!' no es un hash de bcrypt: con esa cuenta ya no se puede ingresar. El correo queda libre para registrarse de nuevo
        cursor.execute("""
            UPDATE usuarios SET email = 'borrada-' || id || '@cvd.invalid', nombre = 'Cuenta', apellido = 'borrada',
                telefono = NULL, password_hash = '!', borrado_en = now()
            WHERE id = %s;
        """, (uid,))
    borrar_cookie_sesion(response)
    return {"ok": True}

