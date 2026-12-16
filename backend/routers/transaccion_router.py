from fastapi import APIRouter, Depends, HTTPException, status
from decimal import Decimal
from uuid import UUID
from schemas.transaccion_schema import TransaccionCreate, TransaccionResponse, TransaccionEntregar, ContactoResponse, ReclamoCreate, ReclamoRespuesta
from database.database import cursor_db, get_db_connection, error_interno
from utils.security import get_usuario_actual, requerir_cron, requerir_usuario_comun
from utils import cuentas, fotos, pagos


router = APIRouter(
    prefix="/api/transacciones",
    tags=["Transacciones"]
)

PORCENTAJE_COMISION = Decimal('0.05') # 5% de comisión para la plataforma
# Con la comisión pagada, para ver el contacto o arrepentirse
PLAZO_CONTACTO_HORAS = 24
# Plazo desde que el comprador ve el contacto (venta) o se pide el artículo (donación)
PLAZO_ENCUENTRO_DIAS = {'venta': 7, 'donacion': 4}
PLAZO_RECLAMO_HORAS = 48
# Reclama el comprador después de ver el contacto: con la operación en curso, o hasta 48 horas después
# de que venció, de que canceló el vendedor o de que este avisó que el comprador faltó
SE_PUEDE_RECLAMAR = f"""(t.estado_pago = 'confirmado' AND t.contacto_visto_en IS NOT NULL
    OR t.estado_pago IN ('vencido', 'no_vino', 'cancelo_vendedor') AND t.fecha_cierre > now() - interval '{PLAZO_RECLAMO_HORAS} hours')"""
# Operaciones que cierra la tarea diaria. Con un QR recién mostrado se espera a mañana: pueden estar pagando
VENCIO = f"""(t.estado_pago IN ('pendiente', 'confirmado') AND t.vence_el < now()
        AND (t.orden_vence IS NULL OR t.orden_vence < now() - interval '5 minutes')
    OR t.estado_pago = 'en_reclamo' AND r.fecha_respuesta IS NULL AND r.fecha_creacion < now() - interval '{PLAZO_RECLAMO_HORAS} hours')"""
MAX_DONACIONES_PENDIENTES = 3 # Evita que una sola persona reserve todas las donaciones del catálogo

# Estados en los que cada parte puede ver los datos de contacto de la otra (en una venta, además, el comprador tocó "Ver contacto")
ESTADOS_CON_CONTACTO = {'venta': ('confirmado', 'concretado', 'en_reclamo'), 'donacion': ('pendiente', 'concretado')}


