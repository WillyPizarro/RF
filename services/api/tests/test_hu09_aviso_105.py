"""CONTRATO-HU-09 v1.4 §1 y §2 (§5, primera fila): `GET` / `POST /v1/consultas/{id}/aviso-105` y
el evento `AVISO_105_SIMULADO`, de caja negra contra la API.

**Solo con `--api-java`** (§8.1 punto 3): la API en Python no tiene el *endpoint*, así que sin la
opción todo el módulo se omite (como N10 de CONTRATO-API-JAVA).

Cómo se arma cada consulta:
- placa: `POST /v1/consultas/placa` con `ZZA-101` (con requisitoria), `ZZB-201` (sin) y `ZZZ-999`
  (no registrada), simulador en modo `normal`;
- rostro: el **doble del motor** de HU-05 (`test_hu05_rostro.py`, override de compose fuera del
  repositorio) da una consulta con candidatos (SIM-P-0001/0002/0003) y el revisor la decide por la
  API (HU-06). El código y el nombre de cada candidato se leen de la fuente
  `requisitorias-personas` del simulador, no se copian aquí.

Las solicitudes simultáneas (dos `POST` a la vez) salen en paralelo desde el contenedor de pruebas
de la red interna (`en_paralelo` de `test_hu06_revision.py`).

Solo anfitrión, con el compose arriba con el override de Java:
    pytest services/api/tests/test_hu09_aviso_105.py --integracion --api-java
"""

from __future__ import annotations

import json
import re
import uuid
from urllib.parse import urlencode

import pytest

from ayudas_hu01 import PALABRA_PROHIBIDA, problemas_error, tipos
from ayudas_hu03 import PLACA_CON, PLACA_NO_REG, PLACA_SIN, RUTA_BITACORA, RUTA_PLACA, consulta
from test_hu05_rostro import (  # noqa: F401  (fixtures y utilidades, sin pruebas)
    CANDIDATOS, api, con_doble, consultar, doble, fila_consulta, filas, iso,
)
from test_hu06_revision import candidato, decidir, en_paralelo, eventos_de  # noqa: F401
from ayudas_rostro import jpeg_con_orden

pytestmark = pytest.mark.skipif(
    "not config.getoption('--api-java')",
    reason="HU-09 §8.1: las pruebas de la API de HU-09 corren solo con --api-java "
           "(la API en Python no tiene el endpoint)",
)

EVENTO = "AVISO_105_SIMULADO"
CAMPOS_GET = {"consulta_id", "tipo", "habilitado", "registrado_en", "mensaje"}
CAMPOS_CANDIDATO = {"orden", "codigo_requisitoria", "nombre"}
URL_FUENTE = "http://simuladores:8001/control/modos/requisitorias-personas"
# Errores de HU-09 (§1). Los mensajes que el contrato fija se comparan textualmente; los demás, None.
ERR = {
    "NO_AUTENTICADO": (401, "Inicie sesión nuevamente"),
    "SIN_PERMISO": (403, "No tiene permiso para usar esta función"),
    "CONSULTA_NO_ENCONTRADA": (404, "La consulta no existe"),
    "AVISO_YA_REGISTRADO": (409, "Esta consulta ya tiene un aviso simulado registrado"),
    "AVISO_NO_HABILITADO": (409, "Esta consulta no permite el aviso simulado"),
    "SOLICITUD_INVALIDA": (422, None),
    "FUENTE_NO_DISPONIBLE": (503, None),
    "FUENTE_RESPUESTA_INVALIDA": (502, None),
    "SERVICIO_NO_DISPONIBLE": (503, None),
}
# Ninguna clave ni texto que parezca una coordenada (ADR-0016 punto 5).
COORDENADAS = re.compile(r"lat|lon|lng|coord|precision|altitud|gps|-?\d{1,3}\.\d{4,}", re.I)


# ------------------------------------------------------------------------------ utilidades

def ruta(cid: str) -> str:
    return f"/v1/consultas/{cid}/aviso-105"


