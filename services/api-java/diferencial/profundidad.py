"""Mayor anidamiento de JSON que acepta cada API antes del RecursionError (500), por los dos caminos:
el cuerpo de FastAPI (login, antes de la sesion) y request.json() de la decision (despues de la sesion)."""

import uuid

import rostro


def acepta(api, camino, d, abre, cierra, medio=b""):
    cuerpo = abre * d + medio + cierra * d
    if camino == "login":
        r = rostro.CLIENTE.post(rostro.APIS[api] + "/v1/auth/login", content=cuerpo,
                                headers={"Content-Type": "application/json"})
    else:
        r = rostro.pedir(api, "POST", f"/v1/revisiones/{uuid.uuid4()}/decision", "revisor1", content=cuerpo)
    return r.status_code != 500


for camino in ("login", "decision"):
    for nombre, abre, cierra, medio in (("listas", b"[", b"]", b""), ("objetos", b'{"a":', b"}", b"1")):
        res = {}
        for api in rostro.APIS:
            lo, hi = 1, 30000
            while lo < hi:
                m = (lo + hi + 1) // 2
                if acepta(api, camino, m, abre, cierra, medio):
                    lo = m
                else:
                    hi = m - 1
            res[api] = lo
        print(camino, nombre, res)
