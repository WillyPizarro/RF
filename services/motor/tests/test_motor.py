"""CONTRATO-HU-05 v1.3 §3 — Servicio `motor` (ADR-0019), de caja negra y sin rostros.

Lo que se prueba aquí **no necesita rostros**: el contrato propio, sin puerto público, no guarda
nada, versiones fijadas (la prueba de OpenCV 5.1 en la imagen Linux), arranque, caché de la
galería y umbrales configurables. Las bandas con el motor real necesitan rostros (SFHQ, pendiente
de la descarga del humano) y van en otro archivo.

Las imágenes son mosaicos de grises generados en tiempo de ejecución (`ayudas_jpeg`): para el
motor, "sin rostro".

Versiones (TDD "Modelos biométricos fijados" y P8 del humano): OpenCV `5.1.0.95` con YuNet
`2026may`, o la bajada `4.14.0.94` con YuNet `2023mar` si la prueba de 5.1 falló (el DEV lo avisa
en su entrega). SFace `2021dec` en los dos casos.
"""

from __future__ import annotations

import json
import socket
import tempfile
import time
import uuid
from pathlib import Path

import pytest

from ayudas_jpeg import jpeg_sintetico
from conftest import PUERTO, RAIZ_REPO, SERVICIO, al_motor, compose, desde_api, leer_env

SHA_YUNET_2026 = "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0"
SHA_SFACE = "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"
VERSIONES = {  # version_opencv → (archivo del detector, sha256 o None si el contrato no lo fija)
    "5.1.0.95": ("face_detection_yunet_2026may.onnx", SHA_YUNET_2026),
    "4.14.0.94": ("face_detection_yunet_2023mar.onnx", None),  # P8: bajada; sha NO VERIFICADO
}
RECONOCEDOR = ("face_recognition_sface_2021dec.onnx", SHA_SFACE)


def jpeg(marca: str = "", lado: int = 64) -> bytes:
    return jpeg_sintetico(7, "motor-" + (marca or uuid.uuid4().hex), lado, lado)


# ------------------------------------------------------------------- validar contra el yaml

@pytest.fixture(scope="module")
def contrato() -> dict:
    yaml = pytest.importorskip("yaml", reason="falta pyyaml")
    ruta = RAIZ_REPO / "contratos" / "motor" / "motor.yaml"
    assert ruta.is_file(), "no existe contratos/motor/motor.yaml"
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def valida(contrato: dict, ruta: str, metodo: str, estado: int, datos) -> list[str]:
    jsonschema = pytest.importorskip("jsonschema", reason="falta jsonschema")
    referencing = pytest.importorskip("referencing")
    resp = contrato["paths"][ruta][metodo]["responses"].get(str(estado))
    if resp is None:
        return [f"{metodo.upper()} {ruta} no documenta {estado}"]
    if "$ref" in resp:
        resp = contrato["components"]["responses"][resp["$ref"].rsplit("/", 1)[1]]
    esquema = resp["content"]["application/json"]["schema"]
    registro = referencing.Registry().with_resource(
        "urn:motor", referencing.Resource.from_contents(
            contrato, default_specification=referencing.jsonschema.DRAFT202012))
    raiz = {"$ref": "urn:motor" + esquema["$ref"]} if "$ref" in esquema else esquema
    return [e.message for e in jsonschema.Draft202012Validator(raiz, registry=registro).iter_errors(datos)]


def salud_estable(espera: float = 120) -> dict:
    """GET /salud hasta que deje de estar 'cargando'. Justo después de recrear o reiniciar el
    contenedor, el proceso todavía no escucha (conexión rechazada): se espera, no es un error."""
    limite = time.monotonic() + espera
    while True:
        r = al_motor("GET", "/salud")
        if r.estado is None and time.monotonic() < limite:
            time.sleep(1)
            continue
        assert r.estado == 200, r
        d = r.json()
        if d["estado"] != "cargando" or time.monotonic() > limite:
            return d
        time.sleep(2)


# ===================================================================== sin el sistema

@pytest.mark.sin_sistema
def test_el_contrato_del_motor_existe_y_tiene_las_tres_rutas(contrato):
    """§3 'Contrato propio' (decisión 7): OpenAPI 3.1 con GET /salud, POST /calidad y
    POST /comparar, y el servidor interno en el puerto 8002."""
    assert str(contrato["openapi"]).startswith("3.1")
    assert set(contrato["paths"]) == {"/salud", "/calidad", "/comparar"}
    assert "get" in contrato["paths"]["/salud"]
    assert "post" in contrato["paths"]["/calidad"] and "post" in contrato["paths"]["/comparar"]
    assert any(f":{PUERTO}" in s["url"] for s in contrato["servers"])


