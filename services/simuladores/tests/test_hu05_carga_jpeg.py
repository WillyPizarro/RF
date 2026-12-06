"""CONTRATO-HU-05 v1.2 §7 "JPEG en el simulador (antes de las fotos con consentimiento)".

Un JPEG generado en tiempo de ejecución (`ayudas_jpeg.jpeg_sintetico`: un mosaico de grises, **no
es un rostro**), puesto en `SIM_FOTOS_ORIGEN` como `SIM-P-0001__1.jpg`:
- aparece en `GET /galeria` y en `GET /personas/SIM-P-0001`;
- `GET /personas/SIM-P-0001/fotos/SIM-P-0001__1` lo devuelve con `Content-Type: image/jpeg` y los
  mismos bytes;
- y la respuesta valida contra `contratos/fuentes/requisitorias-personas.yaml`.

**Ningún rostro se carga hasta que esto esté en verde** (P2 del humano). La foto se borra al
terminar. Solo anfitrión, con el montaje de fotos (igual que `test_carga_fotos.py`):
    pytest services/simuladores/tests/test_hu05_carga_jpeg.py --integracion
"""

from __future__ import annotations

import uuid

import pytest

from ayudas_contrato import PERSONA_EXISTE, buscar_dir_contratos, cargar_yaml, errores_contra_yaml, problemas_error
from ayudas_jpeg import jpeg_sintetico
from conftest import RAIZ_REPO, compose
from test_carga_fotos import _BUSCAR_MARCA, fotos, origen  # noqa: F401 (fixtures)

FOTO_ID = "SIM-P-0001__1"  # nombre exacto del §7
ARCHIVO = f"{FOTO_ID}.jpg"
assert FOTO_ID.startswith(PERSONA_EXISTE + "__")


def _tipo(r) -> str:
    return (r.cabecera("Content-Type") or "").split(";")[0].strip().lower()


def _foto_ids_galeria(g: dict) -> list[str]:
    return next((e["foto_ids"] for e in g["personas"] if e["persona_id"] == PERSONA_EXISTE), [])


@pytest.fixture
def libre(origen):  # noqa: F811
    """`SIM-P-0001__1` no puede existir antes (con ninguna extensión): no se pisa nada."""
    ya = [f.name for f in origen.iterdir() if f.stem == FOTO_ID]
    if ya:
        pytest.skip(f"ya hay {ya} en SIM_FOTOS_ORIGEN: no la piso (NO VERIFICADO)")
    return origen


# ---- sin el sistema: el JPEG que se genera -------------------------------------------------

def test_el_jpeg_sintetico_es_un_jpeg():
    """El generador produce un JPEG baseline (SOI, SOF0, SOS, EOI) distinto en cada llamada
    (la marca del COM). Que un decodificador real lo abra se comprobó con GDI+ (informe)."""
    a = jpeg_sintetico(1, "marca-" + uuid.uuid4().hex)
    b = jpeg_sintetico(1, "marca-" + uuid.uuid4().hex)
    for j in (a, b):
        assert j.startswith(b"\xFF\xD8\xFF") and j.endswith(b"\xFF\xD9")
        assert b"\xFF\xC0" in j and b"\xFF\xDA" in j
    assert a != b
    assert len(a) < 1_048_576


# ---- con el sistema -----------------------------------------------------------------------

def test_jpeg_en_la_galeria_y_servido_igual(libre, fotos, modos_limpios):  # noqa: F811
    """§7: aparece en /galeria y en /personas/{id}; /fotos/{foto_id} lo devuelve con
    image/jpeg y los mismos bytes; la versión de la galería cambia al agregarlo y al quitarlo."""
    c = modos_limpios
    v0 = c.get("/galeria").json()["version"]
    datos = jpeg_sintetico(11, "hu05-jpeg-" + uuid.uuid4().hex)
    fotos(ARCHIVO, datos)

    g = c.get("/galeria")
    assert g.estado == 200, g.texto[:200]
    assert FOTO_ID in _foto_ids_galeria(g.json()), g.json()
    assert g.json()["version"] != v0, "agregar el JPEG no cambió version"
    p = c.get(f"/personas/{PERSONA_EXISTE}")
    assert p.estado == 200 and FOTO_ID in p.json()["foto_ids"], p.texto[:300]

    r = c.get(f"/personas/{PERSONA_EXISTE}/fotos/{FOTO_ID}")
    assert r.estado == 200, r.texto[:200]
    assert _tipo(r) == "image/jpeg", r.cabecera("Content-Type")
    assert r.cuerpo == datos, "los bytes servidos no son los del JPEG cargado"

    (libre / ARCHIVO).unlink()
    g2 = c.get("/galeria").json()
    assert FOTO_ID not in _foto_ids_galeria(g2)
    assert g2["version"] != g.json()["version"], "quitar el JPEG no cambió version"
    assert problemas_error(c.get(f"/personas/{PERSONA_EXISTE}/fotos/{FOTO_ID}"),
                           404, "FOTO_NO_DISPONIBLE") == []


def test_jpeg_valida_contra_el_yaml(libre, fotos, modos_limpios):  # noqa: F811
    """§7: la respuesta de la foto JPEG (y la ficha que la lista) valida contra
    requisitorias-personas.yaml; la galería que la lista, contra galeria.yaml."""
    pytest.importorskip("yaml", reason="falta pyyaml (requirements-pruebas.txt)")
    pytest.importorskip("jsonschema", reason="falta jsonschema (requirements-pruebas.txt)")
    dir_fuentes = buscar_dir_contratos(RAIZ_REPO)
    assert dir_fuentes is not None, "no se encuentran los yaml de contratos/fuentes/"
    doc = cargar_yaml(dir_fuentes, "requisitorias-personas")

    datos = jpeg_sintetico(12, "hu05-jpeg-" + uuid.uuid4().hex)
    fotos(ARCHIVO, datos)
    c = modos_limpios
    for d, ruta in ((doc, f"/personas/{PERSONA_EXISTE}/fotos/{FOTO_ID}"),
                    (doc, f"/personas/{PERSONA_EXISTE}"),
                    (cargar_yaml(dir_fuentes, "galeria"), "/galeria")):
        r = c.get(ruta)
        assert r.estado == 200, (ruta, r.texto[:200])
        assert errores_contra_yaml(d, ruta, "GET", r) == [], ruta
    assert c.get(f"/personas/{PERSONA_EXISTE}/fotos/{FOTO_ID}").cuerpo == datos


def test_jpeg_guardado_cifrado(libre, fotos, modos_limpios):  # noqa: F811
    """CONTRATO-HU-08 §4 bis 'Cifrado', ahora con JPEG (lo que tendrán los rostros): fuera del
    origen de solo lectura, ningún archivo del contenedor simuladores tiene la marca en claro."""
    marca = "hu05-en-claro-" + uuid.uuid4().hex
    datos = jpeg_sintetico(13, marca)
    fotos(ARCHIVO, datos)
    r = modos_limpios.get(f"/personas/{PERSONA_EXISTE}/fotos/{FOTO_ID}")
    assert r.estado == 200 and r.cuerpo == datos
    b = compose("exec", "-T", "simuladores", "python", "-c", _BUSCAR_MARCA, marca, timeout=600)
    assert b.returncode == 0, b.stderr[-2000:]
    hallados = [ln for ln in b.stdout.splitlines() if ln.strip()]
    assert not hallados, f"el JPEG está en claro en: {hallados}"
