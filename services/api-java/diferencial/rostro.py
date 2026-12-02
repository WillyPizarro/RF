"""Diferencial de rostro y revision (HU-05, HU-06) entre la API en Python (apipy) y la Java (api).

No es la suite del TESTER. Corre en la imagen de la API en Python, en la red interna del entorno
aislado, contra las dos API que comparten base, Auth, llave y doble (doble/doble.py). Solo datos
sinteticos: las "capturas" son falsos JPEG con una marca CASO=...;.

Para cada escenario manda lo mismo a las dos API y compara la respuesta (estado, tipo, cabeceras de
interes y cuerpo con ids y fechas normalizados) y, si hubo consulta, sus filas: consulta, candidatos,
revision, captura y bitacora. Nunca imprime claves ni tokens.

Variables: CLAVE_USUARIOS_PRUEBA, DATABASE_URL (la de api_app).
"""

import asyncio
import hashlib
import json
import os
import re
import sys
import uuid

import asyncpg
import httpx

APIS = {"py": "http://apipy:8000", "java": "http://api:8000"}
DOBLE = "http://doble:8002"
CLAVE = os.environ["CLAVE_USUARIOS_PRUEBA"]
DSN = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
FECHA_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
CLIENTE = httpx.Client(timeout=60)
TOKENS: dict[tuple[str, str], str] = {}
RESULTADOS = {"igual": 0, "distinto": 0}


def token(api, usuario):
    if (api, usuario) not in TOKENS:
        r = CLIENTE.post(APIS[api] + "/v1/auth/login", json={"usuario": usuario, "clave": CLAVE})
        assert r.status_code == 200, (api, usuario, r.status_code)
        TOKENS[(api, usuario)] = r.json()["token_acceso"]
    return TOKENS[(api, usuario)]


def normalizar(texto):
    texto = UUID_RE.sub("<uuid>", texto)
    return FECHA_RE.sub("<fecha>", texto)


def resumen(r):
    tipo = r.headers.get("content-type", "")
    if tipo.startswith("application/json"):
        cuerpo = normalizar(r.text)
    else:
        cuerpo = f"{len(r.content)} bytes sha256={hashlib.sha256(r.content).hexdigest()[:16]}"
    cab = {k: r.headers[k] for k in ("allow", "www-authenticate", "cache-control") if k in r.headers}
    return {"estado": r.status_code, "tipo": tipo, "cab": cab, "cuerpo": cuerpo,
            "traza": bool(r.headers.get("x-id-traza"))}


def pedir(api, metodo, ruta, usuario=None, **kw):
    cab = dict(kw.pop("headers", {}))
    if usuario:
        cab["Authorization"] = "Bearer " + token(api, usuario)
    return CLIENTE.request(metodo, APIS[api] + ruta, headers=cab, **kw)


def comparar(nombre, py, java):
    if py == java:
        RESULTADOS["igual"] += 1
        print(f"IGUAL     {nombre}")
    else:
        RESULTADOS["distinto"] += 1
        print(f"DISTINTO  {nombre}\n   py:   {py}\n   java: {java}")


# --- base -------------------------------------------------------------------------------------------

