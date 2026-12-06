"""CONTRATO-HU-08 v5 §4 y CONTRATO-HU-05 v1.3 §7 'Sin fotos en el repositorio' (AGENTS.md regla 8,
decisión 6, v2 C3).

Ningún archivo de imagen versionado (`git ls-files`) fuera de `apps/movil/assets/` (íconos y
splash de la app) y de `apps/movil/android/app/src/main/res/`, que desde la v5 / v1.3 es una
excepción **solo para los íconos generados de la app** (como `ic_launcher_*.png`, nunca fotos de
personas). Por eso, en `res/` solo se aceptan archivos `ic_*.png` o `ic_*.webp` de menos de
512 KB; cualquier otra imagen ahí cuenta como foto. Solo anfitrión; busca por extensión y por
firma de bytes.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import PurePosixPath

import pytest

EXTENSIONES = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".heif", ".tif",
               ".tiff", ".avif", ".jfif"}
EXCEPCION = "apps/movil/assets/"  # v2 C3
EXCEPCION_ICONOS = "apps/movil/android/app/src/main/res/"  # HU-08 v5 · HU-05 v1.3
MAX_ICONO = 512 * 1024
FIRMAS = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a", b"BM")


def _es_icono_generado(raiz, p: str) -> bool:
    nombre = PurePosixPath(p).name.lower()
    f = raiz / p
    return (p.startswith(EXCEPCION_ICONOS) and nombre.startswith("ic_")
            and nombre.endswith((".png", ".webp")) and f.is_file()
            and f.stat().st_size < MAX_ICONO)


def _versionados(raiz) -> list[str]:
    if shutil.which("git") is None:
        pytest.skip("git no está disponible")
    r = subprocess.run(["git", "ls-files", "-z"], cwd=raiz, capture_output=True)
    assert r.returncode == 0
    return [p for p in r.stdout.decode("utf-8").split("\0")
            if p and not p.startswith(EXCEPCION) and not _es_icono_generado(raiz, p)]


def test_la_excepcion_de_res_es_solo_para_iconos(tmp_path):
    """v5 / v1.3: en `res/` vale un `ic_*.png` chico; una foto con otro nombre, un JPEG o un
    archivo grande no."""
    base = tmp_path
    casos = {
        f"{EXCEPCION_ICONOS}drawable-nodpi/ic_launcher_foreground.png": (1000, True),
        f"{EXCEPCION_ICONOS}mipmap-hdpi/ic_launcher.webp": (1000, True),
        f"{EXCEPCION_ICONOS}drawable-nodpi/rostro.png": (1000, False),
        f"{EXCEPCION_ICONOS}drawable-nodpi/ic_foto.jpg": (1000, False),
        f"{EXCEPCION_ICONOS}drawable-nodpi/ic_grande.png": (MAX_ICONO, False),
        "apps/movil/android/app/src/debug/res/ic_launcher.png": (1000, False),
    }
    for p, (tam, esperado) in casos.items():
        f = base / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * (tam - 8))
        assert _es_icono_generado(base, p) is esperado, p


def test_ninguna_imagen_versionada_por_extension(raiz_repo):
    imagenes = [p for p in _versionados(raiz_repo)
                if any(p.lower().endswith(e) for e in EXTENSIONES)]
    assert not imagenes, imagenes


def test_ninguna_imagen_versionada_por_firma(raiz_repo):
    sospechosos = []
    for p in _versionados(raiz_repo):
        f = raiz_repo / p
        if not f.is_file():
            continue
        with open(f, "rb") as fh:
            inicio = fh.read(16)
        if inicio.startswith(FIRMAS[:4]) or (inicio.startswith(b"BM") and f.suffix == ""):
            sospechosos.append(p)
        elif inicio[4:12] in (b"ftypheic", b"ftypavif", b"ftypmif1") or (
                inicio.startswith(b"RIFF") and inicio[8:12] == b"WEBP"):
            sospechosos.append(p)
    assert not sospechosos, sospechosos
