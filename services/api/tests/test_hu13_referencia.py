"""HU-13 v1 §1–2 y §5, por HTTP contra Compose aislado y con galería sintética propia.

Ejecutar con --integracion en el turno del LEAD. SIM_FOTOS_ORIGEN debe apuntar
a la carpeta de fotos del proyecto de prueba, sin fotos previas de los tres
candidatos reservados por este módulo.
"""

from __future__ import annotations

import base64
import json
import ssl
import struct
import uuid
import zlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import pytest

from ayudas_hu01 import PALABRA_PROHIBIDA, problemas_error, tipos
from ayudas_hu03 import RUTA_PLACA, consulta
from ayudas_rostro import jpeg_sintetico
from red_interna import leer_env
from test_hu05_rostro import api, con_doble, fila_consulta, filas, iso, url_proxy
from test_hu06_revision import candidato, decidir, eventos_de
from test_hu09_aviso_105 import fuente_personas, modo_fuente, placa, tokens, ver

EVENTO = "REFERENCIA_VISTA"
NO_HABILITADA = "REFERENCIA_NO_HABILITADA"
MENSAJE_NO_HABILITADA = "Esta consulta no permite ver la foto de referencia"
PERSONAS = ("SIM-P-0001", "SIM-P-0002", "SIM-P-0003")


def png_sintetico():
    def bloque(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    return b"\x89PNG\r\n\x1a\n" + b"".join((
        bloque(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)),
        bloque(b"IDAT", zlib.compress(b"\x00\x40\x70\xa0")),
        bloque(b"IEND", b""),
    ))


@pytest.fixture(scope="module")
def galeria_hu13(con_doble):
    sistema, _ = con_doble
    origen = leer_env(sistema.env_base).get("SIM_FOTOS_ORIGEN")
    assert origen and Path(origen).is_dir(), "Configurar la galería aislada de HU-13"
    carpeta = Path(origen)
    assert not any(p.name.startswith(tuple(f"{x}__" for x in PERSONAS)) for p in carpeta.iterdir()), (
        "Usar una galería de prueba sin fotos previas de los candidatos de HU-13"
    )
    primeras = [
        (carpeta / f"{PERSONAS[0]}__1.jpg", jpeg_sintetico(71, "hu13-primera"), "image/jpeg"),
        (carpeta / f"{PERSONAS[1]}__1.png", png_sintetico(), "image/png"),
        (carpeta / f"{PERSONAS[2]}__1.jpg", jpeg_sintetico(73, "hu13-tercera"), "image/jpeg"),
    ]
    segunda = carpeta / f"{PERSONAS[0]}__2.jpg"
    creadas = []
    try:
        for archivo, contenido, _ in primeras + [(segunda, jpeg_sintetico(72, "hu13-segunda"), "image/jpeg")]:
            with archivo.open("xb") as salida:
                creadas.append(archivo)
                salida.write(contenido)
        yield primeras
    finally:
        for archivo in creadas:
            archivo.unlink(missing_ok=True)


def referencia(api, token, cid, orden=1):
    return api.pedir("GET", f"/v1/consultas/{cid}/referencia/{orden}", token=token)


def preparar(api, tokens, cantidad=1, decision=None, propietario="agente1"):
    cid, captura, rid = candidato(api, tokens[propietario], candidatos=[[PERSONAS[0], 0.83]])
    for orden, persona in enumerate(PERSONAS[1:cantidad], start=2):
        r = api.psql("insert into candidato (consulta_id, persona_ref_id, score, orden) "
                     f"values ('{uuid.UUID(cid)}', '{persona}', 0.70, {orden});")
        assert r.returncode == 0, r.stderr
    if decision is not None:
        r = decidir(api, tokens["revisor1"], rid, decision)
        assert r.estado == 200, r
    return cid, captura, rid


def verificar_imagen(r, contenido, tipo):
    assert r.estado == 200, r
    assert (r.cabecera("Content-Type") or "").split(";")[0] == tipo
    assert "no-store" in (r.cabecera("Cache-Control") or "").lower()
    assert r.cuerpo == contenido


