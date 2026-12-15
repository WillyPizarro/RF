"""Doble del motor biométrico (CONTRATO-HU-05 v1.2 §3 "Reemplazable"; `contratos/motor/motor.yaml`).

Cumple `contratos/motor/motor.yaml` (GET /salud, POST /calidad, POST /comparar, puerto 8002) para
que la API, con `MOTOR_URL` apuntando aquí, responda las formas de §1 y §2 **sin depender de los
umbrales ni de rostros**: la banda, los scores y las fallas los decide la prueba.

**Cómo decide.** Cada prueba manda un JPEG sintético (`ayudas_rostro.jpeg_con_orden`) con un
segmento COM `doble:{json}`. Así cada pedido lleva su propia orden y las pruebas en paralelo no se
pisan. Claves de la orden (todas opcionales):
- `id`: etiqueta para contar las llamadas que la llevan (`GET /_llamadas?id=…`);
- `calidad`: `"ok"` (por defecto) o un código de rechazo (`sin_rostro`, `varios_rostros`,
  `borrosa`, `exposicion`). Con un rechazo, `/comparar` responde `422 CAPTURA_NO_COMPARABLE`;
- `banda`, `score_max` y `candidatos` (`[[persona_id, score], …]`): la respuesta de `/comparar`.
  Por defecto `sin_coincidencia` con `score_max` 0.1;
- `latencia_ms` y `latencia_en` (`"comparar"`, `"calidad"` o `"ambas"`, por defecto `"ambas"`);
- `falla` y `falla_en` (igual): `"500"`, `"503"`, `"invalida"` (un 200 que no cumple el
  contrato), `"no_json"` (un 200 que no es JSON) o `"cortar"` (cierra la conexión sin responder).

Sin orden (otro JPEG cualquiera) responde calidad aceptada y `sin_coincidencia`.

**Estado global** (lo que no depende del pedido): `PUT /_control` con `{"estado": "listo" |
"cargando" | "sin_galeria"}`. Con un estado distinto de `listo`, `/comparar` responde
`503 MOTOR_NO_LISTO`; con `cargando`, también `/calidad`.

**Lo que se registra** (`GET /_llamadas`, `DELETE /_llamadas`): la ruta, el `id` de la orden,
el `X-Id-Traza`, el tamaño, el SHA-256 del cuerpo y la hora. **Nunca la imagen**: el doble no escribe nada en
disco y descarta el cuerpo al responder (ADR-0008, el mismo criterio que el motor).

Solo biblioteca estándar. Las rutas `/_control` y `/_llamadas` no son del contrato: son del doble.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

MAX_BYTES = 1_048_576
RECHAZOS = ("sin_rostro", "varios_rostros", "borrosa", "exposicion")
VERSION_MODELO = "doble-tester+sin-modelo"
VERSION_UMBRAL = "doble-tester"
VERSION_GALERIA = "g-doble-tester"


def _modelo(nombre: str) -> dict:
    return {"archivo": nombre, "sha256": hashlib.sha256(nombre.encode()).hexdigest()}


def orden_del_jpeg(cuerpo: bytes) -> dict:
    """La orden `doble:{json}` del primer segmento COM del JPEG, o {} si no hay."""
    i = 2
    while i + 4 <= len(cuerpo) and cuerpo[i] == 0xFF:
        marcador = cuerpo[i + 1]
        if marcador in (0xD9, 0xDA):  # EOI o inicio del escaneo: ya no hay COM
            break
        largo = int.from_bytes(cuerpo[i + 2:i + 4], "big")
        if marcador == 0xFE:
            texto = cuerpo[i + 4:i + 2 + largo].decode("utf-8", errors="replace")
            if texto.startswith("doble:"):
                try:
                    orden = json.loads(texto[len("doble:"):])
                    return orden if isinstance(orden, dict) else {}
                except ValueError:
                    return {}
        i += 2 + largo
    return {}


class Estado:
    def __init__(self) -> None:
        self.bloqueo = threading.Lock()
        self.estado = "listo"
        self.llamadas: list[dict] = []

    def anotar(self, **llamada) -> None:
        with self.bloqueo:
            self.llamadas.append(llamada)


ESTADO = Estado()


def _error(codigo: str, mensaje: str, rechazo: str | None = None) -> dict:
    return {"codigo": codigo, "mensaje": mensaje, "rechazo": rechazo}


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "motor-doble"

    def log_message(self, *_):  # sin logs de pedidos (nada de cuerpos, nada de trazas)
        pass

    # ----------------------------------------------------------------- respuestas
    def _json(self, estado: int, datos) -> None:
        cuerpo = datos if isinstance(datos, bytes) else json.dumps(datos).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer_cuerpo(self) -> bytes:
        largo = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(largo) if largo > 0 else b""

    # ------------------------------------------------------------------------ GET
    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/salud":
            personas = 0 if ESTADO.estado == "sin_galeria" else 3
            self._json(200, {
                "estado": ESTADO.estado,
                "version_opencv": "doble",
                "modelos": {"detector": _modelo("doble-detector.onnx"),
                            "reconocedor": _modelo("doble-reconocedor.onnx")},
                "version_modelo": VERSION_MODELO,
                "version_galeria": None if ESTADO.estado == "cargando" else VERSION_GALERIA,
                "personas": 0 if ESTADO.estado == "cargando" else personas,
                "version_umbral": VERSION_UMBRAL,
            })
        elif url.path == "/_llamadas":
            ident = parse_qs(url.query).get("id", [None])[0]
            with ESTADO.bloqueo:
                filas = [ll for ll in ESTADO.llamadas if ident is None or ll["id"] == ident]
            self._json(200, filas)
        else:
            self._json(404, {"codigo": "NO_EXISTE"})

    # ----------------------------------------------------------------- PUT/DELETE
    def do_PUT(self) -> None:
        if urlparse(self.path).path != "/_control":
            return self._json(404, {"codigo": "NO_EXISTE"})
        try:
            estado = json.loads(self._leer_cuerpo() or b"{}").get("estado")
        except ValueError:
            estado = None
        if estado not in ("listo", "cargando", "sin_galeria"):
            return self._json(400, {"codigo": "ESTADO_INVALIDO"})
        ESTADO.estado = estado
        self._json(200, {"estado": estado})

    def do_DELETE(self) -> None:
        if urlparse(self.path).path != "/_llamadas":
            return self._json(404, {"codigo": "NO_EXISTE"})
        with ESTADO.bloqueo:
            ESTADO.llamadas.clear()
        self._json(200, {"borradas": True})

    # ----------------------------------------------------------------------- POST
    def do_POST(self) -> None:
        ruta = urlparse(self.path).path
        if ruta not in ("/calidad", "/comparar"):
            return self._json(404, {"codigo": "NO_EXISTE"})
        cuerpo = self._leer_cuerpo()
        orden = orden_del_jpeg(cuerpo) if cuerpo.startswith(b"\xFF\xD8\xFF") else {}
        ESTADO.anotar(ruta=ruta, id=orden.get("id"), traza=self.headers.get("X-Id-Traza"),
                      bytes=len(cuerpo), sha256=hashlib.sha256(cuerpo).hexdigest(), t=time.time())
        nombre = ruta.strip("/")

        def aplica(clave: str) -> bool:
            return orden.get(clave, "ambas") in ("ambas", nombre)

        if orden.get("latencia_ms") and aplica("latencia_en"):
            time.sleep(float(orden["latencia_ms"]) / 1000)
        falla = orden.get("falla") if aplica("falla_en") else None
        if falla == "cortar":
            self.close_connection = True
            self.connection.close()
            return
        if falla == "500":
            return self._json(500, _error("ERROR_INTERNO", "Falla interna del motor"))
        if falla == "503":
            return self._json(503, _error("MOTOR_NO_LISTO", "El motor no está listo: cargando"))
        if falla == "invalida":
            return self._json(200, {"banda": "otra", "score_max": "alto"})
        if falla == "no_json":
            return self._json(200, b"<html>no es json</html>")

        if len(cuerpo) > MAX_BYTES:
            return self._json(413, _error("CAPTURA_DEMASIADO_GRANDE", "La captura es demasiado grande"))
        if not cuerpo.startswith(b"\xFF\xD8\xFF"):
            return self._json(422, _error("SOLICITUD_INVALIDA", "El cuerpo no es una imagen JPEG"))
        if ESTADO.estado == "cargando" or (ruta == "/comparar" and ESTADO.estado != "listo"):
            texto = "cargando" if ESTADO.estado == "cargando" else "sin galería"
            return self._json(503, _error("MOTOR_NO_LISTO", f"El motor no está listo: {texto}"))

        calidad = orden.get("calidad", "ok")
        rechazo = calidad if calidad in RECHAZOS else None
        if ruta == "/calidad":
            return self._json(200, {"aceptada": rechazo is None, "rechazo": rechazo,
                                    "version_modelo": VERSION_MODELO})
        if rechazo is not None:
            return self._json(422, _error("CAPTURA_NO_COMPARABLE",
                                          "El recorte no tiene exactamente un rostro", rechazo))
        banda = orden.get("banda", "sin_coincidencia")
        candidatos = [{"persona_id": p, "score": float(s)} for p, s in orden.get("candidatos", [])]
        if banda == "candidato" and not candidatos:
            candidatos = [{"persona_id": "SIM-P-0001", "score": float(orden.get("score_max", 0.9))}]
        if banda != "candidato":
            candidatos = []
        candidatos.sort(key=lambda c: -c["score"])
        score_max = float(orden.get("score_max", candidatos[0]["score"] if candidatos else 0.1))
        self._json(200, {"banda": banda, "score_max": score_max, "candidatos": candidatos[:3],
                         "version_modelo": VERSION_MODELO, "version_umbral": VERSION_UMBRAL,
                         "version_galeria": VERSION_GALERIA})


def servidor(puerto: int, anfitrion: str = "0.0.0.0") -> ThreadingHTTPServer:
    s = ThreadingHTTPServer((anfitrion, puerto), Manejador)
    s.daemon_threads = True
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=8002)
    servidor(ap.parse_args().puerto).serve_forever()
