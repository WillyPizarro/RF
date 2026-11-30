"""Sanidad con las 2 personas reales (ENCARGO-HU-05 M-4 punto 5 y M-18; plan del ARCH
docs/arch/evaluaciones/HU-05-plan-calibracion-demo.md §3, §4 y §6). Corre SOLO con el aviso del LEAD.

Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. Sanidad con 2
personas: no es una tasa de error ni vale fuera de esta demo.

Entradas (todo fuera del repositorio; las fotos ya pasaron por procesar_fotos_consentidas.py):
  --fotos A dia1 <carpeta>   recortes de prueba de A del día 1 (se repite por persona y día)
  --prefijo A=_P1_           opcional: con carpetas por día que mezclan a las 2 personas, toma solo los archivos
                             de A (los que contienen ese texto, por ejemplo D1_P1_01.jpg)
  --codigo A=SIM-P-00NN      el código de galería de A en SIM_FOTOS_ORIGEN. La relación código ↔ persona la
                             custodia el humano: se pasa al correr y no se escribe en el repositorio
  --galeria                  SIM_FOTOS_ORIGEN (las 18 de SFHQ y las 2 reales)
  --sanidad-sfhq             PRUEBAS_ROSTROS_DIR\\sanidad\\sfhq (las 70 de fuera de la galería)

Qué reporta (plan §6, más la M-18), solo números y nombres de archivo, nunca FMR ni FNMR:
  1. Genuinos por persona y por día, y juntos: mín, máx, mediana y cuántas fotos quedan < 0,28, en la banda y
     >= 0,363 (cada foto contra su propia foto de galería).
  2. A contra B: el score máximo (fotos de prueba de A contra la galería de B y al revés, y galería contra galería).
  3. Contra SFHQ de fuera de la galería: las 70 de sanidad contra la foto de galería de A y la de B; máximo,
     mediana y cuántas caen en la banda o por encima.
  4. M-18: cada foto de prueba de A y de B contra cada una de las 18 SFHQ de la galería, comparación por
     comparación, junto al dato SFHQ contra SFHQ de la M-15 (41 de 1 080, 51 de 1 260 y 7 de 153 en 0,363 o
     más). Solo dato, sin conclusión.
  5. Búsquedas 1:N contra la galería de la demo: con el MOTOR REAL (galería completa), la banda de cada foto y
     cuántas darían un candidato que no es la persona; y en la PC, con la galería sin A y sin B.

Fuente de cada número: el motor real (POST /comparar por la red interna, desde el contenedor api) para la banda
y el máximo de cada búsqueda con la galería completa; la PC (misma cadena y modelos que el motor, validada contra
score_max; ver impostores_sfhq.py) para las comparaciones sueltas y las galerías sin A y sin B. El informe dice
de dónde sale cada número y la desviación local contra el motor.
"""
from __future__ import annotations

import argparse
import csv
import statistics as st
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from impostores_sfhq import ALTO, BAJO, Cadena, motor  # noqa: E402

ENCABEZADO = ("Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. "
              "Sanidad con 2 personas: no es una tasa de error ni vale fuera de esta demo.")
SFHQ_CONTRA_SFHQ_M15 = "M-15 (SFHQ contra SFHQ): 41 de 1 080 y 51 de 1 260 sueltas en 0,363 o más; 7 de 153 pares de la galería"