@router.post("/", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
def iniciar_transaccion(
    compra: TransaccionCreate,
    usuario_actual = Depends(requerir_usuario_comun) # Los administradores no compran
):
    """
    Inicia una operación.
    Valida el stock, congela el precio, calcula la comisión y reserva el artículo.
    """
    comprador_id = usuario_actual["id"]

    conexion = get_db_connection()
    cursor = conexion.cursor()

    try:
        # 1. Buscamos el artículo y lo bloqueamos (FOR UPDATE) hasta el commit.
        # Si dos compradores llegan a la vez, el segundo espera y después ve el estado 'reservado'.
        cursor.execute('''
            SELECT vendedor_id, precio, estado, tipo
            FROM publicaciones
            WHERE id = %s
            FOR UPDATE;
        ''', (str(compra.publicacion_id),))

        publicacion = cursor.fetchone()

        if not publicacion:
            raise HTTPException(status_code=404, detail="El artículo no existe")

        vendedor_id, precio_original, estado_actual , tipo_publicacion = publicacion

        # 2. Validaciones estrictas de negocio
        if estado_actual != 'disponible':
            raise HTTPException(status_code=400, detail="El artículo ya no está disponible")

        if str(vendedor_id) == str(comprador_id):
            raise HTTPException(status_code=400, detail="No puedes comprar tu propio artículo")

        # Arrepentirse no cuesta nada: sin este límite, alguien podría bloquear un artículo reservándolo una y otra vez
        cursor.execute('''
            SELECT 1 FROM transacciones_escrow WHERE publicacion_id = %s AND comprador_id = %s AND estado_pago = 'arrepentido';
        ''', (str(compra.publicacion_id), str(comprador_id)))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Ya reservaste este artículo y te arrepentiste, así que no podés volver a reservarlo.")

        if tipo_publicacion == 'donacion':
            # Bloqueamos al usuario para que dos pedidos simultáneos no pasen ambos el tope
            cursor.execute("SELECT 1 FROM usuarios WHERE id = %s FOR UPDATE;", (str(comprador_id),))
            cursor.execute('''
                SELECT count(*)
                FROM transacciones_escrow t
                JOIN publicaciones p ON p.id = t.publicacion_id
                WHERE t.comprador_id = %s AND p.tipo = 'donacion' AND t.estado_pago = 'pendiente';
            ''', (str(comprador_id),))
            if cursor.fetchone()[0] >= MAX_DONACIONES_PENDIENTES:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ya tenés {MAX_DONACIONES_PENDIENTES} donaciones pendientes de retirar. Concretá o cancelá alguna antes de pedir otra."
                )

        # 3. Cálculos financieros
        if tipo_publicacion== 'venta':
            comision_calculada = precio_original * PORCENTAJE_COMISION
            plazo_horas = pagos.PLAZO_PAGO_HORAS
        else:
            #Si es donacion, no hay comision
            comision_calculada= Decimal('0.00')
            plazo_horas = PLAZO_ENCUENTRO_DIAS['donacion'] * 24

        # === INICIO DE TRANSACCIÓN SQL ===

        # 4. Registramos la operación
        cursor.execute('''
            INSERT INTO transacciones_escrow
            (publicacion_id, comprador_id, vendedor_id, monto, comision_plataforma, estado_pago, vence_el)
            VALUES (%s, %s, %s, %s, %s, 'pendiente', now() + make_interval(hours => %s))
            RETURNING id, publicacion_id, comprador_id, vendedor_id, monto, comision_plataforma,
                      id_pago_externo, estado_pago, qr_token, fecha_creacion, fecha_cierre, vence_el;
        ''', (
            str(compra.publicacion_id),
            str(comprador_id),
            str(vendedor_id),
            precio_original,
            comision_calculada,
            plazo_horas
        ))

        nueva_transaccion = cursor.fetchone()

        # 5. Reservamos el artículo para que nadie más lo compre
        cursor.execute('''
            UPDATE publicaciones
            SET estado = 'reservado'
            WHERE id = %s;
        ''', (str(compra.publicacion_id),))

        # 6. Confirmamos los cambios (El momento en que todo se guarda definitivamente)
        conexion.commit()

        # 7. Armamos la respuesta mapeando lo que devolvió el RETURNING.
        # Quien llama acá es el comprador: en una donación, el qr_token es suyo.
        return {
            "id": nueva_transaccion[0],
            "publicacion_id": nueva_transaccion[1],
            "comprador_id": nueva_transaccion[2],
            "vendedor_id": nueva_transaccion[3],
            "monto": nueva_transaccion[4],
            "comision_plataforma": nueva_transaccion[5],
            "id_pago_externo": nueva_transaccion[6],
            "estado_pago": nueva_transaccion[7],
            "qr_token": nueva_transaccion[8] if tipo_publicacion == 'donacion' else None,
            "fecha_creacion": nueva_transaccion[9],
            "fecha_cierre": nueva_transaccion[10],
            "vence_el": nueva_transaccion[11]
        }

    except HTTPException:
        conexion.rollback()
        raise
    except Exception as e:
        conexion.rollback()
        raise error_interno("Error interno en la transacción")
    finally:
        cursor.close()
        conexion.close()


