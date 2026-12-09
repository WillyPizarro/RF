"""HU-09 en vivo contra la API en Java (CONTRATO-HU-09 v1.4 §1 y §2). Herramienta propia de DEV-B.

No es la suite del TESTER ni cuenta para el veredicto. Corre en el entorno aislado devb (README §3),
con el Python de apipy, y usa los ayudantes de rostro.py. La API en Python de main no tiene la ruta,
asi que aqui no hay comparacion: se comprueba lo que pide el contrato. Solo datos sinteticos.

Uso: python /r/aviso.py            (casos de §1 y §2)
     python /r/aviso.py e8         (E8: sin INSERT en bitacora → 503 y sin aviso; revoca y devuelve el
                                    permiso de api_app en la base aislada)
"""
import os
import sys
import threading
import uuid

import asyncpg

import rostro as R

API = "java"
FALLAS: list[str] = []
OK = [0]


def ver(nombre, condicion, detalle=""):
    if condicion:
        OK[0] += 1
        print(f"OK     {nombre}")
    else:
        FALLAS.append(nombre)
        print(f"FALLA  {nombre} {detalle}")


def ruta(cid):
    return f"/v1/consultas/{cid}/aviso-105"


def get(cid, usuario="agente1"):
    return R.pedir(API, "GET", ruta(cid), usuario)


def post(cid, cuerpo, usuario="agente1", **kw):
    if "content" in kw:
        return R.pedir(API, "POST", ruta(cid), usuario, **kw)
    return R.pedir(API, "POST", ruta(cid), usuario, json=cuerpo)


async def _eventos(cid, tipo="AVISO_105_SIMULADO"):
    cx = await asyncpg.connect(R.DSN)
    try:
        filas = await cx.fetch(
            "SELECT b.parametros, b.rol, b.motivo, b.resultado, b.score, b.captura_id, b.id_traza, p.usuario "
            "FROM bitacora b LEFT JOIN usuario_perfil p ON p.id = b.usuario_id "
            "WHERE b.tipo_evento = $1 AND b.consulta_id = $2 ORDER BY b.ocurrido_en", tipo, uuid.UUID(cid))
        return [dict(f) for f in filas]
    finally:
        await cx.close()


async def _contar(tipo):
    cx = await asyncpg.connect(R.DSN)
    try:
        return await cx.fetchval("SELECT count(*) FROM bitacora WHERE tipo_evento = $1", tipo)
    finally:
        await cx.close()


def eventos(cid):
    return R.db(_eventos(cid))


def contar(tipo):
    return R.db(_contar(tipo))


def comunes(nombre, r):
    ver(f"{nombre}: X-Id-Traza y no-store", bool(r.headers.get("x-id-traza"))
        and r.headers.get("cache-control") == "no-store", dict(r.headers))


def placa(p):
    r = R.pedir(API, "POST", "/v1/consultas/placa", "agente1",
                json={"placa": p, "motivo_codigo": R.motivo_valido(API)})
    assert r.status_code == 200, r.text
    return r.json()


def rostro_decidido(caso, decision):
    cid, rid, _ = R.nueva_revision(API, caso, (R.motivo_valido(API).encode(), None))
    if decision:
        r = R.pedir(API, "POST", f"/v1/revisiones/{rid}/decision", "revisor1",
                    json={"decision": decision, "motivo": "decision de prueba sintetica"})
        assert r.status_code == 200, r.text
    return cid