def problemas(r, codigo: str) -> list[str]:
    """Formato de error del contrato (ADR-0007) con el estado y, si el contrato lo fija, el mensaje."""
    estado, mensaje = ERR[codigo]
    p = []
    if r.estado != estado:
        p.append(f"estado {r.estado}, se esperaba {estado}: {r.texto[:300]}")
    try:
        d = r.json()
    except ValueError:
        return p + [f"el cuerpo no es JSON: {r.texto[:200]!r}"]
    if not isinstance(d, dict) or d.get("codigo") != codigo:
        p.append(f"codigo {d.get('codigo') if isinstance(d, dict) else d!r}, se esperaba {codigo!r}")
        return p
    if mensaje is not None and d.get("mensaje") != mensaje:
        p.append(f"mensaje {d.get('mensaje')!r}, se esperaba {mensaje!r}")
    if not r.traza or d.get("id_traza") != r.traza:
        p.append(f"id_traza {d.get('id_traza')!r} distinto de X-Id-Traza {r.traza!r}")
    if "resultado" in d:
        p.append("un error trae 'resultado' (regla 7)")
    return p + cabeceras(r)


def cabeceras(r) -> list[str]:
    """§1.2: todas las respuestas llevan X-Id-Traza y Cache-Control: no-store; nunca la palabra prohibida."""
    p = []
    if not r.traza:
        p.append("sin X-Id-Traza")
    if "no-store" not in (r.cabecera("Cache-Control") or ""):
        p.append(f"Cache-Control {r.cabecera('Cache-Control')!r} sin no-store")
    if PALABRA_PROHIBIDA in r.texto.lower():
        p.append("contiene la palabra prohibida")
    return p


def ver(s, token, cid):
    return s.pedir("GET", ruta(cid), token=token)


def avisar(s, token, cid, cuerpo=None, **kw):
    if "crudo" not in kw:
        kw["json"] = {"ubicacion_disponible": True} if cuerpo is None else cuerpo
    return s.pedir("POST", ruta(cid), token=token, **kw)


def placa(s, token, p=PLACA_CON) -> str:
    s.modo_placas("normal")
    r = s.pedir("POST", RUTA_PLACA, json=consulta(p), token=token)
    assert r.estado == 200, r
    return r.json()["consulta_id"]


def rostro_decidido(s, tokens, decision="confirmar") -> str:
    """Consulta de rostro con candidatos (doble del motor), decidida por revisor1."""
    cid, _, rid = candidato(s, tokens["agente1"])
    d = decidir(s, tokens["revisor1"], rid, decision)
    assert d.estado == 200, d
    return cid


def avisos_de(s, cid) -> list[dict]:
    return eventos_de(s, cid, EVENTO)


def fuente_personas(s) -> dict[str, dict]:
    """{persona_id: {codigo, nombres, apellidos}} de la fuente requisitorias-personas (simulador)."""
    out = {}
    for p, _ in CANDIDATOS:
        (r,) = s.lote([{"metodo": "GET", "url": f"http://simuladores:8001/personas/{p}"}])
        assert r.estado == 200, r
        d = r.json()
        out[p] = {"codigo": d["requisitoria"]["codigo"], "nombres": d["nombres"], "apellidos": d["apellidos"]}
    return out


def modo_fuente(s, modo: str) -> None:
    (m,) = s.lote([{"metodo": "PUT", "url": URL_FUENTE, "json": {"modo": modo}}])
    assert m.estado == 200, m


def get_habilitado(r, cid, tipo) -> list[str]:
    p = cabeceras(r)
    if r.estado != 200:
        return p + [f"estado {r.estado}: {r.texto[:300]}"]
    d = r.json()
    if set(d) != CAMPOS_GET:
        p.append(f"claves {sorted(d)}; se esperaban {sorted(CAMPOS_GET)}")
    if d.get("consulta_id") != cid or d.get("tipo") != tipo:
        p.append(f"consulta_id/tipo {d.get('consulta_id')!r}/{d.get('tipo')!r}")
    return p


@pytest.fixture
def tokens(api):
    api.modo_placas("normal")
    modo_fuente(api, "normal")
    t = {u: api.token(u) for u in ("agente1", "agente2", "revisor1", "supervisor1")}
    yield t
    modo_fuente(api, "normal")
    api.modo_placas("normal")


# ===================================================== §1.1 GET: vista previa (no registra nada)