@router.get("/mis-transacciones", response_model=list[TransaccionResponse])
def obtener_mis_transacciones(
    usuario_actual = Depends(get_usuario_actual)
):
    """
    Devuelve el historial de transacciones donde el usuario participó
    (ya sea como comprador o como vendedor).
    """
    usuario_id = usuario_actual["id"]

    conexion = get_db_connection()
    cursor = conexion.cursor()

    try:
        # El código de entrega solo lo ve quien recibe el artículo: si lo viera quien lo entrega,
        # podría confirmar la entrega sin encontrarse con nadie. En una venta aparece al ver el contacto.
        cursor.execute(f'''
            SELECT t.id, t.publicacion_id, t.comprador_id, t.vendedor_id, t.monto, t.comision_plataforma,
                   t.id_pago_externo, t.estado_pago,
                   CASE WHEN t.comprador_id = %s AND (p.tipo = 'donacion' OR t.estado_pago = 'confirmado' AND t.contacto_visto_en IS NOT NULL)
                        THEN t.qr_token END,
                   t.fecha_creacion, t.fecha_cierre,
                   p.titulo, p.tipo, p.imagenes_urls[1],
                   t.vence_el, t.extendida,
                   r.motivo, r.detalle, r.respuesta, r.devuelta, r.fecha_respuesta IS NOT NULL,
                   r.id IS NULL AND t.comprador_id = %s AND {SE_PUEDE_RECLAMAR},
                   t.contacto_visto_en IS NOT NULL, r.foto
            FROM transacciones_escrow t
            JOIN publicaciones p ON p.id = t.publicacion_id
            LEFT JOIN reclamos r ON r.transaccion_id = t.id
            WHERE t.comprador_id = %s OR t.vendedor_id = %s
            ORDER BY t.fecha_creacion DESC;
        ''', (str(usuario_id),) * 4)

        transacciones_db = cursor.fetchall()

        # Mapeamos los resultados de la base de datos a un diccionario que Pydantic entienda
        resultado = []
        for t in transacciones_db:
            resultado.append({
                "id": t[0],
                "publicacion_id": t[1],
                "comprador_id": t[2],
                "vendedor_id": t[3],
                "monto": t[4],
                "comision_plataforma": t[5],
                "id_pago_externo": t[6],
                "estado_pago": t[7],
                "qr_token": t[8],
                "fecha_creacion": t[9],
                "fecha_cierre": t[10],
                "titulo": t[11],
                "tipo": t[12],
                "imagen": t[13],
                "vence_el": t[14],
                "extendida": t[15],
                "reclamo": {"motivo": t[16], "detalle": t[17], "respuesta": t[18], "devuelta": t[19], "respondido": t[20], "foto": t[23]} if t[16] else None,
                "puede_reclamar": t[21],
                "contacto_visto": t[22]
            })

        return resultado

    except Exception as e:
        raise error_interno("Error al obtener el historial")
    finally:
        cursor.close()
        conexion.close()


@router.post("/entregar", status_code=status.HTTP_200_OK)
def confirmar_entrega(
    datos: TransaccionEntregar,
    usuario_actual = Depends(get_usuario_actual)
):
    """
    Escaneo del código de entrega de una donación o de una venta cobrada en efectivo.
    Las ventas cobradas con el QR de Mercado Pago se cierran solas.
    """
    with cursor_db("Error al confirmar la entrega") as cursor:
        cursor.execute('''
            SELECT t.id, p.tipo
            FROM transacciones_escrow t
            JOIN publicaciones p ON p.id = t.publicacion_id
            WHERE t.qr_token = %s;
        ''', (str(datos.qr_token),))
        transaccion = cursor.fetchone()

        if not transaccion:
            raise HTTPException(status_code=404, detail="Código QR inválido o inexistente")

        # Bloqueamos la fila, así una cancelación simultánea no puede pisar el escaneo (o al revés)
        op = _bloquear(cursor, transaccion[0], usuario_actual, "vendedor")
        if transaccion[1] == 'donacion':
            _exigir(op, 'pendiente')
        else:
            _exigir_contacto_visto(op)
            _anular_qr(cursor, op) # Que no se pague dos veces: en efectivo y con el QR
        _cerrar(cursor, op["id"], 'concretado', op["publicacion_id"], 'vendido')

    return {"status": "success", "message": "¡Escaneo exitoso! La entrega quedó confirmada."}