# ===================================================================== con el sistema

def test_salud_con_las_versiones_fijadas(sistema, contrato):
    """§3 'Versiones fijadas (OpenCV 5.1 en Linux)': GET /salud desde la red interna con la
    versión de OpenCV, los archivos y los SHA-256 de los modelos (o la bajada de P8)."""
    d = salud_estable()
    assert valida(contrato, "/salud", "get", 200, d) == []
    assert d["version_opencv"] in VERSIONES, d["version_opencv"]
    archivo, sha = VERSIONES[d["version_opencv"]]
    assert d["modelos"]["detector"]["archivo"] == archivo
    if sha is not None:
        assert d["modelos"]["detector"]["sha256"] == sha
    assert (d["modelos"]["reconocedor"]["archivo"], d["modelos"]["reconocedor"]["sha256"]) == RECONOCEDOR
    # CONTRATO-HU-05 v1.6: version_modelo incluye OpenCV y los dos archivos de modelo
    # (p. ej. opencv-5.1.0.95+yunet-2026may+sface-2021dec).
    vm = d["version_modelo"]
    assert d["version_opencv"] in vm, vm
    for archivo in (d["modelos"]["detector"]["archivo"], d["modelos"]["reconocedor"]["archivo"]):
        familia, version = archivo.removesuffix(".onnx").split("_")[-2:]  # yunet/2026may, sface/2021dec
        assert familia in vm and version in vm, (archivo, vm)


_API_OPENCV = r'''
import json, os, sys
import numpy as np
import cv2
salud = json.loads(sys.argv[1])
def buscar(nombre):
    for raiz, dirs, archivos in os.walk("/", followlinks=False):
        if raiz.startswith(("/proc", "/sys", "/dev")):
            dirs[:] = []
            continue
        if nombre in archivos:
            return os.path.join(raiz, nombre)
    sys.exit("no encuentro " + nombre)
det = buscar(salud["modelos"]["detector"]["archivo"])
rec = buscar(salud["modelos"]["reconocedor"]["archivo"])
img = np.random.default_rng(7).integers(0, 255, (320, 320, 3), dtype=np.uint8)
d = cv2.FaceDetectorYN.create(det, "", (320, 320))
_, caras = d.detect(img)
r = cv2.FaceRecognizerSF.create(rec, "")
cara = np.array([100, 100, 120, 120, 140, 150, 200, 150, 170, 180, 145, 200, 195, 200, 0.99],
                dtype=np.float32)
recorte = r.alignCrop(img, cara)
f1 = r.feature(recorte)
s = r.match(f1, f1, cv2.FaceRecognizerSF_FR_COSINE)
print(json.dumps({"version": cv2.__version__, "recorte": list(recorte.shape),
                  "feature": list(f1.shape), "coseno": float(s),
                  "caras": 0 if caras is None else int(len(caras))}))
'''


def test_api_de_opencv_en_la_imagen_linux(sistema):
    """§3 'Versiones fijadas': en el contenedor motor, con los modelos que informa /salud, la API
    de OpenCV que usa el pipeline funciona: `FaceDetectorYN.create`, `FaceRecognizerSF.create`,
    `alignCrop` de 112×112, `feature` de 1×128 y `match` con `cv.FaceRecognizerSF_FR_COSINE`,
    sobre una imagen generada en tiempo de ejecución. Es la prueba de PENDIENTES / ADR-0004."""
    d = salud_estable()
    r = compose("exec", "-T", SERVICIO, "python", "-c", _API_OPENCV, json.dumps(d), timeout=300)
    assert r.returncode == 0, f"error de API de OpenCV en la imagen:\n{r.stderr[-3000:]}"
    res = json.loads(r.stdout.strip().splitlines()[-1])
    assert res["version"] == d["version_opencv"].rsplit(".", 1)[0] or \
        d["version_opencv"].startswith(res["version"]), (res["version"], d["version_opencv"])
    assert res["recorte"][:2] == [112, 112]
    assert res["feature"] == [1, 128]
    assert res["coseno"] == pytest.approx(1.0, abs=1e-3)


def test_sin_puerto_publico(sistema):
    """§3 'Sin puerto público' (ADR-0019 §2): `docker compose port motor 8002` sin salida, el
    compose no publica puertos del motor, la PC no se conecta y la API sí lo alcanza."""
    r = compose("port", SERVICIO, str(PUERTO))
    assert not r.stdout.strip() or r.stdout.strip().endswith(":0"), r.stdout
    cfg = compose("config", "--format", "json")
    assert cfg.returncode == 0, cfg.stderr[-1000:]
    motor = json.loads(cfg.stdout)["services"][SERVICIO]
    assert not [p for p in motor.get("ports") or [] if p.get("published")], motor.get("ports")
    with socket.socket() as s:
        s.settimeout(2)
        assert s.connect_ex(("127.0.0.1", PUERTO)) != 0, "la PC se conecta al motor"
    assert al_motor("GET", "/salud").estado == 200


