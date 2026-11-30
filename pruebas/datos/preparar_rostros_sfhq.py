"""Prepara los rostros sintéticos de SFHQ parte 1 (CC0) para HU-05 (ENCARGO-HU-05, M-4 puntos 1 a 3).

Lee SFHQ y escribe SOLO fuera del repositorio:
  - <rostros>/dispositivo/   fotos de la cámara de prueba con los nombres fijos del guion (§9.1)
  - <galeria>/               18 personas de SFHQ como SIM-P-000N__1.jpg (SIM-P-0019 y SIM-P-0020 reservados)
  - <rostros>/sanidad/sfhq/  60 o más caras distintas, solo como impostores ("contra sintéticos")
  - <rostros>/MANIFIESTO-SFHQ.csv  qué archivo de SFHQ salió en cada destino (solo nombres)

Los tres sets son disjuntos. La selección es determinista (semilla fija).
No imprime ni copia imágenes a ningún otro lugar; la salida por consola son nombres y conteos.

Uso (venv con opencv-python-headless 5.1, pillow y numpy):
  python -I pruebas/datos/preparar_rostros_sfhq.py --sfhq <sfhq-parte1> --rostros <PRUEBAS_ROSTROS_DIR> \
      --galeria <SIM_FOTOS_ORIGEN> --modelos <carpeta con face_detection_yunet_2026may.onnx>
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SEMILLA = 20261130
LICENCIA = "SFHQ parte 1, CC0 (verificada por el humano en Kaggle, 2026-11-26)"
REPO = Path(__file__).resolve().parents[2]
LIENZO = (720, 1280)  # vertical, como una foto de la app (ResolutionPreset.high, 720p)
CODIGOS_RESERVADOS = ("SIM-P-0019", "SIM-P-0020")  # las 2 personas reales; la relación la custodia el humano
N_GALERIA = 18
N_SANIDAD = 70  # el encargo pide 60 o más
DETECTOR = "face_detection_yunet_2026may.onnx"


def fuera_del_repo(p: Path) -> Path:
    p = p.resolve()
    if p == REPO or REPO in p.parents:
        sys.exit(f"ERROR: {p} está dentro del repositorio; las fotos van fuera")
    return p


class Detector:
    def __init__(self, modelos: Path):
        self.d = cv2.FaceDetectorYN.create(str(modelos / DETECTOR), "", (320, 320), 0.8, 0.3, 5000)

    def caras(self, img: Image.Image) -> np.ndarray:
        # YuNet no detecta caras que llenan una imagen grande (SFHQ a 1024 px): se detecta a 640 px como
        # máximo y las cajas se devuelven en la escala original.
        esc = min(1.0, 640 / max(img.size))
        chica = img.convert("RGB").resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)
        bgr = cv2.cvtColor(np.asarray(chica), cv2.COLOR_RGB2BGR)
        h, w = bgr.shape[:2]
        self.d.setInputSize((w, h))
        _, f = self.d.detect(bgr)
        if f is None:
            return np.zeros((0, 15))
        f = f.copy()
        f[:, :14] /= esc
        return f


def ear(lm: np.ndarray) -> float:
    def uno(e):
        return (np.linalg.norm(e[1] - e[5]) + np.linalg.norm(e[2] - e[4])) / (2 * np.linalg.norm(e[0] - e[3]))
    return (uno(lm[36:42]) + uno(lm[42:48])) / 2


def guardar(img: Image.Image, destino: Path) -> None:
    # JPEG nuevo, sin EXIF ni otros metadatos.
    limpio = Image.new("RGB", img.size)
    limpio.paste(img.convert("RGB"))
    destino.parent.mkdir(parents=True, exist_ok=True)
    limpio.save(destino, "JPEG", quality=92)


def en_lienzo(rostro: Image.Image, ancho: int, fondo=(128, 128, 128)) -> Image.Image:
    lienzo = Image.new("RGB", LIENZO, fondo)
    r = rostro.resize((ancho, ancho), Image.LANCZOS)
    lienzo.paste(r, ((LIENZO[0] - ancho) // 2, (LIENZO[1] - ancho) // 2))
    return lienzo


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sfhq", type=Path, required=True)
    ap.add_argument("--rostros", type=Path, required=True)
    ap.add_argument("--galeria", type=Path, required=True)
    ap.add_argument("--modelos", type=Path, required=True)
    a = ap.parse_args()
    rostros, galeria = fuera_del_repo(a.rostros), fuera_del_repo(a.galeria)
    for destino in (rostros / "dispositivo", rostros / "sanidad" / "sfhq"):
        if destino.exists() and any(destino.iterdir()):
            sys.exit(f"ERROR: {destino} no está vacía; revisarla antes de sobrescribir")
    if galeria.exists() and any(galeria.glob("SIM-P-*")):
        sys.exit(f"ERROR: {galeria} ya tiene SIM-P-*; revisarla antes de sobrescribir")

    imgs = a.sfhq / "images" / "images"
    lms = a.sfhq / "landmarks" / "landmarks"
    nombres = sorted(p.name for p in imgs.glob("SFHQ_pt1_*.jpg"))
    rnd = random.Random(SEMILLA)
    rnd.shuffle(nombres)
    det = Detector(a.modelos)

    usados: set[str] = set()
    descartadas: set[str] = set()
    manifiesto: list[tuple[str, str, str]] = []

    def abrir(n):
        return Image.open(imgs / n).convert("RGB")

    def siguientes(k, filtro=None):
        """Toma k caras no usadas con exactamente 1 rostro (score >= 0,9) y ojos abiertos."""
        out = []
        for n in nombres:
            if len(out) == k:
                break
            if n in usados or n in descartadas:
                continue
            lm = np.load(lms / n.replace(".jpg", ".npz"))["landmarks"]
            if filtro is None and ear(lm) < 0.2:
                continue
            if filtro is not None and not filtro(lm):
                continue
            f = det.caras(abrir(n))
            if len(f) != 1 or f[0][14] < 0.9:
                descartadas.add(n)
                continue
            usados.add(n)
            out.append(n)
        if len(out) < k:
            sys.exit(f"ERROR: solo {len(out)} de {k} caras válidas")
        return out

    # 2. Galería: SIM-P-0001 a SIM-P-0018.
    gal = siguientes(N_GALERIA)
    for i, n in enumerate(gal, 1):
        codigo = f"SIM-P-{i:04d}"
        guardar(abrir(n), galeria / f"{codigo}__1.jpg")
        manifiesto.append(("galeria", f"{codigo}__1.jpg", n))

    # 3. Sanidad.
    san = siguientes(N_SANIDAD)
    for n in san:
        guardar(abrir(n), rostros / "sanidad" / "sfhq" / n)
        manifiesto.append(("sanidad", n, n))

    # 1. Cámara de prueba.
    dsp = rostros / "dispositivo"

    def d(nombre, img, origen):
        guardar(img, dsp / nombre)
        manifiesto.append(("dispositivo", nombre, origen))

    gen = np.random.default_rng(SEMILLA)
    y = np.linspace(60, 200, LIENZO[1])[:, None, None]
    ruido = gen.normal(0, 12, (LIENZO[1], LIENZO[0], 3))
    d("r1_sin_rostro.jpg", Image.fromarray(np.clip(y + ruido, 0, 255).astype(np.uint8)), "generada (degradado y ruido)")

    a1, a2 = siguientes(2)
    lienzo = Image.new("RGB", LIENZO, (128, 128, 128))
    lienzo.paste(abrir(a1).resize((340, 340), Image.LANCZOS), (15, 470))
    lienzo.paste(abrir(a2).resize((340, 340), Image.LANCZOS), (365, 470))
    d("r1_dos_rostros.jpg", lienzo, f"{a1} + {a2}")

    (inc,) = siguientes(1)
    d("r1_inclinado.jpg", en_lienzo(abrir(inc), 600).rotate(30, resample=Image.BICUBIC, fillcolor=(128, 128, 128)), f"{inc} rotada 30°")

    # Ojos cerrados: EAR de los landmarks de SFHQ (orden dlib, 36-47) muy bajo.
    cerr = siguientes(1, filtro=lambda lm: ear(lm) < 0.12)[0]
    d("r1_ojos_cerrados.jpg", en_lienzo(abrir(cerr), 600), f"{cerr} (EAR < 0,12 según sus landmarks)")

    (peq,) = siguientes(1)
    d("r1_pequeno.jpg", en_lienzo(abrir(peq), 180), f"{peq} reducida")

    # R2 candidato: otra toma de SIM-P-0001 (recorte central, otra escala, menos luz).
    g1 = abrir(gal[0])
    w = g1.width
    toma = g1.crop((int(w * 0.06), int(w * 0.04), int(w * 0.94), int(w * 0.92)))
    toma = ImageEnhance.Brightness(toma).enhance(0.85)
    d("r2_candidato.jpg", en_lienzo(toma, 560), f"{gal[0]} (SIM-P-0001), recortada, 85 % de brillo")

    (sin,) = siguientes(1)
    d("r2_sin_coincidencia.jpg", en_lienzo(abrir(sin), 600), f"{sin} (fuera de la galería y de sanidad)")

    (bor,) = siguientes(1)
    borrosa = en_lienzo(abrir(bor), 600).filter(ImageFilter.GaussianBlur(9))
    d("r3_borrosa.jpg", borrosa, f"{bor} con desenfoque gaussiano (radio 9)")

    with open(rostros / "MANIFIESTO-SFHQ.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["set", "archivo", "origen_sfhq", "licencia"])
        for s, arch, o in manifiesto:
            wr.writerow([s, arch, o, LICENCIA])

    # Comprobación con YuNet (no es ML Kit: solo una señal en la PC).
    print("Comprobación YuNet de dispositivo/ (rostros, ancho de la caja / ancho de la imagen, nitidez Laplaciana):")
    for p in sorted(dsp.glob("*.jpg")):
        im = Image.open(p)
        f = det.caras(im)
        anchos = ", ".join(f"{c[2] / im.width:.0%}" for c in f)
        gris = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2GRAY)
        print(f"  {p.name}: {len(f)} rostro(s) [{anchos}] lap={cv2.Laplacian(gris, cv2.CV_64F).var():.0f}")
    print(f"galería: {len(gal)} (reservados {', '.join(CODIGOS_RESERVADOS)}); sanidad: {len(san)}; "
          f"dispositivo: {len(list(dsp.glob('*.jpg')))}; caras de SFHQ usadas: {len(usados)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
