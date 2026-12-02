-- Comisión por adelantado (decisión 004). Correr una sola vez en Supabase (SQL Editor) antes de desplegar esta versión.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

ALTER TABLE publicaciones DROP CONSTRAINT IF EXISTS publicaciones_estado_check;
ALTER TABLE publicaciones ADD CONSTRAINT publicaciones_estado_check
    CHECK (estado IN ('disponible', 'reservado', 'vendido', 'baja', 'pendiente_colegio', 'borrador', 'pausada'));

ALTER TABLE transacciones_escrow DROP CONSTRAINT IF EXISTS transacciones_escrow_estado_pago_check;
UPDATE transacciones_escrow SET estado_pago = 'confirmado' WHERE estado_pago = 'retenido';
UPDATE transacciones_escrow SET estado_pago = 'concretado' WHERE estado_pago = 'liberado';
ALTER TABLE transacciones_escrow ADD CONSTRAINT transacciones_escrow_estado_pago_check
    CHECK (estado_pago IN ('pendiente', 'confirmado', 'concretado', 'cancelado', 'reembolsado', 'vencido', 'no_vino', 'en_reclamo'));
ALTER TABLE transacciones_escrow RENAME COLUMN fecha_liberacion TO fecha_cierre;
ALTER TABLE transacciones_escrow
    ADD COLUMN vence_el TIMESTAMPTZ,
    ADD COLUMN extendida BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN orden_id TEXT,
    ADD COLUMN orden_qr TEXT,
    ADD COLUMN orden_vence TIMESTAMPTZ;
UPDATE transacciones_escrow t
SET vence_el = t.fecha_creacion + CASE WHEN p.tipo = 'donacion' THEN interval '4 days' WHEN t.estado_pago = 'pendiente' THEN interval '1 day' ELSE interval '7 days' END
FROM publicaciones p WHERE p.id = t.publicacion_id;
ALTER TABLE transacciones_escrow ALTER COLUMN vence_el SET NOT NULL;

CREATE TABLE cuentas_mp (
    usuario_id        UUID PRIMARY KEY REFERENCES usuarios(id),
    access_token      BYTEA NOT NULL,
    refresh_token     BYTEA,
    token_vence       TIMESTAMPTZ NOT NULL,
    caja_id           VARCHAR(40) NOT NULL,
    fecha_vinculacion TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE cuentas_mp ENABLE ROW LEVEL SECURITY;

CREATE TABLE reclamos (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaccion_id   UUID NOT NULL UNIQUE REFERENCES transacciones_escrow(id),
    motivo           VARCHAR(20) NOT NULL CHECK (motivo IN ('vendedor_no_fue', 'no_responde', 'no_era_lo_publicado')),
    detalle          TEXT NOT NULL,
    respuesta        TEXT,
    devuelta         BOOLEAN,
    fecha_creacion   TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_respuesta  TIMESTAMPTZ,
    fecha_resolucion TIMESTAMPTZ
);
ALTER TABLE reclamos ENABLE ROW LEVEL SECURITY;
