"""Procesa las fotos de las 2 personas con consentimiento (ENCARGO-HU-05 M-4 punto 4 y M-8; plan ARCH §5, opción b).

Reproduce el recorte de la app tal como lo describe `informes/DEV-HU-05.md`, sección "Recorte de la app"
(commit 3b0a987 del DEV). Por cada JPEG de --entrada:

  1. Aplica la orientación EXIF (la app: `bakeOrientation`).
  2. Descarta TODO el EXIF y los demás metadatos, incluida la ubicación (ADR-0008; la app no lo dice para su
     salida: NO VERIFICADO del lado de la app; acá la salida nunca lleva metadatos).
  3. Lleva la foto a la resolución de la app: lado mayor 1280 (foto de `takePicture` en el S23: 1280 x 720, que
     derecha queda 720 x 1280). Si la proporción no es 16:9, se procesa igual y se avisa por nombre.
  4. Detecta el rostro sobre la foto completa y toma la caja de la única cara (0 o más de 1: no hay recorte).
     **Diferencia conocida (NO VERIFICADO, la mide el piloto): la caja sale de YuNet (OpenCV), no de ML Kit.**
  5. Rostro pequeño: si el ancho de la caja es menor que 0,2 x el ancho de la foto derecha, no hay recorte
     (`ROSTRO_ANCHO_MIN`). Los rechazos de la app por giro, inclinación y ojos cerrados (ML Kit) no se
     reproducen acá: una foto que la app rechazaría por eso puede salir recortada (NO VERIFICADO).
  6. Margen = 0,35 x max(ancho, alto) de la caja, el mismo valor en los 4 lados.
  7. Bordes: se corta al borde de la foto (x0, y0 con floor y mínimo 0; x1, y1 con ceil y máximo el ancho y el alto).
     No se rellena ni se corre la caja.
  8. Si el lado mayor del recorte pasa de 720 px, se reduce a 720 con la misma proporción, con interpolación por
     promedio (Pillow BOX, el equivalente de `average` de `image`); si no pasa, queda igual.
  9. JPEG con calidad 90; si pasa de 1.048.576 bytes, baja de 10 en 10 hasta 50. Si con 50 no cabe, es un
     error: no se escribe nada para esa foto.

Lee y escribe SOLO fuera del repositorio, dentro de PRUEBAS_ROSTROS_DIR\\consentidas\\. No imprime imágenes:
la salida son nombres de archivo, conteos y medidas. Hasta el piloto, no se usa con las fotos de los días 1 y 2.

Uso:
  python -I pruebas/datos/procesar_fotos_consentidas.py --entrada <consentidas\\crudas\\piloto> \
      --salida <consentidas\\procesadas\\piloto> --modelos <carpeta con face_detection_yunet_2026may.onnx> [--piloto]
"""
from __future__ import annotations

import argparse
import io
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

REPO = Path(__file__).resolve().parents[2]
DETECTOR = "face_detection_yunet_2026may.onnx"
MAX_BYTES = 1_048_576
LADO_APP = 1280          # takePicture en el S23: 1280 x 720
ANCHO_MIN = 0.2          # ROSTRO_ANCHO_MIN
MARGEN = 0.35            # x max(ancho, alto) de la caja, en cada lado
MAX_RECORTE = 720
CALIDADES = (90, 80, 70, 60, 50)
ROSTRO_MIN, ROSTRO_MAX = 0.25, 1 / 3  # instructivo: el rostro entre 1/4 y 1/3 del ancho (M-24)


def ruta_valida(p: Path) -> Path:
    p = p.resolve()
    if p == REPO or REPO in p.parents:
        sys.exit(f"ERROR: {p} está dentro del repositorio")
    if "consentidas" not in [x.lower() for x in p.parts]:
        sys.exit(f"ERROR: {p} no está dentro de una carpeta 'consentidas'")
    return p


def a_jpeg(img: Image.Image) -> tuple[bytes, int] | None:
    for q in CALIDADES:
        b = io.BytesIO()
        img.save(b, "JPEG", quality=q)  # sin exif=: el archivo sale sin metadatos
        if b.tell() <= MAX_BYTES:
            return b.getvalue(), q
    return None


