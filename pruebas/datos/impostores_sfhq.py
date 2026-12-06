"""Pruebas de PC del ARCH sobre los impostores de SFHQ (ENCARGO-HU-05 M-15; HU-05-impostores-sfhq.md,
"Cómo separar las causas"). Todo es DATO, nunca tasa.

Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario.

Qué hace:
  1. Matriz completa de las caras de --consultas (60 de búsqueda o 70 de sanidad) contra la galería de 18:
     cada comparación suelta, no solo el máximo; distribución por comparación y cuántas consultas "atrae"
     cada cara de la galería (por encima de 0,28 y de 0,363).
  2. Los 153 pares de la galería entre sí.
  3. Validación contra el motor REAL: cada consulta va también a POST http://motor:8002/comparar por la red
     interna (desde el contenedor api); el máximo local de cada fila tiene que coincidir con `score_max` del
     motor. Si no coincide, la matriz local no vale y el script lo dice.

Cadena local = la que describe contratos/motor/motor.yaml: YuNet → alignCrop 112×112 → SFace feature →
coseno (FR_COSINE); el score de una persona es el de su foto. Modelos con los mismos SHA-256 que el motor.
El recorte de cada consulta es el de procesar_fotos_consentidas.py (alineado al de la app; caja de YuNet, NO
VERIFICADO frente a ML Kit), sobre un lienzo de 720 x 1280 con la cara a 600 px, como las fotos de dispositivo\\.

Lee imágenes solo fuera del repositorio. Escribe la matriz en CSV en --salida (fuera del repositorio) e imprime
solo números y nombres de archivo.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import statistics as st
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import procesar_fotos_consentidas as pfc  # noqa: E402

BAJO, ALTO = 0.28, 0.363
SHA = {
    "face_detection_yunet_2026may.onnx": "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0",
    "face_recognition_sface_2021dec.onnx": "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
}
POST = ("import sys,httpx;r=httpx.post('http://motor:8002/comparar',content=sys.stdin.buffer.read(),"
        "headers={'Content-Type':'image/jpeg'},timeout=30);print(r.status_code);print(r.text)")
CONTENEDOR_API = "movil-buscador-api-1"


class Cadena:
    def __init__(self, modelos: Path):
        for archivo, sha in SHA.items():
            if hashlib.sha256((modelos / archivo).read_bytes()).hexdigest() != sha:
                sys.exit(f"ERROR: {archivo} no tiene el SHA-256 del motor")
        self.det = cv2.FaceDetectorYN.create(str(modelos / "face_detection_yunet_2026may.onnx"), "", (320, 320), 0.8, 0.3, 5000)
        self.rec = cv2.FaceRecognizerSF.create(str(modelos / "face_recognition_sface_2021dec.onnx"), "")

    def caras(self, bgr: np.ndarray) -> np.ndarray | None:
        h, w = bgr.shape[:2]
        ed = min(1.0, 640 / max(w, h))
        chica = cv2.resize(bgr, (round(w * ed), round(h * ed)), interpolation=cv2.INTER_AREA) if ed < 1 else bgr
        self.det.setInputSize((chica.shape[1], chica.shape[0]))
        _, f = self.det.detect(chica)
        if f is None:
            return None
        f = f.copy()
        f[:, :14] /= ed
        return f

    def embedding(self, bgr: np.ndarray) -> np.ndarray | None:
        f = self.caras(bgr)
        if f is None or len(f) != 1:
            return None
        return self.rec.feature(self.rec.alignCrop(bgr, f[0])).copy()

    def coseno(self, a, b) -> float:
        return float(self.rec.match(a, b, cv2.FaceRecognizerSF_FR_COSINE))


def recorte_app(cad: Cadena, img: Image.Image) -> bytes | None:
    """El recorte de procesar_fotos_consentidas.py sobre una foto derecha."""
    bgr = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
    f = cad.caras(bgr)
    if f is None or len(f) != 1:
        return None
    x, y, w, h = (float(v) for v in f[0][:4])
    if w < pfc.ANCHO_MIN * img.width:
        return None
    rec = img.crop(pfc.caja_recorte(x, y, w, h, img.width, img.height))
    if max(rec.size) > pfc.MAX_RECORTE:
        r = pfc.MAX_RECORTE / max(rec.size)
        rec = rec.resize((round(rec.width * r), round(rec.height * r)), Image.BOX)
    j = pfc.a_jpeg(rec)
    return None if j is None else j[0]


def en_lienzo(rostro: Image.Image, ancho: int = 600) -> Image.Image:
    l = Image.new("RGB", (720, 1280), (128, 128, 128))
    l.paste(rostro.resize((ancho, ancho), Image.LANCZOS), ((720 - ancho) // 2, (1280 - ancho) // 2))
    return l


def motor(datos: bytes) -> dict:
    out = subprocess.run(["docker", "exec", "-i", CONTENEDOR_API, "python", "-c", POST],
                         input=datos, capture_output=True, check=True).stdout.decode()
    st_, cuerpo = out.split("\n", 1)
    d = json.loads(cuerpo)
    d["_status"] = int(st_)
    return d


def dist(v: list[float]) -> str:
    q = np.percentile(v, [5, 25, 50, 75, 95])
    return (f"n={len(v)} min={min(v):.4f} p5={q[0]:.4f} p25={q[1]:.4f} mediana={q[2]:.4f} p75={q[3]:.4f} "
            f"p95={q[4]:.4f} max={max(v):.4f} | <{BAJO}: {sum(x < BAJO for x in v)} | en la banda: "
            f"{sum(BAJO <= x < ALTO for x in v)} | >={ALTO}: {sum(x >= ALTO for x in v)}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--galeria", type=Path, required=True, help="SIM_FOTOS_ORIGEN (SIM-P-*__1.jpg)")
    ap.add_argument("--consultas", type=Path, required=True, help="carpeta de SFHQ, o archivo .txt con nombres")
    ap.add_argument("--sfhq", type=Path, required=True, help="images/images de SFHQ parte 1 (para un .txt)")
    ap.add_argument("--modelos", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True, help="CSV de la matriz, fuera del repositorio")
    ap.add_argument("--etiqueta", required=True)
    ap.add_argument("--pares-galeria", action="store_true")
    ap.add_argument("--recortes", action="store_true",
                    help="las consultas ya son recortes de la app (procesar_fotos_consentidas): se mandan tal cual")
    ap.add_argument("--filtro", default="", help="solo los archivos cuyo nombre contiene este texto (p. ej. _P1_)")
    a = ap.parse_args()
    repo = Path(__file__).resolve().parents[2]
    if repo in a.salida.resolve().parents:
        sys.exit("ERROR: --salida dentro del repositorio")
    cad = Cadena(a.modelos)

    print(f"### {a.etiqueta}")
    print("Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. "
          "Datos de PC, no una tasa de error.")
    gal = {}
    for p in sorted(a.galeria.glob("SIM-P-*__1.jpg")):
        e = cad.embedding(cv2.imread(str(p)))
        if e is None:
            sys.exit(f"ERROR: la galería {p.name} no da exactamente 1 rostro")
        gal[p.name.split("__")[0]] = e
    codigos = list(gal)
    print(f"galería: {len(codigos)} personas")

    if a.pares_galeria:
        pares = [(x, y, cad.coseno(gal[x], gal[y])) for x, y in itertools.combinations(codigos, 2)]
        print(f"pares dentro de la galería: {dist([s for *_, s in pares])}")
        for x, y, s in sorted(pares, key=lambda t: -t[2])[:10]:
            print(f"  {x} ~ {y}: {s:.4f}")

    if a.consultas.suffix == ".txt":
        rutas = [a.sfhq / n.strip() for n in a.consultas.read_text().splitlines() if n.strip()]
    else:
        rutas = sorted(a.consultas.glob(f"*{a.filtro}*.jpg"))
    filas, maximos, difs, bandas = [], [], [], {}
    for r in rutas:
        datos = r.read_bytes() if a.recortes else recorte_app(cad, en_lienzo(Image.open(r).convert("RGB")))
        if datos is None:
            print(f"  {r.name}: sin recorte (no 1 rostro o pequeño)")
            continue
        q = cad.embedding(cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR))
        m = motor(datos)
        if q is None or m["_status"] != 200:
            print(f"  {r.name}: local {'sin rostro' if q is None else 'ok'}, motor {m['_status']}")
            continue
        fila = {c: cad.coseno(q, gal[c]) for c in codigos}
        filas.append((r.name, fila))
        maximos.append(max(fila.values()))
        difs.append(abs(max(fila.values()) - m["score_max"]))
        bandas[m["banda"]] = bandas.get(m["banda"], 0) + 1
        top = [c["persona_id"] for c in m.get("candidatos", [])]
        if top and top != sorted(fila, key=lambda c: -fila[c])[: len(top)]:
            print(f"  AVISO {r.name}: orden de candidatos del motor {top} distinto del local")
    print(f"validación contra el motor real: {len(difs)} consultas, |max local - score_max| máx = {max(difs):.4f}, "
          f"mediana = {st.median(difs):.4f}; versión de galería {m['version_galeria']}, umbral {m['version_umbral']}")
    print(f"bandas del motor real (por búsqueda 1:{len(codigos)}): {bandas}")
    sueltas = [s for _, f in filas for s in f.values()]
    print(f"comparaciones sueltas ({len(filas)} x {len(codigos)}): {dist(sueltas)}")
    print(f"máximo por búsqueda: {dist(maximos)}")
    print("cara de la galería → cuántas consultas la superan (>= 0,28 / >= 0,363) y cuántas búsquedas gana con >= 0,363:")
    ganadoras = [max(f, key=f.get) for _, f in filas if max(f.values()) >= ALTO]
    for c in sorted(codigos, key=lambda c: -sum(f[c] >= ALTO for _, f in filas)):
        print(f"  {c}: {sum(f[c] >= BAJO for _, f in filas)} / {sum(f[c] >= ALTO for _, f in filas)} | gana {ganadoras.count(c)}")
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["consulta", *codigos])
        for n, f in filas:
            w.writerow([n, *(f"{f[c]:.4f}" for c in codigos)])
    print(f"matriz en {a.salida} (fuera del repositorio)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
