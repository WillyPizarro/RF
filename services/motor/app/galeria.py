"""Galeria en memoria: embeddings calculados a partir del simulador (ADR-0019 §2, ADR-0004 §2).

- Se cargan al arrancar y se recalculan cuando cambia `version` de `GET /galeria`, antes de la
  comparacion siguiente. Nunca se compara contra embeddings de otra version (CONTRATO-HU-05 §3).
- Las fotos se descargan, se convierten en embedding y se descartan: nada se escribe en disco.
- Sin galeria (vacia, o el simulador falla) el estado es `sin_galeria` y no se compara (regla 7).
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field

import httpx
import numpy as np

from app.config import Config
from app.vision import ImagenInvalida, Vision

log = logging.getLogger("motor.galeria")


class GaleriaNoDisponible(Exception):
    pass


@dataclass
class Instantanea:
    version: str | None = None
    # persona_id -> embeddings de sus fotos validas (1x128 cada uno)
    embeddings: dict[str, list[np.ndarray]] = field(default_factory=dict)


class Galeria:
    def __init__(self, cfg: Config, vision: Vision) -> None:
        self._cfg = cfg
        self._vision = vision
        self._candado = threading.Lock()
        self.estado = "cargando"  # cargando | listo | sin_galeria
        self.actual = Instantanea()

    def _cliente(self) -> httpx.Client:
        return httpx.Client(timeout=self._cfg.fuente_timeout_s)

    def version_remota(self) -> tuple[str, list[dict]]:
        try:
            with self._cliente() as c:
                r = c.get(f"{self._cfg.galeria_url}/galeria")
            r.raise_for_status()
            cuerpo = r.json()
            return str(cuerpo["version"]), list(cuerpo["personas"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise GaleriaNoDisponible(type(exc).__name__) from None

    def _calcular(self, version: str, personas: list[dict]) -> Instantanea:
        nueva = Instantanea(version=version)
        descartadas = 0
        with self._cliente() as c:
            for p in personas:
                pid = str(p["persona_id"])
                for foto_id in p.get("foto_ids", []):
                    try:
                        r = c.get(f"{self._cfg.requisitorias_url}/personas/{pid}/fotos/{foto_id}")
                        r.raise_for_status()
                    except httpx.HTTPError as exc:
                        raise GaleriaNoDisponible(type(exc).__name__) from None
                    try:
                        ev = self._vision.evaluar(self._vision.decodificar(r.content), con_calidad=False)
                    except ImagenInvalida:
                        descartadas += 1
                        continue
                    if ev.alineado is None:
                        descartadas += 1
                        continue
                    nueva.embeddings.setdefault(pid, []).append(self._vision.embedding(ev.alineado))
        log.info(
            "galeria %s: %d personas con embedding, %d fotos descartadas",
            version, len(nueva.embeddings), descartadas,
        )
        return nueva

    def asegurar_vigente(self) -> Instantanea:
        """Devuelve la galeria vigente; la recalcula si cambio la version. Lanza si no hay galeria."""
        with self._candado:
            try:
                version, personas = self.version_remota()
                if version != self.actual.version:
                    self.actual = self._calcular(version, personas)
            except GaleriaNoDisponible:
                self.estado = "sin_galeria"
                raise
            self.estado = "listo" if self.actual.embeddings else "sin_galeria"
            if not self.actual.embeddings:
                raise GaleriaNoDisponible("galeria vacia")
            return self.actual

    def bucle_de_carga(self, parar: threading.Event) -> None:
        """Al arrancar: intenta cargar hasta tener galeria; despues, solo al comparar."""
        while not parar.is_set():
            try:
                self.asegurar_vigente()
                return
            except GaleriaNoDisponible as exc:
                log.warning("sin galeria todavia: %s", exc)
            except Exception:  # noqa: BLE001 - el arranque no debe morir; queda sin_galeria
                log.exception("falla cargando la galeria")
                self.estado = "sin_galeria"
            parar.wait(self._cfg.galeria_reintento_s)
