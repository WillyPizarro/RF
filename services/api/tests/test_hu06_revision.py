"""CONTRATO-HU-06 v1.1 §1 a §4 y §6 — Revisión humana, de caja negra contra la API.

Los candidatos se crean con `POST /v1/consultas/rostro` y el **doble del motor** (el mismo
arranque que `test_hu05_rostro.py`: override de compose fuera del repositorio con `motor-doble` y
`MOTOR_URL`). La referencia de cada candidato es la primera foto de la persona en el simulador:
la prueba pone un JPEG generado (no un rostro) como `SIM-P-000N__1.jpg` en `SIM_FOTOS_ORIGEN`, si
no hay ya una, y lo borra al terminar.

Las solicitudes simultáneas (§3 "solo una gana") salen en paralelo desde dentro del contenedor
`api`, con hilos.

Solo anfitrión, con el compose arriba desde este worktree:
    pytest services/api/tests/test_hu06_revision.py --integracion
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

import pytest

from ayudas_hu01 import ERRORES, PALABRA_PROHIBIDA, problemas_error, tipos
from ayudas_rostro import jpeg_con_orden, jpeg_sintetico
from red_interna import _TRABAJADOR, URL_API, RespuestaApi, leer_env
from test_hu05_rostro import (  # noqa: F401  (fixtures y utilidades, sin pruebas)
    CANDIDATOS, _levantar, api, con_doble, consultar, doble, fila_consulta, filas, iso,
)

ERRORES.update({
    "DECISION_REQUERIDA": (422, "Elija una decisión"),
    "REVISION_NO_PENDIENTE": (409, None),
    "REVISION_NO_ENCONTRADA": (404, None),
    "CANDIDATO_NO_ENCONTRADO": (404, None),
    "CONSULTA_NO_ENCONTRADA": (404, None),
    "CAPTURA_ELIMINADA": (410, None),
})
MSG_MOTIVO_DECISION = "Escriba el motivo de su decisión"
MOTIVO_OK = "Comparación visual hecha con cuidado"
PERSONAS = ("SIM-P-0001", "SIM-P-0002", "SIM-P-0003")  # las de CANDIDATOS
CAMPOS_COLA = {"revision_id", "consulta_id", "creada_en", "vence_en", "agente", "motivo", "candidatos"}
CAMPOS_DETALLE = {"revision_id", "consulta_id", "estado", "creada_en", "vence_en", "agente", "motivo",
                  "candidatos"}


# ------------------------------------------------------------------------------- arranque

@pytest.fixture(scope="module")
def referencias(con_doble):
    """La primera foto de cada persona de CANDIDATOS en el simulador: la que haya, o un JPEG
    generado que se borra al terminar. Devuelve {persona_id: bytes}."""
    s, _ = con_doble
    ruta = leer_env(s.env_base).get("SIM_FOTOS_ORIGEN", "")
    if not ruta or not Path(ruta).is_dir():
        pytest.skip("SIM_FOTOS_ORIGEN no está definida: las referencias quedan NO VERIFICADO")
    origen = Path(ruta)
    creadas, fotos = [], {}
    for i, p in enumerate(PERSONAS):
        propias = sorted(f for f in origen.iterdir() if f.name.startswith(p + "__"))
        if propias:
            continue
        f = origen / f"{p}__1.jpg"
        f.write_bytes(jpeg_sintetico(40 + i, "hu06-ref-" + uuid.uuid4().hex))
        creadas.append(f)
    try:
        for p in PERSONAS:
            (r,) = s.lote([{"metodo": "GET", "url": f"http://simuladores:8001/personas/{p}"}])
            assert r.estado == 200 and r.json()["foto_ids"], r
            primera = r.json()["foto_ids"][0]
            (f,) = s.lote([{"metodo": "GET", "url": f"http://simuladores:8001/personas/{p}/fotos/{primera}"}])
            assert f.estado == 200, f
            fotos[p] = f.cuerpo
        yield fotos
    finally:
        for f in creadas:
            f.unlink(missing_ok=True)


@pytest.fixture
def rev(api, referencias):
    return api


@pytest.fixture
def tokens(rev):
    return {u: rev.token(u) for u in ("agente1", "agente2", "revisor1", "supervisor1")}


def candidato(s, token, candidatos=CANDIDATOS) -> tuple[str, bytes, str]:
    """Deja una consulta con candidato. Devuelve (consulta_id, jpeg enviado, revision_id)."""
    j = jpeg_con_orden(banda="candidato", candidatos=candidatos)
    r = consultar(s, token, j)
    assert r.estado == 200 and r.json()["resultado"] == "candidato", r
    cid = r.json()["consulta_id"]
    (fila,) = filas(s, "revision", cid)
    return cid, j, str(fila["id"])


def pedir(s, metodo, ruta, token, **kw) -> RespuestaApi:
    return s.pedir(metodo, ruta, token=token, **kw)


def decidir(s, token, rid, decision="descartar", motivo=MOTIVO_OK, **kw) -> RespuestaApi:
    cuerpo = {k: v for k, v in (("decision", decision), ("motivo", motivo)) if v is not None}
    return pedir(s, "POST", f"/v1/revisiones/{rid}/decision", token, json=cuerpo, **kw)


def en_paralelo(s, peticiones: list[dict]) -> list[RespuestaApi]:
    """Como `Sistema.lote`, pero todas a la vez (un hilo por petición, desde el contenedor de
    pruebas de la red interna; CONTRATO-API-JAVA §4.2)."""
    ps = []
    for p in peticiones:
        q = dict(p)
        q["url"] = URL_API + q.pop("ruta")
        ps.append(q)
    script = _TRABAJADOR.replace(
        "[una(p) for p in ps]",
        "list(__import__('concurrent.futures').futures.ThreadPoolExecutor(len(ps)).map(una, ps))")
    assert script != _TRABAJADOR, "no se pudo armar el trabajador en paralelo"
    r = s.en_red(script, entrada=json.dumps(ps), timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return [RespuestaApi(d) for d in json.loads(r.stdout)]


def eventos_de(s, cid: str, *tipos_evento: str) -> list[dict]:
    lista = ",".join(f"'{t}'" for t in tipos_evento)
    return s.sql_json(f"select * from bitacora where consulta_id::text = '{cid}' "
                      f"and tipo_evento in ({lista}) order by id")


def sin_score_ni_referencia(r) -> None:
    t = r.texto.lower()
    assert "score" not in t, "la respuesta trae score"
    for p in PERSONAS:
        assert p.lower() not in t, f"la respuesta trae datos de la referencia ({p})"
    assert PALABRA_PROHIBIDA not in t


# =========================================================== §1 Cola del revisor

def test_cola_y_detalle(rev, tokens):
    """§1 'Cola' y 'Detalle': 200 con los campos del contrato, solo pendientes, las más antiguas
    primero, sin score ni datos de la persona de referencia."""
    cid1, _, rid1 = candidato(rev, tokens["agente1"])
    cid2, _, rid2 = candidato(rev, tokens["agente1"], candidatos=CANDIDATOS[:1])
    r = pedir(rev, "GET", "/v1/revisiones", tokens["revisor1"])
    assert r.estado == 200, r
    cola = r.json()["revisiones"]
    assert set(r.json()) == {"revisiones"}
    for x in cola:
        assert set(x) == CAMPOS_COLA, set(x) ^ CAMPOS_COLA
        assert set(x["agente"]) == {"nombre"}
    ids = [x["revision_id"] for x in cola]
    assert rid1 in ids and rid2 in ids and ids.index(rid1) < ids.index(rid2), "no van las más antiguas primero"
    assert [iso(x["creada_en"]) for x in cola] == sorted(iso(x["creada_en"]) for x in cola)
    mia = next(x for x in cola if x["revision_id"] == rid1)
    assert mia["consulta_id"] == cid1 and mia["candidatos"] == len(CANDIDATOS)
    assert mia["motivo"]["codigo"] == "operativo"
    sin_score_ni_referencia(r)

    d = pedir(rev, "GET", f"/v1/revisiones/{rid1}", tokens["revisor1"])
    assert d.estado == 200, d
    assert set(d.json()) == CAMPOS_DETALLE, set(d.json()) ^ CAMPOS_DETALLE
    assert d.json()["estado"] == "pendiente"
    assert d.json()["candidatos"] == [{"orden": i} for i in range(1, len(CANDIDATOS) + 1)]
    sin_score_ni_referencia(d)
    for rid in (rid1, rid2):  # que no queden en la cola de las pruebas siguientes
        assert decidir(rev, tokens["revisor1"], rid).estado == 200


def test_revision_no_existe(rev, tokens):
    """§1 'No existe': 404 REVISION_NO_ENCONTRADA (también en las imágenes y la decisión)."""
    rid = str(uuid.uuid4())
    for metodo, ruta in (("GET", f"/v1/revisiones/{rid}"), ("GET", f"/v1/revisiones/{rid}/captura"),
                         ("GET", f"/v1/revisiones/{rid}/referencia/1")):
        assert problemas_error(pedir(rev, metodo, ruta, tokens["revisor1"]), "REVISION_NO_ENCONTRADA") == [], ruta
    assert problemas_error(decidir(rev, tokens["revisor1"], rid), "REVISION_NO_ENCONTRADA") == []


@pytest.mark.parametrize("usuario", ["agente1", "supervisor1"])
def test_rutas_del_revisor_para_otro_rol(rev, tokens, usuario):
    """§1, §2 y §3 'Otro rol': agente o supervisor → 403 SIN_PERMISO y ACCESO_DENEGADO, sin
    CAPTURA_VISTA ni decisión."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    for metodo, ruta, cuerpo in (
            ("GET", "/v1/revisiones", None), ("GET", f"/v1/revisiones/{rid}", None),
            ("GET", f"/v1/revisiones/{rid}/captura", None), ("GET", f"/v1/revisiones/{rid}/referencia/1", None),
            ("POST", f"/v1/revisiones/{rid}/decision", {"decision": "confirmar", "motivo": MOTIVO_OK})):
        kw = {"json": cuerpo} if cuerpo else {}
        r = pedir(rev, metodo, ruta, tokens[usuario], **kw)
        assert problemas_error(r, "SIN_PERMISO") == [], (usuario, ruta)
        assert tipos(rev.eventos(r.traza)) == ["ACCESO_DENEGADO"], (usuario, ruta)
    assert eventos_de(rev, cid, "CAPTURA_VISTA", "DECISION_REVISION") == []
    (fila,) = filas(rev, "revision", cid)
    assert fila["estado"] == "pendiente"
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