def verificar_error(r, estado, codigo, mensaje=None):
    assert r.estado == estado, r
    assert (r.cabecera("Content-Type") or "").split(";")[0] == "application/json"
    cuerpo = r.json()  # JSON completo: también excluye bytes anexados de la foto.
    assert cuerpo["codigo"] == codigo
    assert cuerpo["id_traza"] == r.traza and r.traza
    assert isinstance(cuerpo["mensaje"], str) and cuerpo["mensaje"].strip()
    if mensaje is not None:
        assert cuerpo["mensaje"] == mensaje
    assert "resultado" not in cuerpo and PALABRA_PROHIBIDA not in r.texto.lower()


def sin_registro(api, r, cid):
    assert api.eventos(r.traza) == []
    assert eventos_de(api, cid, EVENTO) == []


@pytest.mark.parametrize("cantidad", [1, 2, 3])
def test_referencias_por_orden_y_un_registro_por_apertura(api, tokens, galeria_hu13, cantidad):
    cid, captura, rid = preparar(api, tokens, cantidad)
    for orden, (_, contenido, tipo) in enumerate(galeria_hu13[:cantidad], start=1):
        revisor = api.pedir("GET", f"/v1/revisiones/{rid}/referencia/{orden}", token=tokens["revisor1"])
        verificar_imagen(revisor, contenido, tipo)
        assert tipos(api.eventos(revisor.traza)) == []
    assert decidir(api, tokens["revisor1"], rid, "confirmar").estado == 200
    assert filas(api, "captura_pendiente", cid) == []
    agente_id = fila_consulta(api, cid)["agente_id"]
    antes = datetime.now(timezone.utc)
    aperturas = [*range(1, cantidad + 1), 1]
    for total, orden in enumerate(aperturas, start=1):
        _, contenido, tipo = galeria_hu13[orden - 1]
        r = referencia(api, tokens["agente1"], cid, orden)
        verificar_imagen(r, contenido, tipo)
        assert r.cuerpo != captura
        assert len(eventos_de(api, cid, EVENTO)) == total
        (evento,) = api.eventos(r.traza)
        assert evento["tipo_evento"] == EVENTO
        assert evento["usuario_id"] == agente_id and evento["rol"] == "agente"
        assert evento["consulta_id"] == cid and evento["parametros"] == {"orden": orden}
        assert antes.timestamp() - 5 <= iso(evento["ocurrido_en"]).timestamp()
        assert iso(evento["ocurrido_en"]).timestamp() <= datetime.now(timezone.utc).timestamp() + 5
        for campo in ("motivo", "resultado", "score", "captura_id"):
            assert campo in evento and evento[campo] is None


def test_vista_previa_sin_evento_y_filtro_bitacora(api, tokens, galeria_hu13):
    cid, _, _ = preparar(api, tokens, 2, "confirmar")
    vista = ver(api, tokens["agente1"], cid)
    assert vista.estado == 200, vista
    candidatos = vista.json()["mensaje"]["candidatos"]
    assert [c["orden"] for c in candidatos] == [1, 2]
    for c in candidatos:
        assert set(c) == {"orden", "codigo_requisitoria", "nombre"}
        assert c["codigo_requisitoria"] and c["nombre"]
    sin_registro(api, vista, cid)
    assert referencia(api, tokens["agente1"], cid, 1).estado == 200
    assert referencia(api, tokens["agente1"], cid, 2).estado == 200
    r = api.pedir("GET", f"/v1/bitacora?tipo={EVENTO}&limite=100", token=tokens["supervisor1"])
    assert r.estado == 200, r
    registros = r.json()["registros"]
    assert set(tipos(registros)) == {EVENTO}
    propios = [e for e in registros if e["consulta_id"] == cid]
    assert sorted(e["parametros"]["orden"] for e in propios) == [1, 2]
    for e in propios:
        assert e["usuario"] == "agente1" and e["rol"] == "agente"
        assert e["parametros"] in ({"orden": 1}, {"orden": 2})
        for campo in ("motivo", "resultado", "score", "captura_id"):
            assert campo in e and e[campo] is None
    fichas = fuente_personas(api)
    serializado = json.dumps([propios, eventos_de(api, cid, EVENTO)], ensure_ascii=False)
    for persona in PERSONAS[:2]:
        candidato_fuente = fichas[persona]
        for privado in (persona, candidato_fuente["codigo"],
                        candidato_fuente["nombres"], candidato_fuente["apellidos"]):
            assert privado not in serializado
    assert "/9j/" not in serializado and "iVBOR" not in serializado


