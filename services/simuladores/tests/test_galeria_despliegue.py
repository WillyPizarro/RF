"""M-20: conservar la galería al desplegar y ensayar el borrado de SIM-P-0020."""

import base64
import hashlib
import json
import os
import secrets
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

import pytest

from conftest import RAIZ_REPO


BASE = tuple(f"SIM-P-{i:04d}__1" for i in range(1, 19))
ADICIONAL = "SIM-P-0020__1"
HTTP = (
    "import sys, urllib.request\n"
    "with urllib.request.urlopen(sys.argv[1], timeout=5) as r:\n"
    "    sys.stdout.buffer.write(r.read())\n"
)


class ComposeTemporal:
    def __init__(self, carpeta):
        self.proyecto = f"tester-m20-{uuid.uuid4().hex[:12]}"
        self.origen = carpeta / "origen"
        self.origen.mkdir()
        self.env = carpeta / "env"
        self.carga = carpeta / "carga.json"
        self.carga.write_text(json.dumps({"services": {"simuladores": {
            "environment": {"SIM_FOTOS_DIR": "/fotos-origen"},
            "volumes": [{"type": "bind", "source": self.origen.as_posix(),
                         "target": "/fotos-origen", "read_only": True,
                         "bind": {"create_host_path": False}}],
        }}}), encoding="utf-8")

        assert RAIZ_REPO is not None
        infra = RAIZ_REPO / "infra"
        valores = {}
        for linea in (infra / ".env.example").read_text(encoding="utf-8").splitlines():
            nombre, separador, valor = linea.strip().partition("=")
            if separador and nombre.isidentifier() and not nombre.startswith("PROXY_PUERTO_"):
                valores[nombre] = valor or "valor-sintetico"
        self.llave = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
        valores.update(
            DOMINIO="203.0.113.10", SIM_FOTOS_LLAVE=self.llave,
            SIMULADORES_URL="http://simuladores:8001",
            FUENTE_GALERIA_URL="", FUENTE_REQUISITORIAS_URL="",
        )
        self.env.write_text("".join(f"{k}={v}\n" for k, v in valores.items()), encoding="utf-8")
        self.entorno = {
            k: v for k, v in os.environ.items()
            if k not in valores and not k.startswith(("COMPOSE_", "DOCKER_", "SIM_"))
        }
        self.docker = ["docker"]
        contexto = json.loads(self._ejecutar(["docker", "context", "inspect"], 20).stdout)
        endpoint = contexto[0]["Endpoints"]["docker"]["Host"]
        assert endpoint.startswith(("npipe:///", "unix:///")), "Se requiere un daemon Docker local"
        self.docker += ["--context", contexto[0]["Name"]]
        self.base = self.docker + [
            "compose", "--project-name", self.proyecto, "--env-file", str(self.env),
            "-f", str(infra / "docker-compose.yml"), "-f", str(infra / "docker-compose.vps.yml"),
        ]

    def _ejecutar(self, comando, timeout):
        return subprocess.run(comando, cwd=self.env.parent, env=self.entorno,
                              capture_output=True, timeout=timeout)

    def correr(self, *args, carga=False, timeout=120, comprobar=True):
        base = self.base + (["-f", str(self.carga)] if carga else [])
        resultado = self._ejecutar(base + list(args), timeout)
        if comprobar:
            error = resultado.stderr.decode("utf-8", errors="replace").replace(self.llave, "<llave>")
            assert resultado.returncode == 0, f"Compose {args[0]} ({self.proyecto}): {error[-2500:]}"
        return resultado

    def config(self, carga, servicios):
        cfg = json.loads(self.correr("config", "--format", "json", carga=carga).stdout)
        assert cfg["name"] == self.proyecto
        for tipo in ("volumes", "networks"):
            for recurso in cfg.get(tipo, {}).values():
                assert not recurso.get("external") and recurso["name"].startswith(self.proyecto + "_"), (
                    f"{tipo} debe pertenecer al proyecto temporal {self.proyecto}"
                )
        for nombre in servicios:
            servicio = cfg["services"][nombre]
            assert not servicio.get("ports") and not servicio.get("container_name")
            assert not servicio.get("network_mode") and not servicio.get("privileged")
            assert not servicio.get("image") or servicio["image"].startswith(self.proyecto + "-")
            for montaje in servicio.get("volumes", []):
                assert montaje["type"] == "volume" or montaje.get("read_only"), (
                    f"{nombre} tiene un montaje ajeno con escritura"
                )
        simuladores = cfg["services"]["simuladores"]
        assert simuladores["environment"].get("SIM_FOTOS_LLAVE") == self.llave, (
            "simuladores debe recibir la misma llave temporal"
        )
        assert simuladores["environment"].get("SIM_FOTOS_DIR") == ("/fotos-origen" if carga else "")
        volumen = next(v for v in simuladores["volumes"] if v.get("source") == "fotos-galeria")
        return volumen["target"]

    def recrear_simuladores(self, *, carga, construir=False):
        anterior = self.correr("ps", "-aq", "simuladores").stdout.strip()
        opciones = ["--build"] if construir else ["--no-build"]
        self.correr("up", "-d", "--no-deps", "--force-recreate", *opciones, "simuladores",
                    carga=carga, timeout=420)
        actual = self.correr("ps", "-q", "simuladores", carga=carga).stdout.strip()
        assert actual and actual != anterior, "simuladores debe ser un contenedor nuevo"

    def http(self, servicio, url):
        return self.correr("exec", "-T", servicio, "python", "-c", HTTP, url,
                           timeout=12, comprobar=False)

    def esperar(self, servicio, url, condicion, descripcion):
        limite = time.monotonic() + 110
        ultimo = None
        while time.monotonic() < limite:
            resultado = self.http(servicio, url)
            if resultado.returncode == 0:
                ultimo = json.loads(resultado.stdout)
                if condicion(ultimo):
                    return ultimo
            time.sleep(2)
        pytest.fail(f"{descripcion} en {self.proyecto}. Última respuesta JSON: {ultimo}")

    def galeria(self, fotos):
        esperado = {foto_id.split("__", 1)[0]: [foto_id] for foto_id in fotos}
        resultado = self.esperar(
            "simuladores", "http://127.0.0.1:8001/galeria",
            lambda g: len(g["personas"]) == len(esperado)
            and {p["persona_id"]: p["foto_ids"] for p in g["personas"]} == esperado,
            f"simuladores no sirvió las {len(fotos)} personas esperadas",
        )
        assert resultado["version"] and resultado["es_sintetico"] is True
        for foto_id, esperado_hash in fotos.items():
            persona_id = foto_id.split("__", 1)[0]
            respuesta = self.http(
                "simuladores", f"http://127.0.0.1:8001/personas/{persona_id}/fotos/{foto_id}",
            )
            assert respuesta.returncode == 0, f"No se pudo leer la foto sintética {foto_id}"
            assert hashlib.sha256(respuesta.stdout).digest() == esperado_hash, (
                f"Cambió el contenido de {foto_id}"
            )
        return resultado["version"]

    def motor_con_galeria(self, cantidad, version):
        self.esperar(
            "simuladores", "http://motor:8002/salud",
            lambda d: d.get("estado") == "listo" and d.get("personas") == cantidad
            and d.get("version_galeria") == version,
            f"motor no quedó listo con {cantidad} personas y la versión esperada",
        )