# =========================================================== §2 Imágenes

def test_captura_descifrada_y_vista_registrada(rev, tokens):
    """§2 'Captura' y 'Apertura registrada' (v1.1): 200 image/jpeg con los mismos bytes que mandó
    el agente y Cache-Control no-store; CADA apertura deja un CAPTURA_VISTA antes de responder,
    con el revisor, rol, consulta_id y captura_id, sin score ni imagen."""
    cid, j, rid = candidato(rev, tokens["agente1"])
    (cap,) = filas(rev, "captura_pendiente", cid)
    for vez in (1, 2):
        r = pedir(rev, "GET", f"/v1/revisiones/{rid}/captura", tokens["revisor1"])
        assert r.estado == 200, r
        assert (r.cabecera("Content-Type") or "").split(";")[0] == "image/jpeg"
        assert "no-store" in (r.cabecera("Cache-Control") or ""), r.cabeceras
        assert r.cuerpo == j, "la captura no es la que mandó el agente"
        ev = eventos_de(rev, cid, "CAPTURA_VISTA")
        assert len(ev) == vez, f"apertura {vez}: {len(ev)} CAPTURA_VISTA"
    for e in ev:
        assert e["rol"] == "revisor" and e["usuario_id"]
        assert str(e["captura_id"]) == str(cap["id"]) and str(e["consulta_id"]) == cid
        assert e["score"] is None
        assert "/9j/" not in json.dumps(e)
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


