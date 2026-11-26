"""Cliente del motor biometrico (ADR-0019, contratos/motor/motor.yaml, CONTRATO-HU-05 §2 y §3).

- URL y timeout de la configuracion (MOTOR_URL, MOTOR_TIMEOUT_S = 8 s para TODA la consulta:
  /calidad y /comparar juntos). Reemplazar el motor es cambiar la URL.
- **Sin reintento** (ADR-0014): una falla de red, un timeout, un 5xx o un 503 MOTOR_NO_LISTO es
  MotorNoDisponible; nunca se convierte en un resultado (regla 7).
- Cada respuesta se valida contra el contrato con modelos Pydantic estrictos; lo que no calza es
  MotorRespuestaInvalida.
- El recorte viaja como cuerpo image/jpeg y nunca se registra.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.config import obtener_config

log = logging.getLogger("api.motor")

CodigoRechazo = Literal["sin_rostro", "varios_rostros", "borrosa", "exposicion"]


class _Estricto(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class _Calidad(_Estricto):
    aceptada: bool
    rechazo: CodigoRechazo | None
    version_modelo: str

    @model_validator(mode="after")
    def _coherente(self) -> "_Calidad":
        if self.aceptada != (self.rechazo is None):
            raise ValueError("aceptada y rechazo no coinciden")
        return self


class Candidato(_Estricto):
    persona_id: str
    score: float = Field(ge=-1, le=1)


class Comparacion(_Estricto):
    banda: Literal["candidato", "no_concluyente", "sin_coincidencia"]
    score_max: float = Field(ge=-1, le=1)
    candidatos: list[Candidato] = Field(max_length=3)
    version_modelo: str
    version_umbral: str
    version_galeria: str

    @model_validator(mode="after")
    def _coherente(self) -> "Comparacion":
        if (self.banda == "candidato") != bool(self.candidatos):
            raise ValueError("candidatos solo con banda candidato")
        return self


class _Error(_Estricto):
    codigo: Literal[
        "SOLICITUD_INVALIDA", "CAPTURA_DEMASIADO_GRANDE", "CAPTURA_NO_COMPARABLE", "MOTOR_NO_LISTO", "ERROR_INTERNO"
    ]
    mensaje: str
    rechazo: CodigoRechazo | None


class MotorNoDisponible(Exception):
    """Caido, lento, sin galeria (503) o con falla interna (500)."""


class MotorRespuestaInvalida(Exception):
    """El motor respondio algo que no cumple contratos/motor/motor.yaml."""


class CapturaNoValida(Exception):
    """El motor no pudo leer el JPEG (422 SOLICITUD_INVALIDA)."""


class Rechazada(Exception):
    def __init__(self, codigo: str, version_modelo: str | None) -> None:
        super().__init__(codigo)
        self.codigo, self.version_modelo = codigo, version_modelo


def _error_de(respuesta: httpx.Response) -> _Error:
    try:
        return _Error.model_validate_json(respuesta.content)
    except (ValidationError, ValueError) as exc:
        raise MotorRespuestaInvalida(f"error {respuesta.status_code} fuera de contrato") from exc


def _interpretar_error(respuesta: httpx.Response) -> None:
    """Para todo lo que no es 200. Siempre lanza."""
    estado = respuesta.status_code
    if estado in (500, 503):
        error = _error_de(respuesta)
        if (estado, error.codigo) in ((503, "MOTOR_NO_LISTO"), (500, "ERROR_INTERNO")):
            raise MotorNoDisponible(error.codigo)
        raise MotorRespuestaInvalida(f"{estado} {error.codigo}")
    if estado >= 500:
        raise MotorNoDisponible(f"estado {estado}")
    if estado == 422:
        error = _error_de(respuesta)
        if error.codigo == "CAPTURA_NO_COMPARABLE" and error.rechazo:
            raise Rechazada(error.rechazo, None)
        if error.codigo == "SOLICITUD_INVALIDA":
            raise CapturaNoValida()
    raise MotorRespuestaInvalida(f"estado {estado} no previsto")


async def _post(cliente: httpx.AsyncClient, ruta: str, recorte: bytes, id_traza: str) -> httpx.Response:
    config = obtener_config()
    return await cliente.post(
        f"{config.motor_url}{ruta}",
        content=recorte,
        headers={"Content-Type": "image/jpeg", "Accept": "application/json", "X-Id-Traza": id_traza},
    )


async def verificar(recorte: bytes, id_traza: str) -> Comparacion:
    """Calidad y, si pasa, comparacion. Lanza Rechazada, CapturaNoValida, MotorNoDisponible o
    MotorRespuestaInvalida. Una sola llamada a cada operacion, dentro de MOTOR_TIMEOUT_S en total."""
    config = obtener_config()
    try:
        async with asyncio.timeout(config.motor_timeout_s):
            async with httpx.AsyncClient(timeout=config.motor_timeout_s) as cliente:
                r = await _post(cliente, "/calidad", recorte, id_traza)
                if r.status_code != 200:
                    _interpretar_error(r)
                try:
                    calidad = _Calidad.model_validate_json(r.content)
                except (ValidationError, ValueError) as exc:
                    raise MotorRespuestaInvalida("calidad fuera de contrato") from exc
                if not calidad.aceptada:
                    raise Rechazada(calidad.rechazo, calidad.version_modelo)

                r = await _post(cliente, "/comparar", recorte, id_traza)
                if r.status_code != 200:
                    try:
                        _interpretar_error(r)
                    except Rechazada as rechazo:  # 422 CAPTURA_NO_COMPARABLE: no se compara
                        raise Rechazada(rechazo.codigo, calidad.version_modelo) from None
                try:
                    return Comparacion.model_validate_json(r.content)
                except (ValidationError, ValueError) as exc:
                    raise MotorRespuestaInvalida("comparacion fuera de contrato") from exc
    except (TimeoutError, httpx.TimeoutException, httpx.TransportError) as exc:
        log.warning("motor_no_disponible", extra={"tipo": type(exc).__name__})
        raise MotorNoDisponible(type(exc).__name__) from exc
