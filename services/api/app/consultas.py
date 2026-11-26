"""Lo que ve el agente de sus verificaciones (CONTRATO-HU-06 v1.1 §4).

- Solo las consultas **propias**. Una ajena responde `404 CONSULTA_NO_ENCONTRADA` (no revela que
  existe).
- Nunca trae score, candidatos ni la imagen, ni el motivo o el nombre del revisor (PA #27).
- Una revision cuya hora de vencimiento ya paso se informa como vencida aunque la purga periodica
  todavia no haya corrido.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text

from app.bd import obtener_motor
from app.errores import ErrorApi, ErrorRespuesta, respuestas_error, servicio_no_disponible
from app.sesion import UsuarioSesion, requiere_rol

log = logging.getLogger("api.consultas")

router = APIRouter(prefix="/v1", tags=["consultas"])


class RevisionAgente(BaseModel):
    estado: Literal["pendiente", "decidida", "vencida"]
    decision: Literal["confirmar", "descartar", "no_concluyente"] | None
    decidida_en: str | None


class ConsultaAgente(BaseModel):
    consulta_id: str
    consultado_en: str
    estado: Literal["completada", "pendiente_revision", "revisada", "vencida", "error"]
    resultado: str
    revision: RevisionAgente | None


class RespuestaConsultas(BaseModel):
    consultas: list[ConsultaAgente]


_COLUMNAS = """
    SELECT c.id, c.creada_en, c.estado, c.resultado,
           r.estado AS r_estado, r.decision, r.decidida_en,
           (r.estado = 'pendiente' AND r.vence_en <= now()) AS r_vencida_sin_purgar
    FROM consulta c
    LEFT JOIN revision r ON r.consulta_id = c.id
"""
_LISTA = text(
    _COLUMNAS
    + """
    WHERE c.agente_id = :agente_id AND c.tipo = 'rostro' AND r.id IS NOT NULL
    ORDER BY c.creada_en DESC, c.id DESC
    LIMIT 200
    """
)
_UNA = text(_COLUMNAS + " WHERE c.id = :id AND c.agente_id = :agente_id")


def _iso(valor) -> str | None:
    return valor.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z") if valor else None


def _forma(f) -> dict:
    estado = f["estado"]
    revision = None
    if f["r_estado"] is not None:
        r_estado = f["r_estado"]
        if f["r_vencida_sin_purgar"]:
            r_estado, estado = "vencida", "vencida"
        revision = {
            "estado": r_estado,
            "decision": f["decision"] if r_estado == "decidida" else None,
            "decidida_en": _iso(f["decidida_en"]) if r_estado == "decidida" else None,
        }
    return {
        "consulta_id": str(f["id"]),
        "consultado_en": _iso(f["creada_en"]),
        "estado": estado,
        "resultado": f["resultado"],
        "revision": revision,
    }


@router.get("/consultas", response_model=RespuestaConsultas, responses=respuestas_error(401, 403, 422, 503))
async def mis_consultas(
    tipo: Literal["rostro"] = Query(..., description="Solo `rostro`: las verificaciones que fueron a revisión"),
    agente: UsuarioSesion = Depends(requiere_rol("agente")),
) -> dict:
    try:
        async with obtener_motor().connect() as cx:
            filas = (await cx.execute(_LISTA, {"agente_id": agente.id})).mappings().all()
    except Exception as exc:
        log.warning("consultas_no_leidas", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc
    return {"consultas": [_forma(f) for f in filas]}


@router.get(
    "/consultas/{consulta_id}",
    response_model=ConsultaAgente,
    responses={**respuestas_error(401, 403, 503), 404: {"model": ErrorRespuesta, "description": "No existe o es ajena"}},
)
async def mi_consulta(consulta_id: str, agente: UsuarioSesion = Depends(requiere_rol("agente"))) -> dict:
    no_encontrada = ErrorApi(404, "CONSULTA_NO_ENCONTRADA", "La consulta no existe")
    try:
        cid = str(uuid.UUID(consulta_id))
    except ValueError:
        raise no_encontrada from None
    try:
        async with obtener_motor().connect() as cx:
            fila = (await cx.execute(_UNA, {"id": cid, "agente_id": agente.id})).mappings().one_or_none()
    except Exception as exc:
        log.warning("consulta_no_leida", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc
    if fila is None:
        raise no_encontrada
    return _forma(fila)