def test_referencia(rev, tokens, referencias):
    """§2 'Referencia': 200 image/jpeg o image/png con la primera foto de la persona del candidato
    `orden`, no-store; 'Orden fuera de rango' → 404 CANDIDATO_NO_ENCONTRADO. La referencia no deja
    CAPTURA_VISTA."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    orden_por_score = [p for p, _ in sorted(CANDIDATOS, key=lambda c: -c[1])]
    for orden, persona in enumerate(orden_por_score, start=1):
        r = pedir(rev, "GET", f"/v1/revisiones/{rid}/referencia/{orden}", tokens["revisor1"])
        assert r.estado == 200, (orden, r)
        assert (r.cabecera("Content-Type") or "").split(";")[0] in ("image/jpeg", "image/png")
        assert "no-store" in (r.cabecera("Cache-Control") or "")
        assert r.cuerpo == referencias[persona], f"orden {orden} no es la foto de {persona}"
    for fuera in (0, len(CANDIDATOS) + 1):
        r = pedir(rev, "GET", f"/v1/revisiones/{rid}/referencia/{fuera}", tokens["revisor1"])
        assert problemas_error(r, "CANDIDATO_NO_ENCONTRADO") == [], fuera
    assert eventos_de(rev, cid, "CAPTURA_VISTA") == []
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


def test_simulador_caido_para_la_referencia(rev, tokens):
    """§2 'Simulador caído': 503 FUENTE_NO_DISPONIBLE con ERROR_FUENTE (fuente =
    requisitorias-personas)."""
    _, _, rid = candidato(rev, tokens["agente1"])
    url = "http://simuladores:8001/control/modos/requisitorias-personas"
    (m,) = rev.lote([{"metodo": "PUT", "url": url, "json": {"modo": "error_500"}}])
    assert m.estado == 200, m
    try:
        r = pedir(rev, "GET", f"/v1/revisiones/{rid}/referencia/1", tokens["revisor1"])
    finally:
        rev.lote([{"metodo": "PUT", "url": url, "json": {"modo": "normal"}}])
    assert r.estado == 503 and r.json()["codigo"] == "FUENTE_NO_DISPONIBLE", r
    ev = rev.eventos(r.traza)
    assert tipos(ev) == ["ERROR_FUENTE"], ev
    assert (ev[0]["parametros"] or {}).get("fuente") == "requisitorias-personas"
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


@pytest.fixture
def sin_insert(rev):
    """REVOKE INSERT ON bitacora FROM api_app (como HU-07 §3), restaurado siempre."""
    r = rev.psql("revoke insert on bitacora from api_app;\n")
    assert r.returncode == 0, r.stderr
    try:
        yield rev
    finally:
        r = rev.psql("grant insert on bitacora to api_app;\n")
        assert r.returncode == 0, f"NO SE PUDO RESTAURAR EL INSERT: {r.stderr}"


def test_captura_fail_closed(rev, tokens):
    """§2 'Apertura registrada' (v1.1): si la bitácora no se puede escribir, 503
    SERVICIO_NO_DISPONIBLE y NO se entrega la imagen."""
    cid, j, rid = candidato(rev, tokens["agente1"])
    r = rev.psql("revoke insert on bitacora from api_app;\n")
    assert r.returncode == 0, r.stderr
    try:
        r = pedir(rev, "GET", f"/v1/revisiones/{rid}/captura", tokens["revisor1"])
    finally:
        g = rev.psql("grant insert on bitacora to api_app;\n")
        assert g.returncode == 0, f"NO SE PUDO RESTAURAR EL INSERT: {g.stderr}"
    assert problemas_error(r, "SERVICIO_NO_DISPONIBLE") == []
    assert j[:200] not in r.cuerpo and not r.cuerpo.startswith(b"\xFF\xD8"), "entregó la imagen"
    assert eventos_de(rev, cid, "CAPTURA_VISTA") == []
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


# =========================================================== §3 Decidir

@pytest.mark.parametrize("decision", ["confirmar", "descartar", "no_concluyente"])
def test_decision_valida(rev, tokens, decision):
    """§3 'Decisión válida': 200 {revision_id, decision, decidida_en}; revisión decidida con
    revisor, decisión y motivo; consulta revisada; captura borrada; DECISION_REVISION y
    CAPTURA_ELIMINADA (causa = decision)."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    (cap,) = filas(rev, "captura_pendiente", cid)
    motivo = "  " + MOTIVO_OK + "  "
    r = decidir(rev, tokens["revisor1"], rid, decision, motivo)
    assert r.estado == 200, r
    assert set(r.json()) == {"revision_id", "decision", "decidida_en"}, r.json()
    assert r.json()["revision_id"] == rid and r.json()["decision"] == decision
    (f,) = filas(rev, "revision", cid)
    assert (f["estado"], f["decision"]) == ("decidida", decision)
    assert f["revisor_id"] and (f["motivo_decision"] or "").strip() == MOTIVO_OK and f["decidida_en"]
    assert fila_consulta(rev, cid)["estado"] == "revisada"
    assert filas(rev, "captura_pendiente", cid) == [], "la captura no se borró"
    ev = eventos_de(rev, cid, "DECISION_REVISION", "CAPTURA_ELIMINADA")
    assert sorted(tipos(ev)) == ["CAPTURA_ELIMINADA", "DECISION_REVISION"], tipos(ev)
    d = next(e for e in ev if e["tipo_evento"] == "DECISION_REVISION")
    assert d["rol"] == "revisor" and (d["parametros"] or {}).get("decision") == decision
    assert MOTIVO_OK in json.dumps(d["motivo"], ensure_ascii=False)
    assert str(d["captura_id"]) == str(cap["id"])
    e = next(e for e in ev if e["tipo_evento"] == "CAPTURA_ELIMINADA")
    assert (e["parametros"] or {}).get("causa") == "decision" and str(e["captura_id"]) == str(cap["id"])


