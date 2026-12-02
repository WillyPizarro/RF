"""Prepara las caras de la carga (M-31 B2.2): SOLO SFHQ de fuera de la galería que NO den candidato.

Fuentes: PRUEBAS_ROSTROS_DIR\\dispositivo\\r2_no_concluyente.jpg y r2_sin_coincidencia.jpg (fotos de cámara de
prueba) y PRUEBAS_ROSTROS_DIR\\sanidad\\sfhq\\*.jpg (70 caras sueltas, sobre un lienzo de 720 x 1280 como en la
M-15). Nunca consentidas\\ (P1 y P2). Cada una pasa por el recorte de la app (procesar_fotos_consentidas.py).

1. PC: se descarta toda cara cuyo máximo contra la galería actual (SIM_FOTOS_ORIGEN, 20) sea >= --tope-local
   (0,33 por defecto: 0,363 menos un margen mayor que la desviación PC-motor medida, 0,025).
2. --motor: cada recorte que queda va a POST http://motor:8002/comparar (red interna, desde el contenedor api; no
   pasa por la API, no deja consulta ni bitácora). Se descarta todo candidato y todo score_max >= --tope-motor.
   La banda del motor queda como RESULTADO ESPERADO (regla 7 bajo carga).
   Antes, POST http://motor:8002/calidad (la API lo llama antes de comparar, CONTRATO-HU-05 §2): un recorte con
   "aceptada": false se descarta (corrida medida del 2-dic: carga_026 daba "exposicion" y la API, captura_rechazada).

Escribe los recortes y manifiesto.csv en --salida (fuera del repositorio). Imprime solo nombres y números.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "datos"))
import comun  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402

from impostores_sfhq import CONTENEDOR_API, Cadena, en_lienzo, motor, recorte_app  # noqa: E402

CALIDAD = ("import sys,httpx;r=httpx.post('http://motor:8002/calidad',content=sys.stdin.buffer.read(),"
           "headers={'Content-Type':'image/jpeg'},timeout=30);print(r.status_code);print(r.text)")


def calidad(datos: bytes) -> tuple[int, dict]:
    out = subprocess.run(["docker", "exec", "-i", CONTENEDOR_API, "python", "-c", CALIDAD],
                         input=datos, capture_output=True, check=True).stdout.decode()
    st_, cuerpo = out.split("\n", 1)
    return int(st_), json.loads(cuerpo)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--galeria", type=Path, default=Path("C:/Willy/Trabajo/MININTER/hu08-fotos-origen"))
    ap.add_argument("--modelos", type=Path, default=comun.PRUEBAS_ROSTROS / "modelos")
    ap.add_argument("--salida", type=Path, default=comun.CARPETA_CARGA / "rostros")
    ap.add_argument("--tope-local", type=float, default=0.33)
    ap.add_argument("--tope-motor", type=float, default=0.34)
    ap.add_argument("--motor", action="store_true", help="verifica cada recorte con el motor real")
    a = ap.parse_args()
    sal = comun.fuera_del_repo(a.salida)
    if sal.exists() and any(sal.iterdir()):
        sys.exit(f"ERROR: {sal} no está vacía; revisarla antes de sobrescribir")
    sal.mkdir(parents=True, exist_ok=True)
    cad = Cadena(a.modelos)
    gal = {p.name.split("__")[0]: cad.embedding(cv2.imread(str(p))) for p in sorted(a.galeria.glob("SIM-P-*__1.jpg"))}
    print(f"galería: {len(gal)}")

    fuentes = [comun.PRUEBAS_ROSTROS / "dispositivo" / n for n in ("r2_no_concluyente.jpg", "r2_sin_coincidencia.jpg")]
    fuentes += sorted((comun.PRUEBAS_ROSTROS / "sanidad" / "sfhq").glob("*.jpg"))
    filas, desc = [], {"sin recorte": 0, "local": 0, "motor candidato": 0, "motor tope": 0, "motor error": 0, "calidad": 0}
    for f in fuentes:
        comun.fuera_del_repo(f)
        img = Image.open(f).convert("RGB")
        datos = recorte_app(cad, img if f.parent.name == "dispositivo" else en_lienzo(img))
        if datos is None:
            desc["sin recorte"] += 1
            continue
        q = cad.embedding(cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR))
        if q is None:
            desc["sin recorte"] += 1
            continue
        mx = max(cad.coseno(q, e) for e in gal.values())
        if mx >= a.tope_local:
            desc["local"] += 1
            continue
        banda, smax = "", ""
        if a.motor:
            st_c, c = calidad(datos)
            if st_c != 200 or not c.get("aceptada"):
                desc["calidad"] += 1
                print(f"  {f.name}: /calidad {st_c} {c.get('rechazo', c.get('codigo', ''))}; se descarta")
                continue
            m = motor(datos)
            if m["_status"] != 200:
                desc["motor error"] += 1
                print(f"  {f.name}: motor {m['_status']} {m.get('codigo', '')}; se descarta")
                continue
            if m["banda"] == "candidato":
                desc["motor candidato"] += 1
                continue
            if m["score_max"] >= a.tope_motor:
                desc["motor tope"] += 1
                continue
            banda, smax = m["banda"], f"{m['score_max']:.4f}"
        nombre = f"carga_{len(filas) + 1:03d}.jpg"
        (sal / nombre).write_bytes(datos)
        filas.append([nombre, f.parent.name + "/" + f.name, f"{mx:.4f}", smax, banda])
    with open(sal / "manifiesto.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["archivo", "origen", "max_local", "score_max_motor", "resultado_esperado"])
        w.writerows(filas)
    bandas: dict[str, int] = {}
    for *_, b in filas:
        bandas[b or "sin verificar"] = bandas.get(b or "sin verificar", 0) + 1
    print(f"quedan {len(filas)} de {len(fuentes)}; descartadas: {desc}; resultado esperado: {bandas}")
    print(f"recortes y manifiesto en {sal} (fuera del repositorio)")
    return 0 if filas else 1


if __name__ == "__main__":
    sys.exit(main())