def caja_recorte(x: float, y: float, w: float, h: float, ancho: int, alto: int) -> tuple[int, int, int, int]:
    m = MARGEN * max(w, h)
    return (max(0, math.floor(x - m)), max(0, math.floor(y - m)),
            min(ancho, math.ceil(x + w + m)), min(alto, math.ceil(y + h + m)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--modelos", type=Path, required=True)
    ap.add_argument("--piloto", action="store_true", help="imprime las medidas para comparar con la app")
    a = ap.parse_args()
    ent, sal = ruta_valida(a.entrada), ruta_valida(a.salida)
    # La salida puede ser una subcarpeta de la entrada (solo se leen los .jpg del primer nivel), pero no la
    # misma carpeta ni una carpeta que contenga a la entrada.
    if ent == sal or sal in ent.parents:
        sys.exit("ERROR: --salida no puede ser --entrada ni contenerla")
    if sal.exists() and any(sal.iterdir()):
        sys.exit(f"ERROR: {sal} no está vacía; revisarla antes de sobrescribir")
    sal.mkdir(parents=True, exist_ok=True)

    det = cv2.FaceDetectorYN.create(str(a.modelos / DETECTOR), "", (320, 320), 0.8, 0.3, 5000)
    fotos = sorted(p for p in ent.iterdir() if p.suffix.lower() in (".jpg", ".jpeg"))
    ok = rech = 0
    marcas: dict[str, list[str]] = {}
    for p in fotos:
        with Image.open(p) as orig:
            img = ImageOps.exif_transpose(orig).convert("RGB")  # 1 y 2
        esc = LADO_APP / max(img.size)
        if esc < 1:
            img = img.resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)  # 3
        if sorted(img.size) != [720, 1280]:
            print(f"  {p.name}: AVISO: queda de {img.width}x{img.height}, no 720x1280 (otra proporción o más chica)")
        # 4. YuNet pierde las caras muy grandes en imágenes grandes: detecta a 640 px como máximo.
        ed = min(1.0, 640 / max(img.size))
        chica = img.resize((round(img.width * ed), round(img.height * ed)), Image.LANCZOS)
        det.setInputSize(chica.size)
        _, f = det.detect(cv2.cvtColor(np.asarray(chica), cv2.COLOR_RGB2BGR))
        if f is not None:
            f = f.copy()
            f[:, :4] /= ed
        n = 0 if f is None else len(f)
        if n != 1:
            rech += 1
            print(f"  {p.name}: RECHAZADA ({n} rostros); no se genera recorte")
            continue
        x, y, w, h = (float(v) for v in f[0][:4])
        if w < ANCHO_MIN * img.width:  # 5
            rech += 1
            print(f"  {p.name}: RECHAZADA (rostro pequeño: caja {w / img.width:.0%} del ancho)")
            continue
        caja = caja_recorte(x, y, w, h, img.width, img.height)  # 6 y 7
        rec = img.crop(caja)
        if max(rec.size) > MAX_RECORTE:  # 8
            r = MAX_RECORTE / max(rec.size)
            rec = rec.resize((round(rec.width * r), round(rec.height * r)), Image.BOX)
        jpeg = a_jpeg(rec)  # 9
        if jpeg is None:
            rech += 1
            print(f"  {p.name}: ERROR: el recorte no entra en 1 MB con calidad 50; no se escribe")
            continue
        datos, q = jpeg
        (sal / (p.stem + ".jpg")).write_bytes(datos)
        ok += 1
        # M-24: se marcan (no se descartan) las que no cumplen 1/4 a 1/3 o cuyo recorte toca el borde.
        prop = w / img.width
        m = []
        if prop > ROSTRO_MAX:
            m.append("alejarse")
        elif prop < ROSTRO_MIN:
            m.append("acercarse")
        if caja[0] == 0 or caja[1] == 0 or caja[2] == img.width or caja[3] == img.height:
            m.append("recorte al borde")
        marcas[p.name] = m
        print(f"  {p.name}: rostro {prop:.0%} del ancho -> {'CONTROL OK' if not m else 'MARCADA: ' + ', '.join(m)}")
        if a.piloto:
            gris = cv2.cvtColor(np.asarray(rec), cv2.COLOR_RGB2GRAY)
            print(f"  {p.name}: foto {img.width}x{img.height}, caja YuNet {w:.0f}x{h:.0f} ({w / img.width:.0%} del ancho), "
                  f"recorte {caja} -> {rec.width}x{rec.height}, calidad {q}, {len(datos)} B, "
                  f"nitidez {cv2.Laplacian(gris, cv2.CV_64F).var():.0f}")
    print(f"procesadas: {ok}; rechazadas: {rech}; total: {len(fotos)}; "
          f"dentro de 1/4 a 1/3 y sin borde: {sum(not m for m in marcas.values())}; "
          f"marcadas: {', '.join(n for n, m in marcas.items() if m) or 'ninguna'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