def test_get_placa_habilitada(api, tokens):
    """§1.1: placa con requisitoria, sin aviso → 200, habilitado true, registrado_en null,
    mensaje {placa, candidatos: null}, sin código de requisitoria (P1). La vista previa no deja
    ningún evento (E5, decisión 4)."""
    cid = placa(api, tokens["agente1"])
    r = ver(api, tokens["agente1"], cid)
    assert get_habilitado(r, cid, "placa") == []
    d = r.json()
    assert d["habilitado"] is True and d["registrado_en"] is None
    assert d["mensaje"] == {"placa": PLACA_CON, "candidatos": None}, d["mensaje"]
    assert "codigo_requisitoria" not in r.texto and "SIM-RQ" not in r.texto, "P1: la placa no lleva código"
    assert api.eventos(r.traza) == [], "la vista previa registró algo"
    assert avisos_de(api, cid) == []


@pytest.mark.parametrize("p", [PLACA_SIN, PLACA_NO_REG])
def test_get_placa_no_habilitada(api, tokens, p):
    """§1.1 / 'Consulta habilitada': sin requisitoria o no registrada → habilitado false, mensaje null."""
    cid = placa(api, tokens["agente1"], p)
    r = ver(api, tokens["agente1"], cid)
    assert get_habilitado(r, cid, "placa") == []
    assert (r.json()["habilitado"], r.json()["registrado_en"], r.json()["mensaje"]) == (False, None, None)
    assert api.eventos(r.traza) == []


def test_get_rostro_confirmado(api, tokens):
    """§1.1: rostro decidido 'confirmar' → habilitado, mensaje {placa: null, candidatos[]} con TODOS
    los candidatos en su orden (P2 = A), cada uno con orden, codigo_requisitoria y nombre de la
    fuente; sin score, persona_ref_id ni foto."""
    cid = rostro_decidido(api, tokens, "confirmar")
    r = ver(api, tokens["agente1"], cid)
    assert get_habilitado(r, cid, "rostro") == []
    d = r.json()
    assert d["habilitado"] is True and d["registrado_en"] is None
    m = d["mensaje"]
    assert set(m) == {"placa", "candidatos"} and m["placa"] is None, m
    fuente = fuente_personas(api)
    por_score = [p for p, _ in sorted(CANDIDATOS, key=lambda c: -c[1])]
    assert [c.get("orden") for c in m["candidatos"]] == list(range(1, len(CANDIDATOS) + 1)), m
    for c, persona in zip(m["candidatos"], por_score):
        assert set(c) == CAMPOS_CANDIDATO, set(c) ^ CAMPOS_CANDIDATO
        f = fuente[persona]
        assert c["codigo_requisitoria"] == f["codigo"], (c, persona)
        assert f["nombres"] in c["nombre"] and f["apellidos"] in c["nombre"], (c, persona)
    t = r.texto.lower()
    for prohibido in ("score", "persona_ref_id", "sim-p-", "foto", "/9j/"):
        assert prohibido not in t, f"la vista previa trae {prohibido!r}"
    assert api.eventos(r.traza) == []


@pytest.mark.parametrize("decision", ["descartar", "no_concluyente"])
def test_get_rostro_no_confirmado(api, tokens, decision):
    """'Consulta habilitada': descartada o no concluyente → habilitado false, mensaje null."""
    cid = rostro_decidido(api, tokens, decision)
    r = ver(api, tokens["agente1"], cid)
    assert get_habilitado(r, cid, "rostro") == []
    assert (r.json()["habilitado"], r.json()["mensaje"]) == (False, None)


def test_get_rostro_pendiente_y_sin_candidato(api, tokens):
    """'Consulta habilitada': pendiente de revisión y sin coincidencia → no habilitadas."""
    cid_pend, _, rid = candidato(api, tokens["agente1"])
    j = jpeg_con_orden(banda="sin_coincidencia", score_max=0.04)
    rs = consultar(api, tokens["agente1"], j)
    assert rs.estado == 200 and rs.json()["resultado"] == "sin_coincidencia", rs
    try:
        for cid in (cid_pend, rs.json()["consulta_id"]):
            r = ver(api, tokens["agente1"], cid)
            assert get_habilitado(r, cid, "rostro") == [], cid
            assert (r.json()["habilitado"], r.json()["mensaje"]) == (False, None), cid
            p = avisar(api, tokens["agente1"], cid)
            assert problemas(p, "AVISO_NO_HABILITADO") == [], cid
            assert avisos_de(api, cid) == []
    finally:
        assert decidir(api, tokens["revisor1"], rid).estado == 200


@pytest.mark.parametrize("modo,codigo", [("error_500", "FUENTE_NO_DISPONIBLE"),
                                         ("malformada", "FUENTE_RESPUESTA_INVALIDA")])