@router.post("/{id}/pago", status_code=status.HTTP_200_OK)
def iniciar_pago(
    id: UUID,
    usuario_actual: dict = Depends(get_usuario_actual)
):
    """
    Devuelve la URL de Mercado Pago (Checkout Pro) para pagar la comisión de una reserva.
    El precio del artículo se paga en el encuentro, con el QR del vendedor o en efectivo.
    Se puede volver a llamar si el comprador cerró la ventana sin pagar.
    """
    conexion = get_db_connection()
    cursor = conexion.cursor()

    try:
        cursor.execute('''
            SELECT t.comprador_id, t.estado_pago, t.comision_plataforma, p.tipo, p.titulo
            FROM transacciones_escrow t
            JOIN publicaciones p ON p.id = t.publicacion_id
            WHERE t.id = %s;
        ''', (str(id),))
        transaccion = cursor.fetchone()

        if not transaccion:
            raise HTTPException(status_code=404, detail="Transacción no encontrada")

        comprador_id, estado_actual, comision, tipo, titulo = transaccion

        if str(comprador_id) != str(usuario_actual["id"]):
            raise HTTPException(status_code=403, detail="Solo el comprador puede pagar esta operación")

        if tipo != 'venta':
            raise HTTPException(status_code=400, detail="Las donaciones no requieren pago")

        if estado_actual != 'pendiente':
            raise HTTPException(status_code=400, detail=f"La operación no se puede pagar en estado: {estado_actual}")

        try:
            url_pago = pagos.crear_preferencia(str(id), f"Comisión CVD: {titulo}", comision)
        except Exception as e:
            raise error_interno("Mercado Pago no respondió correctamente", 502)

        return {"url_pago": url_pago}

    finally:
        cursor.close()
        conexion.close()


def _bloquear(cursor, id: UUID, usuario_actual: dict, rol: str = None) -> dict:
    """
    Trae una operación y la bloquea hasta el commit. Solo para sus partes; con rol, solo para esa parte.
    """
    cursor.execute('''
        SELECT t.id, t.publicacion_id, t.comprador_id, t.vendedor_id, t.monto, t.estado_pago, t.id_pago_externo,
               t.extendida, t.contacto_visto_en, t.orden_id, t.orden_qr, t.orden_vence, t.orden_vence > now() AS qr_vigente,
               t.orden_vence > now() - interval '5 minutes' AS qr_reciente
        FROM transacciones_escrow t
        WHERE t.id = %s
        FOR UPDATE;
    ''', (str(id),))
    fila = cursor.fetchone()
    if not fila:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")

    op = dict(zip([c.name for c in cursor.description], fila))
    partes = {"comprador": str(op["comprador_id"]), "vendedor": str(op["vendedor_id"])}
    if str(usuario_actual["id"]) not in partes.values():
        raise HTTPException(status_code=403, detail="Solo las partes involucradas pueden hacer esto")
    if rol and str(usuario_actual["id"]) != partes[rol]:
        raise HTTPException(status_code=403, detail=f"Solo el {rol} puede hacer esto")
    return op


def _exigir(op: dict, *estados) -> None:
    if op["estado_pago"] not in estados:
        raise HTTPException(status_code=400, detail=f"No se puede hacer esto con la operación en estado: {op['estado_pago']}")


def _exigir_contacto_visto(op: dict) -> None:
    _exigir(op, 'confirmado') # Una donación nunca llega a este estado
    if not op["contacto_visto_en"]:
        raise HTTPException(status_code=400, detail="El comprador todavía no vio el contacto.")


def _cerrar(cursor, transaccion_id, estado, publicacion_id=None, estado_publicacion=None) -> None:
    """
    Pasa la operación a su nuevo estado y, si hace falta, el artículo.
    """
    cursor.execute("UPDATE transacciones_escrow SET estado_pago = %s, fecha_cierre = now() WHERE id = %s;", (estado, str(transaccion_id)))
    if publicacion_id:
        cursor.execute("UPDATE publicaciones SET estado = %s WHERE id = %s AND estado = 'reservado';", (estado_publicacion, str(publicacion_id)))


def devolver_comision(transaccion_id, id_pago_externo) -> None:
    try:
        pagos.reembolsar(id_pago_externo, f"reembolso-{transaccion_id}")
    except Exception:
        raise error_interno("Mercado Pago no pudo procesar la devolución", 502)


def devolver_por_falla(cursor, transaccion_id, id_pago_externo) -> None:
    """
    Resuelve el reclamo a favor del comprador. Cuenta como una venta fallida del vendedor.
    """
    devolver_comision(transaccion_id, id_pago_externo)
    cursor.execute("UPDATE reclamos SET devuelta = true, fecha_resolucion = now() WHERE transaccion_id = %s;", (str(transaccion_id),))
    _cerrar(cursor, transaccion_id, 'reembolsado')


