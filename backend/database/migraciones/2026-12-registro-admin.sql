-- Registro de lo que hace cada administrador. Correr una sola vez en Supabase (SQL Editor) antes de desplegar esta versión.
CREATE TABLE acciones_admin (
    id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_id  UUID NOT NULL REFERENCES usuarios(id),
    accion    VARCHAR(60) NOT NULL,
    detalle   TEXT NOT NULL,
    fecha     TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE acciones_admin ENABLE ROW LEVEL SECURITY;