def _nada_cambio(rev, cid):
    (f,) = filas(rev, "revision", cid)
    assert f["estado"] == "pendiente" and not f.get("decision")
    assert len(filas(rev, "captura_pendiente", cid)) == 1, "la captura se borró"
    assert eventos_de(rev, cid, "DECISION_REVISION", "CAPTURA_ELIMINADA") == []


@pytest.mark.parametrize("motivo", [None, "", "corto", "   nueve    "], ids=["falta", "vacio", "5", "recortado"])
def test_sin_motivo(rev, tokens, motivo):
    """§3 'Sin motivo': 422 MOTIVO_REQUERIDO 'Escriba el motivo de su decisión'; no se guarda nada."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    r = decidir(rev, tokens["revisor1"], rid, "confirmar", motivo)
    assert problemas_error(r, "MOTIVO_REQUERIDO") == []
    assert r.json()["mensaje"] == MSG_MOTIVO_DECISION
    _nada_cambio(rev, cid)
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


@pytest.mark.parametrize("decision,motivo", [(None, MOTIVO_OK), ("aprobar", MOTIVO_OK), (None, None)],
                         ids=["falta", "otro-valor", "faltan-los-dos"])
def test_sin_decision(rev, tokens, decision, motivo):
    """§3 'Sin decisión' y 'Faltan los dos': 422 DECISION_REQUERIDA 'Elija una decisión'."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    r = decidir(rev, tokens["revisor1"], rid, decision, motivo)
    assert problemas_error(r, "DECISION_REQUERIDA") == []
    _nada_cambio(rev, cid)
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