def _anular_qr(cursor, op: dict) -> None:
    """
    Antes de cerrar una operación por otro camino, anula el QR que el vendedor haya mostrado:
    si no, el comprador podría pagar una operación ya cancelada.
    """
    if not op["qr_reciente"]:
        return
    try:
        pagos.cancelar_orden(cuentas.obtener(op["vendedor_id"])[0], op["orden_id"])
    except Exception:
        raise error_interno("Hay un pago con QR en curso. Esperá unos minutos y probá de nuevo.", 409)
    # Ya anulado, no hay que volver a anularlo (por ejemplo, si después reclaman)
    cursor.execute("UPDATE transacciones_escrow SET orden_vence = NULL WHERE id = %s;", (str(op["id"]),))


def registrar_cobro(cursor, transaccion_id, monto, orden: dict) -> bool:
    """
    Si la orden del QR está pagada, cierra la venta. La llaman el webhook y la generación de un QR nuevo.
    """
    if orden.get("status") != "processed" or not str(orden.get("external_reference", "")).startswith(f"{transaccion_id}_"):
        return False
    if Decimal(str(orden["total_amount"])) != monto:
        return False

    # El pago prueba la entrega, aunque la operación se haya cerrado por otro camino mientras llegaba el aviso.
    # Si la comisión ya se devolvió, queda así: no se puede volver a cobrar.
    cursor.execute('''
        UPDATE transacciones_escrow SET estado_pago = 'concretado', fecha_cierre = now()
        WHERE id = %s AND estado_pago NOT IN ('concretado', 'reembolsado')
        RETURNING publicacion_id;
    ''', (str(transaccion_id),))
    cerrada = cursor.fetchone()
    if cerrada:
        cursor.execute("UPDATE publicaciones SET estado = 'vendido' WHERE id = %s;", (str(cerrada[0]),))
        cursor.execute("UPDATE reclamos SET devuelta = false, fecha_resolucion = now() WHERE transaccion_id = %s AND fecha_resolucion IS NULL;", (str(transaccion_id),))
    return True


