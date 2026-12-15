"""Prueba de carga chica (ENCARGO-HU-05 M-31 B2). Caja negra por la entrada de la app (proxy NGINX, HTTPS).

Operaciones: POST /v1/auth/login, POST /v1/consultas/placa y POST /v1/consultas/rostro.

SUPUESTOS (PA #4; no hay umbrales aprobados):
  - usuarios concurrentes: rampa de 1 a 10 agentes en unos 5 minutos (+1 cada 30 s), y una meseta corta;
  - p95 objetivo: placa <= 2 s y rostro <= 5 s (el login no tiene objetivo propuesto; se informa igual).

Datos sintéticos solamente: cuentas agente1 y agente2 (sin crear ni cambiar usuarios), placas ZZ y las caras de
preparar_rostros_carga.py (SFHQ de fuera de la galería, verificadas con el motor: nunca un candidato).

Regla 7 (AGENTS.md) bajo carga: cada respuesta se compara con el resultado esperado, medido en calma:
  - una respuesta que no es 200 y trae "resultado" es una VIOLACIÓN;
  - un 200 con un resultado distinto del esperado es una DISCREPANCIA, y si el resultado es negativo
    ("sin_requisitoria", "placa_no_registrada" o "sin_coincidencia") es una VIOLACIÓN;
  - un candidato que aparezca se cuenta y se reporta con su consulta_id; NO se decide por la API: se deja vencer.

Freno (M-31 adenda 3): un 401 o un 423 en cualquier operación, un candidato o una violación de la regla 7 detienen
la corrida sin reintentar (bloqueo de HU-01; un candidato deja revisión y captura). Las discrepancias solo se cuentan.

Opción --tolerar-401-consulta (ENCARGO-API-JAVA adenda M-13; APAGADA por defecto: sin ella, el freno es el de arriba):
  - un 401 en una consulta (placa o rostro) se cuenta con su hora y la carga sigue (salto atrás del reloj de la VM de
    Docker: un token recién emitido puede traer iat > ahora);
  - un 401 o un 423 en el login, y un 423 en cualquier operación, siguen frenando;
  - si los 401 en consultas pasan del 5 % de las consultas respondidas hasta ese momento, frena igual (eso ya no es el
    salto del reloj). Se evalúa con cada 401.
  El resumen trae "consultas_401" (hora, operación, usuario), "n_consultas_401" y "tasa_401_consultas".

Correr (desde la raíz del repositorio, con venv-pruebas):
  locust -f pruebas/carga/locustfile.py --headless --csv <dir fuera del repo>/carga --html <...>/carga.html \
      --rostros <PRUEBAS_ROSTROS_DIR>/carga/rostros --resumen <dir fuera del repo>/resumen.json
  Humo: añadir --humo (2 usuarios, 30 s, sin rampa). Con la API en Java (M-13): añadir --tolerar-401-consulta.
"""
from __future__ import annotations

import csv
import itertools
import json
import random
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import urllib3
from locust import HttpUser, LoadTestShape, between, events, task
from locust.exception import StopUser

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)  # CA propia del proxy local
NEGATIVOS = {"sin_requisitoria", "placa_no_registrada", "sin_coincidencia"}
TIMEOUT_S = 15  # el de la app (ok_http, CONTRATO-HU-05 ROS-08)

_lock = threading.Lock()
_agentes = itertools.cycle(comun.AGENTES)
ESTADO: dict = {
    "inicio_utc": None, "fin_utc": None, "agentes": list(comun.AGENTES),
    "codigos": {}, "violaciones_regla7": [], "discrepancias": [], "candidatos": [],
    "resultados": {}, "logins_fallidos": [], "esperado_placa": {}, "detenida": None,
    "tolerar_401_consulta": False, "consultas_401": [],
}
TOPE_401_CONSULTAS = 0.05  # adenda M-13: más del 5 % de las consultas ya no es el salto del reloj
ROSTROS: list[tuple[str, bytes, str]] = []
ENTORNO: dict = {}


def _detener(motivo: str) -> None:
    with _lock:
        if ESTADO["detenida"] is None:
            ESTADO["detenida"] = motivo
    print(f"DETENIDA: {motivo}")
    ENTORNO["env"].runner.quit()
    raise StopUser()


@events.init_command_line_parser.add_listener
def _args(parser):
    parser.add_argument("--rostros", type=str, default=str(comun.CARPETA_CARGA / "rostros"))
    parser.add_argument("--resumen", type=str, default="")
    parser.add_argument("--humo", action="store_true", default=False)
    parser.add_argument("--rampa-s", type=int, default=300)
    parser.add_argument("--meseta-s", type=int, default=60)
    parser.add_argument("--max-agentes", type=int, default=10)
    parser.add_argument("--tolerar-401-consulta", action="store_true", default=False)


