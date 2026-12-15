"""Ayudas de HU-05 (CONTRATO-HU-05 v1.2): recortes JPEG sintéticos con la orden para el doble del
motor, y el doble en marcha en la red interna (§3 "Reemplazable").

Los recortes son mosaicos de grises (`services/simuladores/tests/ayudas_jpeg.py`), **no rostros**:
la banda la decide la orden que va en el segmento COM (`motor_doble/motor_doble.py`).
"""

from __future__ import annotations

import importlib.util
import json
import uuid
from pathlib import Path

_AQUI = Path(__file__).resolve().parent
_JPEG = _AQUI.parent.parent / "simuladores" / "tests" / "ayudas_jpeg.py"
_spec = importlib.util.spec_from_file_location("ayudas_jpeg_simuladores", _JPEG)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
jpeg_sintetico = _mod.jpeg_sintetico

DIR_DOBLE = _AQUI / "motor_doble"
PUERTO_MOTOR = 8002  # contratos/motor/motor.yaml, servers
SERVICIO_DOBLE = "motor-doble"
URL_DOBLE = f"http://{SERVICIO_DOBLE}:{PUERTO_MOTOR}"


def nueva_id() -> str:
    return "t-" + uuid.uuid4().hex[:12]


def jpeg_con_orden(semilla: int = 1, ancho: int = 64, alto: int = 64, **orden) -> bytes:
    """Un recorte JPEG con la orden para el doble (`id`, `calidad`, `banda`, `score_max`,
    `candidatos`, `latencia_ms`, `latencia_en`, `falla`, `falla_en`). La orden siempre lleva una
    `id` única, aunque no se pida, para que el JPEG sea único."""
    orden.setdefault("id", nueva_id())
    return jpeg_sintetico(semilla, "doble:" + json.dumps(orden, separators=(",", ":")), ancho, alto)


def jpeg_de_tamano(n: int, **orden) -> bytes:
    """Un JPEG válido de exactamente `n` bytes: el mosaico más segmentos COM de relleno, puestos
    después de la orden y antes de las tablas (el decodificador los ignora)."""
    base = jpeg_con_orden(7, **orden)
    falta = n - len(base)
    assert falta == 0 or falta >= 4, f"no se puede rellenar {falta} bytes"
    relleno = b""
    while falta:
        datos = min(falta - 4, 65533)
        if 0 < falta - 4 - datos < 4:  # que el último segmento no quede de menos de 4 bytes
            datos -= 4
        relleno += b"\xFF\xFE" + (datos + 2).to_bytes(2, "big") + b"\0" * datos
        falta -= datos + 4
    i = base.index(b"\xFF\xDB")  # DQT
    j = base[:i] + relleno + base[i:]
    assert len(j) == n
    return j


def jpeg_mayor_que(limite: int, **orden) -> bytes:
    """Un JPEG válido de `limite` + 1 bytes."""
    return jpeg_de_tamano(limite + 1, **orden)


RUTA_ROSTRO = "/v1/consultas/rostro"
MAX_CAPTURA = 1_048_576  # CAPTURA_MAX_BYTES
MSG_MOTOR = "No se pudo completar la verificación; intente nuevamente"
MSG_GRANDE = "La captura es demasiado grande"
MENSAJES_RECHAZO = {  # §6 ROS-03 (servidor)
    "sin_rostro": "No se detectó un rostro",
    "varios_rostros": "Hay más de una persona en la foto",
    "borrosa": "Imagen borrosa",
    "exposicion": "Más luz",
}
RESULTADOS = ("candidato", "no_concluyente", "sin_coincidencia", "captura_rechazada")

# Formato estándar de error (ayudas_hu01.problemas_error) con los códigos nuevos de HU-05.
from ayudas_hu03 import ERRORES  # noqa: E402  (ya trae MOTIVO_REQUERIDO de HU-03)

ERRORES.update({
    "CAPTURA_DEMASIADO_GRANDE": (413, MSG_GRANDE),
    "MOTOR_NO_DISPONIBLE": (503, MSG_MOTOR),
    "MOTOR_RESPUESTA_INVALIDA": (502, MSG_MOTOR),
})


def multipart(campos: dict[str, str | None], captura: bytes | None = None,
              nombre_archivo: str = "recorte.jpg", tipo: str = "image/jpeg") -> tuple[bytes, str]:
    """(cuerpo, Content-Type) de un multipart/form-data con los campos de texto y `captura`.
    Un campo en None no se manda."""
    limite = "----tester" + uuid.uuid4().hex
    partes: list[bytes] = []
    for k, v in campos.items():
        if v is None:
            continue
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'
                      .encode() + v.encode("utf-8") + b"\r\n")
    if captura is not None:
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="captura"; '
                      f'filename="{nombre_archivo}"\r\nContent-Type: {tipo}\r\n\r\n'.encode()
                      + captura + b"\r\n")
    return b"".join(partes) + f"--{limite}--\r\n".encode(), f"multipart/form-data; boundary={limite}"


def pedido_rostro(token: str | None, captura: bytes | None, motivo: str | None = "operativo",
                  texto: str | None = None, **kw) -> dict:
    """Un pedido para `Sistema.lote`: POST /v1/consultas/rostro en multipart."""
    cuerpo, tipo = multipart({"motivo_codigo": motivo, "motivo_texto": texto}, captura,
                             **{k: kw.pop(k) for k in ("nombre_archivo", "tipo") if k in kw})
    return {"metodo": "POST", "ruta": RUTA_ROSTRO, "crudo": cuerpo, "token": token,
            "cabeceras": {"Content-Type": tipo}, **kw}


class Doble:
    """El doble en marcha, controlado desde la red interna (contenedor de pruebas del arnés)."""

    def __init__(self, sistema) -> None:
        self.s = sistema

    def _pedir(self, metodo: str, ruta: str, **kw):
        return self.s.lote([{"metodo": metodo, "url": URL_DOBLE + ruta, **kw}])[0]

    def estado(self, estado: str) -> None:
        r = self._pedir("PUT", "/_control", json={"estado": estado})
        assert r.estado == 200, f"no se pudo poner el doble en {estado}: {r}"

    def registros(self, ident: str) -> list[dict]:
        r = self._pedir("GET", f"/_llamadas?id={ident}")
        assert r.estado == 200, r
        return r.json()

    def llamadas(self, ident: str, ruta: str | None = None) -> int:
        return sum(1 for f in self.registros(ident) if ruta is None or f["ruta"] == ruta)

    def salud(self):
        return self._pedir("GET", "/salud")


def override_compose(destino: Path) -> Path:
    """Escribe (fuera del repositorio) un compose que agrega el doble a la red interna y apunta
    `MOTOR_URL` de la API a él. Rutas absolutas: no depende de dónde resuelve compose."""
    texto = f"""services:
  {SERVICIO_DOBLE}:
    image: python:3.12.8-slim
    command: ["python", "/doble/motor_doble.py", "--puerto", "{PUERTO_MOTOR}"]
    volumes:
      - type: bind
        source: {DIR_DOBLE.as_posix()}
        target: /doble
        read_only: true
    networks: [interna]
    read_only: true
  api:
    environment:
      MOTOR_URL: {URL_DOBLE}
"""
    destino.write_text(texto, encoding="utf-8")
    return destino