@router.post("/{id}/qr", status_code=status.HTTP_200_OK)
def generar_qr_de_cobro(id: UUID, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    QR de Mercado Pago de la cuenta del vendedor, por el precio del artículo. Solo lo ve el vendedor.
    Mientras haya uno vigente devuelve el mismo, para que no existan dos QR pagables de la misma venta.
    """
    with cursor_db("Error al generar el QR") as cursor:
        op = _bloquear(cursor, id, usuario_actual, "vendedor")
        _exigir_contacto_visto(op)

        cuenta = cuentas.obtener(op["vendedor_id"])
        if not cuenta:
            raise HTTPException(status_code=400, detail="Para cobrar con QR, primero vinculá tu cuenta de Mercado Pago.")
        token, caja_id = cuenta

        if op["qr_vigente"]:
            return {"qr": op["orden_qr"], "vence_el": op["orden_vence"], "pagado": False}

        try:
            # El QR anterior pudo pagarse sin que llegara el aviso: hay que saberlo antes de ofrecer otro
            if op["orden_id"] and registrar_cobro(cursor, id, op["monto"], pagos.obtener_orden(token, op["orden_id"])):
                return {"qr": None, "vence_el": None, "pagado": True}
            orden_id, qr = pagos.crear_orden_qr(token, caja_id, str(id), op["monto"])
        except Exception:
            raise error_interno("Mercado Pago no pudo generar el QR. Probá de nuevo.", 502)

        cursor.execute('''
            UPDATE transacciones_escrow SET orden_id = %s, orden_qr = %s, orden_vence = now() + make_interval(mins => %s)
            WHERE id = %s RETURNING orden_vence;
        ''', (orden_id, qr, pagos.MINUTOS_QR, str(id)))
        return {"qr": qr, "vence_el": cursor.fetchone()[0], "pagado": False}


@router.post("/{id}/ver-contacto", status_code=status.HTTP_200_OK)
def ver_contacto(id: UUID, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    El comprador usa el servicio que pagó: desde acá las dos partes ven sus contactos, corre el plazo
    para encontrarse y arrepentirse ya no devuelve la comisión.
    """
    with cursor_db("Error al mostrar el contacto") as cursor:
        op = _bloquear(cursor, id, usuario_actual, "comprador")
        _exigir(op, 'confirmado')
        if not op["contacto_visto_en"]: # Tocarlo otra vez no alarga el plazo
            cursor.execute('''
                UPDATE transacciones_escrow SET contacto_visto_en = now(), vence_el = now() + make_interval(days => %s) WHERE id = %s;
            ''', (PLAZO_ENCUENTRO_DIAS['venta'], str(id)))
    return {"status": "success"}


@router.post("/{id}/extender", status_code=status.HTTP_200_OK)
def extender_plazo(id: UUID, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    Suma 7 días al plazo del encuentro. Lo puede pedir cualquiera de las partes, una sola vez por operación.
    """
    with cursor_db("Error al extender el plazo") as cursor:
        op = _bloquear(cursor, id, usuario_actual)
        _exigir_contacto_visto(op)
        if op["extendida"]:
            raise HTTPException(status_code=400, detail="El plazo ya se extendió una vez.")
        cursor.execute('''
            UPDATE transacciones_escrow SET extendida = true, vence_el = vence_el + make_interval(days => %s)
            WHERE id = %s RETURNING vence_el;
        ''', (PLAZO_ENCUENTRO_DIAS['venta'], str(id)))
        return {"vence_el": cursor.fetchone()[0]}


@router.post("/{id}/cancelar", status_code=status.HTTP_200_OK)
def cancelar_transaccion(id: UUID, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    Cancela una operación no concretada. El artículo vuelve al catálogo.
    Con la comisión pagada y sin ver el contacto, se devuelve en el momento, cancele quien cancele.
    Con el contacto visto, el comprador la pierde; si cancela el vendedor, el comprador puede pedirla.
    """
    with cursor_db("Error al cancelar") as cursor:
        op = _bloquear(cursor, id, usuario_actual)
        _exigir(op, 'pendiente', 'confirmado')
        _anular_qr(cursor, op)

        cancela_el_vendedor = str(op["vendedor_id"]) == str(usuario_actual["id"])
        nuevo_estado = 'cancelado'
        if op["estado_pago"] == 'confirmado' and not op["contacto_visto_en"]:
            devolver_comision(id, op["id_pago_externo"])
            nuevo_estado = 'reembolsado' if cancela_el_vendedor else 'arrepentido'
        elif op["estado_pago"] == 'confirmado' and cancela_el_vendedor:
            nuevo_estado = 'cancelo_vendedor'
        _cerrar(cursor, id, nuevo_estado, op["publicacion_id"], 'disponible')

    return {"status": "success", "estado_pago": nuevo_estado, "message": "Operación cancelada"}


@router.post("/{id}/no-vino", status_code=status.HTTP_200_OK)
def avisar_que_no_vino(id: UUID, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    El vendedor avisa que el comprador faltó: libera el artículo sin devolver la comisión.
    El comprador todavía puede reclamar.
    """
    with cursor_db("Error al registrar el aviso") as cursor:
        op = _bloquear(cursor, id, usuario_actual, "vendedor")
        _exigir_contacto_visto(op)
        _anular_qr(cursor, op)
        _cerrar(cursor, id, 'no_vino', op["publicacion_id"], 'disponible')
    return {"status": "success", "estado_pago": "no_vino"}


@router.post("/{id}/reclamo", status_code=status.HTTP_201_CREATED)
def reclamar(id: UUID, datos: ReclamoCreate, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    El comprador reclama la comisión porque falló el vendedor. Un solo reclamo por operación.
    Si el vendedor canceló no hay nada que discutir: se devuelve en el momento.
    """
    if datos.foto and not fotos.es_foto_del_usuario(datos.foto, usuario_actual["id"]):
        raise HTTPException(status_code=400, detail="La foto no fue subida por este usuario.")

    with cursor_db("Error al registrar el reclamo") as cursor:
        op = _bloquear(cursor, id, usuario_actual, "comprador")
        cursor.execute(f'''
            SELECT 1 FROM transacciones_escrow t
            WHERE t.id = %s AND {SE_PUEDE_RECLAMAR}
              AND NOT EXISTS (SELECT 1 FROM reclamos r WHERE r.transaccion_id = t.id);
        ''', (str(id),))
        if not cursor.fetchone():
            raise HTTPException(status_code=400, detail="Esta operación ya no admite reclamos.")
        cancelo_el_vendedor = op["estado_pago"] == 'cancelo_vendedor'
        if cancelo_el_vendedor != (datos.motivo == 'vendedor_cancelo'):
            raise HTTPException(status_code=400, detail="Ese motivo no corresponde a esta operación.")
        _anular_qr(cursor, op)

        cursor.execute("INSERT INTO reclamos (transaccion_id, motivo, detalle, foto) VALUES (%s, %s, %s, %s);",
                       (str(id), datos.motivo, datos.detalle, datos.foto))
        if cancelo_el_vendedor:
            devolver_por_falla(cursor, id, op["id_pago_externo"])
            return {"status": "success", "estado_pago": "reembolsado"}

        # Con la operación en curso el artículo queda en pausa: puede estar roto. Si ya se había liberado, no se toca,
        # porque puede estar reservado por otra persona
        _cerrar(cursor, id, 'en_reclamo', op["publicacion_id"] if op["estado_pago"] == 'confirmado' else None, 'pausada')
    return {"status": "success", "estado_pago": "en_reclamo"}


@router.post("/{id}/reclamo/responder", status_code=status.HTTP_200_OK)
def responder_reclamo(id: UUID, datos: ReclamoRespuesta, usuario_actual: dict = Depends(get_usuario_actual)):
    """
    El vendedor confirma el reclamo (se devuelve la comisión) o lo niega (decide el administrador).
    Tiene 48 horas para negarlo; después, la tarea diaria devuelve la comisión.
    """
    with cursor_db("Error al responder el reclamo") as cursor:
        op = _bloquear(cursor, id, usuario_actual, "vendedor")
        _exigir(op, 'en_reclamo')
        cursor.execute('''
            SELECT fecha_respuesta, fecha_creacion > now() - make_interval(hours => %s) FROM reclamos WHERE transaccion_id = %s;
        ''', (PLAZO_RECLAMO_HORAS, str(id)))
        respondido, en_plazo = cursor.fetchone()
        if respondido:
            raise HTTPException(status_code=400, detail="Ya respondiste este reclamo.")

        if datos.confirma:
            cursor.execute("UPDATE reclamos SET fecha_respuesta = now() WHERE transaccion_id = %s;", (str(id),))
            devolver_por_falla(cursor, id, op["id_pago_externo"])
        elif not en_plazo:
            raise HTTPException(status_code=400, detail="Pasaron las 48 horas para responder: la comisión se devuelve.")
        else:
            cursor.execute("UPDATE reclamos SET fecha_respuesta = now(), respuesta = %s WHERE transaccion_id = %s;", (datos.respuesta, str(id)))
    return {"status": "success"}


# Vercel Cron solo hace pedidos GET y se autentica con CRON_SECRET (ver vercel.json).
# Además de vencer operaciones, esta consulta diaria evita que Supabase pause el proyecto por inactividad.
@router.get("/vencer", status_code=status.HTTP_200_OK, dependencies=[Depends(requerir_cron)])
def vencer_transacciones():
    """
    Cierra las operaciones con el plazo vencido:
    - ventas sin la comisión pagada y donaciones sin entregar: se cancelan y el artículo vuelve al catálogo;
    - ventas pagadas en las que el comprador no vio el contacto: se devuelve la comisión y el artículo vuelve al catálogo;
    - ventas con el contacto visto: vencen sin devolución y el vendedor decide si vuelve a publicar;
    - reclamos que el vendedor no respondió: se devuelve la comisión.
    """
    with cursor_db("Error al vencer transacciones") as cursor:
        cursor.execute(f"SELECT t.id FROM transacciones_escrow t LEFT JOIN reclamos r ON r.transaccion_id = t.id WHERE {VENCIO};")
        vencidas = [fila[0] for fila in cursor.fetchall()]

    cerradas = 0
    for transaccion_id in vencidas:
        # Una por una: si Mercado Pago rechaza una devolución, las demás se cierran igual y esa se reintenta mañana
        try:
            with cursor_db("Error al vencer una operación") as cursor:
                cursor.execute(f'''
                    SELECT t.publicacion_id, t.estado_pago, t.contacto_visto_en, t.id_pago_externo
                    FROM transacciones_escrow t LEFT JOIN reclamos r ON r.transaccion_id = t.id
                    WHERE t.id = %s AND {VENCIO} FOR UPDATE OF t;
                ''', (str(transaccion_id),))
                vencida = cursor.fetchone()
                if not vencida:
                    continue # Cambió mientras tanto
                publicacion_id, estado_actual, contacto_visto_en, pago_id = vencida
                if estado_actual == 'en_reclamo':
                    devolver_por_falla(cursor, transaccion_id, pago_id)
                elif estado_actual == 'pendiente':
                    _cerrar(cursor, transaccion_id, 'cancelado', publicacion_id, 'disponible')
                elif contacto_visto_en:
                    _cerrar(cursor, transaccion_id, 'vencido', publicacion_id, 'pausada')
                else:
                    devolver_comision(transaccion_id, pago_id)
                    _cerrar(cursor, transaccion_id, 'arrepentido', publicacion_id, 'disponible')
                cerradas += 1
        except HTTPException:
            pass # Ya quedó en los logs

    return {"status": "success", "vencidas": cerradas}


@router.get("/{id}/contacto", response_model=ContactoResponse, status_code=status.HTTP_200_OK)
def obtener_datos_contacto(
    id: UUID,
    usuario_actual: dict = Depends(get_usuario_actual)
):
    """
    Devuelve los datos de contacto de la otra parte involucrada en la transacción.
    Solo el comprador y el vendedor de esta orden tienen permiso para acceder,
    y en las ventas recién cuando el comprador, con la comisión pagada, tocó "Ver contacto".
    """
    usuario_id = usuario_actual["id"]

    conexion = None
    cursor = None

    try:
        conexion = get_db_connection()
        cursor = conexion.cursor()

        # 1. Buscamos la transacción para ver quiénes son los involucrados
        cursor.execute('''
            SELECT t.comprador_id, t.vendedor_id, t.estado_pago, p.tipo, t.contacto_visto_en
            FROM transacciones_escrow t
            JOIN publicaciones p ON p.id = t.publicacion_id
            WHERE t.id = %s;
        ''', (str(id),))

        transaccion = cursor.fetchone()

        if not transaccion:
            raise HTTPException(status_code=404, detail="Transacción no encontrada")

        comprador_id, vendedor_id, estado_actual, tipo, contacto_visto_en = transaccion

        # 2. Barrera de Privacidad: ¿El usuario que pregunta es parte de la transacción?
        if str(usuario_id) != str(comprador_id) and str(usuario_id) != str(vendedor_id):
            raise HTTPException(
                status_code=403,
                detail="Acceso denegado. Solo las partes involucradas pueden ver los datos de contacto."
            )

        # 3. Sin la comisión pagada y el contacto pedido no se comparten datos
        if estado_actual not in ESTADOS_CON_CONTACTO[tipo] or (tipo == 'venta' and not contacto_visto_en):
            raise HTTPException(
                status_code=400,
                detail=f"Los datos de contacto no están disponibles con la operación en estado: {estado_actual}"
            )

        # 4. Determinamos quién es la "contraparte"
        # Si yo soy el comprador, quiero los datos del vendedor. Y viceversa.
        contraparte_id = vendedor_id if str(usuario_id) == str(comprador_id) else comprador_id

        # 5. Buscamos los datos de contacto en la tabla de usuarios
        cursor.execute('''
            SELECT nombre, apellido, email, telefono
            FROM usuarios
            WHERE id = %s;
        ''', (str(contraparte_id),))

        datos_usuario = cursor.fetchone()

        if not datos_usuario:
            raise HTTPException(status_code=404, detail="Usuario no encontrado en la base de datos")

        return {
            "nombre": datos_usuario[0],
            "apellido": datos_usuario[1],
            "email": datos_usuario[2],
            "telefono": datos_usuario[3]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise error_interno("Error al obtener los datos de contacto")
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()
