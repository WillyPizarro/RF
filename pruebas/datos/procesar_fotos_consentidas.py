"""Procesa las fotos de las 2 personas con consentimiento (ENCARGO-HU-05 M-4 punto 4; plan ARCH §5, opción b).

Por cada JPEG de --entrada:
  1. rota según la orientación EXIF (como la app);
  2. descarta TODO el EXIF y los demás metadatos (incluida la ubicación);
  3. reduce a la resolución de la app (por defecto 1280 px de lado mayor: ResolutionPreset.high, 720p,
     NO VERIFICADO en el S23 hasta que el DEV mida la resolución real de takePicture);
  4. recorta el rostro como la app (opción b): caja del rostro + margen del 35 % (dato de informes/DEV-HU-05.md),
     reducido a 720 px como máximo y codificado en JPEG de 1 MB o menos.

Diferencia conocida con la app: la app usa la caja de ML Kit; aquí se usa YuNet (OpenCV). Con el piloto se mide
la diferencia (--piloto) y, si no alcanza, se pasa a la opción (a) (recortes de un modo de depuración de la app).
Interpretación del margen (NO VERIFICADA contra la app): se agrega el 35 % del ancho de la caja a cada lado y el
35 % del alto arriba y abajo. Se cambia con --margen.

Lee y escribe SOLO fuera del repositorio, dentro de PRUEBAS_ROSTROS_DIR\\consentidas\\. No imprime imágenes:
la salida son nombres de archivo, conteos y medidas.

Uso:
  python -I pruebas/datos/procesar_fotos_consentidas.py --entrada <consentidas\\crudas\\dia1> \
      --salida <consentidas\\procesadas\\dia1> --modelos <carpeta con face_detection_yunet_2026may.onnx> [--piloto]
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

REPO = Path(__file__).resolve().parents[2]
DETECTOR = "face_detection_yunet_2026may.onnx"
MAX_BYTES = 1_048_576


def ruta_valida(p: Path) -> Path:
    p = p.resolve()
    if p == REPO or REPO in p.parents:
        sys.exit(f"ERROR: {p} está dentro del repositorio")
    if "consentidas" not in [x.lower() for x in p.parts]:
        sys.exit(f"ERROR: {p} no está dentro de una carpeta 'consentidas'")
    return p


def a_jpeg(img: Image.Image) -> bytes:
    for q in (92, 85, 75, 65, 50):
        b = io.BytesIO()
        img.save(b, "JPEG", quality=q)  # sin exif=: el archivo sale sin metadatos
        if b.tell() <= MAX_BYTES:
            return b.getvalue()
    raise ValueError("no entra en 1 MB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--modelos", type=Path, required=True)
    ap.add_argument("--lado-app", type=int, default=1280, help="lado mayor de la foto de la app (720p = 1280)")
    ap.add_argument("--margen", type=float, default=0.35)
    ap.add_argument("--max-recorte", type=int, default=720)
    ap.add_argument("--piloto", action="store_true", help="imprime las medidas para comparar con la app")
    a = ap.parse_args()
    ent, sal = ruta_valida(a.entrada), ruta_valida(a.salida)
    if ent == sal or sal in ent.parents or ent in sal.parents:
        sys.exit("ERROR: --entrada y --salida tienen que ser carpetas separadas")
    if sal.exists() and any(sal.iterdir()):
        sys.exit(f"ERROR: {sal} no está vacía; revisarla antes de sobrescribir")
    sal.mkdir(parents=True, exist_ok=True)

    det = cv2.FaceDetectorYN.create(str(a.modelos / DETECTOR), "", (320, 320), 0.8, 0.3, 5000)
    fotos = sorted(p for p in ent.iterdir() if p.suffix.lower() in (".jpg", ".jpeg"))
    ok = rech = 0
    for p in fotos:
        with Image.open(p) as orig:
            img = ImageOps.exif_transpose(orig).convert("RGB")  # 1 y 2: rota y se queda solo con los píxeles
        esc = a.lado_app / max(img.size)
        if esc < 1:
            img = img.resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)  # 3
        # YuNet pierde las caras muy grandes en imágenes grandes: detecta a 640 px como máximo.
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
        x, y, w, h = f[0][:4]
        mx, my = w * a.margen, h * a.margen  # 4
        caja = (max(0, int(x - mx)), max(0, int(y - my)), min(img.width, int(x + w + mx)), min(img.height, int(y + h + my)))
        rec = img.crop(caja)
        r = a.max_recorte / max(rec.size)
        if r < 1:
            rec = rec.resize((round(rec.width * r), round(rec.height * r)), Image.LANCZOS)
        datos = a_jpeg(rec)
        (sal / (p.stem + ".jpg")).write_bytes(datos)
        ok += 1
        if a.piloto:
            gris = cv2.cvtColor(np.asarray(rec), cv2.COLOR_RGB2GRAY)
            print(f"  {p.name}: foto {img.width}x{img.height}, caja {int(w)}x{int(h)} ({w / img.width:.0%} del ancho), "
                  f"recorte {rec.width}x{rec.height}, {len(datos)} B, nitidez {cv2.Laplacian(gris, cv2.CV_64F).var():.0f}")
    print(f"procesadas: {ok}; rechazadas: {rech}; total: {len(fotos)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