def test_ya_decidida_y_410_en_las_imagenes(rev, tokens):
    """§3 'Ya decidida' → 409 REVISION_NO_PENDIENTE, sin cambios; §2 'Revisión no pendiente' →
    410 CAPTURA_ELIMINADA en las dos rutas, sin CAPTURA_VISTA; la decidida sale de la cola (§1)."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    assert decidir(rev, tokens["revisor1"], rid, "confirmar").estado == 200
    r = decidir(rev, tokens["revisor1"], rid, "descartar")
    assert problemas_error(r, "REVISION_NO_PENDIENTE") == []
    (f,) = filas(rev, "revision", cid)
    assert f["decision"] == "confirmar"
    for ruta in (f"/v1/revisiones/{rid}/captura", f"/v1/revisiones/{rid}/referencia/1"):
        assert problemas_error(pedir(rev, "GET", ruta, tokens["revisor1"]), "CAPTURA_ELIMINADA") == [], ruta
    assert eventos_de(rev, cid, "CAPTURA_VISTA") == []
    cola = pedir(rev, "GET", "/v1/revisiones", tokens["revisor1"]).json()["revisiones"]
    assert rid not in [x["revision_id"] for x in cola]


def test_decisiones_simultaneas_solo_una_gana(rev, tokens):
    """§3 'Ya decidida o vencida': con decisiones a la vez, SOLO UNA gana (200) y las demás
    reciben 409; un solo DECISION_REVISION y un solo CAPTURA_ELIMINADA."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    decisiones = ["confirmar", "descartar", "no_concluyente"] * 2
    rs = en_paralelo(rev, [{"metodo": "POST", "ruta": f"/v1/revisiones/{rid}/decision",
                            "json": {"decision": d, "motivo": MOTIVO_OK}, "token": tokens["revisor1"]}
                           for d in decisiones])
    estados = sorted(r.estado for r in rs)
    assert estados.count(200) == 1, estados
    assert all(e == 409 for e in estados if e != 200), estados
    ganadora = next(r for r in rs if r.estado == 200).json()["decision"]
    (f,) = filas(rev, "revision", cid)
    assert f["decision"] == ganadora
    ev = eventos_de(rev, cid, "DECISION_REVISION", "CAPTURA_ELIMINADA")
    assert sorted(tipos(ev)) == ["CAPTURA_ELIMINADA", "DECISION_REVISION"], tipos(ev)


