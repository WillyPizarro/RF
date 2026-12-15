"""El doble del motor cumple `contratos/motor/motor.yaml` (CONTRATO-HU-05 v1.2 §3 "Reemplazable").

Antes de usarlo para probar la API, se comprueba que el doble responde lo que dice el contrato del
motor: cada respuesta (salud en sus tres estados, calidad aceptada y rechazada, las tres bandas,
422, 413 y 503) valida contra el esquema del yaml. No necesita Docker: el doble corre en un hilo,
en `127.0.0.1`. Solo anfitrión (lee el yaml del repositorio).
"""

from __future__ import annotations

import hashlib
import http.client
import importlib.util
import json
import threading

import pytest

from ayudas_rostro import DIR_DOBLE, jpeg_con_orden, jpeg_mayor_que
from conftest import RAIZ_REPO

yaml = pytest.importorskip("yaml", reason="falta pyyaml")
jsonschema = pytest.importorskip("jsonschema", reason="falta jsonschema")
referencing = pytest.importorskip("referencing", reason="falta referencing (viene con jsonschema)")

_spec = importlib.util.spec_from_file_location("motor_doble", DIR_DOBLE / "motor_doble.py")
motor_doble = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(motor_doble)


@pytest.fixture(scope="module")
def contrato() -> dict:
    if RAIZ_REPO is None:
        pytest.skip("lee contratos/motor/motor.yaml: correr desde el anfitrión")
    ruta = RAIZ_REPO / "contratos" / "motor" / "motor.yaml"
    assert ruta.is_file(), "no existe contratos/motor/motor.yaml"
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def doble():
    s = motor_doble.servidor(0, "127.0.0.1")
    hilo = threading.Thread(target=s.serve_forever, daemon=True)
    hilo.start()
    yield s.server_address[1]
    s.shutdown()


@pytest.fixture(autouse=True)
def estado_listo(doble):
    yield
    pedir(doble, "PUT", "/_control", json.dumps({"estado": "listo"}).encode())


def pedir(puerto: int, metodo: str, ruta: str, cuerpo: bytes | None = None,
          cabeceras: dict | None = None):
    c = http.client.HTTPConnection("127.0.0.1", puerto, timeout=10)
    cab = dict(cabeceras or {})
    if cuerpo is not None and metodo == "POST":
        cab.setdefault("Content-Type", "image/jpeg")
    c.request(metodo, ruta, body=cuerpo, headers=cab)
    r = c.getresponse()
    datos = r.read()
    c.close()
    return r.status, r.getheader("Content-Type"), json.loads(datos) if datos else None


def _respuesta_del_contrato(contrato: dict, ruta: str, metodo: str, estado: int) -> dict:
    r = contrato["paths"][ruta][metodo.lower()]["responses"][str(estado)]
    if "$ref" in r:
        r = contrato["components"]["responses"][r["$ref"].rsplit("/", 1)[1]]
    return r["content"]["application/json"]["schema"]


def valida(contrato: dict, ruta: str, metodo: str, estado: int, datos) -> list[str]:
    esquema = _respuesta_del_contrato(contrato, ruta, metodo, estado)
    recurso = referencing.Resource.from_contents(contrato, default_specification=referencing.jsonschema.DRAFT202012)
    registro = referencing.Registry().with_resource("urn:motor", recurso)
    validador = jsonschema.Draft202012Validator({"$ref": "urn:motor" + esquema["$ref"][0:]}
                                                if "$ref" in esquema else esquema,
                                                registry=registro)
    return [e.message for e in validador.iter_errors(datos)]


@pytest.mark.parametrize("estado", ["listo", "cargando", "sin_galeria"])
def test_salud_cumple(contrato, doble, estado):
    pedir(doble, "PUT", "/_control", json.dumps({"estado": estado}).encode())
    s, tipo, datos = pedir(doble, "GET", "/salud")
    assert s == 200 and tipo == "application/json"
    assert datos["estado"] == estado
    assert valida(contrato, "/salud", "GET", 200, datos) == []


@pytest.mark.parametrize("calidad", ["ok", "sin_rostro", "varios_rostros", "borrosa", "exposicion"])
def test_calidad_cumple(contrato, doble, calidad):
    s, _, datos = pedir(doble, "POST", "/calidad", jpeg_con_orden(calidad=calidad))
    assert s == 200
    assert datos["aceptada"] is (calidad == "ok")
    assert datos["rechazo"] == (None if calidad == "ok" else calidad)
    assert valida(contrato, "/calidad", "POST", 200, datos) == []