@pytest.mark.parametrize("estado", ["pendiente", "descartar", "no_concluyente", "vencida", "placa"])
def test_estado_no_habilitado_precede_al_orden(api, tokens, estado):
    if estado == "placa":
        cid = placa(api, tokens["agente1"])
    else:
        decision = estado if estado in {"descartar", "no_concluyente"} else None
        cid, _, rid = preparar(api, tokens, decision=decision)
        if estado == "vencida":
            r = api.psql("begin; "
                         f"update revision set estado = 'vencida' where id = '{uuid.UUID(rid)}'; "
                         f"update consulta set estado = 'vencida' where id = '{uuid.UUID(cid)}'; "
                         f"delete from captura_pendiente where consulta_id = '{uuid.UUID(cid)}'; commit;")
            assert r.returncode == 0, r.stderr
    for orden in (1, 99):
        r = referencia(api, tokens["agente1"], cid, orden)
        verificar_error(r, 409, NO_HABILITADA, MENSAJE_NO_HABILITADA)
        sin_registro(api, r, cid)
    if estado == "pendiente":
        assert decidir(api, tokens["revisor1"], rid).estado == 200


@pytest.mark.parametrize("identificador", ["ajena", "inexistente", "sin-uuid"])
def test_consulta_no_encontrada_precede_al_estado_y_orden(api, tokens, identificador):
    if identificador == "ajena":
        cid = placa(api, tokens["agente2"])
    else:
        cid = str(uuid.uuid4()) if identificador == "inexistente" else identificador
    for orden in (1, 99):
        r = referencia(api, tokens["agente1"], cid, orden)
        verificar_error(r, 404, "CONSULTA_NO_ENCONTRADA")
        sin_registro(api, r, cid)


@pytest.mark.parametrize("usuario", ["revisor1", "supervisor1"])
def test_sin_permiso_precede_a_consulta_estado_y_orden(api, tokens, usuario):
    cid, _, _ = preparar(api, tokens, decision="confirmar")
    for ident, orden in ((cid, 1), ("sin-uuid", 99)):
        r = referencia(api, tokens[usuario], ident, orden)
        verificar_error(r, 403, "SIN_PERMISO")
        assert tipos(api.eventos(r.traza)) == ["ACCESO_DENEGADO"]
    assert eventos_de(api, cid, EVENTO) == []


@pytest.mark.parametrize("orden", [0, 2, 99])
def test_orden_ajeno_a_la_consulta(api, tokens, orden):
    cid, _, _ = preparar(api, tokens, decision="confirmar")
    r = referencia(api, tokens["agente1"], cid, orden)
    verificar_error(r, 404, "CANDIDATO_NO_ENCONTRADO")
    sin_registro(api, r, cid)


def test_bitacora_caida_impide_entregar_la_imagen(api, tokens, galeria_hu13):
    cid, _, _ = preparar(api, tokens, decision="confirmar")
    r = api.psql("revoke insert on bitacora from api_app;")
    assert r.returncode == 0, r.stderr
    try:
        respuesta = referencia(api, tokens["agente1"], cid)
    finally:
        r = api.psql("grant insert on bitacora to api_app;")
        assert r.returncode == 0, r.stderr
    verificar_error(respuesta, 503, "SERVICIO_NO_DISPONIBLE")
    _, contenido, tipo = galeria_hu13[0]
    assert contenido not in respuesta.cuerpo
    assert base64.b64encode(contenido) not in respuesta.cuerpo
    assert eventos_de(api, cid, EVENTO) == []
    verificar_imagen(referencia(api, tokens["agente1"], cid), contenido, tipo)
    assert len(eventos_de(api, cid, EVENTO)) == 1