def test_decision_con_bitacora_caida(tokens, sin_insert):
    """§3 'Bitácora caída': 503 SERVICIO_NO_DISPONIBLE; NO se guarda la decisión y la captura NO
    se borra."""
    rev = sin_insert
    rev.psql("grant insert on bitacora to api_app;\n")  # el candidato necesita la bitácora
    cid, _, rid = candidato(rev, tokens["agente1"])
    rev.psql("revoke insert on bitacora from api_app;\n")
    r = decidir(rev, tokens["revisor1"], rid, "confirmar")
    assert problemas_error(r, "SERVICIO_NO_DISPONIBLE") == []
    (f,) = filas(rev, "revision", cid)
    assert f["estado"] == "pendiente" and not f.get("decision")
    assert len(filas(rev, "captura_pendiente", cid)) == 1
    rev.psql("grant insert on bitacora to api_app;\n")
    assert decidir(rev, tokens["revisor1"], rid).estado == 200


# =========================================================== §4 Lo que ve el agente

def test_lo_que_ve_el_agente(rev, tokens):
    """§4: la lista trae solo las propias con resultado inicial candidato, las más nuevas
    primero; pendiente → revisada con la decisión, sin el motivo ni el nombre del revisor; la
    ajena → 404 CONSULTA_NO_ENCONTRADA; nada de score, candidatos ni imagen."""
    a1 = tokens["agente1"]
    cid1, _, rid1 = candidato(rev, a1)
    cid2, _, _ = candidato(rev, a1)
    sin = consultar(rev, a1, jpeg_con_orden(banda="sin_coincidencia")).json()["consulta_id"]
    ajena, _, rid_ajena = candidato(rev, tokens["agente2"])

    r = pedir(rev, "GET", "/v1/consultas?tipo=rostro", a1)
    assert r.estado == 200, r
    lista = r.json()["consultas"]
    for x in lista:
        assert set(x) == {"consulta_id", "consultado_en", "estado", "revision"}, set(x)
        assert set(x["revision"]) == {"estado", "decision", "decidida_en"}, x["revision"]  # v1.2
    ids = [x["consulta_id"] for x in lista]
    assert cid1 in ids and cid2 in ids and sin not in ids and ajena not in ids
    assert ids.index(cid2) < ids.index(cid1), "no van las más nuevas primero"
    mia = next(x for x in lista if x["consulta_id"] == cid1)
    assert (mia["estado"], mia["revision"]) == ("pendiente_revision",
                                              {"estado": "pendiente", "decision": None, "decidida_en": None})

    assert decidir(rev, tokens["revisor1"], rid1, "no_concluyente").estado == 200
    d = pedir(rev, "GET", f"/v1/consultas/{cid1}", a1)
    assert d.estado == 200, d
    assert d.json()["estado"] == "revisada" and d.json()["revision"]["decision"] == "no_concluyente"
    iso(d.json()["revision"]["decidida_en"])  # v1.2: la hora de la decisión, dentro de revision
    en_lista = next(x for x in pedir(rev, "GET", "/v1/consultas?tipo=rostro", a1).json()["consultas"]
                    if x["consulta_id"] == cid1)
    assert en_lista["revision"]["decidida_en"] == d.json()["revision"]["decidida_en"]
    for prohibido in (MOTIVO_OK.lower(), "revisor1", "score", "candidatos", "/9j/"):
        assert prohibido not in d.texto.lower(), f"el agente ve {prohibido!r}"
    for x in (r, d):
        assert "score" not in x.texto.lower() and "/9j/" not in x.texto

    assert problemas_error(pedir(rev, "GET", f"/v1/consultas/{ajena}", a1), "CONSULTA_NO_ENCONTRADA") == []
    assert problemas_error(pedir(rev, "GET", f"/v1/consultas/{uuid.uuid4()}", a1), "CONSULTA_NO_ENCONTRADA") == []
    for rid in (rid_ajena,):
        decidir(rev, tokens["revisor1"], rid)
    for cid in (cid2,):
        (f,) = filas(rev, "revision", cid)
        decidir(rev, tokens["revisor1"], str(f["id"]))