@pytest.mark.parametrize("orden", [
    {"banda": "candidato", "candidatos": [["SIM-P-0002", 0.5], ["SIM-P-0001", 0.7]]},
    {"banda": "candidato", "candidatos": [["SIM-P-0001", 0.9], ["SIM-P-0002", 0.8],
                                          ["SIM-P-0003", 0.7], ["SIM-P-0004", 0.6]]},
    {"banda": "no_concluyente", "score_max": 0.3},
    {"banda": "sin_coincidencia", "score_max": 0.05},
    {},
], ids=["candidato-2", "candidato-tope-3", "no_concluyente", "sin_coincidencia", "sin-orden"])
def test_comparar_cumple(contrato, doble, orden):
    s, _, datos = pedir(doble, "POST", "/comparar", jpeg_con_orden(**orden))
    assert s == 200
    assert valida(contrato, "/comparar", "POST", 200, datos) == []
    assert datos["banda"] == orden.get("banda", "sin_coincidencia")
    scores = [c["score"] for c in datos["candidatos"]]
    assert scores == sorted(scores, reverse=True) and len(scores) <= 3


def test_comparar_no_comparable_cumple(contrato, doble):
    s, _, datos = pedir(doble, "POST", "/comparar", jpeg_con_orden(calidad="varios_rostros"))
    assert s == 422 and datos["codigo"] == "CAPTURA_NO_COMPARABLE"
    assert datos["rechazo"] == "varios_rostros"
    assert valida(contrato, "/comparar", "POST", 422, datos) == []


@pytest.mark.parametrize("ruta", ["/calidad", "/comparar"])
def test_no_jpeg_y_grande_cumplen(contrato, doble, ruta):
    s, _, datos = pedir(doble, "POST", ruta, b"%PDF-1.4 no es un jpeg")
    assert s == 422 and datos["codigo"] == "SOLICITUD_INVALIDA"
    assert valida(contrato, ruta, "POST", 422, datos) == []
    s, _, datos = pedir(doble, "POST", ruta, jpeg_mayor_que(1_048_576))
    assert s == 413 and datos["codigo"] == "CAPTURA_DEMASIADO_GRANDE"
    assert valida(contrato, ruta, "POST", 413, datos) == []


@pytest.mark.parametrize("estado", ["cargando", "sin_galeria"])
def test_comparar_no_listo_cumple(contrato, doble, estado):
    pedir(doble, "PUT", "/_control", json.dumps({"estado": estado}).encode())
    s, _, datos = pedir(doble, "POST", "/comparar", jpeg_con_orden(banda="candidato"))
    assert s == 503 and datos["codigo"] == "MOTOR_NO_LISTO"
    assert valida(contrato, "/comparar", "POST", 503, datos) == []


def test_falla_500_cumple_y_la_invalida_no(contrato, doble):
    s, _, datos = pedir(doble, "POST", "/comparar", jpeg_con_orden(falla="500"))
    assert s == 500 and valida(contrato, "/comparar", "POST", 500, datos) == []
    s, _, datos = pedir(doble, "POST", "/comparar", jpeg_con_orden(falla="invalida"))
    assert s == 200 and valida(contrato, "/comparar", "POST", 200, datos) != [], \
        "la falla 'invalida' tiene que estar FUERA del contrato"


def test_cuenta_llamadas_sin_guardar_la_imagen(doble):
    """El doble registra metadatos y SHA-256, sin guardar el JPEG."""
    pedir(doble, "DELETE", "/_llamadas")
    j = jpeg_con_orden(id="cuenta-1")
    pedir(doble, "POST", "/calidad", j, {"X-Id-Traza": "traza-1"})
    pedir(doble, "POST", "/comparar", j, {"X-Id-Traza": "traza-1"})
    s, _, filas = pedir(doble, "GET", "/_llamadas?id=cuenta-1")
    assert s == 200 and [f["ruta"] for f in filas] == ["/calidad", "/comparar"]
    assert all(f["traza"] == "traza-1" and f["bytes"] == len(j) for f in filas)
    esperado = hashlib.sha256(j).hexdigest()
    for fila in filas:
        assert set(fila) == {"ruta", "id", "traza", "bytes", "sha256", "t"}
        assert fila["sha256"] == esperado
