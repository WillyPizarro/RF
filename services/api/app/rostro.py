"""POST /v1/consultas/rostro (CONTRATO-HU-05 v1.2 §1, §2 y §4; ADR-0004, ADR-0008, ADR-0014, ADR-0019).

Orden: sesion y rol (401, 403), motivo (422 MOTIVO_REQUERIDO), captura (422 SOLICITUD_INVALIDA o
413 CAPTURA_DEMASIADO_GRANDE), motor (calidad y comparacion, sin reintento) y, en una sola
transaccion, consulta + candidatos + revision + captura cifrada + bitacora (fail-closed, ADR-0005).

- El agente nunca recibe el score ni datos del candidato (decision 2): el score va solo a la
  bitacora y a la tabla `candidato`.
- Un error del motor nunca se convierte en un resultado (regla 7).
- El recorte vive solo en memoria; se guarda (cifrado) solo si hay candidato.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import text

from app import cliente_motor
from app.bd import obtener_motor
from app.bitacora import registrar
from app.captura import LlaveNoDisponible, cifrar
from app.config import obtener_config
from app.errores import ErrorApi, ErrorRespuesta, respuestas_error, servicio_no_disponible
from app.placas import MotivoConsulta, _texto_motivo, _validar_motivo
from app.sesion import UsuarioSesion, requiere_rol

log = logging.getLogger("api.rostro")

router = APIRouter(prefix="/v1", tags=["rostro"])

MENSAJE_MOTOR = "No se pudo completar la verificación; intente nuevamente"
MENSAJES_RECHAZO = {
    "sin_rostro": "No se detectó un rostro",
    "varios_rostros": "Hay más de una persona en la foto",
    "borrosa": "Imagen borrosa",
    "exposicion": "Más luz",
}
# Tope para leer el cuerpo: el recorte (1 MB) mas el multipart, con holgura. NGINX corta en 2 MB.
_FACTOR_CUERPO = 4


class Rechazo(BaseModel):
    codigo: Literal["sin_rostro", "varios_rostros", "borrosa", "exposicion"]
    mensaje: str


class RespuestaConsultaRostro(BaseModel):
    consulta_id: str
    resultado: Literal["candidato", "no_concluyente", "sin_coincidencia", "captura_rechazada"]
    estado: Literal["pendiente_revision", "completada"]
    motivo: MotivoConsulta
    consultado_en: str
    rechazo: Rechazo | None = None


_CUERPO_OPENAPI = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["captura", "motivo_codigo"],
                    "properties": {
                        "captura": {
                            "type": "string",
                            "contentMediaType": "image/jpeg",
                            "description": "Recorte del rostro en JPEG, de 1 048 576 bytes como máximo",
                        },
                        "motivo_codigo": {"type": "string", "description": "Código de GET /v1/motivos"},
                        "motivo_texto": {"type": "string", "description": "Obligatorio si motivo_codigo = otro (≥ 10)"},
                    },
                },
                "encoding": {"captura": {"contentType": "image/jpeg"}},
            }
        },
    }
}


# --- multipart en memoria (el recorte nunca se escribe en disco) ---------------------------------


def _partes(content_type: str, cuerpo: bytes) -> dict[str, bytes]:
    if not content_type.lower().startswith("multipart/form-data"):
        return {}
    m = re.search(r'boundary="?([^";,\s]+)"?', content_type, re.IGNORECASE)
    if not m:
        return {}
    delimitador = b"--" + m.group(1).encode("latin-1")
    partes: dict[str, bytes] = {}
    for trozo in cuerpo.split(delimitador)[1:]:
        if trozo.startswith(b"--"):
            break
        if trozo.startswith(b"\r\n"):
            trozo = trozo[2:]
        cabeceras, separador, datos = trozo.partition(b"\r\n\r\n")
        if not separador:
            continue
        if datos.endswith(b"\r\n"):
            datos = datos[:-2]
        nombre = re.search(rb'(?i)content-disposition:[^\r\n]*?\bname="([^"]*)"', cabeceras)
        if nombre:
            partes.setdefault(nombre.group(1).decode("utf-8", "replace"), datos)
    return partes


def _texto(valor: bytes | None) -> str | None:
    return None if valor is None else valor.decode("utf-8", "replace")


def _solicitud_invalida() -> ErrorApi:
    return ErrorApi(422, "SOLICITUD_INVALIDA", "La solicitud no es valida.")


def _demasiado_grande() -> ErrorApi:
    return ErrorApi(413, "CAPTURA_DEMASIADO_GRANDE", "La captura es demasiado grande")


async def _leer_cuerpo(request: Request, tope: int) -> bytes:
    largo = request.headers.get("content-length", "")
    if largo.isdigit() and int(largo) > tope:
        raise _demasiado_grande()
    datos = bytearray()
    async for bloque in request.stream():
        datos.extend(bloque)
        if len(datos) > tope:
            raise _demasiado_grande()
    return bytes(datos)


# --- persistencia --------------------------------------------------------------------------------

_INSERTAR_CONSULTA = text(
    """
    INSERT INTO consulta (tipo, agente_id, motivo_codigo, motivo_texto, resultado, estado,
                          version_modelo, version_umbral)
    VALUES ('rostro', :agente_id, :motivo_codigo, :motivo_texto, :resultado, :estado,
            :version_modelo, :version_umbral)
    RETURNING id, creada_en
    """
)
_INSERTAR_CANDIDATO = text(
    "INSERT INTO candidato (consulta_id, persona_ref_id, score, orden) VALUES (:consulta_id, :persona, :score, :orden)"
)
_INSERTAR_REVISION = text(
    """
    INSERT INTO revision (consulta_id, estado, vence_en, creada_en)
    VALUES (:consulta_id, 'pendiente', :vence_en, :creada_en)
    """
)
_INSERTAR_CAPTURA = text(
    """
    INSERT INTO captura_pendiente (consulta_id, imagen_cifrada, nonce, expira_en)
    VALUES (:consulta_id, :imagen_cifrada, :nonce, :expira_en)
    RETURNING id
    """
)


@router.post(
    "/consultas/rostro",
    response_model=RespuestaConsultaRostro,
    response_model_exclude_unset=True,
    responses={
        **respuestas_error(401, 403, 422, 502, 503),
        413: {"model": ErrorRespuesta, "description": "La captura supera 1 MB"},
    },
    openapi_extra=_CUERPO_OPENAPI,
)
async def consultar_rostro(
    request: Request,
    usuario: UsuarioSesion = Depends(requiere_rol("agente")),
) -> dict:
    config = obtener_config()
    cuerpo = await _leer_cuerpo(request, config.captura_max_bytes * _FACTOR_CUERPO)
    partes = _partes(request.headers.get("content-type", ""), cuerpo)

    motivo_codigo, motivo_texto = await _validar_motivo(
        _texto(partes.get("motivo_codigo")), _texto(partes.get("motivo_texto"))
    )
    recorte = partes.get("captura") or b""
    if not recorte:
        raise _solicitud_invalida()
    if len(recorte) > config.captura_max_bytes:
        raise _demasiado_grande()
    if not recorte.startswith(b"\xff\xd8\xff"):  # se mira el contenido, no el nombre
        raise _solicitud_invalida()

    id_traza = getattr(request.state, "id_traza", "")
    comparacion: cliente_motor.Comparacion | None = None
    rechazo: cliente_motor.Rechazada | None = None
    error: ErrorApi | None = None
    try:
        comparacion = await cliente_motor.verificar(recorte, id_traza)
    except cliente_motor.Rechazada as exc:
        rechazo = exc
    except cliente_motor.CapturaNoValida:
        raise _solicitud_invalida() from None
    except cliente_motor.MotorNoDisponible:
        error = ErrorApi(503, "MOTOR_NO_DISPONIBLE", MENSAJE_MOTOR)
    except cliente_motor.MotorRespuestaInvalida as exc:
        log.warning("motor_respuesta_invalida", extra={"detalle": str(exc)})
        error = ErrorApi(502, "MOTOR_RESPUESTA_INVALIDA", MENSAJE_MOTOR)

    if error:
        resultado, estado = "error", "error"
    elif rechazo:
        resultado, estado = "captura_rechazada", "completada"
    else:
        resultado = comparacion.banda
        estado = "pendiente_revision" if resultado == "candidato" else "completada"

    motivo = _texto_motivo(motivo_codigo, motivo_texto)
    try:
        async with obtener_motor().begin() as cx:
            fila = (
                await cx.execute(
                    _INSERTAR_CONSULTA,
                    {
                        "agente_id": usuario.id,
                        "motivo_codigo": motivo_codigo,
                        "motivo_texto": motivo_texto,
                        "resultado": resultado,
                        "estado": estado,
                        "version_modelo": comparacion.version_modelo if comparacion
                        else (rechazo.version_modelo if rechazo else None),
                        "version_umbral": comparacion.version_umbral if comparacion else None,
                    },
                )
            ).mappings().one()
            consulta_id = fila["id"]
            base = {"usuario_id": usuario.id, "rol": usuario.rol, "motivo": motivo, "consulta_id": consulta_id}

            if error:
                await registrar(
                    cx, request, "ERROR_FUENTE", parametros={"fuente": "motor"}, resultado="error",
                    codigo_error=error.codigo, **base,
                )
            elif rechazo:
                await registrar(
                    cx, request, "CAPTURA_RECHAZADA", parametros={"rechazo": rechazo.codigo},
                    resultado="captura_rechazada", version_modelo=rechazo.version_modelo, **base,
                )
            else:
                captura_id = None
                if resultado == "candidato":
                    for orden, c in enumerate(comparacion.candidatos, start=1):
                        await cx.execute(
                            _INSERTAR_CANDIDATO,
                            {"consulta_id": consulta_id, "persona": c.persona_id, "score": c.score, "orden": orden},
                        )
                    vence_en = fila["creada_en"] + timedelta(seconds=config.captura_retencion_s)
                    await cx.execute(
                        _INSERTAR_REVISION,
                        {"consulta_id": consulta_id, "vence_en": vence_en, "creada_en": fila["creada_en"]},
                    )
                    imagen_cifrada, nonce = cifrar(recorte, str(consulta_id))
                    captura_id = (
                        await cx.execute(
                            _INSERTAR_CAPTURA,
                            {"consulta_id": consulta_id, "imagen_cifrada": imagen_cifrada, "nonce": nonce,
                             "expira_en": vence_en},
                        )
                    ).scalar_one()
                await registrar(
                    cx, request, "CONSULTA_ROSTRO", parametros={"version_galeria": comparacion.version_galeria},
                    resultado=resultado, score=comparacion.score_max, version_modelo=comparacion.version_modelo,
                    version_umbral=comparacion.version_umbral, captura_id=captura_id, **base,
                )
    except LlaveNoDisponible as exc:
        log.warning("captura_llave_no_disponible")
        raise servicio_no_disponible() from exc
    except Exception as exc:  # sin registro no hay resultado (ADR-0005 §2)
        log.warning("consulta_no_registrada", extra={"tipo": type(exc).__name__})
        raise servicio_no_disponible() from exc

    if error:
        raise error
    respuesta = {
        "consulta_id": str(consulta_id),
        "resultado": resultado,
        "estado": estado,
        "motivo": {"codigo": motivo_codigo, "texto": motivo_texto},
        "consultado_en": fila["creada_en"].astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }
    if rechazo:
        respuesta["rechazo"] = {"codigo": rechazo.codigo, "mensaje": MENSAJES_RECHAZO[rechazo.codigo]}
    return respuesta