def casos():
    # --- placa con requisitoria: vista previa, dos POST a la vez, ya registrado ------------------
    c = placa("ZZ1-228")
    ver("placa ZZ1-228 con_requisitoria", c.get("resultado") == "con_requisitoria", c)
    cid = c["consulta_id"]
    antes = contar("AVISO_105_SIMULADO")
    r = get(cid)
    ver("GET placa habilitada: 200", r.status_code == 200, r.text)
    comunes("GET placa", r)
    ver("GET placa habilitada: cuerpo", r.json() == {
        "consulta_id": cid, "tipo": "placa", "habilitado": True, "registrado_en": None,
        "mensaje": {"placa": "ZZ1-228", "candidatos": None}}, r.text)
    ver("GET no registra nada", contar("AVISO_105_SIMULADO") == antes)

    resultados = []
    barrera = threading.Barrier(2)

    def uno():
        barrera.wait()
        resultados.append(post(cid, {"ubicacion_disponible": True}))

    hilos = [threading.Thread(target=uno) for _ in range(2)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    estados = sorted(x.status_code for x in resultados)
    ver("dos POST a la vez: un 201 y un 409", estados == [201, 409], [x.text for x in resultados])
    creado = next(x for x in resultados if x.status_code == 201)
    otro = next(x for x in resultados if x.status_code == 409)
    comunes("POST 201", creado)
    ver("201: consulta_id y registrado_en con Z", creado.json()["consulta_id"] == cid
        and R.FECHA_RE.fullmatch(creado.json()["registrado_en"]) is not None and len(creado.json()) == 2, creado.text)
    ver("409 AVISO_YA_REGISTRADO", otro.json()["codigo"] == "AVISO_YA_REGISTRADO"
        and otro.json()["mensaje"] == "Esta consulta ya tiene un aviso simulado registrado", otro.text)
    ev = eventos(cid)
    ver("exactamente un AVISO_105_SIMULADO", len(ev) == 1, ev)
    e = ev[0]
    ver("evento: parametros solo ubicacion_disponible y tipo (sin coordenadas)",
        e["parametros"] in ('{"tipo": "placa", "ubicacion_disponible": true}',
                            '{"ubicacion_disponible": true, "tipo": "placa"}'), e["parametros"])
    ver("evento: usuario agente1, rol agente, motivo/resultado/score/captura null, con traza",
        e["usuario"] == "agente1" and e["rol"] == "agente" and e["motivo"] is None and e["resultado"] is None
        and e["score"] is None and e["captura_id"] is None and e["id_traza"], e)
    r = get(cid)
    ver("GET despues: habilitado false, registrado_en del 201, mensaje igual", r.json() == {
        "consulta_id": cid, "tipo": "placa", "habilitado": False, "registrado_en": creado.json()["registrado_en"],
        "mensaje": {"placa": "ZZ1-228", "candidatos": None}}, r.text)
    r = post(cid, {"ubicacion_disponible": False})
    ver("tercer POST: 409 AVISO_YA_REGISTRADO y nada nuevo",
        r.status_code == 409 and r.json()["codigo"] == "AVISO_YA_REGISTRADO" and len(eventos(cid)) == 1, r.text)

    # --- placa sin requisitoria: no habilitada ------------------------------------------------------
    c = placa("ZZ0-229")
    cid2 = c["consulta_id"]
    r = get(cid2)
    ver("GET sin_requisitoria: habilitado false, mensaje null", r.status_code == 200 and r.json() == {
        "consulta_id": cid2, "tipo": "placa", "habilitado": False, "registrado_en": None, "mensaje": None}, r.text)
    r = post(cid2, {"ubicacion_disponible": True})
    ver("POST sin_requisitoria: 409 AVISO_NO_HABILITADO, nada en bitacora",
        r.status_code == 409 and r.json() == {"codigo": "AVISO_NO_HABILITADO",
                                             "mensaje": "Esta consulta no permite el aviso simulado",
                                             "id_traza": r.json().get("id_traza")} and not eventos(cid2), r.text)

    # --- cuerpo invalido: 422 y nada --------------------------------------------------------------
    cid3 = placa("ZZ1-906")["consulta_id"]
    malos = {
        "campo de mas (coordenadas)": {"json": {"ubicacion_disponible": True, "latitud": -12.04, "longitud": -77.03}},
        "campo de mas null": {"json": {"ubicacion_disponible": True, "x": None}},
        "texto": {"json": {"ubicacion_disponible": "true"}},
        "numero": {"json": {"ubicacion_disponible": 1}},
        "null": {"json": {"ubicacion_disponible": None}},
        "falta": {"json": {}},
        "lista": {"json": [True]},
        "JSON roto": {"content": b"{", "headers": {"Content-Type": "application/json"}},
        "sin Content-Type": {"content": b'{"ubicacion_disponible": true}'},
        "vacio": {"content": b"", "headers": {"Content-Type": "application/json"}},
    }
    for nombre, kw in malos.items():
        r = R.pedir(API, "POST", ruta(cid3), "agente1", **kw)
        ver(f"422 {nombre}", r.status_code == 422 and r.json()["codigo"] == "SOLICITUD_INVALIDA", r.text)
    ver("422: nada en bitacora", not eventos(cid3))
    r = post(cid3, {"ubicacion_disponible": False})
    ev = eventos(cid3)
    ver("POST false: 201 y parametros.ubicacion_disponible false", r.status_code == 201 and len(ev) == 1
        and '"ubicacion_disponible": false' in ev[0]["parametros"], (r.text, ev))
    r = R.pedir(API, "POST", ruta(cid3), "agente1", content=b"{", headers={"Content-Type": "application/json"})
    ver("JSON roto sin sesion valida tambien 422 (antes de la sesion, como placa)",
        R.CLIENTE.post(R.APIS[API] + ruta(cid3), content=b"{",
                       headers={"Content-Type": "application/json"}).status_code == 422)

    # --- roles, ajena, id raro, sin sesion ---------------------------------------------------------
    for usuario in ("revisor1", "supervisor1"):
        antes = contar("ACCESO_DENEGADO")
        g = get(cid, usuario)
        p = post(cid, {"ubicacion_disponible": True}, usuario)
        ver(f"{usuario}: 403 SIN_PERMISO en GET y POST, con ACCESO_DENEGADO",
            g.status_code == 403 and p.status_code == 403 and g.json()["codigo"] == "SIN_PERMISO"
            and contar("ACCESO_DENEGADO") == antes + 2, (g.text, p.text))
    g = get(cid, "agente2")
    p = post(cid, {"ubicacion_disponible": True}, "agente2")
    ver("agente2 sobre consulta ajena: 404 CONSULTA_NO_ENCONTRADA",
        g.status_code == 404 and p.status_code == 404 and g.json()["codigo"] == "CONSULTA_NO_ENCONTRADA"
        and g.json()["mensaje"] == "La consulta no existe", (g.text, p.text))
    for raro in ("no-es-uuid", str(uuid.uuid4())):
        g = get(raro)
        ver(f"GET {raro[:12]}…: 404", g.status_code == 404 and g.json()["codigo"] == "CONSULTA_NO_ENCONTRADA", g.text)
    for forma in (cid.upper(), cid.replace("-", ""), "{" + cid + "}", "urn:uuid:" + cid):
        g = get(forma)
        ver(f"GET con forma UUID {forma[:14]}… (V15): 200 con el id canonico",
            g.status_code == 200 and g.json()["consulta_id"] == cid, g.text)
    r = R.CLIENTE.get(R.APIS[API] + ruta(cid))
    ver("sin sesion: 401 NO_AUTENTICADO", r.status_code == 401 and r.json()["codigo"] == "NO_AUTENTICADO", r.text)
    r = R.pedir(API, "PUT", ruta(cid), "agente1")
    ver("PUT: 405 METODO_NO_PERMITIDO con Allow GET (dos rutas, como FastAPI)", r.status_code == 405
        and r.headers.get("allow") == "GET" and r.json()["codigo"] == "METODO_NO_PERMITIDO",
        dict(r.headers))

    # --- rostro ------------------------------------------------------------------------------------
    cr = rostro_decidido("candidato", "confirmar")
    r = get(cr)
    ver("GET rostro confirmado: candidatos en orden, sin score ni persona_ref_id", r.status_code == 200 and r.json() == {
        "consulta_id": cr, "tipo": "rostro", "habilitado": True, "registrado_en": None,
        "mensaje": {"placa": None, "candidatos": [
            {"orden": 1, "codigo_requisitoria": "SIM-RQP-p-1", "nombre": "Nombre p-1 Apellido Sintetico"},
            {"orden": 2, "codigo_requisitoria": "SIM-RQP-p-2", "nombre": "Nombre p-2 Apellido Sintetico"}]}}, r.text)
    r = post(cr, {"ubicacion_disponible": True})
    ev = eventos(cr)
    ver("POST rostro: 201 y tipo rostro en parametros", r.status_code == 201 and len(ev) == 1
        and '"tipo": "rostro"' in ev[0]["parametros"], (r.text, ev))
    for decision in ("descartar", "no_concluyente", None):
        c = rostro_decidido("candidato", decision)
        g = get(c)
        p = post(c, {"ubicacion_disponible": True})
        ver(f"rostro {decision or 'pendiente'}: no habilitado (GET mensaje null, POST 409 NO_HABILITADO)",
            g.json()["habilitado"] is False and g.json()["mensaje"] is None and p.status_code == 409
            and p.json()["codigo"] == "AVISO_NO_HABILITADO", (g.text, p.text))

    # --- fuente de personas que falla: 503 / 502, nunca un mensaje a medias -----------------------
    for caso, estado, codigo in (("persona_500", 503, "FUENTE_NO_DISPONIBLE"),
                                 ("persona_lista", 502, "FUENTE_RESPUESTA_INVALIDA"),
                                 ("persona_sin_fotos", 502, "FUENTE_RESPUESTA_INVALIDA")):
        c = rostro_decidido(caso, "confirmar")
        antes = contar("ERROR_FUENTE")
        g = get(c)
        ver(f"fuente {caso}: {estado} {codigo}, sin evento", g.status_code == estado
            and g.json()["codigo"] == codigo and contar("ERROR_FUENTE") == antes and not eventos(c), g.text)

    # --- bitacora: el supervisor filtra por el tipo nuevo ------------------------------------------
    r = R.pedir(API, "GET", "/v1/bitacora?tipo=AVISO_105_SIMULADO", "supervisor1")
    regs = r.json().get("registros", r.json().get("eventos", [])) if r.status_code == 200 else []
    ver("GET /v1/bitacora?tipo=AVISO_105_SIMULADO: 200", r.status_code == 200, r.text[:300])
    texto = r.text
    ver("bitacora sin coordenadas", "latitud" not in texto and "longitud" not in texto, texto[:300])

    # --- la API en Python de main no tiene la ruta (diferencia esperada de HU-09) -----------------
    r = R.pedir("py", "GET", ruta(cid), "agente1")
    print(f"INFO   Python GET {ruta('<id>')}: {r.status_code} {r.json().get('codigo')}")


def e8():
    """Sin permiso de INSERT en bitacora: 503 SERVICIO_NO_DISPONIBLE y no queda aviso."""
    cid = placa("ZZ2-491")["consulta_id"]
    dueno = os.environ["MIGRACION_DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")

    async def permiso(orden):
        cx = await asyncpg.connect(dueno)
        try:
            await cx.execute(orden)
        finally:
            await cx.close()

    R.db(permiso("REVOKE INSERT ON bitacora FROM api_app"))
    try:
        r = post(cid, {"ubicacion_disponible": True})
    finally:
        R.db(permiso("GRANT INSERT ON bitacora TO api_app"))
    ver("E8: 503 SERVICIO_NO_DISPONIBLE", r.status_code == 503 and r.json()["codigo"] == "SERVICIO_NO_DISPONIBLE",
        r.text)
    ver("E8: no queda aviso", not eventos(cid) and get(cid).json()["habilitado"] is True)
    r = post(cid, {"ubicacion_disponible": True})
    ver("E8: con el permiso devuelto, el aviso se registra", r.status_code == 201, r.text)


if __name__ == "__main__":
    (e8 if sys.argv[1:] == ["e8"] else casos)()
    print(f"RESUMEN: {OK[0]} ok, {len(FALLAS)} fallas")
    for f in FALLAS:
        print(f"  - {f}")
