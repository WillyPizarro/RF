"""Captura de un candidato: cifrado y vencimiento a las 24 h (ADR-0008, CONTRATO-HU-05 v1.2 §4).

- Se guarda solo si el resultado es `candidato`, cifrada con AES-GCM (llave CAPTURA_LLAVE, 32
  bytes en base64, que nunca se versiona). El `consulta_id` va como dato asociado: una captura no
  se puede descifrar como si fuera de otra consulta.
- Un proceso periodico (cada CAPTURA_PURGA_CADA_S) borra fisicamente las capturas vencidas, pasa la
  revision y la consulta a `vencida` y registra CAPTURA_ELIMINADA y REVISION_VENCIDA.
- Nada de la imagen llega a los logs ni a la bitacora.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import logging
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import text

from app.bd import obtener_motor
from app.bitacora import registrar
from app.config import obtener_config

log = logging.getLogger("api.captura")


class LlaveNoDisponible(Exception):
    """CAPTURA_LLAVE falta o no es una llave AES de 32 bytes en base64."""


def _llave() -> bytes:
    try:
        llave = base64.b64decode(obtener_config().captura_llave, validate=True)
    except (binascii.Error, ValueError):
        raise LlaveNoDisponible from None
    if len(llave) != 32:
        raise LlaveNoDisponible
    return llave


def cifrar(recorte: bytes, consulta_id: str) -> tuple[bytes, bytes]:
    """Devuelve (imagen_cifrada, nonce). Lanza LlaveNoDisponible."""
    nonce = os.urandom(12)
    return AESGCM(_llave()).encrypt(nonce, recorte, consulta_id.encode()), nonce


def descifrar(imagen_cifrada: bytes, nonce: bytes, consulta_id: str) -> bytes:
    """Para HU-06 (vista del revisor)."""
    return AESGCM(_llave()).decrypt(nonce, imagen_cifrada, consulta_id.encode())


_VENCIDAS = text(
    """
    SELECT id, consulta_id FROM revision
    WHERE estado = 'pendiente' AND vence_en <= now()
    ORDER BY vence_en
    LIMIT 100
    FOR UPDATE SKIP LOCKED
    """
)
_BORRAR_CAPTURA = text("DELETE FROM captura_pendiente WHERE consulta_id = :consulta_id RETURNING id")
_REVISION_VENCIDA = text("UPDATE revision SET estado = 'vencida' WHERE id = :id")
_CONSULTA_VENCIDA = text("UPDATE consulta SET estado = 'vencida' WHERE id = :consulta_id")
# Capturas vencidas que ya no tienen una revision pendiente (por ejemplo, decidida sin borrar).
_HUERFANAS = text(
    """
    DELETE FROM captura_pendiente c
    WHERE c.expira_en <= now()
      AND NOT EXISTS (SELECT 1 FROM revision r WHERE r.consulta_id = c.consulta_id AND r.estado = 'pendiente')
    RETURNING c.id, c.consulta_id
    """
)


async def purgar_vencidas() -> int:
    """Una pasada del proceso periodico. Devuelve cuantas revisiones vencio."""
    vencidas = 0
    async with obtener_motor().begin() as cx:
        for fila in (await cx.execute(_VENCIDAS)).mappings().all():
            borrada = (await cx.execute(_BORRAR_CAPTURA, {"consulta_id": fila["consulta_id"]})).scalar_one_or_none()
            await cx.execute(_REVISION_VENCIDA, {"id": fila["id"]})
            await cx.execute(_CONSULTA_VENCIDA, {"consulta_id": fila["consulta_id"]})
            if borrada:
                await registrar(
                    cx, None, "CAPTURA_ELIMINADA", parametros={"causa": "vencimiento"},
                    captura_id=borrada, consulta_id=fila["consulta_id"],
                )
            await registrar(cx, None, "REVISION_VENCIDA", consulta_id=fila["consulta_id"])
            vencidas += 1
        for fila in (await cx.execute(_HUERFANAS)).mappings().all():
            await registrar(
                cx, None, "CAPTURA_ELIMINADA", parametros={"causa": "vencimiento"},
                captura_id=fila["id"], consulta_id=fila["consulta_id"],
            )
    return vencidas


async def bucle_de_purga() -> None:
    cada = max(1, obtener_config().captura_purga_cada_s)
    while True:
        try:
            n = await purgar_vencidas()
            if n:
                log.info("capturas_vencidas", extra={"revisiones": n})
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - se reintenta en la pasada siguiente
            log.warning("purga_fallida", extra={"tipo": type(exc).__name__})
        await asyncio.sleep(cada)