async def filas(consulta_id):
    if not consulta_id:
        return None
    cx = await asyncpg.connect(DSN)
    try:
        c = await cx.fetchrow(
            "SELECT c.tipo, c.resultado, c.estado, c.motivo_codigo, c.motivo_texto, c.version_modelo, "
            "c.version_umbral, p.usuario FROM consulta c JOIN usuario_perfil p ON p.id = c.agente_id "
            "WHERE c.id = $1", uuid.UUID(consulta_id))
        cand = await cx.fetch("SELECT persona_ref_id, score, orden FROM candidato WHERE consulta_id = $1 ORDER BY orden",
                              uuid.UUID(consulta_id))
        rev = await cx.fetchrow("SELECT estado, decision, motivo_decision, (vence_en - creada_en) AS vida, "
                                "revisor_id IS NOT NULL AS con_revisor FROM revision WHERE consulta_id = $1",
                                uuid.UUID(consulta_id))
        cap = await cx.fetchrow("SELECT length(imagen_cifrada) AS largo, length(nonce) AS nonce, "
                                "expira_en = (SELECT vence_en FROM revision WHERE consulta_id = $1) AS expira_ok "
                                "FROM captura_pendiente WHERE consulta_id = $1", uuid.UUID(consulta_id))
        bit = await cx.fetch(
            "SELECT b.tipo_evento, b.rol, b.motivo, b.parametros, b.resultado, b.score, b.version_modelo, "
            "b.version_umbral, b.captura_id IS NOT NULL AS con_captura, b.id_traza IS NOT NULL AS con_traza, "
            "p.usuario FROM bitacora b LEFT JOIN usuario_perfil p ON p.id = b.usuario_id "
            "WHERE b.consulta_id = $1 ORDER BY b.ocurrido_en, b.tipo_evento", uuid.UUID(consulta_id))
        return {"consulta": dict(c) if c else None, "candidatos": [dict(x) for x in cand],
                "revision": {k: str(v) for k, v in dict(rev).items()} if rev else None,
                "captura": dict(cap) if cap else None, "bitacora": [dict(x) for x in bit]}
    finally:
        await cx.close()


async def sql(consulta, *args):
    cx = await asyncpg.connect(DSN)
    try:
        return await cx.execute(consulta, *args)
    finally:
        await cx.close()


def db(coro):
    return asyncio.run(coro)


# --- multipart --------------------------------------------------------------------------------------

def jpeg(caso, relleno=200):
    return b"\xff\xd8\xff\xe0" + f"CASO={caso};".encode() + bytes((i * 37 + 11) % 256 for i in range(relleno))


def multipart(partes, limite="LimiteDevB7"):
    cuerpo = b""
    for nombre, datos, extra in partes:
        cuerpo += f"--{limite}\r\n".encode()
        cuerpo += f'Content-Disposition: form-data; name="{nombre}"{extra}\r\n\r\n'.encode("latin-1") + datos + b"\r\n"
    cuerpo += f"--{limite}--\r\n".encode()
    return cuerpo, {"Content-Type": f"multipart/form-data; boundary={limite}"}


def rostro(api, usuario, partes=None, cuerpo=None, cab=None, motivo=(b"control_rutinario", None)):
    if cuerpo is None:
        lista = []
        if motivo[0] is not None:
            lista.append(("motivo_codigo", motivo[0], ""))
        if motivo[1] is not None:
            lista.append(("motivo_texto", motivo[1], ""))
        cuerpo, cab2 = multipart(lista + (partes or []))
        cab = cab if cab is not None else cab2
    return pedir(api, "POST", "/v1/consultas/rostro", usuario, content=cuerpo, headers=cab or {})


def escenario_rostro(nombre, con_filas=True, **kw):
    salida = {}
    for api in APIS:
        r = rostro(api, **kw)
        res = resumen(r)
        cid = r.json().get("consulta_id") if r.headers.get("content-type", "").startswith("application/json") else None
        if con_filas:
            if cid is None and res["estado"] in (502, 503):
                # sin consulta_id en la respuesta: la ultima consulta de rostro del agente
                cid = db(ultima_consulta(kw.get("usuario")))
            res["filas"] = normalizar(json.dumps(db(filas(cid)), default=str)) if cid else None
        salida[api] = res
    comparar("rostro " + nombre, salida["py"], salida["java"])


async def ultima_consulta(usuario):
    cx = await asyncpg.connect(DSN)
    try:
        v = await cx.fetchval("SELECT c.id FROM consulta c JOIN usuario_perfil p ON p.id = c.agente_id "
                              "WHERE p.usuario = $1 AND c.tipo = 'rostro' ORDER BY c.creada_en DESC LIMIT 1", usuario)
        return str(v) if v else None
    finally:
        await cx.close()


def motivo_valido(api="py"):
    r = pedir(api, "GET", "/v1/motivos", "agente1")
    codigos = [m["codigo"] for m in r.json()["motivos"]]
    return next(c for c in codigos if c != "otro")


