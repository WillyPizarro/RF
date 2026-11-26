"""Deteccion (YuNet), calidad del servidor y embeddings (SFace). ADR-0004 §2 y §3.

Todo en memoria: ninguna imagen se escribe en disco ni en los logs. Los objetos de OpenCV no son
seguros entre hilos, asi que se usan bajo un candado.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

import cv2 as cv
import numpy as np

from app import modelos
from app.config import Config

LADO_MAX = 640  # se reduce la imagen antes de detectar: el recorte no necesita mas
MARGEN = 0.3  # borde que se agrega si YuNet no encuentra el rostro en un recorte muy ajustado


class ImagenInvalida(Exception):
    """El cuerpo no es un JPEG que OpenCV pueda decodificar."""


@dataclass(frozen=True)
class Evaluacion:
    rechazo: str | None  # sin_rostro | varios_rostros | borrosa | exposicion | None
    alineado: np.ndarray | None  # 112x112 alineado, solo si hay exactamente 1 rostro


class Vision:
    def __init__(self, cfg: Config) -> None:
        self._cfg = cfg
        self._candado = threading.Lock()
        det = modelos.DIRECTORIO / modelos.DETECTOR
        rec = modelos.DIRECTORIO / modelos.RECONOCEDOR
        self.sha_detector = modelos.sha256(det)
        self.sha_reconocedor = modelos.sha256(rec)
        self._detector = cv.FaceDetectorYN.create(
            str(det), "", (320, 320), cfg.deteccion_score_min, 0.3, 5000
        )
        self._reconocedor = cv.FaceRecognizerSF.create(str(rec), "")

    @staticmethod
    def decodificar(datos: bytes) -> np.ndarray:
        if not datos.startswith(b"\xff\xd8\xff"):
            raise ImagenInvalida
        img = cv.imdecode(np.frombuffer(datos, dtype=np.uint8), cv.IMREAD_COLOR)
        if img is None or img.size == 0:
            raise ImagenInvalida
        return img

    def _detectar(self, img: np.ndarray) -> tuple[np.ndarray, list[np.ndarray]]:
        h, w = img.shape[:2]
        escala = min(1.0, LADO_MAX / max(h, w))
        if escala < 1.0:
            img = cv.resize(img, (round(w * escala), round(h * escala)), interpolation=cv.INTER_AREA)
        for intento in (img, None):
            if intento is None:
                h, w = img.shape[:2]
                b = round(max(h, w) * MARGEN)
                intento = cv.copyMakeBorder(img, b, b, b, b, cv.BORDER_CONSTANT, value=(0, 0, 0))
            alto, ancho = intento.shape[:2]
            self._detector.setInputSize((ancho, alto))
            _, caras = self._detector.detect(intento)
            filas = [] if caras is None else [c for c in caras]
            if filas:
                return intento, filas
        return img, []

    def evaluar(self, img: np.ndarray, *, con_calidad: bool) -> Evaluacion:
        """Exactamente 1 rostro y, si `con_calidad`, nitidez y exposicion del rostro alineado."""
        with self._candado:
            usada, filas = self._detectar(img)
            if not filas:
                return Evaluacion("sin_rostro", None)
            if len(filas) > 1:
                return Evaluacion("varios_rostros", None)
            alineado = self._reconocedor.alignCrop(usada, filas[0])
        if con_calidad:
            gris = cv.cvtColor(alineado, cv.COLOR_BGR2GRAY)
            if cv.Laplacian(gris, cv.CV_64F).var() < self._cfg.nitidez_min:
                return Evaluacion("borrosa", None)
            brillo = float(gris.mean())
            if not self._cfg.brillo_min <= brillo <= self._cfg.brillo_max:
                return Evaluacion("exposicion", None)
        return Evaluacion(None, alineado)

    def embedding(self, alineado: np.ndarray) -> np.ndarray:
        with self._candado:
            return self._reconocedor.feature(alineado).copy()

    def similitud(self, a: np.ndarray, b: np.ndarray) -> float:
        with self._candado:
            return float(self._reconocedor.match(a, b, cv.FaceRecognizerSF_FR_COSINE))
