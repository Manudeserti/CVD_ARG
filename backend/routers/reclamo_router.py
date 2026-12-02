from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from database.database import cursor_db
from routers.transaccion_router import PLAZO_RECLAMO_HORAS, devolver_comision
from utils.security import requerir_admin

router = APIRouter(
    prefix="/api/reclamos",
    tags=["Reclamos (administrador)"]
)

# Le toca al administrador cuando el vendedor negó el reclamo o no respondió a tiempo
LE_TOCA_AL_ADMIN = f"(r.fecha_respuesta IS NOT NULL OR r.fecha_creacion < now() - interval '{PLAZO_RECLAMO_HORAS} hours')"


class Resolucion(BaseModel):
    devolver: bool


@router.get("/", status_code=status.HTTP_200_OK, dependencies=[Depends(requerir_admin)])
def listar_reclamos():
    """
    Reclamos que esperan una decisión del administrador.
    """
    with cursor_db("Error al obtener los reclamos") as cursor:
        cursor.execute(f'''
            SELECT r.id, r.motivo, r.detalle, r.respuesta, p.titulo, t.comision_plataforma,
                   c.nombre || ' ' || c.apellido AS comprador, c.email AS comprador_email,
                   v.nombre || ' ' || v.apellido AS vendedor, v.email AS vendedor_email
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
            SELECT t.id, t.id_pago_externo, t.comprador_id, t.vendedor_id, {LE_TOCA_AL_ADMIN}
            FROM transacciones_escrow t
            JOIN reclamos r ON r.transaccion_id = t.id
            WHERE r.id = %s AND t.estado_pago = 'en_reclamo'
            FOR UPDATE;
        ''', (str(id),))
        reclamo = cursor.fetchone()
        if not reclamo:
            raise HTTPException(status_code=404, detail="Reclamo no encontrado o ya resuelto")
        transaccion_id, pago_id, comprador_id, vendedor_id, le_toca = reclamo

        if str(admin["id"]) in (str(comprador_id), str(vendedor_id)):
            raise HTTPException(status_code=403, detail="No podés resolver un reclamo de tu propia operación")
        if not le_toca:
            raise HTTPException(status_code=400, detail="El vendedor todavía está en plazo para responder")

        if datos.devolver:
            devolver_comision(transaccion_id, pago_id)
        cursor.execute("UPDATE reclamos SET devuelta = %s, fecha_resolucion = now() WHERE id = %s;", (datos.devolver, str(id)))
        cursor.execute("UPDATE transacciones_escrow SET estado_pago = %s WHERE id = %s;",
                       ('reembolsado' if datos.devolver else 'cancelado', str(transaccion_id)))
    return {"status": "success"}
