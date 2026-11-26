"""Consulta de rostro, revision pendiente y captura cifrada (HU-05, CONTRATO-HU-05 v1.2 §1 y §4).

Columnas del TECH-DESIGN, "Modelo de datos":
- candidato: consulta_id, persona_ref_id (id en el simulador), score, orden (1-3). Como maximo 3
  por consulta (ADR-0004). El score nunca se expone al agente.
- revision: id, consulta_id, estado (pendiente, decidida, vencida), revisor_id, decision,
  motivo_decision, decidida_en, vence_en. Una por consulta con candidato (HU-06).
- captura_pendiente: id, consulta_id, imagen_cifrada (AES-GCM), nonce, expira_en. Solo para
  candidatos; se borra fisicamente al vencer (ADR-0008) o al decidir (HU-06).

api_app: puede insertar y actualizar candidato y revision, e insertar y borrar captura_pendiente.
`embedding_galeria` no se crea: los embeddings viven en la memoria del motor (ADR-0019 §2).

Revision ID: 0004_rostro
Revises: 0003_placa_bitacora_blindada
Create Date: 2026-11-25
"""

from alembic import op

revision = "0004_rostro"
down_revision = "0003_placa_bitacora_blindada"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE candidato (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            consulta_id uuid NOT NULL REFERENCES consulta (id),
            persona_ref_id text NOT NULL,
            score double precision NOT NULL,
            orden smallint NOT NULL CHECK (orden BETWEEN 1 AND 3),
            es_sintetico boolean NOT NULL DEFAULT true,
            UNIQUE (consulta_id, orden)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE revision (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            consulta_id uuid NOT NULL UNIQUE REFERENCES consulta (id),
            estado text NOT NULL CHECK (estado IN ('pendiente', 'decidida', 'vencida')),
            revisor_id uuid NULL REFERENCES usuario_perfil (id),
            decision text NULL CHECK (decision IN ('confirmar', 'descartar', 'no_concluyente')),
            motivo_decision text NULL,
            decidida_en timestamptz NULL,
            vence_en timestamptz NOT NULL,
            creada_en timestamptz NOT NULL DEFAULT now(),
            es_sintetico boolean NOT NULL DEFAULT true
        )
        """
    )
    op.execute("CREATE INDEX revision_pendiente_vence_idx ON revision (vence_en) WHERE estado = 'pendiente'")
    op.execute(
        """
        CREATE TABLE captura_pendiente (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            consulta_id uuid NOT NULL UNIQUE REFERENCES consulta (id),
            imagen_cifrada bytea NOT NULL,
            nonce bytea NOT NULL,
            expira_en timestamptz NOT NULL,
            es_sintetico boolean NOT NULL DEFAULT true
        )
        """
    )
    op.execute("CREATE INDEX captura_pendiente_expira_idx ON captura_pendiente (expira_en)")

    op.execute("GRANT SELECT, INSERT, UPDATE ON candidato, revision TO api_app")
    op.execute("GRANT SELECT, INSERT, DELETE ON captura_pendiente TO api_app")


def downgrade() -> None:
    op.execute("REVOKE ALL ON candidato, revision, captura_pendiente FROM api_app")
    op.execute("DROP TABLE captura_pendiente")
    op.execute("DROP TABLE revision")
    op.execute("DROP TABLE candidato")
