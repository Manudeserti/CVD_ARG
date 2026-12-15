from fastapi import APIRouter, Depends, status
from database.database import cursor_db
from utils.security import requerir_admin

router = APIRouter(
    prefix="/api/admin",
    tags=["Administración"]
)


def registrar_accion(cursor, admin: dict, accion: str, detalle: str):
    """
    Anota una acción de un administrador. Se llama con el cursor de la acción, así queda en la misma transacción:
    si la acción se deshace, el registro también.
    """
    cursor.execute("INSERT INTO acciones_admin (admin_id, accion, detalle) VALUES (%s, %s, %s);",
                   (str(admin["id"]), accion, detalle))


@router.get("/registro", status_code=status.HTTP_200_OK, dependencies=[Depends(requerir_admin)])
def ver_registro():
    """
    Lo que hicieron los administradores, de lo más nuevo a lo más viejo.
    """
    with cursor_db("Error al obtener el registro") as cursor:
        # ponytail: tope fijo de 500, paginar como el catálogo si el registro crece
        cursor.execute("""
            SELECT a.id, a.fecha, a.accion, a.detalle, u.email AS autor
            FROM acciones_admin a JOIN usuarios u ON u.id = a.admin_id
            ORDER BY a.fecha DESC LIMIT 500;
        """)
        columnas = [c.name for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
