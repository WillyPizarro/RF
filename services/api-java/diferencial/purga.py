"""Purga a las 24 h (CONTRATO-API-JAVA 1.13) para el diferencial de DEV-B.

  python purga.py crear <py|java>   crea, por esa API, una revision vencida y una captura huerfana
                                    (revision decidida en la base sin borrar su captura, ya vencida)
  python purga.py ver '<json>'      filas normalizadas de esas consultas

Se usa con la otra API detenida y reiniciando la que se prueba (la purga corre al arrancar).
"""

import json
import sys
import uuid

import rostro


def crear(api):
    m = (rostro.motivo_valido(api).encode(), None)
    vencida, rid_v, _ = rostro.nueva_revision(api, m=m)
    huerfana, rid_h, _ = rostro.nueva_revision(api, m=m)
    rostro.db(rostro.sql("UPDATE revision SET vence_en = now() - interval '1 second' WHERE id = $1", uuid.UUID(rid_v)))
    rostro.db(rostro.sql("UPDATE revision SET estado = 'decidida' WHERE id = $1", uuid.UUID(rid_h)))
    print(json.dumps({"vencida": vencida, "huerfana": huerfana}))


def ver(ids):
    for nombre, cid in json.loads(ids).items():
        print(nombre, rostro.normalizar(json.dumps(rostro.db(rostro.filas(cid)), default=str)))


if __name__ == "__main__":
    crear(sys.argv[2]) if sys.argv[1] == "crear" else ver(sys.argv[2])
