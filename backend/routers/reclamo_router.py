from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from database.database import cursor_db
from routers.admin_router import registrar_accion
from routers.transaccion_router import devolver_comision
from utils.security import requerir_admin

router = APIRouter(
    prefix="/api/reclamos",
    tags=["Reclamos (administrador)"]
)

# Le toca al administrador cuando el vendedor negó el reclamo. Si no respondió, la comisión se devuelve sola
LE_TOCA_AL_ADMIN = "r.fecha_respuesta IS NOT NULL"


class Resolucion(BaseModel):
    devolver: bool


@router.get("/", status_code=status.HTTP_200_OK, dependencies=[Depends(requerir_admin)])
def listar_reclamos():
    """
    Reclamos que esperan una decisión del administrador, con los antecedentes de las partes.
    Los pedidos porque canceló el vendedor no cuentan como antecedente: no dependen de la palabra del comprador.
    """
    with cursor_db("Error al obtener los reclamos") as cursor:
        cursor.execute(f'''
            SELECT r.id, r.motivo, r.detalle, r.foto, r.respuesta, p.titulo, t.comision_plataforma,
                   c.nombre || ' ' || c.apellido AS comprador, c.email AS comprador_email,
                   v.nombre || ' ' || v.apellido AS vendedor, v.email AS vendedor_email,
                   (SELECT count(*) FROM reclamos r2 JOIN transacciones_escrow t2 ON t2.id = r2.transaccion_id
                    WHERE t2.comprador_id = t.comprador_id AND r2.id <> r.id AND r2.fecha_creacion <= r.fecha_creacion
                      AND r2.motivo <> 'vendedor_cancelo') AS reclamos_previos,
                   (SELECT count(*) FROM reclamos r2 JOIN transacciones_escrow t2 ON t2.id = r2.transaccion_id
                    WHERE t2.vendedor_id = t.vendedor_id AND r2.devuelta) AS fallidas
            FROM reclamos r
            JOIN transacciones_escrow t ON t.id = r.transaccion_id
            JOIN publicaciones p ON p.id = t.publicacion_id
            JOIN usuarios c ON c.id = t.comprador_id
            JOIN usuarios v ON v.id = t.vendedor_id
            WHERE r.fecha_resolucion IS NULL AND {LE_TOCA_AL_ADMIN}
            ORDER BY r.fecha_creacion;
        ''')
        columnas = [c.name for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


@router.post("/{id}/resolver", status_code=status.HTTP_200_OK)
def resolver_reclamo(id: UUID, datos: Resolucion, admin: dict = Depends(requerir_admin)):
    """
    El administrador decide si se devuelve la comisión.
    """
    with cursor_db("Error al resolver el reclamo") as cursor:
        cursor.execute(f'''
            SELECT t.id, t.id_pago_externo, t.comprador_id, t.vendedor_id, {LE_TOCA_AL_ADMIN}, p.titulo
            FROM transacciones_escrow t
            JOIN reclamos r ON r.transaccion_id = t.id
            JOIN publicaciones p ON p.id = t.publicacion_id
            WHERE r.id = %s AND t.estado_pago = 'en_reclamo'
            FOR UPDATE;
        ''', (str(id),))
        reclamo = cursor.fetchone()
        if not reclamo:
            raise HTTPException(status_code=404, detail="Reclamo no encontrado o ya resuelto")
        transaccion_id, pago_id, comprador_id, vendedor_id, le_toca, titulo = reclamo

        if str(admin["id"]) in (str(comprador_id), str(vendedor_id)):
            raise HTTPException(status_code=403, detail="No podés resolver un reclamo de tu propia operación")
        if not le_toca:
            raise HTTPException(status_code=400, detail="El vendedor todavía está en plazo para responder")

        registrar_accion(cursor, admin, "Devolvió la comisión de un reclamo" if datos.devolver else "Rechazó un reclamo",
                         f'"{titulo}" (operación {transaccion_id})')
        if datos.devolver:
            devolver_comision(transaccion_id, pago_id)
        cursor.execute("UPDATE reclamos SET devuelta = %s, fecha_resolucion = now() WHERE id = %s;", (datos.devolver, str(id)))
        cursor.execute("UPDATE transacciones_escrow SET estado_pago = %s WHERE id = %s;",
                       ('reembolsado' if datos.devolver else 'cancelado', str(transaccion_id)))
    return {"status": "success"}
