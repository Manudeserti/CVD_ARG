from pydantic import BaseModel, Field, model_validator
from typing import Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from typing import Literal

# 1. Lo único que recibimos del Frontend (Cero confianza)
class TransaccionCreate(BaseModel):
    publicacion_id: UUID = Field(..., description="ID del artículo que se quiere comprar")

class ReclamoResponse(BaseModel):
    motivo: str
    detalle: str
    foto: Optional[str] = None
    respuesta: Optional[str] = None
    devuelta: Optional[bool] = None
    respondido: bool = False

# 2. Lo que le devolvemos al Frontend
class TransaccionResponse(BaseModel):
    id: UUID
    publicacion_id: UUID
    comprador_id: UUID
    vendedor_id: UUID
    
    # Datos financieros
    monto: Decimal = Field(..., decimal_places=2)
    comision_plataforma: Decimal = Field(..., decimal_places=2)
    id_pago_externo: Optional[str] = None
    estado_pago: Literal['pendiente', 'confirmado', 'concretado', 'cancelado', 'reembolsado', 'vencido', 'no_vino', 'en_reclamo', 'arrepentido', 'cancelo_vendedor']
    
    # Seguridad y tiempos (el qr_token es solo para quien recibe el artículo)
    qr_token: Optional[UUID] = None
    fecha_creacion: datetime
    fecha_cierre: Optional[datetime] = None
    vence_el: datetime
    extendida: bool = False
    contacto_visto: bool = False
    reclamo: Optional[ReclamoResponse] = None
    puede_reclamar: bool = False

    # Datos del artículo para mostrar el historial sin pedir cada publicación por separado
    titulo: Optional[str] = None
    tipo: Optional[Literal['venta', 'donacion']] = None
    imagen: Optional[str] = None

    class Config:
        from_attributes = True


# Código de entrega de una donación o de una venta en efectivo
class TransaccionEntregar(BaseModel):
    qr_token: UUID = Field(..., description="El token único del código QR")


class ReclamoCreate(BaseModel):
    motivo: Literal['vendedor_no_fue', 'no_responde', 'no_era_lo_publicado', 'vendedor_cancelo']
    detalle: str = Field(..., min_length=10, max_length=1000)
    foto: Optional[str] = None

    @model_validator(mode="after")
    def mal_publicado_exige_foto(self):
        if self.motivo == 'no_era_lo_publicado' and not self.foto:
            raise ValueError("Para reclamar que no era lo publicado hay que subir una foto")
        return self


class ReclamoRespuesta(BaseModel):
    confirma: bool
    respuesta: Optional[str] = Field(None, min_length=10, max_length=1000)

    @model_validator(mode="after")
    def negar_exige_explicar(self):
        if not self.confirma and not self.respuesta:
            raise ValueError("Para negar el reclamo hay que explicar qué pasó")
        return self


class ContactoResponse(BaseModel):
    nombre: str
    apellido: str
    email: str
    telefono: Optional[str] = None # Es opcional en el registro