def main():
    global MOTIVO
    MOTIVO = motivo_valido().encode()
    m = (MOTIVO, None)
    base = [("captura", jpeg("candidato"), '; filename="x.jpg"')]

    print("== HU-05: POST /v1/consultas/rostro")
    escenario_rostro("sin token", con_filas=False, usuario=None, partes=base, motivo=m)
    escenario_rostro("supervisor", con_filas=False, usuario="supervisor1", partes=base, motivo=m)
    escenario_rostro("revisor", con_filas=False, usuario="revisor1", partes=base, motivo=m)
    escenario_rostro("sin content-type", con_filas=False, usuario="agente1", partes=base, motivo=m, cab={"Content-Type": ""})
    escenario_rostro("json", con_filas=False, usuario="agente1", cuerpo=b'{"motivo_codigo": "x"}',
                     cab={"Content-Type": "application/json"})
    escenario_rostro("multipart sin boundary", con_filas=False, usuario="agente1", partes=base, motivo=m,
                     cab={"Content-Type": "multipart/form-data"})
    escenario_rostro("boundary con comillas", con_filas=False, usuario="agente1", partes=base, motivo=m,
                     cab={"Content-Type": 'Multipart/Form-Data; charset=x; BOUNDARY="LimiteDevB7"'})
    escenario_rostro("sin motivo", con_filas=False, usuario="agente1", partes=base, motivo=(None, None))
    escenario_rostro("motivo vacio", con_filas=False, usuario="agente1", partes=base, motivo=(b"  ", None))
    escenario_rostro("motivo inexistente", con_filas=False, usuario="agente1", partes=base, motivo=(b"nada", None))
    escenario_rostro("otro corto", con_filas=False, usuario="agente1", partes=base, motivo=(b"otro", b" corto  "))
    escenario_rostro("motivo con espacios", usuario="agente1", partes=[("captura", jpeg("sin"), "")],
                     motivo=(b"  " + MOTIVO + b"\t", b"ignorado"))
    escenario_rostro("otro con bytes no UTF-8", usuario="agente1", partes=[("captura", jpeg("sin"), "")],
                     motivo=(b"otro", b"  texto largo \xff\xe9 con \xed\xa0\x80 raro  "))
    escenario_rostro("sin captura", con_filas=False, usuario="agente1", partes=[], motivo=m)
    escenario_rostro("captura vacia", con_filas=False, usuario="agente1", partes=[("captura", b"", "")], motivo=m)
    escenario_rostro("captura no jpeg", con_filas=False, usuario="agente1",
                     partes=[("captura", b"\x89PNG CASO=sin;", '; filename="x.jpg"')], motivo=m)
    escenario_rostro("captura de 1 MB + 1", con_filas=False, usuario="agente1",
                     partes=[("captura", jpeg("sin", 1048576 - 14 + 1), "")], motivo=m)
    escenario_rostro("captura de 1 MB justo", usuario="agente1",
                     partes=[("captura", jpeg("sin", 1048576 - 14), "")], motivo=m)
    escenario_rostro("cuerpo de mas de 4 MB", con_filas=False, usuario="agente1",
                     partes=[("relleno", b"x" * (4 * 1048576), ""), ("captura", jpeg("sin"), "")], motivo=m)
    escenario_rostro("413 antes que el motivo", con_filas=False, usuario="agente1",
                     partes=[("relleno", b"x" * (4 * 1048576), "")], motivo=(None, None))
    escenario_rostro("motivo antes que 413 de captura", con_filas=False, usuario="agente1",
                     partes=[("captura", jpeg("sin", 1048576), "")], motivo=(None, None))
    escenario_rostro("captura repetida (gana la primera)", usuario="agente1",
                     partes=[("captura", jpeg("sin"), ""), ("captura", b"no jpeg", "")], motivo=m)
    escenario_rostro("motivo repetido", usuario="agente1", partes=[("captura", jpeg("nc"), "")],
                     motivo=(MOTIVO, None))
    cuerpo, cab = multipart([("motivo_codigo", MOTIVO, ""), ("motivo_codigo", b"nada", ""), ("captura", jpeg("nc"), "")])
    escenario_rostro("motivo repetido, gana el primero", usuario="agente1", cuerpo=cuerpo, cab=cab)
    cuerpo, cab = multipart([("motivo_codigo", MOTIVO, ""), ("captura", jpeg("sin"), "")])
    escenario_rostro("sin CRLF final y basura antes", usuario="agente1",
                     cuerpo=b"preambulo\r\n" + cuerpo[:-2], cab=cab)
    escenario_rostro("tipo y nombre de archivo raros", usuario="agente1",
                     partes=[("captura", jpeg("sin"), '; filename="a.png"\r\nContent-Type: image/png')], motivo=m)
    escenario_rostro("CONTENT-DISPOSITION en mayusculas", usuario="agente1",
                     cuerpo=(b"--L\r\nCONTENT-DISPOSITION: form-data; NAME=\"x\"; name=\"motivo_codigo\"\r\n\r\n"
                             + MOTIVO + b"\r\n--L\r\ncontent-disposition: form-data; name=\"captura\"\r\n\r\n"
                             + jpeg("sin") + b"\r\n--L--\r\n"),
                     cab={"Content-Type": "multipart/form-data; boundary=L"})

    for caso in ["candidato", "sin", "nc", "borrosa", "calidad_503", "calidad_503_otro", "calidad_500_raro",
                 "calidad_502", "calidad_extra", "calidad_bool_1", "calidad_sin_rechazo", "calidad_incoherente",
                 "calidad_422_invalida", "calidad_422_rechazo", "calidad_422_sin_rechazo", "calidad_418",
                 "calidad_301", "calidad_gzip_roto", "lento", "lento_comparar", "comparar_422", "comparar_503",
                 "comparar_500", "enteros", "cuatro", "incoherente", "score_fuera", "score_texto", "score_nan",
                 "extra", "candidato_extra", "duplicada", "gzip", "comparar_gzip_roto"]:
        escenario_rostro("motor " + caso, usuario="agente1", partes=[("captura", jpeg(caso), "")], motivo=m)

    print("== N3: el motor recibe los mismos bytes")
    for api in APIS:
        CLIENTE.delete(DOBLE + "/recibidos")
        captura = jpeg("candidato", 5000)
        rostro(api, "agente1", partes=[("captura", captura, "")], motivo=m)
        recibidos = CLIENTE.get(DOBLE + "/recibidos").json()
        esperado = hashlib.sha256(captura).hexdigest()
        ok = [x["sha256"] == esperado and x["tipo"] == "image/jpeg" and x["traza"] for x in recibidos]
        print(f"{'IGUAL    ' if ok == [True, True] else 'DISTINTO '} N3 {api}: {ok}")

    revision_completa(m)


