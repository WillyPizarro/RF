"""Ayudas de HU-05 (CONTRATO-HU-05 v1.2): recortes JPEG sintéticos con la orden para el doble del
motor, y el doble en marcha en la red interna (§3 "Reemplazable").

Los recortes son mosaicos de grises (`services/simuladores/tests/ayudas_jpeg.py`), **no rostros**:
la banda la decide la orden que va en el segmento COM (`motor_doble/motor_doble.py`).
"""

from __future__ import annotations

import importlib.util
import json
import uuid
from pathlib import Path

_AQUI = Path(__file__).resolve().parent
_JPEG = _AQUI.parent.parent / "simuladores" / "tests" / "ayudas_jpeg.py"
_spec = importlib.util.spec_from_file_location("ayudas_jpeg_simuladores", _JPEG)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
jpeg_sintetico = _mod.jpeg_sintetico

DIR_DOBLE = _AQUI / "motor_doble"
PUERTO_MOTOR = 8002  # contratos/motor/motor.yaml, servers
SERVICIO_DOBLE = "motor-doble"
URL_DOBLE = f"http://{SERVICIO_DOBLE}:{PUERTO_MOTOR}"


def nueva_id() -> str:
    return "t-" + uuid.uuid4().hex[:12]


def jpeg_con_orden(semilla: int = 1, ancho: int = 64, alto: int = 64, **orden) -> bytes:
    """Un recorte JPEG con la orden para el doble (`id`, `calidad`, `banda`, `score_max`,
    `candidatos`, `latencia_ms`, `latencia_en`, `falla`, `falla_en`). La orden siempre lleva una
    `id` única, aunque no se pida, para que el JPEG sea único."""
    orden.setdefault("id", nueva_id())
    return jpeg_sintetico(semilla, "doble:" + json.dumps(orden, separators=(",", ":")), ancho, alto)


def jpeg_mayor_que(limite: int, **orden) -> bytes:
    """Un JPEG válido de más de `limite` bytes: crece el mosaico hasta pasarlo."""
    lado = 512
    while True:
        j = jpeg_con_orden(7, lado, lado, **orden)
        if len(j) > limite:
            return j
        lado *= 2


def override_compose(destino: Path) -> Path:
    """Escribe (fuera del repositorio) un compose que agrega el doble a la red interna y apunta
    `MOTOR_URL` de la API a él. Rutas absolutas: no depende de dónde resuelve compose."""
    texto = f"""services:
  {SERVICIO_DOBLE}:
    image: python:3.12.8-slim
    command: ["python", "/doble/motor_doble.py", "--puerto", "{PUERTO_MOTOR}"]
    volumes:
      - type: bind
        source: {DIR_DOBLE.as_posix()}
        target: /doble
        read_only: true
    networks: [interna]
    read_only: true
  api:
    environment:
      MOTOR_URL: {URL_DOBLE}
"""
    destino.write_text(texto, encoding="utf-8")
    return destino
