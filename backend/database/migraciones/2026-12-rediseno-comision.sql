-- Rediseño de la comisión (decisión 005). Correr una sola vez en Supabase (SQL Editor) antes de desplegar esta versión.
ALTER TABLE transacciones_escrow DROP CONSTRAINT IF EXISTS transacciones_escrow_estado_pago_check;
ALTER TABLE transacciones_escrow ADD CONSTRAINT transacciones_escrow_estado_pago_check
    CHECK (estado_pago IN ('pendiente', 'confirmado', 'concretado', 'cancelado', 'reembolsado', 'vencido', 'no_vino', 'en_reclamo', 'arrepentido', 'cancelo_vendedor'));
ALTER TABLE transacciones_escrow ADD COLUMN contacto_visto_en TIMESTAMPTZ;
-- Hasta ahora el contacto se veía al pagar la comisión
UPDATE transacciones_escrow SET contacto_visto_en = fecha_creacion WHERE id_pago_externo IS NOT NULL;

ALTER TABLE reclamos DROP CONSTRAINT IF EXISTS reclamos_motivo_check;
ALTER TABLE reclamos ADD CONSTRAINT reclamos_motivo_check
    CHECK (motivo IN ('vendedor_no_fue', 'no_responde', 'no_era_lo_publicado', 'vendedor_cancelo'));
ALTER TABLE reclamos ADD COLUMN foto TEXT;