def test_get_rostro_fuente_falla(api, tokens, modo, codigo):
    """§1.1 'Errores': la fuente de personas falla o responde fuera de contrato → 503
    FUENTE_NO_DISPONIBLE / 502 FUENTE_RESPUESTA_INVALIDA; nunca un mensaje con datos faltantes ni
    inventados (regla 7)."""
    cid = rostro_decidido(api, tokens, "confirmar")
    modo_fuente(api, modo)
    try:
        r = ver(api, tokens["agente1"], cid)
    finally:
        modo_fuente(api, "normal")
    assert problemas(r, codigo) == []
    assert "mensaje\": {" not in r.texto and "candidatos" not in r.texto
    assert avisos_de(api, cid) == []


@pytest.mark.disruptiva
def test_get_base_caida(api, tokens):
    """§1.1 'Errores': base caída → 503 SERVICIO_NO_DISPONIBLE. Restaura db y espera la API."""
    cid = placa(api, tokens["agente1"])
    d = api.compose("stop", "db")
    assert d.returncode == 0, d.stderr[-1000:]
    try:
        r = ver(api, tokens["agente1"], cid)
    finally:
        i = api.compose("start", "db")
        assert i.returncode == 0, f"NO SE PUDO VOLVER A INICIAR db: {i.stderr[-1000:]}"
        api.esperar_api()
    assert problemas(r, "SERVICIO_NO_DISPONIBLE") == []
    assert "habilitado" not in r.texto


# ===================================================== §1.2 POST: registrar el aviso simulado

@pytest.mark.parametrize("ubicacion", [True, False])
def test_post_placa_registra_un_aviso(api, tokens, ubicacion):
    """§1.2 'Habilitada y sin aviso': 201 {consulta_id, registrado_en ISO UTC con Z}; un solo
    AVISO_105_SIMULADO (§2). La consulta no cambia. Después, GET: habilitado false, registrado_en
    igual, mensaje sigue."""
    cid = placa(api, tokens["agente1"])
    antes = fila_consulta(api, cid)
    r = avisar(api, tokens["agente1"], cid, {"ubicacion_disponible": ubicacion})
    assert r.estado == 201, r
    assert cabeceras(r) == []
    d = r.json()
    assert set(d) == {"consulta_id", "registrado_en"} and d["consulta_id"] == cid, d
    assert d["registrado_en"].endswith("Z") and iso(d["registrado_en"]).utcoffset().total_seconds() == 0
    _evento_ok(api, cid, r, ubicacion, "placa")
    despues = fila_consulta(api, cid)
    assert {k: despues[k] for k in ("estado", "resultado", "tipo")} == \
        {k: antes[k] for k in ("estado", "resultado", "tipo")}, "el aviso cambió la consulta"
    g = ver(api, tokens["agente1"], cid)
    assert get_habilitado(g, cid, "placa") == []
    assert g.json()["habilitado"] is False
    assert iso(g.json()["registrado_en"]) == iso(d["registrado_en"])
    assert g.json()["mensaje"] == {"placa": PLACA_CON, "candidatos": None}


def test_post_rostro_registra_y_no_cambia_la_revision(api, tokens):
    """§1.2 con rostro confirmado: 201, evento con tipo 'rostro', y ni la consulta ni la revisión cambian."""
    cid = rostro_decidido(api, tokens, "confirmar")
    (rev_antes,) = filas(api, "revision", cid)
    cons_antes = fila_consulta(api, cid)
    r = avisar(api, tokens["agente1"], cid, {"ubicacion_disponible": False})
    assert r.estado == 201, r
    _evento_ok(api, cid, r, False, "rostro")
    (rev_despues,) = filas(api, "revision", cid)
    assert {k: rev_despues[k] for k in ("estado", "decision")} == {k: rev_antes[k] for k in ("estado", "decision")}
    assert fila_consulta(api, cid)["estado"] == cons_antes["estado"]
    g = ver(api, tokens["agente1"], cid)
    assert g.json()["habilitado"] is False and g.json()["registrado_en"]
    assert g.json()["mensaje"] and len(g.json()["mensaje"]["candidatos"]) == len(CANDIDATOS)