def nueva_revision(api, caso="candidato", m=None):
    captura = jpeg(caso, 3000)
    r = rostro(api, "agente1", partes=[("captura", captura, "")], motivo=m)
    assert r.status_code == 200 and r.json()["resultado"] == "candidato", (api, caso, r.status_code, r.text[:200])
    cid = r.json()["consulta_id"]
    rid = db(revision_de(cid))
    return cid, rid, captura


async def revision_de(cid):
    cx = await asyncpg.connect(DSN)
    try:
        return str(await cx.fetchval("SELECT id FROM revision WHERE consulta_id = $1", uuid.UUID(cid)))
    finally:
        await cx.close()


def lado(nombre, funcion):
    salida = {api: funcion(api) for api in APIS}
    comparar(nombre, salida["py"], salida["java"])


def revision_completa(m):
    print("== HU-06: revision, imagenes, decision y consultas del agente")
    ids = {api: nueva_revision(api, m=m) for api in APIS}

    def item_cola(api):
        r = pedir(api, "GET", "/v1/revisiones", "revisor1")
        mio = [x for x in r.json()["revisiones"] if x["revision_id"] == ids[api][1]]
        return {"estado": r.status_code, "item": normalizar(json.dumps(mio)), "tipo": r.headers["content-type"]}

    lado("cola: el item propio", item_cola)
    lado("cola: agente (403)", lambda api: resumen(pedir(api, "GET", "/v1/revisiones", "agente1")))
    lado("cola: sin token", lambda api: resumen(pedir(api, "GET", "/v1/revisiones")))
    lado("detalle", lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{ids[api][1]}", "revisor1")))
    lado("detalle con id en mayusculas y llaves",
         lambda api: resumen(pedir(api, "GET", "/v1/revisiones/{" + ids[api][1].upper() + "}", "revisor1")))
    lado("detalle urn:uuid sin guiones",
         lambda api: resumen(pedir(api, "GET", "/v1/revisiones/urn:uuid:" + ids[api][1].replace("-", ""), "revisor1")))
    lado("detalle id invalido", lambda api: resumen(pedir(api, "GET", "/v1/revisiones/xyz", "revisor1")))
    lado("detalle id %E9", lambda api: resumen(pedir(api, "GET", "/v1/revisiones/%E9", "revisor1")))
    lado("detalle id inexistente", lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{uuid.uuid4()}", "revisor1")))
    lado("detalle agente (403)", lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{ids[api][1]}", "agente1")))

    def captura(api, ruta_id=None):
        r = pedir(api, "GET", f"/v1/revisiones/{ruta_id or ids[api][1]}/captura", "revisor1")
        res = resumen(r)
        if r.status_code == 200:
            res["igual_a_la_enviada"] = r.content == ids[api][2]
        return res

    lado("captura", captura)
    lado("captura otra vez (cada apertura se registra)", captura)
    print("== N6: captura cifrada por una API, leida por la otra")
    for de, a in (("py", "java"), ("java", "py")):
        r = pedir(a, "GET", f"/v1/revisiones/{ids[de][1]}/captura", "revisor1")
        ok = r.status_code == 200 and r.content == ids[de][2]
        print(f"{'IGUAL    ' if ok else 'DISTINTO '} N6 cifrada por {de}, leida por {a}: {r.status_code} {ok}")
    for orden in ["1", "2", "3", "0", "01", "x", "%C2%B2", "%D9%A1", "1" * 4301, "-1", "%201"]:
        lado(f"referencia {orden[:12]}",
             lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{ids[api][1]}/referencia/{orden}", "revisor1")))

    for caso in ["persona_rara", "persona_ctrl", "persona_sin_fotos", "persona_500", "persona_png", "persona_texto",
                 "persona_lista", "persona_profunda"]:
        otro = {api: nueva_revision(api, caso, m) for api in APIS}
        lado(f"referencia {caso}", lambda api: resumen(
            pedir(api, "GET", f"/v1/revisiones/{otro[api][1]}/referencia/1", "revisor1")))
        lado(f"bitacora tras referencia {caso}", lambda api: normalizar(json.dumps(db(filas(otro[api][0])), default=str)))

    # consultas del agente
    def consulta_propia(api):
        r = pedir(api, "GET", "/v1/consultas?tipo=rostro", "agente1")
        mio = [x for x in r.json()["consultas"] if x["consulta_id"] == ids[api][0]]
        return {"estado": r.status_code, "item": normalizar(json.dumps(mio))}

    lado("consultas: la propia en la lista", consulta_propia)
    for q in ["", "?tipo=placa", "?tipo=ROSTRO", "?tipo=rostro&tipo=placa", "?tipo=placa&tipo=rostro", "?tipo="]:
        lado(f"consultas {q or 'sin tipo'}", lambda api: {k: v for k, v in resumen(
            pedir(api, "GET", "/v1/consultas" + q, "agente1")).items() if k != "cuerpo" or "consultas" not in v})
    lado("consultas sin token y sin tipo", lambda api: resumen(pedir(api, "GET", "/v1/consultas")))
    lado("consultas revisor (403)", lambda api: resumen(pedir(api, "GET", "/v1/consultas?tipo=rostro", "revisor1")))
    lado("consulta propia", lambda api: resumen(pedir(api, "GET", f"/v1/consultas/{ids[api][0]}", "agente1")))
    lado("consulta ajena (404)", lambda api: resumen(pedir(api, "GET", f"/v1/consultas/{ids[api][0]}", "agente2")))
    lado("consulta id invalido", lambda api: resumen(pedir(api, "GET", "/v1/consultas/xyz", "agente1")))
    lado("GET /v1/consultas/placa", lambda api: resumen(pedir(api, "GET", "/v1/consultas/placa", "agente1")))

    # decision
    def decidir(api, cuerpo, crudo=None, rid=None, cab=None):
        kw = {"content": crudo} if crudo is not None else {"json": cuerpo}
        return resumen(pedir(api, "POST", f"/v1/revisiones/{rid or ids[api][1]}/decision", "revisor1",
                             headers=cab or {}, **kw))

    for nombre, cuerpo, crudo in [
        ("vacio", None, b""), ("no json", None, b"{x"), ("lista", [1], None), ("sin decision", {"motivo": "x" * 12}, None),
        ("decision rara", {"decision": "CONFIRMAR", "motivo": "x" * 12}, None),
        ("motivo corto", {"decision": "descartar", "motivo": "   corto    "}, None),
        ("motivo no texto", {"decision": "descartar", "motivo": 1234567890123}, None),
        ("entero de 4301 digitos", None, b'{"decision": "descartar", "motivo": "motivo largo ok", "x": 1' + b"0" * 4300 + b"}"),
        ("utf-16", None, json.dumps({"decision": "descartar", "motivo": "motivo largo"}).encode("utf-16")),
        ("bytes no utf-8", None, b'{"decision": "descartar", "motivo": "motivo \xff largo"}'),
        ("profundo", None, b'{"a": ' + b"[" * 20000 + b"]" * 20000 + b"}"),
        ("surrogado suelto", None, b'{"decision": "descartar", "motivo": "motivo largo \\ud800 x"}'),
    ]:
        lado(f"decision {nombre}", lambda api: decidir(api, cuerpo, crudo))
    lado("decision sin token", lambda api: resumen(pedir(api, "POST", f"/v1/revisiones/{ids[api][1]}/decision",
                                                             content=b"{x", headers={"Content-Type": "application/json"})))
    lado("decision id inexistente", lambda api: decidir(api, {"decision": "confirmar", "motivo": "x" * 12},
                                                          rid=str(uuid.uuid4())))
    lado("decision valida", lambda api: decidir(api, {"decision": "no_concluyente", "motivo": "  coincide poco  "}))
    lado("decision repetida (409)", lambda api: decidir(api, {"decision": "confirmar", "motivo": "x" * 12}))
    lado("filas tras decidir", lambda api: normalizar(json.dumps(db(filas(ids[api][0])), default=str)))
    lado("captura tras decidir (410)", captura)
    lado("detalle tras decidir", lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{ids[api][1]}", "revisor1")))
    lado("consulta del agente tras decidir", lambda api: resumen(pedir(api, "GET", f"/v1/consultas/{ids[api][0]}", "agente1")))

    # revision propia (ADR-0003): la consulta pasa a ser del revisor en la base
    propia = {api: nueva_revision(api, m=m) for api in APIS}
    for api in APIS:
        db(sql("UPDATE consulta SET agente_id = (SELECT id FROM usuario_perfil WHERE usuario = 'revisor1') "
               "WHERE id = $1", uuid.UUID(propia[api][0])))
    lado("decision sobre la consulta propia (403)",
         lambda api: decidir(api, {"decision": "confirmar", "motivo": "x" * 12}, rid=propia[api][1]))
    lado("bitacora de la consulta propia", lambda api: normalizar(json.dumps(db(filas(propia[api][0])), default=str)))

    # vencida sin purgar
    vence = {api: nueva_revision(api, m=m) for api in APIS}
    for api in APIS:
        db(sql("UPDATE revision SET vence_en = now() - interval '1 second' WHERE id = $1", uuid.UUID(vence[api][1])))
    lado("detalle vencida sin purgar", lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{vence[api][1]}", "revisor1")))
    lado("captura vencida (410)", lambda api: resumen(pedir(api, "GET", f"/v1/revisiones/{vence[api][1]}/captura", "revisor1")))
    lado("consulta vencida para el agente", lambda api: resumen(pedir(api, "GET", f"/v1/consultas/{vence[api][0]}", "agente1")))
    lado("decision vencida (409)", lambda api: decidir(api, {"decision": "confirmar", "motivo": "x" * 12}, rid=vence[api][1]))
    print("PURGA:", json.dumps({api: vence[api][0] for api in APIS}))

    print(f"\nRESUMEN: {RESULTADOS['igual']} iguales, {RESULTADOS['distinto']} distintos")


if __name__ == "__main__":
    main()
    sys.exit(0)
