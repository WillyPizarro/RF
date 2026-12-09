"""Doble del motor biometrico y de la fuente requisitorias-personas, para el diferencial de DEV-B.

Solo datos sinteticos: no hay rostros ni fotos reales. La "captura" es un falso JPEG (FF D8 FF y texto)
con una marca CASO=<nombre>; que elige la respuesta. Corre en la imagen de la API en Python, en la red
interna del entorno aislado, sin puertos publicados.

- POST /calidad y /comparar: respuestas segun la marca. Guarda el sha256 de cada cuerpo recibido (N3).
- GET /recibidos: los sha256 recibidos, en orden. DELETE /recibidos los borra.
- GET /personas/{id} y /personas/{id}/fotos/{foto}: la fuente de personas, segun el id.
"""

import asyncio
import gzip
import hashlib
import json
import re

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

RECIBIDOS: list[dict] = []
CALIDAD_OK = {"aceptada": True, "rechazo": None, "version_modelo": "modelo-1"}


def _caso(cuerpo: bytes) -> str:
    m = re.search(rb"CASO=([a-z0-9_]+);", cuerpo)
    return m.group(1).decode() if m else "candidato"


def _json(datos, estado=200, gz=False):
    crudo = json.dumps(datos).encode()
    if gz:
        return Response(gzip.compress(crudo), estado, media_type="application/json",
                        headers={"Content-Encoding": "gzip"})
    return Response(crudo, estado, media_type="application/json")


def _error(estado, codigo, rechazo=None):
    return _json({"codigo": codigo, "mensaje": "x", "rechazo": rechazo}, estado)


async def calidad(request: Request):
    cuerpo = await request.body()
    caso = _caso(cuerpo)
    RECIBIDOS.append({"op": "calidad", "sha256": hashlib.sha256(cuerpo).hexdigest(),
                      "tipo": request.headers.get("content-type"), "traza": bool(request.headers.get("x-id-traza"))})
    if caso == "lento":
        await asyncio.sleep(5)
    if caso == "lento_comparar":
        await asyncio.sleep(1.2)
    tabla = {
        "borrosa": lambda: _json({"aceptada": False, "rechazo": "borrosa", "version_modelo": "modelo-1"}),
        "calidad_503": lambda: _error(503, "MOTOR_NO_LISTO"),
        "calidad_503_otro": lambda: _error(503, "ERROR_INTERNO"),
        "calidad_500_raro": lambda: Response(b"no es json", 500),
        "calidad_502": lambda: Response(b"", 502),
        "calidad_extra": lambda: _json({**CALIDAD_OK, "otro": 1}),
        "calidad_bool_1": lambda: _json({**CALIDAD_OK, "aceptada": 1}),
        "calidad_sin_rechazo": lambda: _json({"aceptada": True, "version_modelo": "modelo-1"}),
        "calidad_incoherente": lambda: _json({"aceptada": True, "rechazo": "borrosa", "version_modelo": "m"}),
        "calidad_422_invalida": lambda: _error(422, "SOLICITUD_INVALIDA"),
        "calidad_422_rechazo": lambda: _error(422, "CAPTURA_NO_COMPARABLE", "exposicion"),
        "calidad_422_sin_rechazo": lambda: _error(422, "CAPTURA_NO_COMPARABLE"),
        "calidad_418": lambda: _json({}, 418),
        "calidad_301": lambda: Response(b"", 301, headers={"Location": "/x"}),
        "calidad_gzip_roto": lambda: Response(b"no es gzip", 200, headers={"Content-Encoding": "gzip"}),
    }
    return tabla.get(caso, lambda: _json(CALIDAD_OK))()


def _comparacion(banda, score_max, candidatos, **extra):
    return {"banda": banda, "score_max": score_max, "candidatos": candidatos, "version_modelo": "modelo-1",
            "version_umbral": "umbral-1", "version_galeria": "galeria-1", **extra}


CAND = [{"persona_id": "p-1", "score": 0.91}, {"persona_id": "p-2", "score": 0.87}]


