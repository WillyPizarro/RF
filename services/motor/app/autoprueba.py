"""Prueba de OpenCV en la imagen Linux (CONTRATO-HU-05 v1.2 §3, ADR-0004 "Requisito del contrato").

Corre al construir la imagen (`RUN python -m app.autoprueba`) y falla la construccion si la API de
OpenCV que usa el motor no funciona con la version y los modelos fijados:
FaceDetectorYN, FaceRecognizerSF, `alignCrop` de 112x112, `feature` de 1x128 y la constante
`cv.FaceRecognizerSF_FR_COSINE`. Usa una imagen generada en tiempo de ejecucion: ninguna foto.
"""

from __future__ import annotations

import sys

import cv2 as cv
import numpy as np

from app import modelos


def main() -> int:
    det_ruta = modelos.DIRECTORIO / modelos.DETECTOR
    rec_ruta = modelos.DIRECTORIO / modelos.RECONOCEDOR
    for ruta in (det_ruta, rec_ruta):
        esperado = modelos.CATALOGO[ruta.name][1]
        real = modelos.sha256(ruta)
        assert real == esperado, f"{ruta.name}: {real} != {esperado}"

    rng = np.random.default_rng(20261125)
    imagen = rng.integers(0, 256, size=(240, 320, 3), dtype=np.uint8)
    cv.circle(imagen, (160, 120), 60, (200, 180, 160), -1)

    detector = cv.FaceDetectorYN.create(str(det_ruta), "", (320, 240), 0.8, 0.3, 5000)
    _, caras = detector.detect(imagen)
    n = 0 if caras is None else len(caras)

    reconocedor = cv.FaceRecognizerSF.create(str(rec_ruta), "")
    # Fila de YuNet sintetica: caja + 5 puntos + score (15 valores).
    fila = np.array(
        [110, 60, 100, 120, 135, 105, 185, 105, 160, 130, 140, 155, 180, 155, 0.99],
        dtype=np.float32,
    )
    recorte = reconocedor.alignCrop(imagen, fila)
    assert recorte.shape == (112, 112, 3), recorte.shape
    rasgo = reconocedor.feature(recorte)
    assert rasgo.shape == (1, 128), rasgo.shape
    coseno = reconocedor.match(rasgo, rasgo, cv.FaceRecognizerSF_FR_COSINE)
    assert abs(coseno - 1.0) < 1e-3, coseno

    print(
        f"autoprueba OK: opencv {cv.__version__}, detector {det_ruta.name}, "
        f"reconocedor {rec_ruta.name}, caras en la imagen generada: {n}, "
        f"alignCrop {recorte.shape}, feature {rasgo.shape}, coseno consigo mismo {coseno:.4f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