@pytest.mark.parametrize("ruta", ["/calidad", "/comparar"])
def test_no_jpeg_y_grande(sistema, contrato, ruta):
    """motor.yaml: un cuerpo que no es JPEG → 422 SOLICITUD_INVALIDA; más de 1 048 576 bytes →
    413 CAPTURA_DEMASIADO_GRANDE (o 422/503 si el motor no está listo para /comparar)."""
    r = al_motor("POST", ruta, b"%PDF-1.4 no es un jpeg")
    assert r.estado == 422 and r.json()["codigo"] == "SOLICITUD_INVALIDA", r
    assert valida(contrato, ruta, "post", 422, r.json()) == []
    j = jpeg()
    grande = j[:2] + b"".join(b"\xFF\xFE\xFF\xFF" + b"\0" * 65533 for _ in range(17)) + j[2:]
    assert len(grande) > 1_048_576
    r = al_motor("POST", ruta, grande)
    assert r.estado == 413 and r.json()["codigo"] == "CAPTURA_DEMASIADO_GRANDE", r
    assert valida(contrato, ruta, "post", 413, r.json()) == []


def test_imagen_sin_rostro(sistema, contrato):
    """motor.yaml: un JPEG sin rostro → /calidad 200 aceptada=false, rechazo=sin_rostro;
    /comparar 422 CAPTURA_NO_COMPARABLE con rechazo (no compara) o, si no hay galería,
    503 MOTOR_NO_LISTO. Nunca una banda."""
    j = jpeg()
    r = al_motor("POST", "/calidad", j)
    assert r.estado == 200, r
    assert r.json()["aceptada"] is False and r.json()["rechazo"] == "sin_rostro", r.json()
    assert valida(contrato, "/calidad", "post", 200, r.json()) == []
    r = al_motor("POST", "/comparar", j)
    assert r.estado in (422, 503), r
    assert valida(contrato, "/comparar", "post", r.estado, r.json()) == []
    if r.estado == 422:
        assert (r.json()["codigo"], r.json()["rechazo"]) == ("CAPTURA_NO_COMPARABLE", "sin_rostro")
    else:
        assert r.json()["codigo"] == "MOTOR_NO_LISTO"


_BUSCAR = r'''
import os, sys
marcas = [m.encode("ascii") for m in sys.argv[1:]]
hallados = []
for raiz, dirs, archivos in os.walk("/", followlinks=False):
    if raiz.startswith(("/proc", "/sys", "/dev")):
        dirs[:] = []
        continue
    for a in archivos:
        p = os.path.join(raiz, a)
        try:
            if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) > 50_000_000:
                continue
            with open(p, "rb") as f:
                datos = f.read()
            if any(m in datos for m in marcas):
                hallados.append(p)
        except OSError:
            pass
print("\n".join(hallados))
'''


def test_no_guarda_nada(sistema):
    """§3 'No guarda nada' (ADR-0019 §2, ADR-0008): después de 20 consultas, ningún archivo del
    contenedor motor tiene alguna de las imágenes (marca única de cada una), y el motor no
    tiene volúmenes de escritura."""
    marcas = ["sinrastro-" + uuid.uuid4().hex for _ in range(20)]
    pedidos = []
    for i, m in enumerate(marcas):
        ruta = "/calidad" if i % 2 else "/comparar"
        pedidos.append({"metodo": "POST", "ruta": ruta, "crudo": jpeg(m),
                        "cabeceras": {"Content-Type": "image/jpeg"}})
    respuestas = desde_api(pedidos)
    assert all(r.estado in (200, 422, 503) for r in respuestas), respuestas
    b = compose("exec", "-T", SERVICIO, "python", "-c", _BUSCAR, *marcas, timeout=900)
    assert b.returncode == 0, b.stderr[-2000:]
    hallados = [ln for ln in b.stdout.splitlines() if ln.strip()]
    assert not hallados, f"el motor guardó imágenes en: {hallados}"
    cfg = json.loads(compose("config", "--format", "json").stdout)["services"][SERVICIO]
    escritura = [v for v in cfg.get("volumes") or [] if not v.get("read_only") and v.get("type") != "tmpfs"]
    assert not escritura, f"el motor tiene volúmenes de escritura: {escritura}"


# ------------------------------------------------------------------- caché de la galería

def _origen_fotos() -> Path:
    ruta = leer_env(RAIZ_REPO / "infra" / ".env").get("SIM_FOTOS_ORIGEN", "")
    if not ruta or not Path(ruta).is_dir():
        pytest.skip("SIM_FOTOS_ORIGEN no definida o no es una carpeta: NO VERIFICADO")
    return Path(ruta)


