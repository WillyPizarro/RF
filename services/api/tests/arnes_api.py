"""Arnés común para correr las suites contra la API en Python o en Java (CONTRATO-API-JAVA v1.9
§4.2, §5 y §3.6; ENCARGO-API-JAVA M-6 y M-7). Lo usan `services/api/tests`,
`services/motor/tests` y `services/simuladores/tests`.

Solo mecanismo; no cambia nada de lo que comparan las pruebas:

- `archivos_compose`: `-f` del compose del proyecto. Con `--api-java` agrega el *override*
  `services/api-java/docker-compose.java.yml` (de DEV-B: aquí solo se usa su ruta). Sin la
  opción, todo corre contra Python como antes.
- `comando_api`: los comandos de la imagen de `api` según la API (§3.6): contra Python los de
  siempre, contra Java `migrar` y `cargar-usuarios`.
- `ContenedorPruebas`: el contenedor de pruebas propio en la red `interna`
  (`compose.pruebas.yml`). Los pedidos desde la red interna salen de él: nada del arnés corre
  `python` dentro de `api`.
- `entorno_contenedor`: el entorno de un contenedor con `docker inspect`.
- `buscar_marcas`: busca marcas en todo lo que ve un proceso del contenedor, incluidos los
  `tmpfs` y los volúmenes, desde un contenedor auxiliar que comparte su espacio de procesos
  (`--pid=container:<id>`, con `CAP_SYS_PTRACE` solo en el auxiliar) y recorre
  `/proc/1/root` (v1.9; `docker export` y `docker cp` no ven los `tmpfs`).

Solo biblioteca estándar más pytest.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
COMPOSE_PRUEBAS = AQUI / "compose.pruebas.yml"
SERVICIO_PRUEBAS = "pruebas"
IMAGEN_PRUEBAS = "python:3.12.8-slim"  # la misma de compose.pruebas.yml y de motor-doble
RUTA_OVERRIDE_JAVA = Path("services") / "api-java" / "docker-compose.java.yml"  # §5

# §3.6: (Python, Java). Contra Python, exactamente los comandos de antes de la M-6.
COMANDOS_API = {
    "cargar_usuarios": (["python", "-m", "app.cargar_usuarios"], ["cargar-usuarios"]),
    "migrar_esquema": (["alembic", "upgrade", "head"], ["migrar"]),
}


def _correr(cmd: list[str], *, cwd: Path | None = None, entrada: str | None = None,
            timeout: float = 300, env: dict[str, str] | None = None
            ) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, input=entrada, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=env)


# --------------------------------------------------------------------------- compose

def override_java(raiz: Path) -> Path:
    return raiz / RUTA_OVERRIDE_JAVA


def archivos_compose(raiz: Path, api_java: bool, con_fotos: bool = True) -> list[str]:
    """Los `-f` del proyecto: base, fotos (si existe y `con_fotos`) y, con `--api-java`, el
    override de §5. `con_fotos=False` conserva el comando de las suites que hoy no lo usan
    (simuladores). Si se pidió Java y el override no existe, falla: nunca corre contra Python
    sin decirlo."""
    args = ["-f", str(raiz / "infra" / "docker-compose.yml")]
    fotos = raiz / "infra" / "docker-compose.fotos.yml"
    if con_fotos and fotos.is_file():
        args += ["-f", str(fotos)]
    if api_java:
        ov = override_java(raiz)
        if not ov.is_file():
            pytest.fail(f"--api-java: no existe {RUTA_OVERRIDE_JAVA.as_posix()} "
                        "(CONTRATO-API-JAVA §5)")
        args += ["-f", str(ov)]
    return args


def agregar_opcion_api_java(parser: pytest.Parser, grupo: str) -> None:
    """`--api-java` en el conftest de cada suite (si ya existe, por correr suites juntas, no
    se agrega de nuevo)."""
    try:
        parser.getgroup(grupo).addoption(
            "--api-java", action="store_true", default=False,
            help="Corre contra la API en Java: agrega -f services/api-java/docker-compose.java.yml "
                 "(CONTRATO-API-JAVA §5). Sin la opción, contra la API en Python.")
    except ValueError:
        pass


def comando_api(nombre: str, api_java: bool) -> list[str]:
    """Comando de la imagen de `api` (§3.6) para `run --rm api <comando>`."""
    python, java = COMANDOS_API[nombre]
    return list(java if api_java else python)


# ------------------------------------------------------------------- docker inspect

def id_contenedor(base: list[str], servicio: str, cwd: Path) -> str | None:
    """Id del contenedor EN MARCHA del servicio (`compose ps -q`), o None."""
    r = _correr(base + ["ps", "-q", servicio], cwd=cwd, timeout=60)
    assert r.returncode == 0, f"docker compose ps {servicio} falló:\n{r.stderr[-1500:]}"
    ids = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    return ids[0] if ids else None


def entorno_contenedor(id_: str) -> dict[str, str]:
    """Variables de entorno del contenedor (imagen + compose), con `docker inspect`."""
    r = _correr(["docker", "inspect", "--format", "{{json .Config.Env}}", id_], timeout=60)
    assert r.returncode == 0, f"docker inspect falló:\n{r.stderr[-1500:]}"
    entorno: dict[str, str] = {}
    for par in json.loads(r.stdout) or []:
        k, _, v = par.partition("=")
        entorno[k] = v
    return entorno


# ------------------------------------------------------- búsqueda en el sistema de archivos

# Corre en el auxiliar. argv: raíz a recorrer, exclusiones (JSON), tope en bytes, marcas…
# Mismo recorrido que la búsqueda de antes dentro de `api` (os.walk sin seguir enlaces; se
# saltan las carpetas cuya ruta empieza con una exclusión, los enlaces, lo que no es archivo
# regular y lo que pasa del tope), con las rutas relativas a la raíz del contenedor.
BUSCAR_MARCAS = r'''
import json, os, sys
raiz = sys.argv[1].rstrip("/")
fuera = tuple(json.loads(sys.argv[2]))
tope = int(sys.argv[3])
marcas = sys.argv[4:]
bm = {m: m.encode("ascii") for m in marcas}
hallados = {m: [] for m in marcas}
for actual, dirs, archivos in os.walk(raiz + "/", followlinks=False):
    rel = actual[len(raiz):].replace(os.sep, "/").rstrip("/") or "/"
    if rel.startswith(fuera):
        dirs[:] = []
        continue
    for a in archivos:
        p = os.path.join(actual, a)
        try:
            if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) > tope:
                continue
            with open(p, "rb") as f:
                datos = f.read()
        except OSError:
            continue
        for m, b in bm.items():
            if b in datos:
                hallados[m].append(rel.rstrip("/") + "/" + a)
sys.stdout.write(json.dumps(hallados))
'''


def comando_auxiliar(id_: str, marcas: list[str], fuera: tuple[str, ...], tope_bytes: int
                     ) -> list[str]:
    """`docker run` del auxiliar: comparte el espacio de procesos del contenedor `id_` (su PID 1
    es el proceso principal del contenedor) y recorre `/proc/1/root`, que es el sistema de
    archivos tal como lo ve ese proceso, con sus `tmpfs` y volúmenes. Sin red, solo lectura."""
    return ["docker", "run", "--rm", "--pid", f"container:{id_}", "--cap-add", "SYS_PTRACE",
            "--network", "none", "--read-only", "--user", "0", IMAGEN_PRUEBAS,
            "python", "-c", BUSCAR_MARCAS, "/proc/1/root", json.dumps(list(fuera)),
            str(tope_bytes), *marcas]


def buscar_marcas(id_: str, marcas: list[str], fuera: tuple[str, ...],
                  tope_bytes: int = 50_000_000, timeout: float = 600) -> dict[str, list[str]]:
    """Archivos del contenedor `id_` que contienen cada marca (ruta dentro del contenedor)."""
    r = _correr(comando_auxiliar(id_, marcas, fuera, tope_bytes), timeout=timeout)
    assert r.returncode == 0, f"la búsqueda con el auxiliar falló:\n{r.stderr[-2000:]}"
    hallados = json.loads(r.stdout)
    assert set(hallados) == set(marcas), hallados
    return hallados


# ------------------------------------------------------------- contenedor de pruebas

_INICIADOS: dict[str, "ContenedorPruebas"] = {}


class ContenedorPruebas:
    """El contenedor de pruebas en la red `interna` del proyecto (`compose.pruebas.yml`).

    `base` es el prefijo `docker compose -f … --env-file …` del proyecto: de su
    `docker compose config` sale el nombre real de la red `interna`."""

    def __init__(self, base: list[str], raiz: Path) -> None:
        self.base = base
        self.raiz = raiz
        self._red: str | None = None

    def red_interna(self) -> str:
        if self._red is None:
            r = _correr(self.base + ["config", "--format", "json"], cwd=self.raiz, timeout=120)
            assert r.returncode == 0, f"docker compose config falló:\n{r.stderr[-1500:]}"
            redes = json.loads(r.stdout).get("networks") or {}
            nombre = (redes.get("interna") or {}).get("name")
            assert nombre, f"el compose del proyecto no tiene la red interna: {sorted(redes)}"
            self._red = nombre
        return self._red

    def _compose(self, *args: str, entrada: str | None = None, timeout: float = 300
                 ) -> subprocess.CompletedProcess:
        env = dict(os.environ, RED_INTERNA=self.red_interna())
        return _correr(["docker", "compose", "-f", str(COMPOSE_PRUEBAS)] + list(args),
                       cwd=self.raiz, entrada=entrada, timeout=timeout, env=env)

    def asegurar(self) -> None:
        """Lo levanta si no está en marcha (idempotente)."""
        r = self._compose("ps", "-q", SERVICIO_PRUEBAS, timeout=60)
        if r.returncode == 0 and r.stdout.strip():
            return
        r = self._compose("up", "-d", "--wait", SERVICIO_PRUEBAS, timeout=600)
        assert r.returncode == 0, f"no se pudo levantar el contenedor de pruebas:\n{r.stderr[-2000:]}"
        _INICIADOS[self.red_interna()] = self

    def python(self, script: str, *args: str, entrada: str | None = None,
               timeout: float = 300) -> subprocess.CompletedProcess:
        """`python -c script args…` dentro del contenedor de pruebas."""
        self.asegurar()
        return self._compose("exec", "-T", SERVICIO_PRUEBAS, "python", "-c", script, *args,
                             entrada=entrada, timeout=timeout)

    def bajar(self) -> None:
        self._compose("down", "--timeout", "5", timeout=300)


def bajar_contenedores_pruebas() -> None:
    """Al terminar la sesión de pytest: baja los contenedores de pruebas que levantó."""
    while _INICIADOS:
        _, c = _INICIADOS.popitem()
        try:
            c.bajar()
        except Exception as e:  # noqa: BLE001  el cierre no cambia el resultado de las pruebas
            print(f"\n[arnes] no se pudo bajar el contenedor de pruebas: {e!r}")
