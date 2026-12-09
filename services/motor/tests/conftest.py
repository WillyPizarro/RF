"""Arnés de caja negra del servicio `motor` (CONTRATO-HU-05 v1.3 §3; `contratos/motor/motor.yaml`).

El motor no tiene puerto público (ADR-0019 §2): los pedidos salen desde la red `interna`, el único
camino que el contrato permite, hacia `http://motor:8002`. Desde CONTRATO-API-JAVA v1.9 §4.2 salen
del contenedor de pruebas del arnés (`services/api/tests/arnes_api.py`, `compose.pruebas.yml`) y
no de dentro de `api` (`exec -T api python`): la API en Java no tiene `python`. Solo anfitrión,
con el sistema arrancado **desde este worktree**:
    pytest services/motor/tests --integracion              # contra la API en Python
    pytest services/motor/tests --integracion --api-java   # con el override de la API en Java
(Aparte de services/api/tests y services/simuladores/tests: cada carpeta declara --integracion.)

Solo biblioteca estándar más pytest (y pyyaml/jsonschema para validar contra el yaml).
"""

from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

import pytest


def _raiz() -> Path | None:
    for carpeta in Path(__file__).resolve().parents:
        if (carpeta / "infra" / "docker-compose.yml").is_file():
            return carpeta
    return None


RAIZ_REPO = _raiz()
URL_MOTOR = "http://motor:8002"  # contratos/motor/motor.yaml, servers
SERVICIO = "motor"
PUERTO = 8002

# Para generar los JPEG se reusa el ayudante de los simuladores (mosaico de grises, no un rostro).
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "simuladores" / "tests"))


def pytest_addoption(parser: pytest.Parser) -> None:
    try:  # si se corre junto con services/api/tests, la opción ya existe
        parser.getgroup("motor").addoption(
            "--integracion", action="store_true", default=False,
            help="Corre contra el sistema arrancado (docker compose, con el motor).")
    except ValueError:
        pass
    _arnes().agregar_opcion_api_java(parser, "motor")


def _arnes():
    """`services/api/tests/arnes_api.py`, cargado por ruta (sin tocar sys.path: hay otro
    conftest en esa carpeta)."""
    import importlib.util  # noqa: PLC0415

    if "arnes_api" not in sys.modules:
        ruta = Path(__file__).resolve().parents[2] / "api" / "tests" / "arnes_api.py"
        spec = importlib.util.spec_from_file_location("arnes_api", ruta)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["arnes_api"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["arnes_api"]


_API_JAVA = False
_PRUEBAS = None


def pytest_sessionfinish(session, exitstatus) -> None:
    """Baja el contenedor de pruebas del arnés si esta sesión lo levantó."""
    _arnes().bajar_contenedores_pruebas()


def pytest_collection_modifyitems(config, items) -> None:
    if config.getoption("--integracion"):
        return
    omitir = pytest.mark.skip(reason="Necesita el sistema arrancado: correr con --integracion")
    for item in items:
        if "sin_sistema" not in item.keywords:
            item.add_marker(omitir)


def pytest_configure(config) -> None:
    global _API_JAVA
    config.addinivalue_line("markers", "sin_sistema: no necesita docker")
    _API_JAVA = bool(config.getoption("--api-java", default=False))


def leer_env(ruta: Path) -> dict[str, str]:
    valores: dict[str, str] = {}
    if ruta.is_file():
        for ln in ruta.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    return valores


def compose(*args: str, entrada: str | None = None, timeout: float = 300,
            env: Path | None = None) -> subprocess.CompletedProcess:
    assert RAIZ_REPO is not None
    # Con --api-java, además el override de CONTRATO-API-JAVA §5.
    cmd = ["docker", "compose"] + _arnes().archivos_compose(RAIZ_REPO, _API_JAVA)
    env = env or RAIZ_REPO / "infra" / ".env"
    if env.is_file():
        cmd += ["--env-file", str(env)]
    return subprocess.run(cmd + list(args), cwd=RAIZ_REPO, input=entrada, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)


_TRABAJADOR = r'''
import base64, json, sys, urllib.request, urllib.error
def una(p):
    datos = base64.b64decode(p["crudo"]) if p.get("crudo") is not None else None
    req = urllib.request.Request(p["url"], data=datos, method=p.get("metodo", "GET"),
                                 headers=p.get("cabeceras") or {})
    try:
        r = urllib.request.urlopen(req, timeout=p.get("timeout", 30))
        s, h, b = r.status, dict(r.headers.items()), r.read()
    except urllib.error.HTTPError as e:
        s, h, b = e.code, dict(e.headers.items()), e.read()
    except Exception as e:
        return {"s": None, "h": {}, "b": "", "error": repr(e)}
    return {"s": s, "h": h, "b": base64.b64encode(b).decode("ascii")}
sys.stdout.write(json.dumps([una(p) for p in json.loads(sys.stdin.read())]))
'''


class Resp:
    def __init__(self, d: dict) -> None:
        self.estado = d["s"]
        self.cabeceras = d["h"]
        self.cuerpo = base64.b64decode(d["b"]) if d["b"] else b""
        self.error = d.get("error")

    def json(self):
        return json.loads(self.cuerpo.decode("utf-8"))

    def __repr__(self) -> str:
        return f"<{self.estado} {self.cuerpo[:300]!r} {self.error or ''}>"


def desde_api(peticiones: list[dict]) -> list[Resp]:
    """Cada petición: {metodo, url | ruta (del motor), crudo(bytes)?, cabeceras?}. Sale del
    contenedor de pruebas de la red interna (el nombre se conserva por las pruebas que lo
    importan; CONTRATO-API-JAVA v1.9 §4.2)."""
    global _PRUEBAS
    ps = []
    for p in peticiones:
        q = dict(p)
        if "url" not in q:
            q["url"] = URL_MOTOR + q.pop("ruta")
        if isinstance(q.get("crudo"), (bytes, bytearray)):
            q["crudo"] = base64.b64encode(q["crudo"]).decode("ascii")
        ps.append(q)
    if _PRUEBAS is None:
        base = ["docker", "compose"] + _arnes().archivos_compose(RAIZ_REPO, _API_JAVA)
        env = RAIZ_REPO / "infra" / ".env"
        if env.is_file():
            base += ["--env-file", str(env)]
        _PRUEBAS = _arnes().ContenedorPruebas(base, RAIZ_REPO)
    r = _PRUEBAS.python(_TRABAJADOR, entrada=json.dumps(ps), timeout=900)
    assert r.returncode == 0, f"no se pudo pedir desde la red interna:\n{r.stderr[-2000:]}"
    return [Resp(d) for d in json.loads(r.stdout)]


def al_motor(metodo: str, ruta: str, crudo: bytes | None = None, **kw) -> Resp:
    cab = {"Content-Type": "image/jpeg"} if crudo is not None else {}
    return desde_api([{"metodo": metodo, "ruta": ruta, "crudo": crudo, "cabeceras": cab, **kw}])[0]


@pytest.fixture(scope="session")
def sistema(pytestconfig) -> Path:
    if RAIZ_REPO is None:
        pytest.skip("correr desde el anfitrión")
    r = compose("ps", "--status", "running", "--services")
    assert r.returncode == 0, r.stderr[-1000:]
    servicios = set(r.stdout.split())
    assert {"api", SERVICIO} <= servicios, f"faltan servicios en marcha: {servicios}"
    return RAIZ_REPO
