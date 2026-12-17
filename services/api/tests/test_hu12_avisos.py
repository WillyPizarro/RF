"""CONTRATO-HU-12 v1, parte 1. Ejecutar solo durante el turno de Compose local.

Los candidatos usan el doble de HU-05 y mosaicos sintéticos en memoria.
"""

from __future__ import annotations

import time
import uuid

import pytest

from ayudas_hu01 import firma_error, problemas_error, problemas_login_ok, tipos
from test_hu01_sesion import _me, _refresh
from test_hu06_revision import (
    _levantar, api, candidato, con_doble, decidir, eventos_de, filas, referencias, rev,
)

AUTO = {"X-Consulta-Automatica": "1"}
COLA = "/v1/revisiones"
ACCESOS = ("", "/captura", "/referencia/1")


def sesion(s, usuario, clave):
    r = s.login(usuario, clave)
    assert r.estado == 200, f"No se pudo preparar la sesión de {usuario}: {r.estado}"
    return r.json()


def comprobar_vencimiento(s, vencida, *posteriores):
    assert problemas_error(vencida, "SESION_VENCIDA") == []
    eventos = [e for r in (vencida, *posteriores) for e in s.eventos(r.traza)]
    assert tipos(eventos).count("SESION_VENCIDA") == 1
    assert [r.estado for r in posteriores] == [401] * len(posteriores)


@pytest.mark.parametrize(("usuario", "ruta"), [
    ("agente1", "/v1/consultas?tipo=rostro"),
    ("revisor1", COLA),
    ("supervisor1", "/v1/me"),
])
def test_solo_automaticas_vencen(config_corta, clave, usuario, ruta):
    s = config_corta
    login = sesion(s, usuario, clave)
    acceso = login["token_acceso"]
    peticion = {"metodo": "GET", "ruta": ruta, "token": acceso, "cabeceras": AUTO}
    ok, vencida, acceso_despues, renovacion_despues = s.lote([
        dict(peticion, esperar_s=7), dict(peticion, esperar_s=8),
        _me(acceso), _refresh(login["token_renovacion"], cabeceras=AUTO),
    ])
    assert ok.estado == 200
    comprobar_vencimiento(s, vencida, acceso_despues, renovacion_despues)


@pytest.mark.parametrize("cabeceras", [{}, {"X-Consulta-Automatica": "0"}],
                         ids=["sin-cabecera", "valor-distinto-de-1"])
def test_solo_la_solicitud_normal_reinicia_el_plazo(config_corta, clave, cabeceras):
    s = config_corta
    acceso = sesion(s, "supervisor1", clave)["token_acceso"]
    primera, normal, despues, vencida = s.lote([
        _me(acceso, cabeceras=AUTO, esperar_s=4),
        _me(acceso, cabeceras=cabeceras, esperar_s=5),
        _me(acceso, cabeceras=AUTO, esperar_s=7),
        _me(acceso, cabeceras=AUTO, esperar_s=8),
    ])
    assert [r.estado for r in (primera, normal, despues)] == [200, 200, 200]
    comprobar_vencimiento(s, vencida)


@pytest.mark.parametrize("cabeceras", [AUTO, {"X-Consulta-Automatica": "0"}],
                         ids=["automatica", "normal-con-otro-valor"])
def test_cabecera_en_refresh(config_corta, clave, cabeceras):
    s = config_corta
    login = sesion(s, "supervisor1", clave)
    (renovada,) = s.lote([_refresh(login["token_renovacion"], cabeceras=cabeceras, esperar_s=7)])
    assert renovada.estado == 200
    assert problemas_login_ok(renovada, "supervisor1", "supervisor", 120, 12) == []
    acceso = renovada.json()["token_acceso"]
    sirve, despues = s.lote([_me(acceso, cabeceras=AUTO), _me(acceso, cabeceras=AUTO, esperar_s=8)])
    assert sirve.estado == 200
    if cabeceras == AUTO:
        comprobar_vencimiento(s, despues)
    else:
        assert despues.estado == 200


def test_cabecera_no_altera_cuerpo_permisos_ni_bitacora(config_defecto):
    s = config_defecto
    acceso = s.token("agente1")
    for ruta, token, codigo, eventos in (
        ("/v1/me", acceso, None, []),
        (COLA, acceso, "SIN_PERMISO", ["ACCESO_DENEGADO"]),
        ("/v1/me", None, "NO_AUTENTICADO", []),
    ):
        normal, auto = s.lote([
            {"metodo": "GET", "ruta": ruta, "token": token, "cabeceras": c} for c in ({}, AUTO)
        ])
        assert firma_error(auto) == firma_error(normal)
        if codigo:
            assert problemas_error(auto, codigo) == []
        else:
            assert auto.estado == 200
        assert tipos(s.eventos(auto.traza)) == tipos(s.eventos(normal.traza))
        if eventos:
            assert tipos(s.eventos(auto.traza)) == eventos


@pytest.fixture
def crear_propia(rev, clave):
    """Crea la consulta como agente y obtiene un token nuevo tras el cambio de rol."""
    login = sesion(rev, "agente1", clave)
    uid = uuid.UUID(login["usuario"]["id"])
    otro_revisor = rev.token("revisor1")
    casos = []

    def crear():
        propia = candidato(rev, login["token_acceso"])
        casos.append(propia)
        cambio = rev.psql(f"update usuario_perfil set rol = 'revisor' where id = '{uid}';")
        assert cambio.returncode == 0, "No se pudo preparar el perfil de revisor"
        nuevo = sesion(rev, "agente1", clave)
        assert nuevo["usuario"]["rol"] == "revisor"
        assert nuevo["usuario"]["id"] == str(uid)
        return propia, nuevo["token_acceso"], otro_revisor

    try:
        yield crear
    finally:
        if casos:
            restaura = rev.psql(f"update usuario_perfil set rol = 'agente' where id = '{uid}';")
            assert restaura.returncode == 0, "No se pudo restaurar el perfil de agente"
        for cid, _, rid in casos:
            if filas(rev, "revision", cid)[0]["estado"] == "pendiente":
                assert decidir(rev, otro_revisor, rid).estado == 200


