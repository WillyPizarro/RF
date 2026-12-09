"""Rutas de escritura con ;x y variantes, CON sesion y cuerpo valido (hallazgo 1 del bloque 4).

Cada pedido va a las dos API. Se comparan estado, cuerpo y cabeceras, y ademas se cuenta que ninguna
variante haya escrito en la base (consultas, revisiones decididas, bitacora; un login o logout se ve en la respuesta): si Spring
llegara al handler de placa, rostro, decision o auth, Python no lo haria.

  python escritura.py
"""

import json

import asyncpg

import rostro

VARIANTES = [";", ";x", ";x=1", ";x;y", "%3B", "%3Bx", "%3bx=1", ";%3B", "%3B;x"]


async def conteo():
    cx = await asyncpg.connect(rostro.DSN)
    try:
        return {
            "consulta": await cx.fetchval("SELECT count(*) FROM consulta"),
            "decidida": await cx.fetchval("SELECT count(*) FROM revision WHERE estado <> 'pendiente'"),
            "bitacora": await cx.fetchval("SELECT count(*) FROM bitacora"),
        }
    finally:
        await cx.close()


def main():
    motivo = rostro.motivo_valido("py")
    # Una revision pendiente por API, para la decision.
    rid = {api: rostro.nueva_revision(api, m=(motivo.encode(), None))[1] for api in rostro.APIS}
    for api in rostro.APIS:  # tokens antes de contar las sesiones
        rostro.token(api, "agente1")
        rostro.token(api, "revisor1")
    multipart, cab_mp = rostro.multipart([("motivo_codigo", motivo.encode(), ""),
                                          ("imagen", rostro.jpeg("candidato"), "c.jpg")])
    login = {"usuario": "agente1", "clave": rostro.CLAVE}

    def casos(api):
        """(nombre, metodo, ruta, usuario, kwargs) para cada ruta de escritura y cada variante."""
        out = []
        for v in VARIANTES:
            out += [
                (f"placa{v}", "POST", f"/v1/consultas/placa{v}", "agente1",
                 {"json": {"placa": "ABC-123", "motivo_codigo": motivo}}),
                (f"rostro{v}", "POST", f"/v1/consultas/rostro{v}", "agente1",
                 {"content": multipart, "headers": cab_mp}),
                (f"consultas{v}/placa", "POST", f"/v1/consultas{v}/placa", "agente1",
                 {"json": {"placa": "ABC-123", "motivo_codigo": motivo}}),
                (f"v1{v}/consultas/rostro", "POST", f"/v1{v}/consultas/rostro", "agente1",
                 {"content": multipart, "headers": cab_mp}),
                (f"decision{v}", "POST", f"/v1/revisiones/{rid[api]}/decision{v}", "revisor1",
                 {"json": {"decision": "descartar", "motivo": "variante con punto y coma"}}),
                (f"revisiones{v}/id/decision", "POST", f"/v1/revisiones{v}/{rid[api]}/decision", "revisor1",
                 {"json": {"decision": "descartar", "motivo": "variante con punto y coma"}}),
                (f"login{v}", "POST", f"/v1/auth/login{v}", None, {"json": login}),
                (f"auth{v}/login", "POST", f"/v1/auth{v}/login", None, {"json": login}),
                (f"logout{v}", "POST", f"/v1/auth/logout{v}", "agente1", {}),
                (f"refresh{v}", "POST", f"/v1/auth/refresh{v}", None, {"json": {"token_renovacion": "x"}}),
                (f"GET consultas/placa{v}", "GET", f"/v1/consultas/placa{v}", "agente1", {}),
                (f"PUT consultas/rostro{v}", "PUT", f"/v1/consultas/rostro{v}", "agente1", {}),
            ]
        return out

    antes = rostro.db(conteo())
    salidas = {api: [(c[0], rostro.resumen(rostro.pedir(api, c[1], c[2], c[3], **c[4]))) for c in casos(api)]
               for api in rostro.APIS}
    despues = rostro.db(conteo())
    for (nombre, py), (_, java) in zip(salidas["py"], salidas["java"]):
        rostro.comparar(f"N4 {nombre}", py, java)
    rostro.comparar("N4 ninguna variante escribio en la base", {}, {k: despues[k] - antes[k]
                                                                    for k in antes if despues[k] != antes[k]})
    print("RESUMEN:", rostro.RESULTADOS["igual"], "iguales,", rostro.RESULTADOS["distinto"], "distintos")
    print("ESTADOS:", json.dumps(sorted({(n, r["estado"]) for n, r in salidas["java"]})[:12]))


if __name__ == "__main__":
    main()