@pytest.fixture(scope="module")
def fotos_sinteticas(pytestconfig):
    ruta = pytestconfig.getoption("--galeria-sintetica-despliegue")
    if not ruta:
        pytest.skip("M-20 requiere turno de Docker y --galeria-sintetica-despliegue")
    origen = Path(ruta).resolve(strict=True)
    assert RAIZ_REPO is not None and not origen.is_relative_to(RAIZ_REPO.resolve())
    assert origen.name == "galeria-sintetica-t6", "Usar solo la carpeta SFHQ de M-20, adenda 3"
    ids = (*BASE, ADICIONAL)
    assert {p.name for p in origen.glob("*.jpg")} == {f"{foto_id}.jpg" for foto_id in ids}
    fotos = {}
    for foto_id in ids:
        archivo = origen / f"{foto_id}.jpg"
        assert archivo.resolve().parent == origen
        fotos[foto_id] = archivo.read_bytes()
        assert fotos[foto_id].startswith(b"\xff\xd8"), f"{foto_id} no es un JPEG"
    assert len(set(fotos.values())) == len(fotos), "El juego SFHQ debe tener 19 JPEG distintos"
    return fotos


@pytest.fixture
def proyecto_temporal(fotos_sinteticas, pytestconfig, request):
    motor = request.node.name == "test_t6_borrado_p2_sintetico" and not pytestconfig.getoption(
        "--sin-motor-despliegue"
    )
    servicios = ("simuladores", "motor") if motor else ("simuladores",)
    with tempfile.TemporaryDirectory(prefix="tester-m20-") as carpeta:
        compose = ComposeTemporal(Path(carpeta))
        destino = compose.config(False, servicios)
        assert compose.config(True, servicios) == destino
        print(f"Proyecto temporal {compose.proyecto}", flush=True)
        try:
            yield compose, destino, motor
        finally:
            compose.correr("down", "--volumes", "--rmi", "local", timeout=90)
            for recurso in ("container", "network", "volume"):
                filtro = f"label=com.docker.compose.project={compose.proyecto}"
                resto = compose._ejecutar(compose.docker + [recurso, "ls", "-q", "--filter", filtro], 30)
                assert resto.returncode == 0 and not resto.stdout.strip(), (
                    f"Quedaron recursos {recurso} del proyecto temporal {compose.proyecto}"
                )


