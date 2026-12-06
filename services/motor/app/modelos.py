"""Modelos fijados (ADR-0004 "Versiones y modelos fijados", TECH-DESIGN).

Los .onnx se descargan al construir la imagen desde opencv_zoo, en un commit fijo, y se verifican
por SHA-256 (`python -m app.modelos --descargar`). Si un hash no coincide, la imagen no se construye.
Los archivos viven en la imagen (/modelos), nunca en el repositorio.
"""

from __future__ import annotations

import hashlib
import os
import sys
import urllib.request
from pathlib import Path

OPENCV_ZOO_COMMIT = "48b10fa505aeb51fbd127fc60a5c660040e823b7"
_BASE = f"https://media.githubusercontent.com/media/opencv/opencv_zoo/{OPENCV_ZOO_COMMIT}/models"

# archivo -> (ruta en opencv_zoo, sha256)
CATALOGO: dict[str, tuple[str, str]] = {
    "face_detection_yunet_2026may.onnx": (
        "face_detection_yunet",
        "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0",
    ),
    "face_recognition_sface_2021dec.onnx": (
        "face_recognition_sface",
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    ),
}

DIRECTORIO = Path(os.environ.get("MOTOR_MODELOS_DIR", "/modelos"))
DETECTOR = os.environ.get("MOTOR_DETECTOR", "face_detection_yunet_2026may.onnx")
RECONOCEDOR = os.environ.get("MOTOR_RECONOCEDOR", "face_recognition_sface_2021dec.onnx")


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def etiqueta(archivo: str) -> str:
    """`face_detection_yunet_2026may.onnx` -> `yunet-2026may`."""
    partes = archivo.removesuffix(".onnx").split("_")
    return f"{partes[-2]}-{partes[-1]}"


def descargar(destino: Path = DIRECTORIO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for archivo in (DETECTOR, RECONOCEDOR):
        carpeta, esperado = CATALOGO[archivo]
        ruta = destino / archivo
        urllib.request.urlretrieve(f"{_BASE}/{carpeta}/{archivo}", ruta)  # noqa: S310 (URL fija)
        real = sha256(ruta)
        if real != esperado:
            ruta.unlink()
            raise SystemExit(f"SHA-256 de {archivo} no coincide: {real} != {esperado}")
        print(f"{archivo}: {ruta.stat().st_size} bytes, sha256 {real}")


if __name__ == "__main__" and "--descargar" in sys.argv:
    descargar()