def _evento_ok(s, cid, r, ubicacion, tipo) -> None:
    """§2: un AVISO_105_SIMULADO con usuario, rol agente, consulta_id y parametros
    {ubicacion_disponible, tipo}; motivo, resultado, score y captura_id null; nunca coordenadas."""
    ev = s.eventos(r.traza)
    assert tipos(ev) == [EVENTO], ev
    e = ev[0]
    assert e["rol"] == "agente" and e["usuario_id"] and e["ocurrido_en"]
    assert str(e["consulta_id"]) == cid
    assert e["parametros"] == {"ubicacion_disponible": ubicacion, "tipo": tipo}, e["parametros"]
    for k in ("motivo", "resultado", "score", "captura_id"):
        assert e[k] is None, f"{k} = {e[k]!r}"
    assert not COORDENADAS.search(json.dumps(e["parametros"])), e["parametros"]
    assert len(avisos_de(s, cid)) == 1


def test_post_ya_registrado(api, tokens):
    """§1.2 'Ya tiene aviso': 409 AVISO_YA_REGISTRADO y nada nuevo en la bitácora."""
    cid = placa(api, tokens["agente1"])
    assert avisar(api, tokens["agente1"], cid).estado == 201
    r = avisar(api, tokens["agente1"], cid, {"ubicacion_disponible": False})
    assert problemas(r, "AVISO_YA_REGISTRADO") == []
    assert api.eventos(r.traza) == []
    assert len(avisos_de(api, cid)) == 1


@pytest.mark.parametrize("p", [PLACA_SIN, PLACA_NO_REG])
def test_post_no_habilitada(api, tokens, p):
    """§1.2 'No habilitada': 409 AVISO_NO_HABILITADO y nada en la bitácora."""
    cid = placa(api, tokens["agente1"], p)
    r = avisar(api, tokens["agente1"], cid)
    assert problemas(r, "AVISO_NO_HABILITADO") == []
    assert api.eventos(r.traza) == [] and avisos_de(api, cid) == []


def test_post_dos_a_la_vez(api, tokens):
    """§1.2 'Dos POST a la vez': exactamente un 201 y el otro 409 AVISO_YA_REGISTRADO; un evento."""
    cid = placa(api, tokens["agente1"])
    pet = {"metodo": "POST", "ruta": ruta(cid), "token": tokens["agente1"],
           "json": {"ubicacion_disponible": True}}
    rs = en_paralelo(api, [dict(pet), dict(pet)])
    estados = sorted(r.estado for r in rs)
    assert estados == [201, 409], [(r.estado, r.texto[:200]) for r in rs]
    perdedor = next(r for r in rs if r.estado == 409)
    assert problemas(perdedor, "AVISO_YA_REGISTRADO") == []
    assert len(avisos_de(api, cid)) == 1


@pytest.mark.parametrize("cuerpo", [
    {"ubicacion_disponible": "true"},
    {"ubicacion_disponible": 1},
    {"ubicacion_disponible": None},
    {},
    {"ubicacion_disponible": True, "latitud": -12.04637},
    {"ubicacion_disponible": True, "longitud": -77.04279},
    {"ubicacion_disponible": True, "x": 1},
    [True],
], ids=["texto", "numero", "null", "vacio", "latitud", "longitud", "otro-campo", "lista"])
def test_post_cuerpo_invalido(api, tokens, cuerpo):
    """§1.2: booleano estricto y cualquier otro campo se rechaza (decisión 3) → 422
    SOLICITUD_INVALIDA; nada registrado y la consulta sigue habilitada."""
    cid = placa(api, tokens["agente1"])
    r = avisar(api, tokens["agente1"], cid, cuerpo)
    assert problemas(r, "SOLICITUD_INVALIDA") == []
    assert api.eventos(r.traza) == [] and avisos_de(api, cid) == []
    assert ver(api, tokens["agente1"], cid).json()["habilitado"] is True


def test_post_cuerpo_no_json(api, tokens):
    """§1.2 'Cuerpo inválido': un cuerpo que no es JSON → 422 SOLICITUD_INVALIDA."""
    cid = placa(api, tokens["agente1"])
    r = api.pedir("POST", ruta(cid), token=tokens["agente1"], crudo=b"ubicacion_disponible=true",
                  cabeceras={"Content-Type": "application/json"})
    assert problemas(r, "SOLICITUD_INVALIDA") == []
    assert avisos_de(api, cid) == []


