"""Servicio `motor` (ADR-0019, contratos/motor/motor.yaml).

Solo red interna, sin puerto publicado. No guarda nada: recibe el recorte, responde y lo descarta.
Los logs llevan metodo, ruta, estado, duracion e id de traza; nunca la imagen ni los scores.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from contextlib import asynccontextmanager
from importlib.metadata import version as version_paquete

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config, modelos
from app.galeria import Galeria, GaleriaNoDisponible
from app.vision import ImagenInvalida, Vision

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("motor")

CFG = config.cargar()
VERSION_OPENCV = version_paquete("opencv-python-headless")
VERSION_MODELO = (
    f"opencv-{VERSION_OPENCV}+{modelos.etiqueta(modelos.DETECTOR)}+{modelos.etiqueta(modelos.RECONOCEDOR)}"
)

_estado: dict = {"vision": None, "galeria": None}
_parar = threading.Event()


@asynccontextmanager
async def _vida(_: FastAPI):
    vision = await run_in_threadpool(Vision, CFG)
    galeria = Galeria(CFG, vision)
    _estado.update(vision=vision, galeria=galeria)
    hilo = threading.Thread(target=galeria.bucle_de_carga, args=(_parar,), daemon=True)
    hilo.start()
    yield
    _parar.set()


app = FastAPI(title="Movil Buscador Motor", version="0.1.0", docs_url=None, redoc_url=None,
              openapi_url=None, lifespan=_vida)


class ErrorMotor(Exception):
    def __init__(self, estado: int, codigo: str, mensaje: str, rechazo: str | None = None) -> None:
        self.estado, self.codigo, self.mensaje, self.rechazo = estado, codigo, mensaje, rechazo


def _error(estado: int, codigo: str, mensaje: str, rechazo: str | None = None) -> JSONResponse:
    return JSONResponse(status_code=estado,
                        content={"codigo": codigo, "mensaje": mensaje, "rechazo": rechazo})


@app.exception_handler(ErrorMotor)
async def _manejar_motor(_: Request, exc: ErrorMotor) -> JSONResponse:
    return _error(exc.estado, exc.codigo, exc.mensaje, exc.rechazo)


@app.exception_handler(StarletteHTTPException)
async def _manejar_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code in (404, 405):
        return _error(exc.status_code, "SOLICITUD_INVALIDA", "Ruta o método no válido")
    return _error(500, "ERROR_INTERNO", "Falla interna del motor")


@app.exception_handler(Exception)
async def _manejar_otro(_: Request, exc: Exception) -> JSONResponse:
    log.error(json.dumps({"evento": "error_interno", "tipo": type(exc).__name__}))
    return _error(500, "ERROR_INTERNO", "Falla interna del motor")


@app.middleware("http")
async def _registro(request: Request, siguiente):
    inicio = time.perf_counter()
    respuesta = await siguiente(request)
    log.info(json.dumps({
        "metodo": request.method,
        "ruta": request.url.path,
        "estado": respuesta.status_code,
        "duracion_ms": round((time.perf_counter() - inicio) * 1000, 1),
        "id_traza": request.headers.get("x-id-traza"),
    }))
    return respuesta


async def _leer_recorte(request: Request) -> bytes:
    largo = request.headers.get("content-length")
    if largo and largo.isdigit() and int(largo) > CFG.captura_max_bytes:
        raise ErrorMotor(413, "CAPTURA_DEMASIADO_GRANDE", "La captura es demasiado grande")
    datos = await request.body()
    if len(datos) > CFG.captura_max_bytes:
        raise ErrorMotor(413, "CAPTURA_DEMASIADO_GRANDE", "La captura es demasiado grande")
    if not datos:
        raise ErrorMotor(422, "SOLICITUD_INVALIDA", "El cuerpo no es una imagen JPEG")
    return datos


def _vision() -> Vision:
    vision = _estado["vision"]
    if vision is None:
        raise ErrorMotor(503, "MOTOR_NO_LISTO", "El motor no está listo: cargando")
    return vision


def _decodificar(vision: Vision, datos: bytes):
    try:
        return vision.decodificar(datos)
    except ImagenInvalida:
        raise ErrorMotor(422, "SOLICITUD_INVALIDA", "El cuerpo no es una imagen JPEG") from None


@app.get("/salud")
def salud() -> dict:
    galeria: Galeria | None = _estado["galeria"]
    vision: Vision | None = _estado["vision"]
    actual = galeria.actual if galeria else None
    return {
        "estado": galeria.estado if galeria else "cargando",
        "version_opencv": VERSION_OPENCV,
        "modelos": {
            "detector": {"archivo": modelos.DETECTOR,
                         "sha256": vision.sha_detector if vision else modelos.CATALOGO[modelos.DETECTOR][1]},
            "reconocedor": {"archivo": modelos.RECONOCEDOR,
                            "sha256": vision.sha_reconocedor if vision else modelos.CATALOGO[modelos.RECONOCEDOR][1]},
        },
        "version_modelo": VERSION_MODELO,
        "version_galeria": actual.version if actual else None,
        "personas": len(actual.embeddings) if actual else 0,
        "version_umbral": CFG.umbral_version,
    }


@app.post("/calidad")
async def calidad(request: Request) -> dict:
    datos = await _leer_recorte(request)
    vision = _vision()
    img = _decodificar(vision, datos)
    ev = await run_in_threadpool(vision.evaluar, img, con_calidad=True)
    return {"aceptada": ev.rechazo is None, "rechazo": ev.rechazo, "version_modelo": VERSION_MODELO}


def _comparar(vision: Vision, galeria: Galeria, img) -> dict:
    try:
        vigente = galeria.asegurar_vigente()
    except GaleriaNoDisponible:
        raise ErrorMotor(503, "MOTOR_NO_LISTO", "El motor no está listo: sin galería") from None
    ev = vision.evaluar(img, con_calidad=False)
    if ev.alineado is None:
        raise ErrorMotor(422, "CAPTURA_NO_COMPARABLE", "El recorte no tiene exactamente un rostro",
                         ev.rechazo)
    consulta = vision.embedding(ev.alineado)
    scores = sorted(
        ((pid, max(vision.similitud(consulta, e) for e in embs)) for pid, embs in vigente.embeddings.items()),
        key=lambda x: x[1], reverse=True,
    )
    score_max = scores[0][1]
    if score_max >= CFG.umbral_alto:
        banda = "candidato"
        candidatos = [{"persona_id": pid, "score": round(max(-1.0, min(1.0, s)), 4)}
                      for pid, s in scores[:3] if s >= CFG.umbral_alto]
    elif score_max >= CFG.umbral_bajo:
        banda, candidatos = "no_concluyente", []
    else:
        banda, candidatos = "sin_coincidencia", []
    return {
        "banda": banda,
        "score_max": round(max(-1.0, min(1.0, score_max)), 4),
        "candidatos": candidatos,
        "version_modelo": VERSION_MODELO,
        "version_umbral": CFG.umbral_version,
        "version_galeria": vigente.version,
    }


@app.post("/comparar")
async def comparar(request: Request) -> dict:
    datos = await _leer_recorte(request)
    vision = _vision()
    galeria: Galeria = _estado["galeria"]
    if galeria.estado == "cargando":
        raise ErrorMotor(503, "MOTOR_NO_LISTO", "El motor no está listo: cargando")
    img = _decodificar(vision, datos)
    return await run_in_threadpool(_comparar, vision, galeria, img)