def _escribir_fotos(compose, datos, ids):
    fotos = {}
    for foto_id in ids:
        foto = datos[foto_id]
        (compose.origen / f"{foto_id}.jpg").write_bytes(foto)
        fotos[foto_id] = hashlib.sha256(foto).digest()
    return fotos


def _quitar_origen(compose):
    for archivo in compose.origen.glob("*.jpg"):
        archivo.unlink()
    compose.origen.rmdir()


def test_t3_bis_b_galeria_persiste_al_recrear(proyecto_temporal, fotos_sinteticas):
    compose, _, _ = proyecto_temporal
    fotos = _escribir_fotos(compose, fotos_sinteticas, BASE[:2])
    compose.recrear_simuladores(carga=True, construir=True)
    inicial = compose.galeria(fotos)
    _quitar_origen(compose)
    compose.recrear_simuladores(carga=False)
    assert compose.galeria(fotos) == inicial
    print("T3 bis (b): 2 personas, mismos JPEG y misma versión tras recrear simuladores")


def test_t6_borrado_p2_sintetico(proyecto_temporal, fotos_sinteticas):
    compose, destino, motor = proyecto_temporal
    fotos = _escribir_fotos(compose, fotos_sinteticas, BASE)
    compose.recrear_simuladores(carga=True, construir=True)
    inicial = compose.galeria(fotos)
    if motor:
        compose.correr("up", "-d", "--no-deps", "--build", "motor", timeout=420)
        compose.motor_con_galeria(18, inicial)

    ampliada = fotos | _escribir_fotos(compose, fotos_sinteticas, (ADICIONAL,))
    version_19 = compose.galeria(ampliada)
    assert version_19 != inicial
    _quitar_origen(compose)
    compose.recrear_simuladores(carga=False)
    assert compose.galeria(ampliada) == version_19
    if motor:
        compose.correr("restart", "motor")
        compose.motor_con_galeria(19, version_19)

    archivo = f"{destino}/{ADICIONAL}.jpg.enc"
    compose.correr("exec", "-T", "simuladores", "python", "-c",
                   "import pathlib, sys; pathlib.Path(sys.argv[1]).unlink()", archivo)
    if motor:
        compose.correr("restart", "motor")
    assert compose.galeria(fotos) == inicial
    desaparecida = compose.http(
        "simuladores", f"http://127.0.0.1:8001/personas/SIM-P-0020/fotos/{ADICIONAL}",
    )
    assert desaparecida.returncode != 0 and b"HTTP Error 404" in desaparecida.stderr
    if motor:
        compose.motor_con_galeria(18, inicial)
        print("T6: motor listo con 18 personas y versión inicial después del reinicio")
    else:
        print("T6: reinicio del motor NO VERIFICADO (--sin-motor-despliegue)")
    print("T6: galería de 18 a 19 y de vuelta a 18, JPEG intactos y versión inicial recuperada")
