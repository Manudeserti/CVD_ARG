from uuid import UUID
from fastapi import APIRouter, Body, HTTPException, Request, status
from database.database import cursor_db, get_db_connection, error_interno
from routers.transaccion_router import PLAZO_CONTACTO_HORAS, registrar_cobro
from utils import cuentas, pagos

router = APIRouter(
    prefix="/api/pagos",
    tags=["Pagos (Mercado Pago)"]
)


@router.post("/webhook", status_code=status.HTTP_200_OK)
def webhook_mercadopago(request: Request):
    """
    Recibe los avisos de pago de la comisión (cuenta de CVD).
    Cuando el pago se aprueba, la transacción pasa de 'pendiente' a 'confirmado'.
    Mercado Pago reintenta si no respondemos 200, así que tiene que poder recibir el mismo aviso varias veces.
    """
    data_id = request.query_params.get("data.id")

    # 1. Solo aceptamos avisos firmados por Mercado Pago
    if not pagos.firma_valida(request.headers.get("x-signature"), request.headers.get("x-request-id"), data_id):
        raise HTTPException(status_code=401, detail="Firma inválida")

    if request.query_params.get("type") != "payment" or not data_id:
        return {"status": "ignorado"}

    # 2. Consultamos el pago a Mercado Pago en lugar de creerle al cuerpo del aviso
    pago = pagos.obtener_pago(data_id)
    if pago.get("status") != "approved" or not pago.get("external_reference"):
        return {"status": "ignorado"}

    conexion = get_db_connection()
    cursor = conexion.cursor()

    try:
        cursor.execute('''
            SELECT estado_pago, id_pago_externo FROM transacciones_escrow WHERE id = %s FOR UPDATE;
        ''', (pago["external_reference"],))
        transaccion = cursor.fetchone()

        if not transaccion:
            return {"status": "ignorado"}

        estado_actual, pago_anterior = transaccion

        if estado_actual == 'pendiente':
            # 3. Caso normal: desde acá corre el plazo para ver el contacto o arrepentirse
            cursor.execute('''
                UPDATE transacciones_escrow
                SET estado_pago = 'confirmado', id_pago_externo = %s, vence_el = now() + make_interval(hours => %s)
                WHERE id = %s;
            ''', (str(pago["id"]), PLAZO_CONTACTO_HORAS, pago["external_reference"]))

        elif pago_anterior is None:
            # 4. Pagó una reserva que ya estaba cancelada (por ejemplo, porque venció): se devuelve
            pagos.reembolsar(str(pago["id"]), f"tardio-{pago['id']}")
            cursor.execute('''
                UPDATE transacciones_escrow SET estado_pago = 'reembolsado', id_pago_externo = %s WHERE id = %s;
            ''', (str(pago["id"]), pago["external_reference"]))

        elif pago_anterior != str(pago["id"]):
            # 5. Pagó dos veces la misma comisión: se devuelve la segunda
            pagos.reembolsar(str(pago["id"]), f"repetido-{pago['id']}")

        # Si no entró en ningún caso, este aviso ya se procesó antes

        conexion.commit()
        return {"status": "ok"}

    except Exception as e:
        conexion.rollback()
        # Respondemos error para que Mercado Pago reintente más tarde
        raise error_interno("Error al procesar el pago")
    finally:
        cursor.close()
        conexion.close()


@router.post("/webhook-qr", status_code=status.HTTP_200_OK)
def webhook_qr(request: Request, aviso: dict = Body(default_factory=dict)):
    """
    Recibe los avisos de los QR de cobro (cuentas de los vendedores). Al pagarse uno, se cierra la venta.
    """
    orden_id = request.query_params.get("data.id")

    # Los QR son de otra aplicación de Mercado Pago, con su propia clave
    if not pagos.firma_valida(request.headers.get("x-signature"), request.headers.get("x-request-id"), orden_id, "MP_QR_WEBHOOK_SECRET"):
        raise HTTPException(status_code=401, detail="Firma inválida")
    if request.query_params.get("type") != "order" or not orden_id:
        return {"status": "ignorado"}

    # La firma no cubre el cuerpo: sirve para ubicar la operación, pero el pago se confirma consultando la orden
    datos = aviso.get("data")
    referencia = str(datos.get("external_reference", "")) if isinstance(datos, dict) else ""
    try:
        transaccion_id = UUID(referencia.split("_")[0])
    except ValueError:
        return {"status": "ignorado"}

    with cursor_db("Error al procesar el cobro") as cursor:
        cursor.execute("SELECT vendedor_id, monto FROM transacciones_escrow WHERE id = %s FOR UPDATE;", (str(transaccion_id),))
        transaccion = cursor.fetchone()
        cuenta = cuentas.obtener(transaccion[0]) if transaccion else None
        if not cuenta:
            return {"status": "ignorado"}
        cobrado = registrar_cobro(cursor, transaccion_id, transaccion[1], pagos.obtener_orden(cuenta[0], orden_id))
        return {"status": "ok" if cobrado else "ignorado"}