def test_post_bitacora_caida(api, tokens):
    """§1.2 'No se puede escribir la bitácora' (E8): 503 SERVICIO_NO_DISPONIBLE y NO queda aviso:
    con la bitácora de vuelta, la consulta sigue habilitada y el POST da 201."""
    cid = placa(api, tokens["agente1"])
    r = api.psql("revoke insert on bitacora from api_app;\n")
    assert r.returncode == 0, r.stderr
    try:
        p = avisar(api, tokens["agente1"], cid)
    finally:
        g = api.psql("grant insert on bitacora to api_app;\n")
        assert g.returncode == 0, f"NO SE PUDO RESTAURAR EL INSERT: {g.stderr}"
    assert problemas(p, "SERVICIO_NO_DISPONIBLE") == []
    g = ver(api, tokens["agente1"], cid)
    assert (g.json()["habilitado"], g.json()["registrado_en"]) == (True, None), "quedó un aviso"
    assert avisar(api, tokens["agente1"], cid).estado == 201


# ===================================================== §1 Quién: rol, consulta ajena, id

@pytest.mark.parametrize("usuario", ["revisor1", "supervisor1"])
def test_otro_rol(api, tokens, usuario):
    """§1 'Quién': otro rol → 403 SIN_PERMISO con ACCESO_DENEGADO, en GET y POST; nada registrado."""
    cid = placa(api, tokens["agente1"])
    for r in (ver(api, tokens[usuario], cid), avisar(api, tokens[usuario], cid)):
        assert problemas(r, "SIN_PERMISO") == [], usuario
        assert tipos(api.eventos(r.traza)) == ["ACCESO_DENEGADO"], usuario
    assert avisos_de(api, cid) == []


@pytest.mark.parametrize("caso", ["ajena", "inexistente", "no-uuid"])
def test_consulta_no_encontrada(api, tokens, caso):
    """§1 'Quién': consulta ajena, inexistente o id que no es UUID → 404 CONSULTA_NO_ENCONTRADA
    'La consulta no existe', en GET y POST; sin ACCESO_DENEGADO y sin aviso."""
    if caso == "ajena":
        cid = placa(api, tokens["agente2"])
    elif caso == "inexistente":
        cid = str(uuid.uuid4())
    else:
        cid = "no-es-un-uuid"
    for r in (ver(api, tokens["agente1"], cid), avisar(api, tokens["agente1"], cid)):
        assert problemas(r, "CONSULTA_NO_ENCONTRADA") == [], caso
        assert "ACCESO_DENEGADO" not in tipos(api.eventos(r.traza)), caso
    if caso == "ajena":
        assert avisos_de(api, cid) == []
        assert ver(api, tokens["agente2"], cid).json()["habilitado"] is True


@pytest.mark.parametrize("token", [None, "basura"], ids=["sin-token", "token-invalido"])
def test_sin_sesion(api, tokens, token):
    """Sin sesión → 401 NO_AUTENTICADO, en GET y POST."""
    cid = placa(api, tokens["agente1"])
    for r in (ver(api, token, cid), avisar(api, token, cid)):
        assert problemas(r, "NO_AUTENTICADO") == []
    assert avisos_de(api, cid) == []


# ===================================================== §2 Bitácora por la API

def test_bitacora_filtra_el_evento(api, tokens):
    """§2: GET /v1/bitacora acepta tipo=AVISO_105_SIMULADO; el registro trae consulta_id y
    parametros {ubicacion_disponible, tipo}, sin coordenadas."""
    cid = placa(api, tokens["agente1"])
    assert avisar(api, tokens["agente1"], cid, {"ubicacion_disponible": True}).estado == 201
    q = urlencode({"tipo": EVENTO, "usuario": "agente1", "limite": 100})
    r = api.pedir("GET", f"{RUTA_BITACORA}?{q}", token=tokens["supervisor1"])
    assert r.estado == 200, r
    regs = r.json()["registros"]
    assert regs and all(x["tipo_evento"] == EVENTO for x in regs), [x.get("tipo_evento") for x in regs]
    mio = [x for x in regs if x.get("consulta_id") == cid]
    assert len(mio) == 1, f"el aviso de {cid} no está en el filtro"
    assert mio[0]["parametros"] == {"ubicacion_disponible": True, "tipo": "placa"}, mio[0]["parametros"]
    for x in regs:
        assert not COORDENADAS.search(json.dumps(x.get("parametros"))), x
        assert x.get("score") is None and x.get("resultado") is None
