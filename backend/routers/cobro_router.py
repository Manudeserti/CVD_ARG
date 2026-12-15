import jwt
import os
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from database.database import cursor_db, error_interno
from utils import cuentas, pagos
from utils.security import ALGORITHM, SECRET_KEY, get_usuario_actual, requerir_usuario_comun

router = APIRouter(
    prefix="/api/cobros",
    tags=["Cobros (cuenta de Mercado Pago del vendedor)"]
)

# Otra clave que la de la sesión: el state viaja en la URL y no tiene que servir para iniciar sesión
CLAVE_STATE = SECRET_KEY + ":vincular-mercado-pago"
MINUTOS_STATE = 30


class Lugar(BaseModel):
    provincia: str = Field(..., min_length=3, max_length=100)
    localidad: str = Field(..., min_length=3, max_length=100)


class Autorizacion(BaseModel):
    code: str = Field(..., max_length=200)
    state: str = Field(..., max_length=1000)


@router.get("/", status_code=status.HTTP_200_OK)
def estado_de_la_cuenta(usuario_actual: dict = Depends(get_usuario_actual)):
    with cursor_db("Error al consultar la cuenta") as cursor:
        return {"vinculada": cuentas.esta_vinculada(cursor, usuario_actual["id"])}


@router.post("/vincular", status_code=status.HTTP_200_OK)
def empezar_vinculacion(lugar: Lugar, usuario_actual: dict = Depends(requerir_usuario_comun)):
    """
    Devuelve la página de Mercado Pago donde el vendedor autoriza a CVD a generar cobros en su cuenta.
    """
    if not os.getenv("MP_QR_CLIENT_ID"):
        raise HTTPException(status_code=503, detail="Los cobros con QR todavía no están configurados.")
    try:
        existe = pagos.ubicar(lugar.provincia, lugar.localidad)
    except Exception:
        raise error_interno("No pudimos consultar la localidad. Probá de nuevo.", 502)
    if not existe:
        raise HTTPException(status_code=400, detail="No encontramos esa localidad. Elegí una de la lista.")

    state = jwt.encode({
        "id": str(usuario_actual["id"]), **lugar.model_dump(),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_STATE)
    }, CLAVE_STATE, algorithm=ALGORITHM)
    return {"url": pagos.url_autorizacion(state)}


@router.post("/autorizacion", status_code=status.HTTP_200_OK)
def terminar_vinculacion(datos: Autorizacion, usuario_actual: dict = Depends(requerir_usuario_comun)):
    """
    Recibe el código que Mercado Pago le dio al navegador del vendedor y guarda su cuenta.
    """
    try:
        pedido = jwt.decode(datos.state, CLAVE_STATE, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=400, detail="El pedido venció. Volvé a vincular tu cuenta.")
    # Quien termina tiene que ser quien empezó: si no, se podría colgar la cuenta de uno en la de otro
    if pedido["id"] != str(usuario_actual["id"]):
        raise HTTPException(status_code=403, detail="Este pedido es de otro usuario.")

    with cursor_db("Error al guardar la cuenta") as cursor:
        try:
            token = pagos.pedir_token(code=datos.code)
            # El QR no acepta credenciales de prueba: para no mover plata real, se vinculan solo usuarios de prueba
            if os.getenv("MP_QR_PRUEBA") and not pagos.es_cuenta_de_prueba(token["access_token"]):
                raise HTTPException(status_code=400, detail="Por ahora solo se pueden vincular cuentas de prueba de Mercado Pago.")
            centro = pagos.ubicar(pedido["provincia"], pedido["localidad"])
            caja_id = pagos.crear_caja(token["access_token"], token["user_id"], pedido["provincia"], pedido["localidad"], centro)
        except HTTPException:
            raise
        except Exception:
            raise error_interno("Mercado Pago no pudo vincular la cuenta. Probá de nuevo.", 502)
        cuentas.guardar(cursor, usuario_actual["id"], token, caja_id)
    return {"vinculada": True}
