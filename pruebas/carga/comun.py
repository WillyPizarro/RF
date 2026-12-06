"""Configuración compartida de la prueba de carga (ENCARGO-HU-05 M-31 B2).

Lee de infra/.env SOLO el puerto del proxy y la clave de las cuentas sintéticas (nunca la imprime). No cambia nada
del compose. Todas las imágenes viven fuera del repositorio.
"""
from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ENV = REPO / "infra" / ".env"

# Datos sintéticos (M-31 B2.2)
AGENTES = ("agente1", "agente2")            # cuentas sintéticas existentes; no se crean ni se cambian
REVISOR = "revisor1"                        # solo para contar la cola (GET /v1/revisiones), nunca decide
# Contrato de la fuente (contratos/fuentes/placas.yaml): ZZA-101 con requisitoria, ZZB-201 sin requisitoria.
# ZZZ-999: placa sintética de la que el contrato no dice nada; su resultado esperado se toma en calma al empezar.
PLACAS = ("ZZA-101", "ZZB-201", "ZZZ-999")
MOTIVO_PLACA = "control_vehicular"
MOTIVO_ROSTRO = "operativo"

# Rutas observables (contratos/api/openapi.json)
LOGIN, PLACA, ROSTRO, COLA, SALUD = ("/v1/auth/login", "/v1/consultas/placa", "/v1/consultas/rostro",
                                     "/v1/revisiones", "/v1/salud")

# Línea base que la carga no puede mover (M-31 B2.4 y B2.6)
LINEA_BASE_MOTOR = {"personas": 20, "version_galeria": "g-99503df178596f0b",
                    "version_modelo": "opencv-5.1.0.95+yunet-2026may+sface-2021dec",
                    "version_umbral": "demo-nocal-2026-11-26"}

PRUEBAS_ROSTROS = Path(os.environ.get("PRUEBAS_ROSTROS_DIR", "C:/Willy/Trabajo/MININTER/pruebas-rostros"))
CARPETA_CARGA = PRUEBAS_ROSTROS / "carga"


def env() -> dict[str, str]:
    v: dict[str, str] = {}
    for ln in ENV.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#") and "=" in ln:
            k, x = ln.split("=", 1)
            v[k.strip()] = x.strip().strip('"').strip("'")
    return v


def url_base() -> str:
    p = env().get("PROXY_PUERTO_HTTPS", "")
    return f"https://localhost:{p}" if p and p != "443" else "https://localhost"


def clave() -> str:
    c = os.environ.get("CLAVE_USUARIOS_PRUEBA") or env().get("CLAVE_USUARIOS_PRUEBA")
    if not c:
        raise SystemExit("CLAVE_USUARIOS_PRUEBA no está en infra/.env ni en el entorno")
    return c


def fuera_del_repo(p: Path) -> Path:
    p = p.resolve()
    if p == REPO or REPO in p.parents:
        raise SystemExit(f"ERROR: {p} está dentro del repositorio")
    if "consentidas" in [x.lower() for x in p.parts]:
        raise SystemExit(f"ERROR: {p} está en consentidas: nunca fotos de P1 o P2 en la carga")
    return p
