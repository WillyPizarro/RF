-- V3 (Alembic 0003_placa_bitacora_blindada): consulta de placa y bitacora de solo insercion (HU-03, HU-07).
-- Traduccion 1 a 1 (ADR-0021 punto 4). Unica diferencia (CONTRATO-API-JAVA v1.1, alcance y N7): el
-- GRANT de lectura que Alembic daba sobre alembic_version va sobre flyway_schema_history.
--
-- - motivo_catalogo: catalogo configurable de motivos (ADR-0011, provisional PA #21). "otro" va
--   siempre al final de la lista.
-- - consulta: una fila por consulta (TECH-DESIGN, modelo de datos). Nunca guarda imagenes.
-- - api_app: rol con el que la API se conecta a Postgres (ADR-0005 §1). Se crea sin login si no
--   existe; la clave la fija el comando migrar desde API_APP_CLAVE, nunca esta migracion.
-- - bitacora: api_app solo tiene INSERT y SELECT; un trigger rechaza UPDATE, DELETE y TRUNCATE para
--   cualquier rol, incluido el dueño (CONTRATO-HU-07 §1, decision 2).
--
-- Ninguna migracion posterior puede quitar estos triggers sin un ADR nuevo (ADR-0005 §1).

CREATE TABLE motivo_catalogo (
    codigo text PRIMARY KEY,
    descripcion text NOT NULL,
    activo boolean NOT NULL DEFAULT true,
    orden integer NOT NULL DEFAULT 100
);

INSERT INTO motivo_catalogo (codigo, descripcion, orden) VALUES
    ('control_vehicular', 'Control vehicular', 10),
    ('intervencion_policial', 'Intervención policial', 20),
    ('denuncia', 'Denuncia', 30),
    ('operativo', 'Operativo', 40),
    ('otro', 'Otro', 1000);

CREATE TABLE consulta (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tipo text NOT NULL CHECK (tipo IN ('placa', 'rostro')),
    agente_id uuid NOT NULL REFERENCES usuario_perfil (id),
    motivo_codigo text NOT NULL,
    motivo_texto text NULL,
    placa text NULL,
    resultado text NOT NULL,
    estado text NOT NULL
        CHECK (estado IN ('completada', 'pendiente_revision', 'revisada', 'vencida', 'error')),
    version_modelo text NULL,
    version_umbral text NULL,
    creada_en timestamptz NOT NULL DEFAULT now(),
    es_sintetico boolean NOT NULL DEFAULT true
);

CREATE INDEX consulta_agente_id_idx ON consulta (agente_id);

-- Indices para los filtros y el cursor de GET /v1/bitacora (ADR-0005 §3).
CREATE INDEX bitacora_orden_idx ON bitacora (ocurrido_en DESC, id DESC);
CREATE INDEX bitacora_tipo_evento_idx ON bitacora (tipo_evento);

-- Solo insercion, para cualquier rol (incluido el dueño de la tabla).
CREATE FUNCTION bitacora_solo_insercion() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'bitacora es de solo insercion (% rechazado)', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END
$$;

CREATE TRIGGER bitacora_sin_modificar
BEFORE UPDATE OR DELETE ON bitacora
FOR EACH ROW EXECUTE FUNCTION bitacora_solo_insercion();

CREATE TRIGGER bitacora_sin_truncar
BEFORE TRUNCATE ON bitacora
FOR EACH STATEMENT EXECUTE FUNCTION bitacora_solo_insercion();

-- Rol de la API. Sin login hasta que el comando migrar le fije la clave (API_APP_CLAVE).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'api_app') THEN
        CREATE ROLE api_app NOLOGIN;
    END IF;
END
$$;

DO $$
BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO api_app', current_database());
END
$$;

GRANT USAGE ON SCHEMA public TO api_app;
REVOKE ALL ON bitacora FROM api_app;
GRANT SELECT, INSERT ON bitacora TO api_app;
GRANT SELECT ON usuario_perfil, motivo_catalogo, flyway_schema_history TO api_app;
GRANT SELECT, INSERT, UPDATE ON control_acceso, sesion, consulta TO api_app;
