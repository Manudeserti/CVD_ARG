-- Política de privacidad, borrado de la cuenta y botón de arrepentimiento. Correr una sola vez en Supabase (SQL Editor) antes de desplegar esta versión.
ALTER TABLE usuarios ADD COLUMN acepto_privacidad_en TIMESTAMPTZ, ADD COLUMN borrado_en TIMESTAMPTZ;
CREATE TABLE pedidos_arrepentimiento (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    codigo       VARCHAR(12) NOT NULL UNIQUE,
    email        VARCHAR(255) NOT NULL,
    detalle      TEXT NOT NULL,
    fecha        TIMESTAMPTZ NOT NULL DEFAULT now(),
    atendido_en  TIMESTAMPTZ,
    respuesta    TEXT
);
ALTER TABLE pedidos_arrepentimiento ENABLE ROW LEVEL SECURITY;