@pytest.mark.parametrize("modo", ["error_500", "malformada", "sin_foto"])
def test_error_de_fuente_no_registra_apertura(api, tokens, galeria_hu13, modo):
    cid, _, _ = preparar(api, tokens, 3, "confirmar")
    archivo, contenido, tipo = galeria_hu13[2]
    if modo == "sin_foto":
        archivo.unlink()
    else:
        modo_fuente(api, modo)
    try:
        r = referencia(api, tokens["agente1"], cid, 3)
    finally:
        if modo == "sin_foto":
            archivo.write_bytes(contenido)
        else:
            modo_fuente(api, "normal")
    verificar_error(r, 503, "FUENTE_NO_DISPONIBLE")
    (evento,) = api.eventos(r.traza)
    assert evento["tipo_evento"] == "ERROR_FUENTE"
    assert evento["parametros"]["fuente"] == "requisitorias-personas"
    assert eventos_de(api, cid, EVENTO) == []
    verificar_imagen(referencia(api, tokens["agente1"], cid, 3), contenido, tipo)


def test_rutas_del_revisor_y_borrado_de_captura(api, tokens, galeria_hu13):
    cid, captura, rid = preparar(api, tokens, 2)
    revisor = tokens["revisor1"]
    ruta = f"/v1/revisiones/{rid}"
    cola = api.pedir("GET", "/v1/revisiones", token=revisor)
    assert cola.estado == 200 and rid in {r["revision_id"] for r in cola.json()["revisiones"]}
    detalle = api.pedir("GET", ruta, token=revisor)
    assert detalle.estado == 200 and detalle.json()["candidatos"] == [{"orden": 1}, {"orden": 2}]
    verificar_imagen(api.pedir("GET", ruta + "/captura", token=revisor), captura, "image/jpeg")
    assert len(eventos_de(api, cid, "CAPTURA_VISTA")) == 1
    assert decidir(api, revisor, rid, "confirmar").estado == 200
    assert filas(api, "captura_pendiente", cid) == []
    for imagen in ("captura", "referencia/1"):
        r = api.pedir("GET", f"{ruta}/{imagen}", token=revisor)
        assert problemas_error(r, "CAPTURA_ELIMINADA") == []
    cola = api.pedir("GET", "/v1/revisiones", token=revisor)
    assert cola.estado == 200 and rid not in {r["revision_id"] for r in cola.json()["revisiones"]}
    assert eventos_de(api, cid, EVENTO) == []
    _, contenido, tipo = galeria_hu13[0]
    verificar_imagen(referencia(api, tokens["agente1"], cid), contenido, tipo)


def test_logs_sin_imagen_ni_identificador_de_persona(api, tokens, galeria_hu13, url_proxy):
    desde = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cid, _, _ = preparar(api, tokens, 2, "confirmar")
    contexto = ssl.create_default_context()
    contexto.check_hostname, contexto.verify_mode = False, ssl.CERT_NONE  # CA del proxy local
    for orden, (_, contenido, _) in enumerate(galeria_hu13[:2], start=1):
        pedido = Request(f"{url_proxy.rstrip('/')}/v1/consultas/{cid}/referencia/{orden}",
                         headers={"Authorization": "Bearer " + tokens["agente1"]})
        with urlopen(pedido, timeout=15, context=contexto) as r:
            assert r.status == 200 and r.read() == contenido
    r = api.compose("logs", "--no-color", "--since", desde, "api", "proxy")
    assert r.returncode == 0, r.stderr
    logs = r.stdout + r.stderr
    for privado in (*PERSONAS[:2], "/9j/", "iVBOR", "hu13-primera"):
        assert privado not in logs


def test_api_no_completa_el_guion(api, tokens):
    r = api.pedir("POST", RUTA_PLACA, json=consulta("ABC123"), token=tokens["agente1"])
    verificar_error(r, 422, "PLACA_FORMATO_INVALIDO")
