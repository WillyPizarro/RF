"""Configuracion del motor por variables de entorno (CONTRATO-HU-05 v1.2, "Nombres que no se negocian").

Umbrales PROVISIONALES, sin calibrar (ADR-0004 §4, P1): los calibran el TESTER y el ARCH antes de
la sesion del bloque HU-05 + HU-06. Cambiarlos no requiere tocar codigo.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _txt(nombre: str, por_defecto: str) -> str:
    return os.environ.get(nombre, "").strip() or por_defecto


def _num(nombre: str, por_defecto: float) -> float:
    return float(_txt(nombre, str(por_defecto)))


@dataclass(frozen=True)
class Config:
    galeria_url: str
    requisitorias_url: str
    fuente_timeout_s: float
    umbral_alto: float
    umbral_bajo: float
    umbral_version: str
    captura_max_bytes: int
    nitidez_min: float
    brillo_min: float
    brillo_max: float
    deteccion_score_min: float
    galeria_reintento_s: float


def cargar() -> Config:
    simuladores = _txt("SIMULADORES_URL", "http://simuladores:8001")
    cfg = Config(
        galeria_url=_txt("FUENTE_GALERIA_URL", simuladores).rstrip("/"),
        requisitorias_url=_txt("FUENTE_REQUISITORIAS_URL", simuladores).rstrip("/"),
        fuente_timeout_s=_num("FUENTE_TIMEOUT_S", 3),
        # SFace, coseno: 0.363 es el umbral de referencia de opencv_zoo. PROVISIONAL.
        umbral_alto=_num("MOTOR_UMBRAL_ALTO", 0.363),
        # Bajo 0.28 (arbitrario) y version de demo por defecto: ENCARGO-HU-05 M-34 p.3, aprobado 2-dic.
        # Si cambia un umbral, cambia tambien la version (ADR-0019 p.5). NO CALIBRADOS.
        umbral_bajo=_num("MOTOR_UMBRAL_BAJO", 0.28),
        umbral_version=_txt("MOTOR_UMBRAL_VERSION", "demo-nocal-2026-11-26"),
        captura_max_bytes=int(_num("CAPTURA_MAX_BYTES", 1_048_576)),
        # Calidad del servidor (ADR-0004 §3; "Fuera del contrato": valores del DEV). PROVISIONALES.
        nitidez_min=_num("MOTOR_NITIDEZ_MIN", 40.0),
        brillo_min=_num("MOTOR_BRILLO_MIN", 50.0),
        brillo_max=_num("MOTOR_BRILLO_MAX", 210.0),
        deteccion_score_min=_num("MOTOR_DETECCION_SCORE_MIN", 0.8),
        galeria_reintento_s=_num("MOTOR_GALERIA_REINTENTO_S", 15),
    )
    if not cfg.umbral_bajo <= cfg.umbral_alto:
        raise SystemExit("MOTOR_UMBRAL_BAJO debe ser <= MOTOR_UMBRAL_ALTO")
    return cfg
