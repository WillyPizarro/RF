"""CONTRATO-HU-05 v1.3 §1 (consultar rostro), §2 (errores del motor), §4 (retención) y §8 (logs y
palabra prohibida), contra la API con el **doble del motor** (§3 "Reemplazable").

La API se recrea con un override de compose (fuera del repositorio, `ayudas_rostro.override_compose`)
que agrega `motor-doble` a la red interna y pone `MOTOR_URL=http://motor-doble:8002`. Los pedidos
salen desde dentro del contenedor `api` (`red_interna.Sistema`). Al terminar, `api` vuelve a
`infra/.env` sin el override y el doble se borra.

Las bandas las decide la orden que va en el JPEG (`motor_doble.py`), así que estas pruebas **no
dependen de los umbrales ni de rostros**: los recortes son mosaicos de grises.

Nombres de columnas que no fija el contrato (se toman del TDD, "Modelo de datos"):
`candidato.consulta_id`, `revision.consulta_id`, `captura_pendiente.consulta_id` y
`consulta.creada_en`. Si el DEV usa otros, el rojo lo dice y se arbitra.

Solo anfitrión, con el compose arriba **desde este worktree** y la API del DEV:
    pytest services/api/tests/test_hu05_rostro.py --integracion
"""

from __future__ import annotations

import base64
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

import pytest

from ayudas_hu01 import PALABRA_PROHIBIDA, problemas_error, tipos
from ayudas_hu03 import MSG_OTRO_CORTO, MSG_SIN_MOTIVO
from ayudas_rostro import (
    MAX_CAPTURA, MENSAJES_RECHAZO, SERVICIO_DOBLE, Doble, jpeg_con_orden, jpeg_de_tamano,
    jpeg_mayor_que, nueva_id, override_compose, pedido_rostro,
)
from red_interna import leer_env

PNG_CON_NOMBRE_JPG = b"\x89PNG\r\n\x1a\n" + b"\0" * 64
CANDIDATOS = [["SIM-P-0002", 0.71], ["SIM-P-0001", 0.83], ["SIM-P-0003", 0.69]]


# ----------------------------------------------------------------------------- arranque