def _anotar(op: str, codigo, cuerpo: dict | None) -> None:
    with _lock:
        ESTADO["codigos"].setdefault(op, {}).setdefault(str(codigo), 0)
        ESTADO["codigos"][op][str(codigo)] += 1
        if cuerpo and "resultado" in cuerpo and codigo == 200:
            ESTADO["resultados"].setdefault(op, {}).setdefault(cuerpo["resultado"], 0)
            ESTADO["resultados"][op][cuerpo["resultado"]] += 1


def _regla7(op: str, clave: str, codigo, cuerpo: dict | None, esperado: str | None) -> None:
    ahora = datetime.now(timezone.utc).isoformat()
    if cuerpo is None or "resultado" not in cuerpo:
        return
    r = cuerpo["resultado"]
    n_v = len(ESTADO["violaciones_regla7"])
    with _lock:
        if codigo != 200:
            ESTADO["violaciones_regla7"].append({"op": op, "dato": clave, "http": codigo, "resultado": r, "en": ahora})
        elif esperado and r != esperado:
            x = {"op": op, "dato": clave, "esperado": esperado, "resultado": r, "en": ahora,
                 "consulta_id": cuerpo.get("consulta_id")}
            (ESTADO["violaciones_regla7"] if r in NEGATIVOS else ESTADO["discrepancias"]).append(x)
        if op == "rostro" and r == "candidato":
            ESTADO["candidatos"].append({"dato": clave, "consulta_id": cuerpo.get("consulta_id"), "en": ahora})
    if len(ESTADO["violaciones_regla7"]) > n_v:
        _detener(f"violación de la regla 7 en {op} {clave}")
    if op == "rostro" and r == "candidato":
        _detener(f"candidato con {clave} (consulta {cuerpo.get('consulta_id')}); no se decide, se deja vencer")


def _n_consultas() -> int:
    return sum(sum(ESTADO["codigos"].get(op, {}).values()) for op in ("placa", "rostro"))


def _freno_consulta(op: str, codigo, usuario: str) -> None:
    """Freno ante un 401 o un 423 en una consulta (después de _anotar)."""
    if codigo == 423:
        _detener(f"423 en una consulta de {usuario}: no se reintenta")
    if codigo != 401:
        return
    if not ESTADO["tolerar_401_consulta"]:
        _detener(f"401 en una consulta de {usuario}: no se reintenta")
    with _lock:
        ESTADO["consultas_401"].append({"op": op, "usuario": usuario,
                                        "en": datetime.now(timezone.utc).isoformat()})
        n401, total = len(ESTADO["consultas_401"]), _n_consultas()
    if n401 > TOPE_401_CONSULTAS * total:
        _detener(f"401 en consultas: {n401} de {total} (> 5 %); ya no es el salto del reloj")


def _json(resp) -> dict | None:
    try:
        d = resp.json()
        return d if isinstance(d, dict) else None
    except Exception:
        return None


@events.test_start.add_listener
def _inicio(environment, **_):
    ENTORNO["env"] = environment
    o = environment.parsed_options
    ESTADO["tolerar_401_consulta"] = bool(o.tolerar_401_consulta)
    carpeta = comun.fuera_del_repo(Path(o.rostros))
    with open(carpeta / "manifiesto.csv", encoding="utf-8") as fh:
        for f in csv.DictReader(fh):
            if f["resultado_esperado"] not in ("no_concluyente", "sin_coincidencia"):
                raise SystemExit(f"{f['archivo']}: sin resultado esperado verificado por el motor (preparar con --motor)")
            ROSTROS.append((f["archivo"], (carpeta / f["archivo"]).read_bytes(), f["resultado_esperado"]))
    if not ROSTROS:
        raise SystemExit("no hay caras preparadas")
    # Resultado esperado de cada placa, en calma, antes de la rampa (1 consulta por placa con agente1).
    import requests
    ESTADO["inicio_utc"] = datetime.now(timezone.utc).isoformat()  # antes del login en calma
    s = requests.Session()
    s.verify = False
    r = s.post(environment.host + comun.LOGIN, json={"usuario": comun.AGENTES[0], "clave": comun.clave()},
               timeout=TIMEOUT_S)
    if r.status_code != 200:
        environment.runner.quit()
        raise SystemExit(f"login inicial {r.status_code}: no se reintenta (HU-01)")
    tok = r.json()["token_acceso"]
    for p in comun.PLACAS:
        r = s.post(environment.host + comun.PLACA, headers={"Authorization": f"Bearer {tok}"},
                   json={"placa": p, "motivo_codigo": comun.MOTIVO_PLACA, "motivo_texto": None}, timeout=TIMEOUT_S)
        d = _json(r)
        if r.status_code != 200 or not d or "resultado" not in d:
            raise SystemExit(f"placa {p} en calma: {r.status_code}; no hay resultado esperado")
        ESTADO["esperado_placa"][p] = d["resultado"]
    print(f"esperado en calma: placas {ESTADO['esperado_placa']}; caras {len(ROSTROS)}")