async def comparar(request: Request):
    cuerpo = await request.body()
    caso = _caso(cuerpo)
    RECIBIDOS.append({"op": "comparar", "sha256": hashlib.sha256(cuerpo).hexdigest(),
                      "tipo": request.headers.get("content-type"), "traza": bool(request.headers.get("x-id-traza"))})
    if caso == "lento_comparar":
        await asyncio.sleep(1.2)
    tabla = {
        "sin": lambda: _json(_comparacion("sin_coincidencia", 0.12, [])),
        "nc": lambda: _json(_comparacion("no_concluyente", 0.55, [])),
        "comparar_422": lambda: _error(422, "CAPTURA_NO_COMPARABLE", "varios_rostros"),
        "comparar_503": lambda: _error(503, "MOTOR_NO_LISTO"),
        "comparar_500": lambda: _error(500, "ERROR_INTERNO"),
        "enteros": lambda: _json(_comparacion("candidato", 1, [{"persona_id": "p-1", "score": 1}])),
        "cuatro": lambda: _json(_comparacion("candidato", 0.9, CAND * 2)),
        "incoherente": lambda: _json(_comparacion("sin_coincidencia", 0.9, CAND)),
        "score_fuera": lambda: _json(_comparacion("candidato", 1.5, CAND)),
        "score_texto": lambda: _json(_comparacion("candidato", "0.9", CAND)),
        "score_nan": lambda: Response(json.dumps(_comparacion("candidato", 0.9, CAND)).replace("0.9,", "NaN,", 1)
                                      .encode(), media_type="application/json"),
        "extra": lambda: _json(_comparacion("candidato", 0.9, CAND, otro=True)),
        "candidato_extra": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "p-1", "score": 0.9, "x": 1}])),
        "duplicada": lambda: Response(b'{"banda": "sin_coincidencia", "banda": "candidato", "score_max": 0.9, '
                                      b'"candidatos": [{"persona_id": "p-1", "score": 0.9}], "version_modelo": "m", '
                                      b'"version_umbral": "u", "version_galeria": "g"}', media_type="application/json"),
        "gzip": lambda: _json(_comparacion("candidato", 0.9, CAND), gz=True),
        "comparar_gzip_roto": lambda: Response(b"x", 200, headers={"Content-Encoding": "gzip"}),
        "persona_rara": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "a b/../c?d#e", "score": 0.9}])),
        "persona_ctrl": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "a\nb", "score": 0.9}])),
        "persona_sin_fotos": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "sinfotos", "score": 0.9}])),
        "persona_500": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "p-500", "score": 0.9}])),
        "persona_png": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "p-png", "score": 0.9}])),
        "persona_texto": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "p-txt", "score": 0.9}])),
        "persona_lista": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "p-lista", "score": 0.9}])),
        "persona_profunda": lambda: _json(_comparacion("candidato", 0.9, [{"persona_id": "p-prof", "score": 0.9}])),
        "lento_comparar": lambda: _json(_comparacion("candidato", 0.9, CAND)),
    }
    return tabla.get(caso, lambda: _json(_comparacion("candidato", 0.9, CAND)))()


async def recibidos(request: Request):
    if request.method == "DELETE":
        RECIBIDOS.clear()
        return Response(status_code=204)
    return JSONResponse(RECIBIDOS)


async def personas(request: Request):
    crudo = request.scope["raw_path"].decode("latin-1")
    partes = crudo.split("/")
    pid = partes[2] if len(partes) > 2 else ""
    if len(partes) == 3:
        if pid == "sinfotos":
            return _json({"foto_ids": []})
        if pid == "p-500":
            return _json({"x": 1}, 500)
        if pid == "p-lista":
            return _json(["no", "es", "objeto"])
        if pid == "p-prof":
            return Response(b"[" * 20000 + b"]" * 20000, media_type="application/json")
        # Esquema Persona completo (sintetico) para el aviso al 105 (HU-09). La foto de referencia solo lee
        # foto_ids, asi que los campos de mas no cambian el diferencial de rostro.
        return _json({"foto_ids": ["f-1", "f-2"], "persona_id": pid, "nombres": "Nombre " + pid,
                      "apellidos": "Apellido Sintetico", "documento": "SIM-00000000",
                      "requisitoria": {"codigo": "SIM-RQP-" + pid, "motivo": "Simulada", "autoridad": "Simulada",
                                       "fecha_emision": "2023-01-01"},
                      "es_sintetico": True})
    tipo = {"p-png": "image/png", "p-txt": "text/plain"}.get(pid, "image/jpeg")
    return Response(b"\xff\xd8\xffREFERENCIA-SINTETICA " + crudo.encode("latin-1"), media_type=tipo)


app = Starlette(routes=[
    Route("/calidad", calidad, methods=["POST"]),
    Route("/comparar", comparar, methods=["POST"]),
    Route("/recibidos", recibidos, methods=["GET", "DELETE"]),
    Route("/personas/{resto:path}", personas, methods=["GET"]),
])