def _compose_con_doble(s, env: Path, override: Path, *args: str, timeout: float = 600):
    return subprocess.run(s._base(env) + ["-f", str(override)] + list(args), cwd=s.raiz,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def _levantar(s, override: Path, overrides_env: dict[str, str] | None = None) -> None:
    env = s.env_base
    if overrides_env:
        valores = leer_env(s.env_base)
        valores.update(overrides_env)
        env = Path(tempfile.mkdtemp(prefix="tester-hu05-")) / "env"
        env.write_text("".join(f"{k}={v}\n" for k, v in valores.items()), encoding="utf-8")
    r = _compose_con_doble(s, env, override, "up", "-d", "--no-deps", "--force-recreate",
                           SERVICIO_DOBLE, "api")
    assert r.returncode == 0, f"no se pudo levantar api con el doble:\n{r.stderr[-2000:]}"
    s.esperar_api()


def _bajar(s, override: Path) -> None:
    """Vuelve api a infra/.env sin el override y borra el doble."""
    r = s.compose("up", "-d", "--no-deps", "--force-recreate", "api", env=s.env_base)
    _compose_con_doble(s, s.env_base, override, "rm", "-sf", SERVICIO_DOBLE)
    s.env_actual, s.overrides_actuales = s.env_base, {}
    assert r.returncode == 0, f"NO SE PUDO RESTAURAR api:\n{r.stderr[-2000:]}"
    s.esperar_api()


@pytest.fixture(scope="module")
def con_doble(sistema):
    sistema.configurar({})
    override = override_compose(Path(tempfile.mkdtemp(prefix="tester-hu05-")) / "override.yml")
    _levantar(sistema, override)
    try:
        yield sistema, override
    finally:
        _bajar(sistema, override)


@pytest.fixture
def api(con_doble):
    s, _ = con_doble
    doble = Doble(s)
    doble.estado("listo")
    yield s
    doble.estado("listo")


@pytest.fixture
def doble(api) -> Doble:
    return Doble(api)


@pytest.fixture
def agente(api) -> str:
    return api.token("agente1")


# ----------------------------------------------------------------------------- utilidades

def consultar(s, token, captura, motivo="operativo", texto=None, **kw):
    return s.lote([pedido_rostro(token, captura, motivo, texto, **kw)])[0]


def filas(s, tabla: str, consulta_id: str) -> list[dict]:
    return s.sql_json(f"select * from {tabla} where consulta_id::text = '{consulta_id}'")


def fila_consulta(s, consulta_id: str) -> dict:
    (f,) = s.sql_json(f"select * from consulta where id::text = '{consulta_id}'")
    return f


def iso(t: str) -> datetime:
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def problemas_resultado(r, resultado: str, estado: str, motivo: str = "operativo") -> list[str]:
    p: list[str] = []
    if r.estado != 200:
        return [f"estado {r.estado}: {r.texto[:300]}"]
    d = r.json()
    esperadas = {"consulta_id", "resultado", "estado", "motivo", "consultado_en"}
    if resultado == "captura_rechazada":
        esperadas.add("rechazo")
    if set(d) != esperadas:
        p.append(f"claves {sorted(d)}; se esperaban {sorted(esperadas)}")
    if d.get("resultado") != resultado:
        p.append(f"resultado {d.get('resultado')!r}, se esperaba {resultado!r}")
    if d.get("estado") != estado:
        p.append(f"estado {d.get('estado')!r}, se esperaba {estado!r}")
    if (d.get("motivo") or {}).get("codigo") != motivo:
        p.append(f"motivo {d.get('motivo')!r}")
    try:
        assert iso(d["consultado_en"]).utcoffset().total_seconds() == 0
    except Exception:  # noqa: BLE001
        p.append(f"consultado_en no es ISO 8601 UTC: {d.get('consultado_en')!r}")
    texto = r.texto.lower()
    for prohibido in ("score", "persona_id", "sin_requisitoria", "sin requisitoria", PALABRA_PROHIBIDA):
        if prohibido in texto:
            p.append(f"la respuesta contiene {prohibido!r}")
    return p


def sin_filas_de_candidato(s, consulta_id: str) -> None:
    for tabla in ("candidato", "revision", "captura_pendiente"):
        assert filas(s, tabla, consulta_id) == [], f"quedó una fila en {tabla}"


def un_evento(s, r, tipo: str) -> dict:
    ev = s.eventos(r.traza)
    assert tipos(ev) == [tipo], ev
    return ev[0]


# =========================================================== §1 Consultar rostro (API)

def test_posible_coincidencia(api, agente):
    """§1 'Posible coincidencia' (Gherkin 1): 200 sin score ni datos del candidato; consulta
    candidato/pendiente_revision; 1 a 3 candidatos en orden de score; una revisión pendiente
    que vence a CAPTURA_RETENCION_S; una captura cifrada; CONSULTA_ROSTRO con score, versiones,
    captura_id y consulta_id."""
    j = jpeg_con_orden(banda="candidato", candidatos=CANDIDATOS)
    r = consultar(api, agente, j)
    assert problemas_resultado(r, "candidato", "pendiente_revision") == []
    cid = r.json()["consulta_id"]

    f = fila_consulta(api, cid)
    assert (f["tipo"], f["resultado"], f["estado"]) == ("rostro", "candidato", "pendiente_revision")
    assert (f["version_modelo"], f["version_umbral"]) == ("doble-tester+sin-modelo", "doble-tester"), "v1.6: versiones en consulta"
    cands = filas(api, "candidato", cid)
    assert 1 <= len(cands) <= 3
    assert [c["score"] for c in sorted(cands, key=lambda c: c.get("orden", 0))] == \
        sorted((c["score"] for c in cands), reverse=True), "candidatos fuera de orden de score"
    assert {c["persona_ref_id"] for c in cands} <= {p for p, _ in CANDIDATOS}

    (rev,) = filas(api, "revision", cid)
    assert rev["estado"] == "pendiente"
    retencion = float(leer_env(api.env_base).get("CAPTURA_RETENCION_S", "86400"))
    dif = (iso(rev["vence_en"]) - iso(r.json()["consultado_en"])).total_seconds()
    assert abs(dif - retencion) <= 5, f"vence_en - consultado_en = {dif} s (se esperaban {retencion})"

    (cap,) = filas(api, "captura_pendiente", cid)
    e = un_evento(api, r, "CONSULTA_ROSTRO")
    assert e["resultado"] == "candidato"
    assert float(e["score"]) == pytest.approx(0.83)
    assert e["version_modelo"] == "doble-tester+sin-modelo"
    assert e["version_umbral"] == "doble-tester"
    assert str(e["consulta_id"]) == cid
    assert e["captura_id"] and str(e["captura_id"]) == str(cap["id"])


@pytest.mark.parametrize("banda,score", [("no_concluyente", 0.31), ("sin_coincidencia", 0.04)])
def test_no_concluyente_y_sin_coincidencia(api, agente, banda, score):
    """§1 'No concluyente' (Gherkin 3) y 'Sin coincidencia' (Gherkin 4): completada, sin filas
    de candidato, revisión ni captura; CONSULTA_ROSTRO con el score; nunca 'sin requisitoria'."""
    r = consultar(api, agente, jpeg_con_orden(banda=banda, score_max=score))
    assert problemas_resultado(r, banda, "completada") == []
    cid = r.json()["consulta_id"]
    sin_filas_de_candidato(api, cid)
    f = fila_consulta(api, cid)
    assert (f["tipo"], f["resultado"], f["estado"]) == ("rostro", banda, "completada")
    assert (f["version_modelo"], f["version_umbral"]) == ("doble-tester+sin-modelo", "doble-tester"), "v1.6: versiones en consulta"
    e = un_evento(api, r, "CONSULTA_ROSTRO")
    assert e["resultado"] == banda and float(e["score"]) == pytest.approx(score)
    assert (e["version_modelo"], e["version_umbral"]) == ("doble-tester+sin-modelo", "doble-tester"), "v1.6: versiones en CONSULTA_ROSTRO"
    assert not e.get("captura_id")


@pytest.mark.parametrize("codigo", list(MENSAJES_RECHAZO))
def test_rechazada_en_el_servidor(api, agente, doble, codigo):
    """§1 'Rechazada en el servidor' (Gherkin 2, decisión 3): 200 captura_rechazada con
    rechazo {codigo, mensaje de §6}; no se compara (ninguna banda, ninguna fila);
    CAPTURA_RECHAZADA con parametros.rechazo y sin score. El orden entre /calidad y /comparar
    lo decide el DEV ('Fuera del contrato'): si llama a /comparar, el doble responde 422
    CAPTURA_NO_COMPARABLE y no compara."""
    ident = nueva_id()
    r = consultar(api, agente, jpeg_con_orden(id=ident, calidad=codigo, banda="candidato"))
    assert problemas_resultado(r, "captura_rechazada", "completada") == []
    assert r.json()["rechazo"] == {"codigo": codigo, "mensaje": MENSAJES_RECHAZO[codigo]}
    cid = r.json()["consulta_id"]
    sin_filas_de_candidato(api, cid)
    e = un_evento(api, r, "CAPTURA_RECHAZADA")
    assert (e["parametros"] or {}).get("rechazo") == codigo
    assert e.get("score") is None
    assert e["version_modelo"] == "doble-tester+sin-modelo", "v1.6: CAPTURA_RECHAZADA con el version_modelo de /calidad"
    assert e["version_umbral"] is None, "v1.6: CAPTURA_RECHAZADA con version_umbral null"
    assert doble.llamadas(ident) >= 1


def _sin_llamar_ni_registrar(api, doble, r, ident):
    assert doble.llamadas(ident) == 0, "la API llamó al motor"
    assert api.eventos(r.traza) == [], "quedó un evento"


@pytest.mark.parametrize("motivo", [None, "", "inventado"], ids=["falta", "vacio", "fuera-del-catalogo"])
def test_sin_motivo(api, agente, doble, motivo):
    """§1 'Sin motivo' (regla 2): 422 MOTIVO_REQUERIDO 'Indique el motivo de la consulta'; no
    llama al motor; sin evento."""
    ident = nueva_id()
    r = consultar(api, agente, jpeg_con_orden(id=ident, banda="candidato"), motivo=motivo)
    assert problemas_error(r, "MOTIVO_REQUERIDO") == []
    assert r.json()["mensaje"] == MSG_SIN_MOTIVO
    _sin_llamar_ni_registrar(api, doble, r, ident)


@pytest.mark.parametrize("texto", [None, "", "corto", "  nueve    "], ids=["sin-texto", "vacio", "5", "recortado-5"])
def test_otro_corto(api, agente, doble, texto):
    """§1 '"Otro" corto': 422 MOTIVO_REQUERIDO 'Describa el motivo (mínimo 10 caracteres)'
    (recortado); no llama al motor."""
    ident = nueva_id()
    r = consultar(api, agente, jpeg_con_orden(id=ident), motivo="otro", texto=texto)
    assert problemas_error(r, "MOTIVO_REQUERIDO") == []
    assert r.json()["mensaje"] == MSG_OTRO_CORTO
    _sin_llamar_ni_registrar(api, doble, r, ident)


def test_otro_con_texto_suficiente(api, agente):
    """§1 y ADR-0011: 'otro' con 10 caracteres o más pasa, y el motivo vuelve en la respuesta."""
    texto = "Persona en control de prueba"
    r = consultar(api, agente, jpeg_con_orden(banda="sin_coincidencia"), motivo="otro", texto=texto)
    assert problemas_resultado(r, "sin_coincidencia", "completada", motivo="otro") == []
    assert r.json()["motivo"]["texto"] == texto


@pytest.mark.parametrize("caso", ["sin-captura", "vacia", "png-con-nombre-jpg", "texto"])
def test_captura_ausente_o_no_jpeg(api, agente, doble, caso):
    """§1 'Captura ausente o no JPEG' (decisión 4): se mira el contenido, no el nombre →
    422 SOLICITUD_INVALIDA; no llama al motor; sin evento."""
    ident = nueva_id()
    captura = {"sin-captura": None, "vacia": b"", "png-con-nombre-jpg": PNG_CON_NOMBRE_JPG,
               "texto": ("doble:" + ident).encode()}[caso]
    r = consultar(api, agente, captura)
    assert problemas_error(r, "SOLICITUD_INVALIDA") == []
    _sin_llamar_ni_registrar(api, doble, r, ident)


def test_captura_grande(api, agente, doble):
    """§1 'Captura grande': más de CAPTURA_MAX_BYTES → 413 CAPTURA_DEMASIADO_GRANDE 'La captura
    es demasiado grande'; no llama al motor. (Por la red interna, sin NGINX: lo corta la API.)"""
    ident = nueva_id()
    j = jpeg_mayor_que(MAX_CAPTURA, id=ident)
    r = consultar(api, agente, j)
    assert problemas_error(r, "CAPTURA_DEMASIADO_GRANDE") == []
    _sin_llamar_ni_registrar(api, doble, r, ident)


def test_captura_justo_en_el_limite_pasa(api, agente):
    """§1 y decisión 4: exactamente CAPTURA_MAX_BYTES (1 048 576) se acepta; el límite es
    'más de 1 MB'."""
    j = jpeg_de_tamano(MAX_CAPTURA, banda="sin_coincidencia")
    r = consultar(api, agente, j)
    assert problemas_resultado(r, "sin_coincidencia", "completada") == []


def _por_el_proxy(url_base: str, token: str, captura: bytes):
    """POST /v1/consultas/rostro por NGINX (TLS de la CA local, sin verificar)."""
    import http.client
    import json as _json
    import ssl
    from urllib.parse import urlparse

    from ayudas_rostro import multipart
    cuerpo, tipo = multipart({"motivo_codigo": "operativo"}, captura)
    u = urlparse(url_base)
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    c = http.client.HTTPSConnection(u.hostname, u.port or 443, context=ctx, timeout=30)
    try:
        c.request("POST", "/v1/consultas/rostro", body=cuerpo,
                  headers={"Content-Type": tipo, "Authorization": "Bearer " + token})
        r = c.getresponse()
        datos = r.read()
    finally:
        c.close()
    try:
        return r.status, _json.loads(datos)
    except ValueError:
        return r.status, datos[:300]


@pytest.fixture
def url_proxy(pytestconfig, proxy_disponible) -> str:
    if not proxy_disponible:
        pytest.skip("NO VERIFICADO: el proxy no responde")
    return pytestconfig.getoption("--url-base")


def test_captura_grande_por_nginx(api, agente, doble, url_proxy):
    """§1 'Captura grande' por NGINX (aviso de contexto, ADR-0018): más de 1 MB → 413
    CAPTURA_DEMASIADO_GRANDE con el mismo código aunque lo corte NGINX; no llama al motor."""
    ident = nueva_id()
    estado, d = _por_el_proxy(url_proxy, agente, jpeg_mayor_que(MAX_CAPTURA, id=ident))
    assert estado == 413, (estado, d)
    assert isinstance(d, dict) and d.get("codigo") == "CAPTURA_DEMASIADO_GRANDE", d
    assert doble.llamadas(ident) == 0


def test_captura_de_1_mb_pasa_por_nginx(api, agente, url_proxy):
    """Aviso de contexto (ADR-0018): el límite de cuerpo de NGINX para /v1/consultas/rostro es
    de al menos 1 MB, más lo que agrega el multipart: una captura de exactamente 1 MB llega a la
    API y tiene resultado."""
    estado, d = _por_el_proxy(url_proxy, agente, jpeg_de_tamano(MAX_CAPTURA, banda="sin_coincidencia"))
    assert estado == 200 and d.get("resultado") == "sin_coincidencia", (estado, d)


def test_faltan_motivo_y_captura(api, agente):
    """§1 'Faltan el motivo y la captura': 422 MOTIVO_REQUERIDO (primero el motivo)."""
    r = consultar(api, agente, None, motivo=None)
    assert problemas_error(r, "MOTIVO_REQUERIDO") == []
    assert r.json()["mensaje"] == MSG_SIN_MOTIVO


@pytest.mark.parametrize("usuario", ["revisor1", "supervisor1"])
def test_otro_rol(api, doble, usuario):
    """§1 'Otro rol' (CONTRATO-HU-02): 403 SIN_PERMISO y ACCESO_DENEGADO; no llama al motor."""
    ident = nueva_id()
    r = consultar(api, api.token(usuario), jpeg_con_orden(id=ident, banda="candidato"))
    assert problemas_error(r, "SIN_PERMISO") == []
    assert tipos(api.eventos(r.traza)) == ["ACCESO_DENEGADO"]
    assert doble.llamadas(ident) == 0


@pytest.mark.parametrize("token", [None, "no-es-un-token"], ids=["sin-token", "token-invalido"])
def test_sin_sesion(api, doble, token):
    """§1 'Sin sesión' (CONTRATO-HU-01): 401; no llama al motor."""
    ident = nueva_id()
    r = consultar(api, token, jpeg_con_orden(id=ident, banda="candidato"))
    assert r.estado == 401, r
    assert doble.llamadas(ident) == 0


# =========================================================== §2 Errores del motor (Gherkin 5)

def _evento_error_motor(api, r, codigo: str) -> None:
    """§2 'Evento de error': ERROR_FUENTE con fuente=motor, resultado=error, codigo_error,
    id_traza y consulta_id; consulta en error/error; sin captura_pendiente."""
    e = un_evento(api, r, "ERROR_FUENTE")
    assert (e["parametros"] or {}).get("fuente") == "motor", e["parametros"]
    assert e["resultado"] == "error" and e["codigo_error"] == codigo
    assert e["id_traza"] == r.traza and e["consulta_id"]
    f = fila_consulta(api, str(e["consulta_id"]))
    assert (f["resultado"], f["estado"]) == ("error", "error")
    assert filas(api, "captura_pendiente", str(e["consulta_id"])) == []


def _nunca_un_resultado(r) -> None:
    t = r.texto.lower()
    for res in ("candidato", "no_concluyente", "sin_coincidencia", "sin requisitoria"):
        assert res not in t, f"un error devolvió {res!r}"


@pytest.mark.parametrize("falla", ["500", "503", "cortar"])
def test_motor_falla_sin_reintento(api, agente, doble, falla):
    """§2 'Motor caído' (por respuesta): 500, 503 o conexión cortada → 503 MOTOR_NO_DISPONIBLE,
    sin reintento (el doble cuenta 1 llamada a la ruta que falló), ERROR_FUENTE."""
    ident = nueva_id()
    r = consultar(api, agente, jpeg_con_orden(id=ident, banda="candidato", falla=falla))
    assert problemas_error(r, "MOTOR_NO_DISPONIBLE") == []
    _nunca_un_resultado(r)
    _evento_error_motor(api, r, "MOTOR_NO_DISPONIBLE")
    assert doble.llamadas(ident) == 1, "la API reintentó (o siguió) después de la falla"


def test_motor_detenido(con_doble, api, agente, doble):
    """§2 'Motor caído': el contenedor del motor detenido → 503 MOTOR_NO_DISPONIBLE y
    ERROR_FUENTE. Después, 'Vuelve el motor': la consulta siguiente funciona."""
    s, override = con_doble
    r = _compose_con_doble(s, s.env_actual, override, "stop", SERVICIO_DOBLE)
    assert r.returncode == 0, r.stderr[-1000:]
    try:
        r = consultar(api, agente, jpeg_con_orden(banda="candidato"))
        assert problemas_error(r, "MOTOR_NO_DISPONIBLE") == []
        _nunca_un_resultado(r)
        _evento_error_motor(api, r, "MOTOR_NO_DISPONIBLE")
    finally:
        _compose_con_doble(s, s.env_actual, override, "start", SERVICIO_DOBLE)
    for _ in range(30):
        if doble.salud().estado == 200:
            break
        time.sleep(1)
    r = consultar(api, agente, jpeg_con_orden(banda="no_concluyente", score_max=0.3))
    assert problemas_resultado(r, "no_concluyente", "completada") == []


def test_motor_lento(api, agente, doble):
    """§2 'Motor lento': el motor no responde en MOTOR_TIMEOUT_S (8 s) → 503
    MOTOR_NO_DISPONIBLE en ≤ 9 s, con una sola llamada a /comparar. Se mide dentro del
    contenedor api (de la consulta a la solicitud siguiente del mismo lote)."""
    ident = nueva_id()
    r, siguiente = api.lote([
        pedido_rostro(agente, jpeg_con_orden(id=ident, banda="candidato", latencia_ms=12000,
                                             latencia_en="comparar"), timeout=30),
        {"metodo": "GET", "ruta": "/v1/salud"},
    ])
    duracion = siguiente.enviada_en - r.enviada_en
    assert problemas_error(r, "MOTOR_NO_DISPONIBLE") == []
    _evento_error_motor(api, r, "MOTOR_NO_DISPONIBLE")
    assert duracion <= 9.0, f"respondió en {duracion:.2f} s (> 9 s)"
    assert doble.llamadas(ident, "/comparar") <= 1, "la API reintentó /comparar"


@pytest.mark.parametrize("estado", ["cargando", "sin_galeria"])
def test_motor_sin_galeria(api, agente, doble, estado):
    """§2 'Motor sin galería' (regla 7, decisión 6) y §3 'Arranque': cargando o sin galería →
    503 MOTOR_NO_DISPONIBLE, nunca sin_coincidencia."""
    doble.estado(estado)
    r = consultar(api, agente, jpeg_con_orden(banda="sin_coincidencia"))
    assert problemas_error(r, "MOTOR_NO_DISPONIBLE") == []
    _nunca_un_resultado(r)
    _evento_error_motor(api, r, "MOTOR_NO_DISPONIBLE")


@pytest.mark.parametrize("falla", ["invalida", "no_json"])
def test_respuesta_fuera_de_contrato(api, agente, doble, falla):
    """§2 'Respuesta fuera de contrato': 502 MOTOR_RESPUESTA_INVALIDA, ERROR_FUENTE, sin
    reintento."""
    ident = nueva_id()
    r = consultar(api, agente, jpeg_con_orden(id=ident, falla=falla, falla_en="comparar"))
    assert problemas_error(r, "MOTOR_RESPUESTA_INVALIDA") == []
    _nunca_un_resultado(r)
    _evento_error_motor(api, r, "MOTOR_RESPUESTA_INVALIDA")
    assert doble.llamadas(ident, "/comparar") == 1


def test_vuelve_el_motor(api, agente):
    """§2 'Vuelve el motor' (sin circuit breaker): después de un error, la siguiente funciona."""
    assert consultar(api, agente, jpeg_con_orden(falla="500")).estado == 503
    r = consultar(api, agente, jpeg_con_orden(banda="sin_coincidencia"))
    assert problemas_resultado(r, "sin_coincidencia", "completada") == []


@pytest.fixture
def sin_insert(api):
    """Como HU-07 §3 (decisión 3): REVOKE INSERT ON bitacora FROM api_app, restaurado siempre."""
    token = api.token("agente1")
    r = api.psql("revoke insert on bitacora from api_app;\n")
    assert r.returncode == 0, r.stderr
    try:
        yield api, token
    finally:
        r = api.psql("grant insert on bitacora to api_app;\n")
        assert r.returncode == 0, f"NO SE PUDO RESTAURAR EL INSERT: {r.stderr}"


def test_bitacora_caida(sin_insert):
    """§2 'Bitácora caída' (ADR-0005 §2, ADR-0008): 503 SERVICIO_NO_DISPONIBLE sin resultado; con
    un candidato no queda una fila nueva en captura_pendiente."""
    s, token = sin_insert
    antes = s.sql_json("select count(*) as n from captura_pendiente")[0]["n"]
    r = consultar(s, token, jpeg_con_orden(banda="candidato", candidatos=CANDIDATOS))
    assert problemas_error(r, "SERVICIO_NO_DISPONIBLE") == []
    assert "resultado" not in r.json()
    assert s.sql_json("select count(*) as n from captura_pendiente")[0]["n"] == antes


# =========================================================== §4 Retención de la captura

_BUSCAR = r'''
import os, sys
marca = sys.argv[1].encode("ascii")
fuera = ("/proc", "/sys", "/dev", "/app/tests")
hallados = []
for raiz, dirs, archivos in os.walk("/", followlinks=False):
    if raiz.startswith(fuera):
        dirs[:] = []
        continue
    for a in archivos:
        p = os.path.join(raiz, a)
        try:
            if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) > 50_000_000:
                continue
            with open(p, "rb") as f:
                if marca in f.read():
                    hallados.append(p)
        except OSError:
            pass
print("\n".join(hallados))
'''


def test_no_candidato_no_deja_nada(api, agente):
    """§4 'No candidato': con no_concluyente, sin_coincidencia, captura_rechazada o un error no
    queda ninguna fila en captura_pendiente ni ningún archivo de imagen en el contenedor api
    (se busca la marca única de cada JPEG)."""
    marcas = []
    for orden in ({"banda": "no_concluyente", "score_max": 0.3},
                  {"banda": "sin_coincidencia"}, {"calidad": "borrosa"}, {"falla": "500"}):
        ident = nueva_id()
        r = consultar(api, agente, jpeg_con_orden(id=ident, **orden))
        assert r.estado in (200, 503), r
        if r.estado == 200:
            sin_filas_de_candidato(api, r.json()["consulta_id"])
        marcas.append(ident)
    for ident in marcas:
        b = api.compose("exec", "-T", "api", "python", "-c", _BUSCAR, ident, timeout=600)
        assert b.returncode == 0, b.stderr[-2000:]
        assert not [ln for ln in b.stdout.splitlines() if ln.strip()], \
            f"la imagen ({ident}) quedó en el contenedor api: {b.stdout}"


def test_candidato_cifrada(api, agente):
    """§4 'Candidato, cifrada': la fila de captura_pendiente no contiene el JPEG: no empieza con
    FF D8, y el JPEG no está ni en crudo ni en base64."""
    j = jpeg_con_orden(banda="candidato", candidatos=CANDIDATOS)
    r = consultar(api, agente, j)
    assert r.estado == 200, r
    (cap,) = filas(api, "captura_pendiente", r.json()["consulta_id"])
    texto = str(cap).lower()
    assert "\\xffd8" not in texto, "un campo de la fila empieza con FF D8 (JPEG en claro)"
    assert j[20:80].hex() not in texto, "los bytes del JPEG están en la fila"
    assert base64.b64encode(j)[8:60].decode().lower() not in texto, "el JPEG está en base64"


def test_get_bitacora_sin_score(api, agente):
    """CONTRATO-HU-07 v6 'Forma de un registro' y HU-05 P9: en GET /v1/bitacora la clave `score`
    está siempre presente y siempre vale null, también en CONSULTA_ROSTRO; el score sigue
    guardado en la tabla `bitacora`."""
    from ayudas_hu03 import CAMPOS_REGISTRO_API
    cids = []
    for orden in ({"banda": "candidato", "candidatos": CANDIDATOS},
                  {"banda": "no_concluyente", "score_max": 0.33}):
        r = consultar(api, agente, jpeg_con_orden(**orden))
        assert r.estado == 200, r
        cids.append(r.json()["consulta_id"])
    sup = api.token("supervisor1")
    r = api.pedir("GET", "/v1/bitacora?tipo=CONSULTA_ROSTRO&usuario=agente1&limite=100", token=sup)
    assert r.estado == 200, r
    regs = {str(x["consulta_id"]): x for x in r.json()["registros"] if str(x["consulta_id"]) in cids}
    assert set(regs) == set(cids), "GET /v1/bitacora no devuelve los CONSULTA_ROSTRO nuevos"
    for cid, reg in regs.items():
        assert set(reg) == CAMPOS_REGISTRO_API, set(reg) ^ CAMPOS_REGISTRO_API
        assert reg["score"] is None, f"la API devuelve el score ({reg['score']})"
        (fila,) = api.sql_json(f"select score from bitacora where consulta_id::text = '{cid}' "
                               "and tipo_evento = 'CONSULTA_ROSTRO'")
        assert fila["score"] is not None, "el score no quedó guardado en la tabla"


def test_ningun_evento_lleva_la_imagen(api, agente):
    """§4 'Nada de la imagen en la bitácora': ningún evento de la consulta lleva la imagen ni su
    base64 (se busca el comienzo base64 del JPEG, `/9j/`, y la marca)."""
    ident = nueva_id()
    j = jpeg_con_orden(id=ident, banda="candidato", candidatos=CANDIDATOS)
    r = consultar(api, agente, j)
    assert r.estado == 200, r
    texto = str(api.eventos(r.traza))
    assert "/9j/" not in texto and ident not in texto


# =========================================================== §8 Transversales

def test_logs_sin_la_imagen(con_doble, api, agente):
    """§8 'Logs': después de consultas, los logs de api, proxy y el motor (aquí, el doble) no
    tienen la imagen ni su base64 (`/9j/`, la marca única)."""
    s, override = con_doble
    desde = s.ahora_docker()
    time.sleep(1)
    marcas = []
    for orden in ({"banda": "candidato", "candidatos": CANDIDATOS}, {"calidad": "varios_rostros"},
                  {"falla": "invalida", "falla_en": "comparar"}):
        ident = nueva_id()
        consultar(api, agente, jpeg_con_orden(id=ident, **orden))
        marcas.append(ident)
    r = _compose_con_doble(s, s.env_actual, override, "logs", "--no-color", "--since", desde,
                           "api", "proxy", SERVICIO_DOBLE)
    assert r.returncode == 0, r.stderr[-1000:]
    logs = r.stdout + r.stderr
    assert "/9j/" not in logs, "un log tiene un JPEG en base64"
    for ident in marcas:
        assert ident not in logs, f"un log tiene el contenido de la imagen ({ident})"


def test_palabra_prohibida_en_el_repositorio(sistema):
    """§8 'Palabra prohibida' (regla 1): `git grep -niw <la palabra prohibida> -- apps services contratos`
    sin resultados."""
    r = subprocess.run(["git", "grep", "-niw", "identific" + "ado", "--", "apps", "services",
                        "contratos"], cwd=sistema.raiz, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    assert r.returncode == 1 and not r.stdout.strip(), r.stdout


# =========================================================== §4 Vencimiento (recrea api)

RETENCION_CORTA = {"CAPTURA_RETENCION_S": "6", "CAPTURA_PURGA_CADA_S": "2"}


@pytest.fixture
def retencion_corta(con_doble):
    s, override = con_doble
    _levantar(s, override, RETENCION_CORTA)
    try:
        yield s
    finally:
        _levantar(s, override)


def test_vencimiento(retencion_corta):
    """§4 'Vencimiento a las 24 h' (decisión 9), con CAPTURA_RETENCION_S=6 y
    CAPTURA_PURGA_CADA_S=2: la captura se borra, la revisión pasa a vencida, la consulta a
    vencida, y la bitácora registra CAPTURA_ELIMINADA (causa vencimiento, captura_id) y
    REVISION_VENCIDA."""
    s = retencion_corta
    token = s.token("agente1")
    r = consultar(s, token, jpeg_con_orden(banda="candidato", candidatos=CANDIDATOS))
    assert problemas_resultado(r, "candidato", "pendiente_revision") == []
    cid = r.json()["consulta_id"]
    (cap,) = filas(s, "captura_pendiente", cid)
    limite = time.monotonic() + 6 + 2 * 2 + 10
    while time.monotonic() < limite and filas(s, "captura_pendiente", cid):
        time.sleep(1)
    assert filas(s, "captura_pendiente", cid) == [], "la captura no se borró al vencer"
    (rev,) = filas(s, "revision", cid)
    assert rev["estado"] == "vencida"
    assert fila_consulta(s, cid)["estado"] == "vencida"
    ev = s.sql_json(f"select * from bitacora where consulta_id::text = '{cid}' "
                    "and tipo_evento in ('CAPTURA_ELIMINADA','REVISION_VENCIDA') order by id")
    por_tipo = {e["tipo_evento"]: e for e in ev}
    assert set(por_tipo) == {"CAPTURA_ELIMINADA", "REVISION_VENCIDA"}, tipos(ev)
    eliminada = por_tipo["CAPTURA_ELIMINADA"]
    assert (eliminada["parametros"] or {}).get("causa") == "vencimiento"
    assert str(eliminada["captura_id"]) == str(cap["id"])
