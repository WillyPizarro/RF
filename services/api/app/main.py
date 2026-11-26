"""API Movil Buscador: unico punto de entrada de la app (ADR-0001)."""

import asyncio
import contextlib
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import obtener_config
from app.errores import registrar_manejadores
from app.auth import router as router_auth
from app.captura import bucle_de_purga
from app.consulta_bitacora import router as router_bitacora
from app.consultas import router as router_consultas
from app.perfil import router as router_perfil
from app.placas import router as router_placas
from app.revisiones import router as router_revisiones
from app.rostro import router as router_rostro
from app.salud import router as router_salud
from app.traza import registrar_middleware_traza


@asynccontextmanager
async def _vida(_: FastAPI):
    # Vencimiento de las capturas de candidatos a las 24 h (ADR-0008, CONTRATO-HU-05 §4).
    purga = asyncio.create_task(bucle_de_purga())
    try:
        yield
    finally:
        purga.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await purga


def crear_app() -> FastAPI:
    app = FastAPI(
        title="Movil Buscador API",
        version=obtener_config().version,
        docs_url=None,
        redoc_url=None,
        lifespan=_vida,
    )
    registrar_manejadores(app)
    registrar_middleware_traza(app)
    app.include_router(router_salud)
    app.include_router(router_auth)
    app.include_router(router_perfil)
    app.include_router(router_placas)
    app.include_router(router_rostro)
    app.include_router(router_revisiones)
    app.include_router(router_consultas)
    app.include_router(router_bitacora)
    return app


app = crear_app()