def sin_datos(r, codigo):
    tipo = r.cabecera("content-type") or ""
    assert tipo.split(";")[0] == "application/json", "La respuesta de error no es JSON"
    assert problemas_error(r, codigo) == []
    assert set(r.json()) == {"codigo", "mensaje", "id_traza"}


def denegada(s, r, cid):
    sin_datos(r, "SIN_PERMISO")
    ev = s.eventos(r.traza)
    assert tipos(ev) == ["ACCESO_DENEGADO"]
    assert str(ev[0]["consulta_id"]) == cid
    assert eventos_de(s, cid, "CAPTURA_VISTA") == []


def test_cola_excluye_solo_la_propia(rev, crear_propia):
    """§2: no incluye ninguna consulta propia, tampoco las anteriores; las demás siguen igual."""
    cid_ajena, _, rid_ajena = candidato(rev, rev.token("agente2"))
    _, _, rid_anterior = candidato(rev, rev.token("agente1"))
    try:
        (cid, _, rid), propio, otro = crear_propia()
        normal, automatica, cola_otro = rev.lote([
            {"metodo": "GET", "ruta": COLA, "token": propio},
            {"metodo": "GET", "ruta": COLA, "token": propio, "cabeceras": AUTO},
            {"metodo": "GET", "ruta": COLA, "token": otro},
        ])
        assert [r.estado for r in (normal, automatica, cola_otro)] == [200] * 3
        assert automatica.json() == normal.json()
        ajenas = normal.json()["revisiones"]
        todas = cola_otro.json()["revisiones"]
        propias = {fila["consulta_id"] for fila in rev.sql_json(
            "select id::text as consulta_id from consulta where agente_id = "
            f"(select agente_id from consulta where id::text = '{cid}')")}
        assert cid in propias and cid_ajena not in propias
        assert {rid, rid_anterior} <= {fila["revision_id"] for fila in todas}
        assert all(fila["consulta_id"] not in propias for fila in ajenas)
        assert any(fila["revision_id"] == rid_ajena for fila in ajenas)
        assert ajenas == [fila for fila in todas if fila["consulta_id"] not in propias]
        assert filas(rev, "revision", cid)[0]["estado"] == "pendiente"
    finally:
        for pendiente in (rid_ajena, rid_anterior):
            assert decidir(rev, rev.token("revisor1"), pendiente).estado == 200


@pytest.mark.parametrize("recurso", ACCESOS)
def test_consulta_propia_pendiente(rev, crear_propia, recurso):
    (cid, _, rid), propio, otro = crear_propia()
    ruta = f"{COLA}/{rid}{recurso}"
    denegada(rev, rev.pedir("GET", ruta, token=propio), cid)
    assert filas(rev, "revision", cid)[0]["estado"] == "pendiente"
    assert rev.pedir("GET", ruta, token=otro).estado == 200


def test_decision_propia_se_rechaza_y_otro_puede_decidir(rev, crear_propia):
    (cid, _, rid), propio, otro = crear_propia()
    denegada(rev, decidir(rev, propio, rid), cid)
    assert filas(rev, "revision", cid)[0]["estado"] == "pendiente"
    assert eventos_de(rev, cid, "DECISION_REVISION") == []
    assert decidir(rev, otro, rid).estado == 200


@pytest.mark.parametrize("estado", ["decidida", "vencida"])
def test_consulta_propia_se_rechaza_antes_de_mirar_el_estado(rev, con_doble, crear_propia, estado):
    s, override = con_doble
    corta = estado == "vencida"
    if corta:
        _levantar(s, override, {"CAPTURA_RETENCION_S": "6", "CAPTURA_PURGA_CADA_S": "2"})
    try:
        (cid, _, rid), propio, otro = crear_propia()
        if corta:
            limite = time.monotonic() + 30
            while time.monotonic() < limite and filas(s, "revision", cid)[0]["estado"] != estado:
                time.sleep(1)
        else:
            assert decidir(s, otro, rid).estado == 200
        assert filas(s, "revision", cid)[0]["estado"] == estado
        for recurso in ACCESOS:
            denegada(s, s.pedir("GET", f"{COLA}/{rid}{recurso}", token=propio), cid)
    finally:
        if corta:
            _levantar(s, override)


@pytest.mark.parametrize("recurso", ACCESOS)
def test_denegacion_propia_con_bitacora_caida(rev, crear_propia, recurso):
    (cid, _, rid), propio, _ = crear_propia()
    assert rev.psql("revoke insert on bitacora from api_app;").returncode == 0
    try:
        r = rev.pedir("GET", f"{COLA}/{rid}{recurso}", token=propio)
    finally:
        assert rev.psql("grant insert on bitacora to api_app;").returncode == 0
    sin_datos(r, "SERVICIO_NO_DISPONIBLE")
    assert eventos_de(rev, cid, "CAPTURA_VISTA", "DECISION_REVISION") == []
    assert filas(rev, "revision", cid)[0]["estado"] == "pendiente"
