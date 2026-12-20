import secrets
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from database.database import cursor_db
from routers.admin_router import registrar_accion
from utils.security import requerir_admin

router = APIRouter(
    prefix="/api/arrepentimientos",
    tags=["Botón de arrepentimiento"]
)


class Pedido(BaseModel):
    email: EmailStr
    detalle: str = Field(..., min_length=3, max_length=1000)


class Atencion(BaseModel):
    respuesta: str = Field(..., min_length=3, max_length=1000)


# ponytail: sin límite de pedidos por persona; agregar uno por IP si llegan pedidos en masa
@router.post("/", status_code=status.HTTP_201_CREATED)
def pedir_arrepentimiento(pedido: Pedido):
    """
    Botón de arrepentimiento (Disposición 954/2025): sin iniciar sesión ni otro trámite.
    Devuelve en el momento el código del pedido, que el artículo 5 exige dentro de las 24 horas.
    Quien tiene sesión se arrepiente directamente desde su operación; esto queda para el administrador.
    """
    codigo = "ARR-" + secrets.token_hex(4).upper()
    with cursor_db("Error al registrar el pedido") as cursor:
        cursor.execute("INSERT INTO pedidos_arrepentimiento (codigo, email, detalle) VALUES (%s, %s, %s);",
                       (codigo, pedido.email.lower(), pedido.detalle))
    return {"codigo": codigo}


@router.get("/", status_code=status.HTTP_200_OK, dependencies=[Depends(requerir_admin)])
def listar_pedidos():
    """Pedidos sin atender, del más viejo al más nuevo."""
    with cursor_db("Error al obtener los pedidos") as cursor:
        cursor.execute("""
            SELECT id, codigo, email, detalle, fecha FROM pedidos_arrepentimiento
            WHERE atendido_en IS NULL ORDER BY fecha;
        """)
        columnas = [c.name for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


@router.post("/{id}/atender", status_code=status.HTTP_200_OK)
def atender_pedido(id: UUID, datos: Atencion, admin: dict = Depends(requerir_admin)):
    """El administrador anota qué respondió. La respuesta a la persona va por correo, fuera de la plataforma."""
    with cursor_db("Error al atender el pedido") as cursor:
        cursor.execute("""
            UPDATE pedidos_arrepentimiento SET atendido_en = now(), respuesta = %s
            WHERE id = %s AND atendido_en IS NULL RETURNING codigo;
        """, (datos.respuesta, str(id)))
        fila = cursor.fetchone()
        if not fila:
            raise HTTPException(status_code=404, detail="El pedido no existe o ya fue atendido.")
        registrar_accion(cursor, admin, "Pedido de arrepentimiento atendido", f"{fila[0]}: {datos.respuesta}")
    return {"ok": True}