def cuenta(v: list[float]) -> str:
    if not v:
        return "sin datos"
    return (f"n={len(v)} mín={min(v):.4f} mediana={st.median(v):.4f} máx={max(v):.4f} | < {BAJO}: "
            f"{sum(x < BAJO for x in v)} | en la banda: {sum(BAJO <= x < ALTO for x in v)} | >= {ALTO}: "
            f"{sum(x >= ALTO for x in v)}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--fotos", nargs=3, action="append", metavar=("PERSONA", "DIA", "CARPETA"), required=True)
    ap.add_argument("--codigo", action="append", required=True, help="A=SIM-P-00NN (no se guarda)")
    ap.add_argument("--prefijo", action="append", default=[],
                    help="A=_P1_: de cada carpeta de A se toman solo los archivos cuyo nombre contiene ese texto (carpetas por día)")
    ap.add_argument("--galeria", type=Path, required=True)
    ap.add_argument("--sanidad-sfhq", type=Path, required=True)
    ap.add_argument("--modelos", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True, help="CSV por comparación, fuera del repositorio")
    a = ap.parse_args()
    repo = Path(__file__).resolve().parents[2]
    for p in [a.galeria, a.sanidad_sfhq, a.salida, *(Path(c) for *_, c in a.fotos)]:
        if repo == p.resolve() or repo in p.resolve().parents:
            sys.exit(f"ERROR: {p} está dentro del repositorio")
    codigo = dict(x.split("=", 1) for x in a.codigo)
    prefijo = dict(x.split("=", 1) for x in a.prefijo)
    personas = sorted({p for p, _, _ in a.fotos})
    if set(personas) != set(codigo):
        sys.exit("ERROR: cada persona de --fotos necesita su --codigo, y al revés")
    cad = Cadena(a.modelos)

    print(ENCABEZADO)
    gal: dict[str, np.ndarray] = {}
    for p in sorted(a.galeria.glob("SIM-P-*__1.jpg")):
        e = cad.embedding(cv2.imread(str(p)))
        if e is None:
            sys.exit(f"ERROR: la foto de galería {p.name} no da exactamente 1 rostro")
        gal[p.name.split("__")[0]] = e
    for per, c in codigo.items():
        if c not in gal:
            sys.exit(f"ERROR: el código de {per} no está en la galería")
    reales = set(codigo.values())
    sfhq_gal = [c for c in gal if c not in reales]
    print(f"galería: {len(gal)} ({len(sfhq_gal)} SFHQ y {len(reales)} reales)")

    filas_csv, genuinos, contra_otra, m18, difs = [], {}, [], {p: [] for p in personas}, []
    bandas_motor: dict[str, dict[str, int]] = {}
    falsos_motor: list[str] = []
    sin_persona: dict[str, list[float]] = {p: [] for p in personas}
    for per, dia, carpeta in a.fotos:
        for f in sorted(Path(carpeta).glob("*" + prefijo.get(per, "") + "*.jpg")):
            datos = f.read_bytes()
            q = cad.embedding(cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR))
            m = motor(datos)
            if q is None or m["_status"] != 200:
                print(f"  {per}/{dia}/{f.name}: local {'sin 1 rostro' if q is None else 'ok'}, motor {m['_status']} "
                      f"{m.get('codigo', '')}; no entra")
                continue
            s = {c: cad.coseno(q, gal[c]) for c in gal}
            difs.append(abs(max(s.values()) - m["score_max"]))
            propio = codigo[per]
            genuinos.setdefault((per, dia), []).append(s[propio])
            contra_otra += [s[codigo[o]] for o in personas if o != per]
            m18[per] += [s[c] for c in sfhq_gal]
            bandas_motor.setdefault(per, {}).setdefault(m["banda"], 0)
            bandas_motor[per][m["banda"]] += 1
            otros = [c["persona_id"] for c in m.get("candidatos", []) if c["persona_id"] != propio]
            if otros:
                falsos_motor.append(f"{per}/{dia}/{f.name}: candidatos que no son la persona {otros}")
            sin_persona[per].append(max(v for c, v in s.items() if c != propio))
            filas_csv.append([per, dia, f.name, m["banda"], f"{m['score_max']:.4f}",
                              *(f"{s[c]:.4f}" for c in gal)])

    print("\n1. Genuinos (cada foto contra su propia foto de galería; PC):")
    for per in personas:
        for dia in sorted({d for p, d, _ in a.fotos if p == per}):
            print(f"  {per} {dia}: {cuenta(genuinos.get((per, dia), []))}")
        print(f"  {per} juntos: {cuenta([x for (p, _), v in genuinos.items() if p == per for x in v])}")

    print("\n2. A contra B (PC):")
    print(f"  fotos de prueba contra la galería de la otra persona: {cuenta(contra_otra)}")
    if len(personas) == 2:
        print(f"  galería contra galería: {cad.coseno(gal[codigo[personas[0]]], gal[codigo[personas[1]]]):.4f}")

    print("\n3. SFHQ de fuera de la galería (sanidad de 70) contra la foto de galería de cada persona (PC):")
    sfhq_fuera = [cad.embedding(cv2.imread(str(p))) for p in sorted(a.sanidad_sfhq.glob("*.jpg"))]
    sfhq_fuera = [e for e in sfhq_fuera if e is not None]
    for per in personas:
        print(f"  {per}: {cuenta([cad.coseno(e, gal[codigo[per]]) for e in sfhq_fuera])}")

    print(f"\n4. M-18: cada foto de prueba contra cada una de las {len(sfhq_gal)} SFHQ de la galería (PC):")
    for per in personas:
        print(f"  {per}: {cuenta(m18[per])}")
    print(f"  junto a: {SFHQ_CONTRA_SFHQ_M15}. Solo dato, sin conclusión.")

    print("\n5. Búsquedas 1:N contra la galería de la demo:")
    for per in personas:
        print(f"  {per}, motor real con la galería completa: {bandas_motor.get(per, {})}")
    print(f"  búsquedas con un candidato que no es la persona (motor real): {len(falsos_motor)}")
    for x in falsos_motor:
        print(f"    {x}")
    for per in personas:
        print(f"  {per} con la galería sin {per} (PC, máximo sobre las demás): {cuenta(sin_persona[per])}")

    if difs:
        print(f"\nvalidación PC contra motor: |máx local - score_max| mediana {st.median(difs):.4f}, máx {max(difs):.4f} "
              f"({len(difs)} búsquedas); galería {m['version_galeria']}, umbral {m['version_umbral']}")
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        etiqueta = {c: per for per, c in codigo.items()}  # las columnas reales van como A y B, sin código
        w.writerow(["persona", "dia", "foto", "banda_motor", "score_max_motor", *(etiqueta.get(c, c) for c in gal)])
        w.writerows(filas_csv)
    print(f"comparaciones en {a.salida} (fuera del repositorio)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
