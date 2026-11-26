"""Revision humana de una posible coincidencia (CONTRATO-HU-06 v1.1 §1 a §3 y §6; ADR-0003, ADR-0005,
ADR-0008, ADR-0004 §5).

- Solo el rol `revisor`. Sin score y sin datos de la persona de referencia: solo las dos fotos
  (decisiones 3 y 4).
- `GET .../captura` registra `CAPTURA_VISTA` en **cada** apertura, antes de responder; si la
  bitacora falla, no se entrega la imagen (fail-closed, v1.1).
- La decision, el borrado fisico de la captura y los dos eventos van en una sola transaccion. Con
  dos decisiones a la vez solo una gana: el `UPDATE` exige `estado = 'pendiente'` y bloquea la fila;
  la otra recibe `409 REVISION_NO_PENDIENTE`.
- Nada automatico despues de decidir: ni alertas, ni notificaciones, ni servicios externos.
- Las imagenes nunca se registran ni se escriben en disco.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import text

from app.bd import obtener_motor
from app.bitacora import registrar
from app.captura import LlaveNoDisponible, descifrar
from app.config import obtener_config
from app.errores import ErrorApi, ErrorRespuesta, respuestas_error, servicio_no_disponible
from app.sesion import UsuarioSesion, requiere_rol

log = logging.getLogger("api.revisiones")

router = APIRouter(prefix="/v1", tags=["revisiones"])

DECISIONES = ("confirmar", "descartar", "no_concluyente")
MOTIVO_MINIMO = 10
FUENTE_PERSONAS = "requisitorias-personas"


def _iso(valor) -> str:
    return valor.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _uuid(valor: str) -> str | None:
    try:
        return str(uuid.UUID(valor))
    except ValueError:
        return None


def _no_encontrada() -> ErrorApi:
    return ErrorApi(404, "REVISION_NO_ENCONTRADA", "La revisión no existe")


def _captura_eliminada() -> ErrorApi:
    return ErrorApi(410, "CAPTURA_ELIMINADA", "La captura ya no existe")


# --- modelos -------------------------------------------------------------------------------------


class Agente(BaseModel):
    nombre: str


class MotivoRevision(BaseModel):
    codigo: str
    texto: str | None


class ItemCola(BaseModel):
    revision_id: str
    consulta_id: str
    creada_en: str
    vence_en: str
    agente: Agente
    motivo: MotivoRevision
    candidatos: int


class RespuestaCola(BaseModel):
    revisiones: list[ItemCola]


class CandidatoOrden(BaseModel):
    orden: int


class DetalleRevision(BaseModel):
    revision_id: str
    consulta_id: str
    estado: Literal["pendiente", "decidida", "vencida"]
    creada_en: str
    vence_en: str
    agente: Agente
    motivo: MotivoRevision
    candidatos: list[CandidatoOrden]


class RespuestaDecision(BaseModel):
    revision_id: str
    decision: Literal["confirmar", "descartar", "no_concluyente"]
    decidida_en: str


_IMAGEN = {
    "content": {"image/jpeg": {"schema": {"type": "string", "contentMediaType": "image/jpeg"}}},
    "description": "La imagen (Cache-Control: no-store)",
}

# Una revision cuya hora de vencimiento ya paso cuenta como vencida aunque la purga no haya corrido.
_PENDIENTE = "r.estado = 'pendiente' AND r.vence_en > now()"

_COLA = text(
    f"""
    SELECT r.id, r.consulta_id, r.creada_en, r.vence_en, p.nombre, c.motivo_codigo, c.motivo_texto,
           (SELECT count(*) FROM candidato k WHERE k.consulta_id = r.consulta_id) AS candidatos
    FROM revision r
    JOIN consulta c ON c.id = r.consulta_id
    JOIN usuario_perfil p ON p.id = c.agente_id
    WHERE {_PENDIENTE}
    ORDER BY r.creada_en, r.id
    """
)
_DETALLE = text(
    f"""
    SELECT r.id, r.consulta_id, r.estado, ({_PENDIENTE}) AS vigente, r.creada_en, r.vence_en,
           p.nombre, c.motivo_codigo, c.motivo_texto, c.agente_id
    FROM revision r
    JOIN consulta c ON c.id = r.consulta_id
    JOIN usuario_perfil p ON p.id = c.agente_id
    WHERE r.id = :id
    """
)
_ORDENES = text("SELECT orden FROM candidato WHERE consulta_id = :consulta_id ORDER BY orden")


async def _detalle(revision_id: str) -> dict:
    rid = _uuid(revision_id)
    if rid is None:
        raise _no_encontrada()
    try:
        async with obtener_motor().connect() as cx:
            fila = (await cx.execute(_DETALLE, {"id": rid})).mappings().one_or_none()
            ordenes = (
                [o for (o,) in (await cx.execute(_ORDENES, {"consulta_id": fila["consulta_id"]})).all()]
                if fila else []
            )
    except Exception as exc:
        log.warning("revision_no_leida", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc
    if fila is None:
        raise _no_encontrada()
    return {**fila, "ordenes": ordenes}


def _estado_visible(f: dict) -> str:
    if f["estado"] == "pendiente" and not f["vigente"]:
        return "vencida"
    return f["estado"]


# --- cola y detalle (§1) -------------------------------------------------------------------------


@router.get("/revisiones", response_model=RespuestaCola, responses=respuestas_error(401, 403, 503))
async def cola(_: UsuarioSesion = Depends(requiere_rol("revisor"))) -> dict:
    try:
        async with obtener_motor().connect() as cx:
            filas = (await cx.execute(_COLA)).mappings().all()
    except Exception as exc:
        log.warning("cola_no_leida", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc
    return {
        "revisiones": [
            {
                "revision_id": str(f["id"]),
                "consulta_id": str(f["consulta_id"]),
                "creada_en": _iso(f["creada_en"]),
                "vence_en": _iso(f["vence_en"]),
                "agente": {"nombre": f["nombre"]},
                "motivo": {"codigo": f["motivo_codigo"], "texto": f["motivo_texto"]},
                "candidatos": f["candidatos"],
            }
            for f in filas
        ]
    }


@router.get(
    "/revisiones/{revision_id}",
    response_model=DetalleRevision,
    responses={**respuestas_error(401, 403, 503), 404: {"model": ErrorRespuesta, "description": "No existe"}},
)
async def detalle(revision_id: str, _: UsuarioSesion = Depends(requiere_rol("revisor"))) -> dict:
    f = await _detalle(revision_id)
    return {
        "revision_id": str(f["id"]),
        "consulta_id": str(f["consulta_id"]),
        "estado": _estado_visible(f),
        "creada_en": _iso(f["creada_en"]),
        "vence_en": _iso(f["vence_en"]),
        "agente": {"nombre": f["nombre"]},
        "motivo": {"codigo": f["motivo_codigo"], "texto": f["motivo_texto"]},
        "candidatos": [{"orden": o} for o in f["ordenes"]],
    }


# --- imagenes (§2) -------------------------------------------------------------------------------

_CAPTURA = text("SELECT id, imagen_cifrada, nonce FROM captura_pendiente WHERE consulta_id = :consulta_id")
_PERSONA_DEL_CANDIDATO = text(
    "SELECT persona_ref_id FROM candidato WHERE consulta_id = :consulta_id AND orden = :orden"
)


@router.get(
    "/revisiones/{revision_id}/captura",
    response_class=Response,
    responses={
        200: _IMAGEN,
        **respuestas_error(401, 403, 503),
        404: {"model": ErrorRespuesta, "description": "No existe"},
        410: {"model": ErrorRespuesta, "description": "La captura ya se borró"},
    },
)
async def captura(
    revision_id: str, request: Request, revisor: UsuarioSesion = Depends(requiere_rol("revisor"))
) -> Response:
    f = await _detalle(revision_id)
    if _estado_visible(f) != "pendiente":
        raise _captura_eliminada()
    try:
        async with obtener_motor().begin() as cx:
            fila = (await cx.execute(_CAPTURA, {"consulta_id": f["consulta_id"]})).mappings().one_or_none()
            if fila is None:
                raise _captura_eliminada()
            imagen = descifrar(bytes(fila["imagen_cifrada"]), bytes(fila["nonce"]), str(f["consulta_id"]))
            # Cada apertura queda registrada ANTES de responder (v1.1); sin registro, sin imagen.
            await registrar(
                cx, request, "CAPTURA_VISTA", usuario_id=revisor.id, rol=revisor.rol,
                consulta_id=f["consulta_id"], captura_id=fila["id"],
            )
    except ErrorApi:
        raise
    except LlaveNoDisponible as exc:
        log.warning("captura_llave_no_disponible")
        raise servicio_no_disponible() from exc
    except Exception as exc:
        log.warning("captura_no_entregada", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc
    return Response(content=imagen, media_type="image/jpeg")


async def _foto_referencia(persona_id: str) -> tuple[bytes, str]:
    """Primera foto de la persona en la fuente. Lanza httpx.HTTPError o ValueError si falla."""
    config = obtener_config()
    base = config.fuente_requisitorias_url
    async with httpx.AsyncClient(timeout=config.fuente_timeout_s) as cliente:
        r = await cliente.get(f"{base}/personas/{persona_id}", headers={"Accept": "application/json"})
        r.raise_for_status()
        fotos = r.json().get("foto_ids") or []
        if not fotos:
            raise ValueError("persona sin fotos")
        r = await cliente.get(f"{base}/personas/{persona_id}/fotos/{fotos[0]}")
        r.raise_for_status()
        tipo = r.headers.get("content-type", "").split(";")[0].strip()
        if tipo not in ("image/jpeg", "image/png"):
            raise ValueError("tipo de imagen no previsto")
        return r.content, tipo


@router.get(
    "/revisiones/{revision_id}/referencia/{orden}",
    response_class=Response,
    responses={
        200: {**_IMAGEN, "content": {**_IMAGEN["content"], "image/png": {"schema": {"type": "string"}}}},
        **respuestas_error(401, 403, 503),
        404: {"model": ErrorRespuesta, "description": "No existe la revisión o el candidato"},
        410: {"model": ErrorRespuesta, "description": "La captura ya se borró"},
    },
)
async def referencia(
    revision_id: str, orden: str, request: Request, revisor: UsuarioSesion = Depends(requiere_rol("revisor"))
) -> Response:
    f = await _detalle(revision_id)
    if _estado_visible(f) != "pendiente":
        raise _captura_eliminada()
    if not orden.isdigit() or int(orden) not in f["ordenes"]:
        raise ErrorApi(404, "CANDIDATO_NO_ENCONTRADO", "El candidato no existe")
    try:
        async with obtener_motor().connect() as cx:
            persona = (
                await cx.execute(_PERSONA_DEL_CANDIDATO, {"consulta_id": f["consulta_id"], "orden": int(orden)})
            ).scalar_one()
    except Exception as exc:
        raise servicio_no_disponible() from exc
    try:
        imagen, tipo = await _foto_referencia(persona)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
        log.warning("referencia_no_disponible", extra={"tipo": type(exc).__name__})
        try:
            async with obtener_motor().begin() as cx:
                await registrar(
                    cx, request, "ERROR_FUENTE", usuario_id=revisor.id, rol=revisor.rol,
                    parametros={"fuente": FUENTE_PERSONAS}, resultado="error",
                    codigo_error="FUENTE_NO_DISPONIBLE", consulta_id=f["consulta_id"],
                )
        except Exception as exc_bitacora:
            raise servicio_no_disponible() from exc_bitacora
        raise ErrorApi(503, "FUENTE_NO_DISPONIBLE", "No se pudo cargar la imagen; intente nuevamente") from exc
    return Response(content=imagen, media_type=tipo)


# --- decidir (§3) --------------------------------------------------------------------------------

_DECIDIR = text(
    f"""
    UPDATE revision r
    SET estado = 'decidida', revisor_id = :revisor_id, decision = :decision,
        motivo_decision = :motivo, decidida_en = now()
    WHERE r.id = :id AND {_PENDIENTE}
    RETURNING r.decidida_en
    """
)
_CONSULTA_REVISADA = text("UPDATE consulta SET estado = 'revisada' WHERE id = :consulta_id")
_BORRAR_CAPTURA = text("DELETE FROM captura_pendiente WHERE consulta_id = :consulta_id RETURNING id")

_CUERPO_DECISION = {
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "properties": {
                        "decision": {"type": "string", "enum": list(DECISIONES)},
                        "motivo": {"type": "string", "description": "Al menos 10 caracteres"},
                    },
                    "required": ["decision", "motivo"],
                }
            }
        },
    }
}


@router.post(
    "/revisiones/{revision_id}/decision",
    response_model=RespuestaDecision,
    responses={
        **respuestas_error(401, 403, 422, 503),
        404: {"model": ErrorRespuesta, "description": "No existe"},
        409: {"model": ErrorRespuesta, "description": "La revisión ya no está pendiente"},
    },
    openapi_extra=_CUERPO_DECISION,
)
async def decidir(
    revision_id: str, request: Request, revisor: UsuarioSesion = Depends(requiere_rol("revisor"))
) -> dict:
    try:
        cuerpo = await request.json()
    except ValueError:
        cuerpo = {}
    if not isinstance(cuerpo, dict):
        cuerpo = {}
    decision = cuerpo.get("decision")
    motivo = cuerpo.get("motivo")
    if decision not in DECISIONES:
        raise ErrorApi(422, "DECISION_REQUERIDA", "Elija una decisión")
    motivo = motivo.strip() if isinstance(motivo, str) else ""
    if len(motivo) < MOTIVO_MINIMO:
        raise ErrorApi(422, "MOTIVO_REQUERIDO", "Escriba el motivo de su decisión")

    f = await _detalle(revision_id)
    if str(f["agente_id"]) == revisor.id:  # ADR-0003: nunca sobre la consulta propia
        try:
            async with obtener_motor().begin() as cx:
                await registrar(
                    cx, request, "ACCESO_DENEGADO", usuario_id=revisor.id, rol=revisor.rol,
                    parametros={"ruta": request.url.path, "metodo": request.method},
                    codigo_error="SIN_PERMISO", consulta_id=f["consulta_id"],
                )
        except Exception as exc:
            raise servicio_no_disponible() from exc
        raise ErrorApi(403, "SIN_PERMISO", "No tiene permiso para usar esta función")

    no_pendiente = ErrorApi(409, "REVISION_NO_PENDIENTE", "Esta revisión ya no está pendiente")
    try:
        async with obtener_motor().begin() as cx:
            decidida_en = (
                await cx.execute(
                    _DECIDIR,
                    {"id": str(f["id"]), "revisor_id": revisor.id, "decision": decision, "motivo": motivo},
                )
            ).scalar_one_or_none()
            if decidida_en is None:
                raise no_pendiente
            await cx.execute(_CONSULTA_REVISADA, {"consulta_id": f["consulta_id"]})
            captura_id = (await cx.execute(_BORRAR_CAPTURA, {"consulta_id": f["consulta_id"]})).scalar_one_or_none()
            await registrar(
                cx, request, "DECISION_REVISION", usuario_id=revisor.id, rol=revisor.rol, motivo=motivo,
                parametros={"decision": decision}, resultado=decision,
                consulta_id=f["consulta_id"], captura_id=captura_id,
            )
            if captura_id:
                await registrar(
                    cx, request, "CAPTURA_ELIMINADA", usuario_id=revisor.id, rol=revisor.rol,
                    parametros={"causa": "decision"}, consulta_id=f["consulta_id"], captura_id=captura_id,
                )
    except ErrorApi:
        raise
    except Exception as exc:  # sin registro no se guarda la decision ni se borra la captura
        log.warning("decision_no_registrada", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc
    return {"revision_id": str(f["id"]), "decision": decision, "decidida_en": _iso(decidida_en)}
