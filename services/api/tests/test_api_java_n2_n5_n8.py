"""Pruebas de caja negra del corte de Java (CONTRATO-API-JAVA §4.3, adenda 2 M-18)."""

from __future__ import annotations

import hashlib
import json
import re
from uuid import UUID

import pytest

from ayudas_hu01 import ERRORES
from ayudas_rostro import jpeg_con_orden, nueva_id
from test_hu05_rostro import (  # noqa: F401 (fixtures y utilidades)
    _FUERA, CANDIDATOS, agente, api, con_doble, consultar, doble, problemas_resultado,
)


def test_n2_candidato_no_deja_jpeg_en_api(api, agente):
    """R6. Buscar en la raíz del proceso, incluidos /tmp y los temporales multipart."""
    marca_jpeg = nueva_id()
    jpeg = jpeg_con_orden(id=marca_jpeg, banda="candidato", candidatos=CANDIDATOS)
    assert marca_jpeg.encode("ascii") in jpeg
    respuesta = consultar(api, agente, jpeg)
    assert problemas_resultado(respuesta, "candidato", "pendiente_revision") == []

    marca_control = nueva_id()
    ruta_control = f"/tmp/tester-n2-{marca_control}"
    creado = api.compose(
        "exec", "-T", "api", "sh", "-ec", 'umask 077; set -C; printf "%s" "$2" > "$1"',
        "sh", ruta_control, marca_control, timeout=30,
    )
    assert creado.returncode == 0, "no se pudo crear el control en /tmp de api"
    try:
        archivos = api.buscar_marcas("api", [marca_control, marca_jpeg], _FUERA)
        assert ruta_control in archivos[marca_control], "el auxiliar no encontró el control en /tmp"
        assert archivos[marca_jpeg] == [], f"quedó la marca del JPEG: {archivos[marca_jpeg]}"
    finally:
        borrado = api.compose(
            "exec", "-T", "api", "sh", "-ec", 'rm -f -- "$1"; test ! -e "$1"',
            "sh", ruta_control, timeout=30,
        )
        assert borrado.returncode == 0, "no se pudo retirar el control de /tmp de api"


def test_n3_motor_recibe_los_mismos_bytes(api, agente, doble):
    """R7. El doble calcula el hash de cada cuerpo recibido."""
    ident = nueva_id()
    jpeg = jpeg_con_orden(id=ident, banda="candidato", candidatos=CANDIDATOS)
    esperado = hashlib.sha256(jpeg).hexdigest()
    respuesta = consultar(api, agente, jpeg)
    assert problemas_resultado(respuesta, "candidato", "pendiente_revision") == []
    registros = doble.registros(ident)
    assert sorted(fila["ruta"] for fila in registros) == ["/calidad", "/comparar"]
    for fila in registros:
        assert fila["sha256"] == esperado, fila["ruta"]


# HTTP intermedio solo para conservar las cabeceras duplicadas y enviar literalmente
# los dos pedidos inválidos de V24/V26. El contenedor de pruebas usa la red interna.
_PEDIDO_HTTP = r'''
import http.client
import json
import socket
import sys

pedido = json.load(sys.stdin)
lineas = [
    "GET " + pedido["ruta"] + " HTTP/1.1",
    "Host: api:8000",
    "Connection: close",
]
if pedido["token"]:
    lineas.append("Authorization: Bearer " + pedido["token"])
if pedido["cabecera_invalida"]:
    lineas.append("X-Cabecera Invalida: prueba")

with socket.create_connection(("api", 8000), timeout=10) as conexion:
    conexion.sendall(("\r\n".join(lineas) + "\r\n\r\n").encode("ascii"))
    respuesta = http.client.HTTPResponse(conexion)
    respuesta.begin()
    print(json.dumps([respuesta.status, respuesta.getheaders(), respuesta.read().decode("utf-8")]))
'''


def _comprobar_error(sistema, ruta, estado, codigo, mensaje, *, token=None, cabecera_invalida=False):
    entrada = json.dumps(dict(ruta=ruta, token=token, cabecera_invalida=cabecera_invalida))
    proceso = sistema.en_red(_PEDIDO_HTTP, entrada=entrada, timeout=30)
    assert proceso.returncode == 0, "no se obtuvo una respuesta HTTP de la API"
    real, cabeceras, cuerpo = json.loads(proceso.stdout)
    assert real == estado
    no_store = [valor for nombre, valor in cabeceras if nombre.lower() == "cache-control"]
    trazas = [valor for nombre, valor in cabeceras if nombre.lower() == "x-id-traza"]
    tipo = [valor.split(";", 1)[0].strip().lower()
            for nombre, valor in cabeceras if nombre.lower() == "content-type"]
    assert no_store == ["no-store"]
    assert len(trazas) == 1
    assert str(UUID(trazas[0])) == trazas[0].lower()
    assert tipo == ["application/json"]
    if estado == 401:
        desafio = [valor for nombre, valor in cabeceras if nombre.lower() == "www-authenticate"]
        assert desafio == ["Bearer"]
    assert not re.search(
        r"<!doctype\s+html|</?(?:html|head|body)\b|traceback|stack\s*trace|"
        r"\bat\s+[\w.$]+\([^)]*\.java:\d+\)",
        cuerpo, re.IGNORECASE,
    )
    error = json.loads(cuerpo)
    assert isinstance(error, dict) and set(error) == {"codigo", "mensaje", "id_traza"}
    assert error["codigo"] == codigo
    assert error["id_traza"] == trazas[0]
    assert isinstance(error["mensaje"], str) and error["mensaje"].strip()
    if mensaje is not None:
        assert error["mensaje"] == mensaje


@pytest.mark.parametrize(
    "ruta,codigo,usuario",
    [
        pytest.param("/v1/me", "NO_AUTENTICADO", None, id="401"),
        pytest.param("/v1/bitacora", "SIN_PERMISO", "agente1", id="403"),
    ],
)
def test_n4_errores_de_seguridad(sistema, ruta, codigo, usuario):
    estado, mensaje = ERRORES[codigo]
    token = sistema.token(usuario) if usuario else None
    _comprobar_error(sistema, ruta, estado, codigo, mensaje, token=token)


@pytest.mark.parametrize(
    "ruta,cabecera_invalida",
    [
        pytest.param("/v1/revisiones/%ZZ/captura", False, id="ruta-v26"),
        pytest.param("/v1/salud", True, id="cabecera-v24"),
    ],
)
def test_n4_pedido_http_invalido(sistema, ruta, cabecera_invalida):
    _comprobar_error(sistema, ruta, 400, "SOLICITUD_INVALIDA", None,
                     cabecera_invalida=cabecera_invalida)


def test_n4_error_sin_pagina_del_framework(sistema):
    _comprobar_error(sistema, "/error", 404, "NO_ENCONTRADO", "El recurso solicitado no existe.")


@pytest.mark.parametrize("ruta", ["/actuator", "/actuator/health"])
def test_n5_actuator_no_expuesto(sistema, ruta):
    _comprobar_error(sistema, ruta, 404, "NO_ENCONTRADO", "El recurso solicitado no existe.")


def test_n8_api_sin_python(sistema):
    comprobacion = sistema.compose(
        "exec", "-T", "api", "sh", "-c",
        "! command -v python >/dev/null && ! command -v python3 >/dev/null",
        timeout=30,
    )
    assert comprobacion.returncode == 0, "api tiene python/python3 o falló la comprobación"