@pytest.mark.parametrize("usuario", ["revisor1", "supervisor1"])
def test_rutas_del_agente_para_otro_rol(rev, tokens, usuario):
    """§4 'Otro rol': revisor o supervisor → 403 SIN_PERMISO y ACCESO_DENEGADO."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    for ruta in ("/v1/consultas?tipo=rostro", f"/v1/consultas/{cid}"):
        r = pedir(rev, "GET", ruta, tokens[usuario])
        assert problemas_error(r, "SIN_PERMISO") == [], ruta
        assert tipos(rev.eventos(r.traza)) == ["ACCESO_DENEGADO"]
    decidir(rev, tokens["revisor1"], rid)


# =========================================================== §6 Bitácora

def test_bitacora_de_la_revision(rev, tokens):
    """§6 'Decisión', 'Borrado' y 'Apertura': DECISION_REVISION, CAPTURA_ELIMINADA y CAPTURA_VISTA
    en GET /v1/bitacora, con el revisor, el consulta_id y score null; ninguno con la imagen."""
    cid, _, rid = candidato(rev, tokens["agente1"])
    assert pedir(rev, "GET", f"/v1/revisiones/{rid}/captura", tokens["revisor1"]).estado == 200
    assert decidir(rev, tokens["revisor1"], rid, "confirmar").estado == 200
    vistos = {}
    for tipo in ("CAPTURA_VISTA", "DECISION_REVISION", "CAPTURA_ELIMINADA"):
        r = pedir(rev, "GET", f"/v1/bitacora?tipo={tipo}&limite=100", tokens["supervisor1"])
        assert r.estado == 200, r
        regs = [x for x in r.json()["registros"] if str(x["consulta_id"]) == cid]
        assert regs, f"{tipo} no aparece en GET /v1/bitacora"
        for x in regs:
            assert x["score"] is None
            assert "/9j/" not in json.dumps(x)
        vistos[tipo] = regs[0]
    for tipo in ("CAPTURA_VISTA", "DECISION_REVISION"):
        assert vistos[tipo]["usuario"] == "revisor1" and vistos[tipo]["rol"] == "revisor", vistos[tipo]
    assert (vistos["DECISION_REVISION"]["parametros"] or {}).get("decision") == "confirmar"
    assert (vistos["CAPTURA_ELIMINADA"]["parametros"] or {}).get("causa") == "decision"


def test_logs_sin_imagenes(con_doble, rev, tokens):
    """§2 'Nada en los logs': después de abrir la captura y la referencia, ningún log de api ni
    proxy tiene una imagen en base64 (`/9j/`, `iVBOR`)."""
    s, _ = con_doble
    desde = s.ahora_docker()
    time.sleep(1)
    _, _, rid = candidato(rev, tokens["agente1"])
    pedir(rev, "GET", f"/v1/revisiones/{rid}/captura", tokens["revisor1"])
    pedir(rev, "GET", f"/v1/revisiones/{rid}/referencia/1", tokens["revisor1"])
    decidir(rev, tokens["revisor1"], rid)
    r = s.compose("logs", "--no-color", "--since", desde, "api", "proxy")
    assert r.returncode == 0, r.stderr[-1000:]
    logs = r.stdout + r.stderr
    assert "/9j/" not in logs and "iVBOR" not in logs


# =========================================================== Vencida (recrea api)

def test_vencida_no_aparece_y_el_agente_la_ve(con_doble, referencias):
    """§1 'La vencida no aparece', §2 'Revisión no pendiente' (410) y §4 'Vencida', con
    CAPTURA_RETENCION_S=6 y CAPTURA_PURGA_CADA_S=2."""
    s, override = con_doble
    _levantar(s, override, {"CAPTURA_RETENCION_S": "6", "CAPTURA_PURGA_CADA_S": "2"})
    try:
        a1, r1 = s.token("agente1"), s.token("revisor1")
        cid, _, rid = candidato(s, a1)
        limite = time.monotonic() + 30
        while time.monotonic() < limite and filas(s, "captura_pendiente", cid):
            time.sleep(1)
        assert filas(s, "captura_pendiente", cid) == []
        cola = pedir(s, "GET", "/v1/revisiones", r1).json()["revisiones"]
        assert rid not in [x["revision_id"] for x in cola]
        assert problemas_error(pedir(s, "GET", f"/v1/revisiones/{rid}/captura", r1), "CAPTURA_ELIMINADA") == []
        assert problemas_error(decidir(s, r1, rid), "REVISION_NO_PENDIENTE") == []
        d = pedir(s, "GET", f"/v1/consultas/{cid}", a1).json()
        assert d["estado"] == "vencida" and d["revision"]["estado"] == "vencida", d
        assert d["revision"]["decidida_en"] is None, d  # v1.2: null si venció
    finally:
        _levantar(s, override)