def _version_galeria() -> str:
    (r,) = desde_api([{"metodo": "GET", "url": "http://simuladores:8001/galeria"}])
    assert r.estado == 200, r
    return r.json()["version"]


def test_cache_de_la_galeria_sigue_la_version(sistema):
    """§3 'Caché de la galería' (ADR-0004 §2): si cambia `version` en GET /galeria, el motor
    recalcula antes de la comparación siguiente: después de un /comparar, `version_galeria` de
    /salud es la versión nueva. Se cambia la galería con un JPEG que no es un rostro (§7 verde),
    y se quita al terminar."""
    origen = _origen_fotos()
    archivo = origen / "SIM-P-0002__950.jpg"
    if archivo.exists():
        pytest.skip(f"{archivo} ya existe: no lo piso")
    v0 = _version_galeria()
    archivo.write_bytes(jpeg())
    try:
        v1 = _version_galeria()
        assert v1 != v0
        al_motor("POST", "/comparar", jpeg())
        assert salud_estable()["version_galeria"] == v1
    finally:
        archivo.unlink(missing_ok=True)
    v2 = _version_galeria()
    al_motor("POST", "/comparar", jpeg())
    assert salud_estable()["version_galeria"] == v2


# ------------------------------------------------------------------ umbrales configurables

def test_umbrales_en_el_env_example(sistema):
    """§3 'Umbrales configurables' (decisión 8): MOTOR_UMBRAL_ALTO, MOTOR_UMBRAL_BAJO y
    MOTOR_UMBRAL_VERSION en infra/.env.example, marcados PROVISIONALES."""
    texto = (RAIZ_REPO / "infra" / ".env.example").read_text(encoding="utf-8")
    for v in ("MOTOR_UMBRAL_ALTO", "MOTOR_UMBRAL_BAJO", "MOTOR_UMBRAL_VERSION"):
        assert f"{v}=" in texto, f"{v} no está en infra/.env.example"
    assert "PROVISIONAL" in texto.upper(), "los umbrales no están marcados PROVISIONALES"


def test_cambiar_la_version_del_umbral_sin_tocar_codigo(sistema):
    """§3 'Umbrales configurables': recrear solo el motor con otro MOTOR_UMBRAL_VERSION cambia
    `version_umbral` de /salud, sin tocar código. (Que llegue a la bitácora necesita una
    comparación con rostro: va con SFHQ.)"""
    base = RAIZ_REPO / "infra" / ".env"
    valores = leer_env(base)
    nueva = "tester-" + uuid.uuid4().hex[:8]
    valores["MOTOR_UMBRAL_VERSION"] = nueva
    env = Path(tempfile.mkdtemp(prefix="tester-motor-")) / "env"
    env.write_text("".join(f"{k}={v}\n" for k, v in valores.items()), encoding="utf-8")
    try:
        r = compose("up", "-d", "--no-deps", "--force-recreate", SERVICIO, env=env, timeout=600)
        assert r.returncode == 0, r.stderr[-2000:]
        assert salud_estable()["version_umbral"] == nueva
    finally:
        r = compose("up", "-d", "--no-deps", "--force-recreate", SERVICIO, env=base, timeout=600)
        assert r.returncode == 0, f"NO SE PUDO RESTAURAR el motor:\n{r.stderr[-2000:]}"
        salud_estable()


def test_arranque_cargando(sistema):
    """§3 'Arranque': mientras carga los modelos y la galería, /salud responde 'cargando' y
    /comparar 503 MOTOR_NO_LISTO. Se reinicia el motor y se mira enseguida; si arranca tan
    rápido que nunca se ve 'cargando', queda NO VERIFICADO (lo de la API lo cubre el doble)."""
    r = compose("restart", SERVICIO, timeout=300)
    assert r.returncode == 0, r.stderr[-1000:]
    visto = None
    limite = time.monotonic() + 120
    while time.monotonic() < limite:
        s, c = desde_api([{"metodo": "GET", "ruta": "/salud"},
                          {"metodo": "POST", "ruta": "/comparar", "crudo": jpeg(),
                           "cabeceras": {"Content-Type": "image/jpeg"}}])
        if s.estado == 200 and s.json()["estado"] == "cargando":
            visto = c
            break
        if s.estado == 200:
            break
        time.sleep(0.5)
    salud_estable()
    if visto is None:
        pytest.skip("NO VERIFICADO: el motor arrancó sin que se viera 'cargando'")
    assert visto.estado == 503 and visto.json()["codigo"] == "MOTOR_NO_LISTO", visto
