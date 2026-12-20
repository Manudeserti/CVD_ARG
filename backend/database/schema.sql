-- Esquema completo de la base de datos (PostgreSQL / Supabase).
-- Reconstruido a partir del código en noviembre 2026 porque el original solo vivía en Supabase.
-- Verificado contra Supabase el 14/12/2026 (catálogo de la base: columnas, restricciones, índices y RLS coinciden).
-- Los tests lo usan para crear una base limpia, así que tiene que poder correrse de cero.

CREATE EXTENSION IF NOT EXISTS pgcrypto; -- gen_random_uuid() y cifrado de los tokens de Mercado Pago

CREATE TABLE instituciones (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(150) NOT NULL,
    ciudad          VARCHAR(100) NOT NULL,
    provincia       VARCHAR(100) NOT NULL DEFAULT 'Buenos Aires',
    fecha_creacion  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE usuarios (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    nombre          VARCHAR(100) NOT NULL,
    apellido        VARCHAR(100) NOT NULL,
    password_hash   TEXT NOT NULL,
    telefono        VARCHAR(20),
    rol             VARCHAR(20) NOT NULL DEFAULT 'usuario' CHECK (rol IN ('usuario', 'admin')),
    fecha_registro  TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Bloqueo temporal tras varios intentos de login fallidos
    intentos_fallidos INTEGER NOT NULL DEFAULT 0,
    bloqueado_hasta   TIMESTAMPTZ,
    acepto_privacidad_en TIMESTAMPTZ, -- Vacío en las cuentas creadas antes de la política de privacidad
    borrado_en        TIMESTAMPTZ -- La cuenta borrada se anonimiza: sus operaciones quedan en el registro
);

CREATE TABLE publicaciones (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vendedor_id        UUID NOT NULL REFERENCES usuarios(id),
    institucion_id     INTEGER REFERENCES instituciones(id),
    titulo             VARCHAR(100) NOT NULL,
    descripcion        TEXT,
    categoria          VARCHAR(20) NOT NULL CHECK (categoria IN ('indumentaria', 'utiles', 'libros', 'instrumentos', 'deportes')),
    talle              VARCHAR(10),
    tipo               VARCHAR(10) NOT NULL CHECK (tipo IN ('venta', 'donacion')),
    precio             NUMERIC(10, 2) NOT NULL DEFAULT 0,
    estado             VARCHAR(20) NOT NULL DEFAULT 'disponible' CHECK (estado IN ('disponible', 'reservado', 'vendido', 'baja', 'pendiente_colegio', 'borrador', 'pausada')),
    aviso              TEXT, -- Mensaje para el dueño cuando se resuelve el alta de su colegio
    imagenes_urls      TEXT[] NOT NULL DEFAULT '{}',
    fecha_publicacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Una venta siempre tiene precio; una donación nunca
    CONSTRAINT precio_segun_tipo CHECK (
        (tipo = 'venta' AND precio > 0) OR (tipo = 'donacion' AND precio = 0)
    )
);

CREATE TABLE transacciones_escrow (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    publicacion_id       UUID NOT NULL REFERENCES publicaciones(id),
    comprador_id         UUID NOT NULL REFERENCES usuarios(id),
    vendedor_id          UUID NOT NULL REFERENCES usuarios(id),
    monto                NUMERIC(10, 2) NOT NULL,
    comision_plataforma  NUMERIC(10, 2) NOT NULL DEFAULT 0,
    id_pago_externo      TEXT, -- Pago de la comisión
    estado_pago          VARCHAR(20) NOT NULL DEFAULT 'pendiente' CHECK (estado_pago IN ('pendiente', 'confirmado', 'concretado', 'cancelado', 'reembolsado', 'vencido', 'no_vino', 'en_reclamo', 'arrepentido', 'cancelo_vendedor')),
    qr_token             UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),
    fecha_creacion       TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_cierre         TIMESTAMPTZ,
    vence_el             TIMESTAMPTZ NOT NULL,
    extendida            BOOLEAN NOT NULL DEFAULT false,
    contacto_visto_en    TIMESTAMPTZ, -- Cuándo el comprador de una venta tocó "Ver contacto"
    -- Último QR de cobro del vendedor (orden de Mercado Pago)
    orden_id             TEXT,
    orden_qr             TEXT,
    orden_vence          TIMESTAMPTZ
);

-- Cuenta de Mercado Pago del vendedor. Los tokens van cifrados con CLAVE_CIFRADO, que no está en la base.
CREATE TABLE cuentas_mp (
    usuario_id        UUID PRIMARY KEY REFERENCES usuarios(id),
    access_token      BYTEA NOT NULL,
    refresh_token     BYTEA,
    token_vence       TIMESTAMPTZ NOT NULL,
    caja_id           VARCHAR(40) NOT NULL,
    fecha_vinculacion TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE reclamos (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaccion_id   UUID NOT NULL UNIQUE REFERENCES transacciones_escrow(id),
    motivo           VARCHAR(20) NOT NULL CHECK (motivo IN ('vendedor_no_fue', 'no_responde', 'no_era_lo_publicado', 'vendedor_cancelo')),
    detalle          TEXT NOT NULL,
    foto             TEXT, -- Obligatoria si el artículo no era lo publicado
    respuesta        TEXT, -- Descargo del vendedor; si lo confirma, se resuelve sin descargo
    devuelta         BOOLEAN,
    fecha_creacion   TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_respuesta  TIMESTAMPTZ,
    fecha_resolucion TIMESTAMPTZ
);

CREATE TABLE solicitudes_institucion (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    publicacion_id  UUID NOT NULL REFERENCES publicaciones(id),
    solicitante_id  UUID NOT NULL REFERENCES usuarios(id),
    nombre          VARCHAR(150) NOT NULL,
    ciudad          VARCHAR(100) NOT NULL,
    provincia       VARCHAR(100) NOT NULL,
    estado          VARCHAR(20) NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'aceptada', 'duplicada', 'rechazada')),
    fecha_creacion  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Lo que hace cada administrador. Se escribe en la misma transacción que la acción y no se edita ni se borra.
CREATE TABLE acciones_admin (
    id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_id  UUID NOT NULL REFERENCES usuarios(id),
    accion    VARCHAR(60) NOT NULL,
    detalle   TEXT NOT NULL,
    fecha     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Pedidos hechos con el botón de arrepentimiento, sin iniciar sesión (Disposición 954/2025)
CREATE TABLE pedidos_arrepentimiento (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    codigo       VARCHAR(12) NOT NULL UNIQUE,
    email        VARCHAR(255) NOT NULL,
    detalle      TEXT NOT NULL,
    fecha        TIMESTAMPTZ NOT NULL DEFAULT now(),
    atendido_en  TIMESTAMPTZ,
    respuesta    TEXT
);

-- Supabase expone el esquema public en su API REST con la clave anon (que va a estar en el frontend).
-- El backend se conecta como dueño de las tablas y RLS no le aplica, así que activarlo
-- sin políticas cierra el acceso directo desde la API REST sin afectar a la app.
ALTER TABLE instituciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE usuarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE publicaciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE transacciones_escrow ENABLE ROW LEVEL SECURITY;
ALTER TABLE cuentas_mp ENABLE ROW LEVEL SECURITY;
ALTER TABLE reclamos ENABLE ROW LEVEL SECURITY;
ALTER TABLE solicitudes_institucion ENABLE ROW LEVEL SECURITY;
ALTER TABLE acciones_admin ENABLE ROW LEVEL SECURITY;
ALTER TABLE pedidos_arrepentimiento ENABLE ROW LEVEL SECURITY;
