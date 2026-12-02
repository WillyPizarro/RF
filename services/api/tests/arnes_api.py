"""Arnés común para correr la suite contra la API en Python o en Java (CONTRATO-API-JAVA v1.8
§4.2, §5 y §3.6; ENCARGO-API-JAVA M-6).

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
- `buscar_marcas`: busca marcas en una copia del sistema de archivos de un contenedor
  (`docker export`), en el anfitrión.

Solo biblioteca estándar más pytest.
"""

from __future__ import annotations

import json
import os
import posixpath
import subprocess
import tarfile
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
COMPOSE_PRUEBAS = AQUI / "compose.pruebas.yml"
SERVICIO_PRUEBAS = "pruebas"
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


def archivos_compose(raiz: Path, api_java: bool) -> list[str]:
    """Los `-f` del proyecto: base, fotos (si existe) y, con `--api-java`, el override de §5.
    Si se pidió Java y el override no existe, falla: nunca corre contra Python sin decirlo."""
    args = ["-f", str(raiz / "infra" / "docker-compose.yml")]
    fotos = raiz / "infra" / "docker-compose.fotos.yml"
    if fotos.is_file():
        args += ["-f", str(fotos)]
    if api_java:
        ov = override_java(raiz)
        if not ov.is_file():
            pytest.fail(f"--api-java: no existe {RUTA_OVERRIDE_JAVA.as_posix()} "
                        "(CONTRATO-API-JAVA §5)")
        args += ["-f", str(ov)]
    return args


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

def buscar_marcas(id_: str, marcas: list[str], fuera: tuple[str, ...],
                  tope_bytes: int = 50_000_000, timeout: float = 600) -> dict[str, list[str]]:
    """Archivos del contenedor que contienen cada marca, sobre una copia de su sistema de archivos
    (`docker export`, leída en el anfitrión). Mismo recorrido que la búsqueda de antes dentro del
    contenedor: se saltan las carpetas que empiezan con `fuera`, los enlaces, lo que no es un
    archivo regular y lo que pasa de `tope_bytes`."""
    hallados: dict[str, list[str]] = {m: [] for m in marcas}
    bytes_marcas = {m: m.encode("ascii") for m in marcas}
    proc = subprocess.Popen(["docker", "export", id_], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            for m in tar:
                if not m.isreg() or m.size > tope_bytes:
                    continue
                nombre = m.name[2:] if m.name.startswith("./") else m.name
                ruta = "/" + nombre.lstrip("/")
                if posixpath.dirname(ruta).startswith(fuera):
                    continue
                f = tar.extractfile(m)
                if f is None:
                    continue
                datos = f.read()
                for marca, b in bytes_marcas.items():
                    if b in datos:
                        hallados[marca].append(ruta)
        error = proc.stderr.read().decode("utf-8", errors="replace")
        codigo = proc.wait(timeout=timeout)
    finally:
        if proc.poll() is None:
            proc.kill()
    assert codigo == 0, f"docker export falló:\n{error[-2000:]}"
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