@events.quitting.add_listener
def _fin(environment, **_):
    ESTADO["fin_utc"] = datetime.now(timezone.utc).isoformat()
    ESTADO["n_violaciones_regla7"] = len(ESTADO["violaciones_regla7"])
    ESTADO["n_discrepancias"] = len(ESTADO["discrepancias"])
    ESTADO["n_candidatos"] = len(ESTADO["candidatos"])
    ESTADO["n_consultas_401"] = len(ESTADO["consultas_401"])
    total = _n_consultas()
    ESTADO["tasa_401_consultas"] = round(ESTADO["n_consultas_401"] / total, 5) if total else None
    txt = json.dumps(ESTADO, ensure_ascii=False, indent=2)
    if environment.parsed_options.resumen:
        dest = comun.fuera_del_repo(Path(environment.parsed_options.resumen))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(txt, encoding="utf-8")
    print(txt)


class Agente(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.client.verify = False
        with _lock:
            self.usuario = next(_agentes)
        self.token = None
        self._login()

    def _login(self):
        with self.client.post(comun.LOGIN, json={"usuario": self.usuario, "clave": comun.clave()},
                              name="login", catch_response=True, timeout=TIMEOUT_S) as r:
            _anotar("login", r.status_code, None)
            if r.status_code == 200:
                self.token = r.json()["token_acceso"]
                r.success()
                return
            r.failure(f"HTTP {r.status_code}")
            if r.status_code in (401, 423):
                with _lock:
                    ESTADO["logins_fallidos"].append({"usuario": self.usuario, "http": r.status_code})
                _detener(f"login {self.usuario} {r.status_code}: no se reintenta (HU-01)")

    def _cab(self):
        return {"Authorization": f"Bearer {self.token}"}

    @task(1)
    def login(self):
        self._login()

    @task(3)
    def placa(self):
        if not self.token:
            return self._login()
        p = random.choice(comun.PLACAS)
        with self.client.post(comun.PLACA, headers=self._cab(), name="consulta placa", catch_response=True,
                              json={"placa": p, "motivo_codigo": comun.MOTIVO_PLACA, "motivo_texto": None},
                              timeout=TIMEOUT_S) as r:
            d = _json(r)
            _anotar("placa", r.status_code, d)
            _regla7("placa", p, r.status_code, d, ESTADO["esperado_placa"].get(p))
            r.success() if r.status_code == 200 else r.failure(f"HTTP {r.status_code}")
            _freno_consulta("placa", r.status_code, self.usuario)

    @task(2)
    def rostro(self):
        if not self.token:
            return self._login()
        nombre, datos, esperado = random.choice(ROSTROS)
        with self.client.post(comun.ROSTRO, headers=self._cab(), name="consulta rostro", catch_response=True,
                              data={"motivo_codigo": comun.MOTIVO_ROSTRO},
                              files={"captura": ("recorte.jpg", datos, "image/jpeg")}, timeout=TIMEOUT_S) as r:
            d = _json(r)
            _anotar("rostro", r.status_code, d)
            _regla7("rostro", nombre, r.status_code, d, esperado)
            r.success() if r.status_code == 200 else r.failure(f"HTTP {r.status_code}")
            _freno_consulta("rostro", r.status_code, self.usuario)
            if d and d.get("resultado") == "candidato":
                with _lock:  # una cara que dio candidato sale del juego (no debería pasar)
                    ROSTROS[:] = [x for x in ROSTROS if x[0] != nombre] or ROSTROS


class Rampa(LoadTestShape):
    """SUPUESTO PA #4: de 1 a --max-agentes en --rampa-s (escalones iguales), luego --meseta-s, y fin."""

    def tick(self):
        o = self.runner.environment.parsed_options
        t = self.get_run_time()
        if o.humo:
            return (2, 2) if t < 30 else None
        n = o.max_agentes
        if t < o.rampa_s:
            return (1 + int(t / (o.rampa_s / n)), 1)
        if t < o.rampa_s + o.meseta_s:
            return (n, 1)
        return None
