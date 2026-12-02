"""N9: purga concurrente con una decision en curso (CONTRATO-API-JAVA §4.3).

Con CAPTURA_PURGA_CADA_S=1 en la API que se prueba: crea revisiones que vencen en ~0,6 s y manda la
decision alrededor de ese momento. Al final cada revision tiene que estar decidida (200, DECISION_REVISION)
o vencida (409, REVISION_VENCIDA), nunca las dos ni ninguna, sin captura y con un solo CAPTURA_ELIMINADA.

  python carrera.py <py|java> [cantidad]
"""

import json
import random
import sys
import threading
import time
import uuid

import asyncpg

import rostro


async def estado(cid):
    cx = await asyncpg.connect(rostro.DSN)
    try:
        rev = await cx.fetchval("SELECT estado FROM revision WHERE consulta_id = $1", uuid.UUID(cid))
        con = await cx.fetchval("SELECT estado FROM consulta WHERE id = $1", uuid.UUID(cid))
        cap = await cx.fetchval("SELECT count(*) FROM captura_pendiente WHERE consulta_id = $1", uuid.UUID(cid))
        eventos = [r["tipo_evento"] for r in await cx.fetch(
            "SELECT tipo_evento FROM bitacora WHERE consulta_id = $1 ORDER BY ocurrido_en", uuid.UUID(cid))]
        return rev, con, cap, eventos
    finally:
        await cx.close()


def main(api, n):
    m = (rostro.motivo_valido(api).encode(), None)
    rnd = random.Random(4)
    casos = []
    respuestas = {}

    def decidir(c):
        espera = c["t0"] + 0.6 + rnd.uniform(-0.35, 0.35) - time.monotonic()
        time.sleep(max(0, espera))
        r = rostro.pedir(api, "POST", f"/v1/revisiones/{c['rid']}/decision", "revisor1",
                         json={"decision": "descartar", "motivo": "carrera con la purga"})
        respuestas[c["rid"]] = r.status_code

    hilos = []
    for _ in range(n):  # cada decision sale apenas se crea su revision
        cid, rid, _ = rostro.nueva_revision(api, m=m)
        rostro.db(rostro.sql("UPDATE revision SET vence_en = now() + interval '600 milliseconds' WHERE id = $1",
                             uuid.UUID(rid)))
        c = {"cid": cid, "rid": rid, "t0": time.monotonic()}
        casos.append(c)
        h = threading.Thread(target=decidir, args=(c,))
        h.start()
        hilos.append(h)
    for h in hilos:
        h.join()
    time.sleep(3)  # que la purga alcance a las que vencieron sin decision
    malos, cuenta = [], {"decidida": 0, "vencida": 0}
    for c in casos:
        rev, con, cap, ev = rostro.db(estado(c["cid"]))
        cod = respuestas[c["rid"]]
        ok_decidida = (rev == "decidida" and con == "revisada" and cod == 200 and "DECISION_REVISION" in ev
                       and "REVISION_VENCIDA" not in ev)
        ok_vencida = (rev == "vencida" and con == "vencida" and cod == 409 and "REVISION_VENCIDA" in ev
                      and "DECISION_REVISION" not in ev)
        if not ((ok_decidida or ok_vencida) and cap == 0 and ev.count("CAPTURA_ELIMINADA") == 1):
            malos.append({"rev": rev, "con": con, "cod": cod, "cap": cap, "ev": ev})
        cuenta[rev] = cuenta.get(rev, 0) + 1
    print(f"N9 {api}: {json.dumps(cuenta)}; incoherentes: {len(malos)}")
    for x in malos[:5]:
        print("   ", x)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 30)
