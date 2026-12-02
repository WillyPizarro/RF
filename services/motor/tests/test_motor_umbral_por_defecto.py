"""ENCARGO-HU-05 M-34 punto 3 (aprobado por el humano el 2-dic): sin MOTOR_UMBRAL_ALTO,
MOTOR_UMBRAL_BAJO ni MOTOR_UMBRAL_VERSION, el motor arranca con 0.363, 0.28 y
`demo-nocal-2026-11-26`.

Caja negra: se recrea solo el motor con un env sin las tres variables (el compose pasa entonces
un valor vacío, que es el caso real cuando faltan en el `.env`) y se mira lo observable:
- `GET /salud`: `version_umbral` = `demo-nocal-2026-11-26`; galería sin cambios.
- `POST /comparar` con las 70 SFHQ de fuera de la galería (PRUEBAS_ROSTROS_DIR/sanidad/sfhq):
  cada `banda` sale de `score_max` con alto 0.363 y bajo 0.28 (motor.yaml: `score_max ≥ alto` →
  candidato; `bajo ≤ score_max < alto` → no_concluyente; `score_max < bajo` → sin_coincidencia).
  Para que el bajo quede demostrado (y no el 0,25 de antes) hace falta al menos un score en
  [0.25, 0.28) que salga `sin_coincidencia`; si no aparece ninguno, esa parte queda NO VERIFICADA.
Al final el motor se recrea con `infra/.env`, siempre.

Corre con el sistema arrancado desde este worktree:
    pytest services/motor/tests/test_motor_umbral_por_defecto.py --integracion
No imprime imágenes ni rutas de fotos: solo nombres de archivo SFHQ (CC0) y scores.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from conftest import SERVICIO, compose, desde_api, leer_env
from test_motor import salud_estable

ALTO = 0.363
BAJO = 0.28
BAJO_ANTERIOR = 0.25
VERSION = "demo-nocal-2026-11-26"
VARIABLES = ("MOTOR_UMBRAL_ALTO", "MOTOR_UMBRAL_BAJO", "MOTOR_UMBRAL_VERSION")
ROSTROS = Path(os.environ.get("PRUEBAS_ROSTROS_DIR",
                              "C:/Willy/Trabajo/MININTER/pruebas-rostros")) / "sanidad" / "sfhq"


def banda_esperada(score: float) -> str:
    if score >= ALTO:
        return "candidato"
    if score >= BAJO:
        return "no_concluyente"
    return "sin_coincidencia"


def _recrear(env: Path) -> None:
    r = compose("up", "-d", "--no-deps", "--force-recreate", SERVICIO, env=env, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]


def test_sin_variables_arranca_con_0363_028_y_demo_nocal(sistema):
    fotos = sorted(ROSTROS.glob("*.jpg"))
    if len(fotos) < 30:
        pytest.skip(f"NO VERIFICADO: faltan las SFHQ de sanidad en PRUEBAS_ROSTROS_DIR ({len(fotos)})")

    base = sistema / "infra" / ".env"
    antes = salud_estable()
    valores = {k: v for k, v in leer_env(base).items() if k not in VARIABLES}
    env = Path(tempfile.mkdtemp(prefix="tester-motor-defecto-")) / "env"
    env.write_text("".join(f"{k}={v}\n" for k, v in valores.items()), encoding="utf-8")
    try:
        _recrear(env)
        # las tres variables llegan vacías al contenedor (no con otro valor)
        r = compose("exec", "-T", SERVICIO, "printenv", *VARIABLES)
        assert all(ln.strip() == "" for ln in r.stdout.splitlines()), \
            "el motor recibió valores de umbral aunque el env no los trae"

        salud = salud_estable()
        assert salud["estado"] != "cargando", salud
        assert salud["version_umbral"] == VERSION, salud["version_umbral"]
        assert salud["personas"] == antes["personas"]
        assert salud["version_galeria"] == antes["version_galeria"]

        resps = desde_api([{"metodo": "POST", "ruta": "/comparar", "crudo": f.read_bytes(),
                            "cabeceras": {"Content-Type": "image/jpeg"}} for f in fotos])
        medidas = []
        for f, r in zip(fotos, resps):
            if r.estado != 200:
                continue  # rechazo de calidad: no aporta a las bandas
            d = r.json()
            assert d["version_umbral"] == VERSION, (f.name, d["version_umbral"])
            assert d["banda"] == banda_esperada(d["score_max"]), (f.name, d["score_max"], d["banda"])
            medidas.append(d["score_max"])
        assert len(medidas) >= 30, f"solo {len(medidas)} de {len(fotos)} comparadas"
        assert any(BAJO <= s < ALTO for s in medidas), "ningún no_concluyente: el bajo no se ve"
        assert any(s >= ALTO for s in medidas), "ningún candidato: el alto no se ve"
        if not any(BAJO_ANTERIOR <= s < BAJO for s in medidas):
            pytest.skip("NO VERIFICADO (bajo): ningún score en [0.25, 0.28); "
                        "la versión y el alto sí se verificaron")
    finally:
        r = compose("up", "-d", "--no-deps", "--force-recreate", SERVICIO, env=base, timeout=600)
        assert r.returncode == 0, f"NO SE PUDO RESTAURAR el motor:\n{r.stderr[-2000:]}"
        despues = salud_estable()
        assert despues["version_umbral"] == antes["version_umbral"], despues
        assert despues["version_galeria"] == antes["version_galeria"], despues
