"""Sanidad con las 2 personas reales (ENCARGO-HU-05 M-4 punto 5, M-18 y M-31 B3 con su adenda; plan del ARCH
docs/arch/evaluaciones/HU-05-plan-calibracion-demo.md §3, §4, §6 y §6.1). Corre SOLO con el aviso del LEAD.

Tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la demo NO ESTÁN
CALIBRADOS. La M-31 B3 (adenda del ARCH, 2918cc4) reemplaza el "sin FMR ni FNMR" de la M-4 punto 5: se informan
tasas observadas k/n, nunca FMR ni FNMR calibrados.

Entradas (todo fuera del repositorio; las fotos ya pasaron por procesar_fotos_consentidas.py):
  --fotos A dia1 <carpeta>   recortes de prueba de A del día 1 (se repite por persona y día)
  --tomadas A dia1 <carpeta> los originales TOMADOS de A ese día (p. ej. consentidas\\dia1-entrada), para la falla
                             de captura y la pérdida del procesamiento K1; usa el mismo --prefijo de A
  --prefijo A=_P1_           opcional: con carpetas por día que mezclan a las 2 personas, toma solo los archivos
                             de A (los que contienen ese texto, por ejemplo D1_P1_01.jpg)
  --codigo A=SIM-P-00NN      el código de galería de A en SIM_FOTOS_ORIGEN. La relación código ↔ persona la
                             custodia el humano: se pasa al correr y no se escribe en el repositorio
  --galeria                  SIM_FOTOS_ORIGEN (las 18 de SFHQ y las 2 reales)
  --sanidad-sfhq             PRUEBAS_ROSTROS_DIR\\sanidad\\sfhq (las 70 de fuera de la galería)

Qué reporta (plan §6, M-18 y M-31 B3), solo números y nombres de archivo:
  1. Genuinos por persona y por día, y juntos: mín, máx, mediana y cuántas fotos quedan < 0,28, en la banda y
     >= 0,363 (cada foto contra su propia foto de galería).
  2. A contra B: el score máximo (fotos de prueba de A contra la galería de B y al revés, y galería contra galería).
  3. Contra SFHQ de fuera de la galería: las 70 de sanidad contra la foto de galería de A y la de B.
  4. M-18: cada foto de prueba de A y de B contra cada una de las 18 SFHQ de la galería, comparación por
     comparación, junto al dato SFHQ contra SFHQ de la M-15. Solo dato, sin conclusión.
  5. Búsquedas 1:N: con el MOTOR REAL (galería completa), la banda de cada foto y cuántas darían un candidato que
     no es la persona; y en la PC, con la galería sin la persona.
  6. M-31 B3 (adenda): k/n por persona, por día y en total, cada fila por separado (nunca se suman entre filas):
     - pérdida del procesamiento K1: tomadas que no salen del procesado de la PC (recorte o EXIF), sobre las tomadas;
     - falla de captura: rechazos del motor por calidad (422 CAPTURA_NO_COMPARABLE), sobre las fotos que llegaron
       al motor (tomadas menos las perdidas K1; adenda 2);
     - falso rechazo (< 0,363) y falso negativo (< 0,28, daría "Sin coincidencia"), cada uno contra la propia foto
       de galería (PC) y en la búsqueda 1:N (motor real), sobre los genuinos válidos;
     - falsa aceptación, en filas separadas: por par entre las personas reales (la otra persona contra la galería
       de esta); por par contra SFHQ ("los sintéticos sesgan al alza"); y por búsqueda 1:N (algún candidato, de
       hasta 3, con >= 0,363 que no es la persona) con la galería completa (motor real) y sin la persona (PC);
     - no concluyente de persona ausente: búsquedas sin la persona en la galería (PC) con el máximo en [0,28; 0,363).
     "Sin A y sin B" = la galería sin la persona buscada (adenda 2).
     Regla de 3 solo con k = 0, marcada "nominal: comparaciones no independientes"; con k > 0, solo k/n.

Fuente de cada número: el motor real (POST /comparar por la red interna, desde el contenedor api) para la banda,
los candidatos y el máximo de cada búsqueda con la galería completa, y para los rechazos por calidad; la PC (misma
cadena y modelos que el motor, validada contra score_max; ver impostores_sfhq.py) para las comparaciones sueltas y
la galería sin la persona. El informe dice de dónde sale cada número y la desviación local contra el motor.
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

# M-31 adenda punto 1: literal.
ENCABEZADO = ("Tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la "
              "demo NO ESTÁN CALIBRADOS. El alto (0,363) es la referencia de OpenCV y el bajo (0,28) es arbitrario. "
              "Fotos del S26 Ultra con la cámara nativa, procesadas en la PC (K1): no miden la app ni otros "
              "teléfonos, y no valen fuera de esta demo.")
SESGO_SFHQ = "los sintéticos sesgan al alza"
SFHQ_CONTRA_SFHQ_M15 = "M-15 (SFHQ contra SFHQ): 41 de 1 080 y 51 de 1 260 sueltas en 0,363 o más; 7 de 153 pares de la galería"
RECHAZO_CALIDAD = "CAPTURA_NO_COMPARABLE"


def cuenta(v: list[float]) -> str:
    if not v:
        return "sin datos"
    return (f"n={len(v)} mín={min(v):.4f} mediana={st.median(v):.4f} máx={max(v):.4f} | < {BAJO}: "
            f"{sum(x < BAJO for x in v)} | en la banda: {sum(BAJO <= x < ALTO for x in v)} | >= {ALTO}: "
            f"{sum(x >= ALTO for x in v)}")


def tasa(k: int | None, n: int | None) -> str:
    """M-31 adenda punto 6: k/n; con k = 0 se suma la regla de 3, marcada nominal."""
    if k is None or n is None:
        return "sin dato"
    if n == 0:
        return "0/0 (sin datos)"
    if k == 0:
        return f"0/{n}; regla de 3 (nominal: comparaciones no independientes): ≤ 3/{n} = {3 / n:.1%}"
    return f"{k}/{n}"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--fotos", nargs=3, action="append", metavar=("PERSONA", "DIA", "CARPETA"), required=True)
    ap.add_argument("--tomadas", nargs=3, action="append", default=[], metavar=("PERSONA", "DIA", "CARPETA"),
                    help="originales tomados de PERSONA ese DIA (falla de captura y pérdida del procesamiento K1)")
    ap.add_argument("--codigo", action="append", required=True, help="A=SIM-P-00NN (no se guarda)")
    ap.add_argument("--prefijo", action="append", default=[],
                    help="A=_P1_: de cada carpeta de A se toman solo los archivos cuyo nombre contiene ese texto (carpetas por día)")
    ap.add_argument("--galeria", type=Path, required=True)
    ap.add_argument("--sanidad-sfhq", type=Path, required=True)
    ap.add_argument("--modelos", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True, help="CSV por comparación, fuera del repositorio")
    a = ap.parse_args()
    repo = Path(__file__).resolve().parents[2]
    for p in [a.galeria, a.sanidad_sfhq, a.salida, *(Path(c) for *_, c in a.fotos + a.tomadas)]:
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

    # Un registro por foto válida (comparada por el motor y por la PC).
    regs: list[dict] = []
    procesadas: dict[tuple, int] = {}
    rech_motor: dict[tuple, int] = {}
    otros_errores: list[str] = []
    filas_csv, difs = [], []
    m: dict = {}
    ver: dict = {}
    for per, dia, carpeta in a.fotos:
        propio = codigo[per]
        for f in sorted(Path(carpeta).glob("*" + prefijo.get(per, "") + "*.jpg")):
            procesadas[(per, dia)] = procesadas.get((per, dia), 0) + 1
            datos = f.read_bytes()
            q = cad.embedding(cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR))
            m = motor(datos)
            if m["_status"] == 422 and m.get("codigo") == RECHAZO_CALIDAD:
                rech_motor[(per, dia)] = rech_motor.get((per, dia), 0) + 1
                print(f"  {per}/{dia}/{f.name}: rechazo del motor por calidad ({RECHAZO_CALIDAD}); falla de captura")
                continue
            if m["_status"] != 200 or q is None:
                # Un error del motor no es falla de captura ni resultado (regla 7): se informa aparte.
                otros_errores.append(f"{per}/{dia}/{f.name}: motor {m['_status']} {m.get('codigo', '')}, "
                                     f"PC {'sin 1 rostro' if q is None else 'ok'}")
                print(f"  {otros_errores[-1]}; no entra en ninguna tasa")
                continue
            ver = m
            s = {c: cad.coseno(q, gal[c]) for c in gal}
            difs.append(abs(max(s.values()) - m["score_max"]))
            cands = m.get("candidatos", [])
            sin = sorted((v for c, v in s.items() if c != propio), reverse=True)
            regs.append({
                "per": per, "dia": dia, "foto": f.name, "propio": s[propio],
                "otra": {o: s[codigo[o]] for o in personas if o != per},
                "sfhq": [s[c] for c in sfhq_gal],
                "banda": m["banda"], "score_max": m["score_max"],
                "propio_en_cands": propio in [c["persona_id"] for c in cands],
                "otros_cands": [c["persona_id"] for c in cands if c["persona_id"] != propio and c["score"] >= ALTO],
                "max_sin": sin[0], "fa_sin": any(v >= ALTO for v in sin[:3]),
            })
            filas_csv.append([per, dia, f.name, m["banda"], f"{m['score_max']:.4f}",
                              *(f"{s[c]:.4f}" for c in gal)])

    def de(per: str, dia: str | None = None) -> list[dict]:
        return [r for r in regs if r["per"] == per and (dia is None or r["dia"] == dia)]

    dias = {per: sorted({d for p, d, _ in a.fotos if p == per}) for per in personas}

    print("\n1. Genuinos (cada foto contra su propia foto de galería; PC):")
    for per in personas:
        for dia in dias[per]:
            print(f"  {per} {dia}: {cuenta([r['propio'] for r in de(per, dia)])}")
        print(f"  {per} juntos: {cuenta([r['propio'] for r in de(per)])}")

    print("\n2. A contra B (PC):")
    print(f"  fotos de prueba contra la galería de la otra persona: {cuenta([v for r in regs for v in r['otra'].values()])}")
    if len(personas) == 2:
        print(f"  galería contra galería: {cad.coseno(gal[codigo[personas[0]]], gal[codigo[personas[1]]]):.4f}")

    print("\n3. SFHQ de fuera de la galería (sanidad de 70) contra la foto de galería de cada persona (PC):")
    sfhq_fuera = [cad.embedding(cv2.imread(str(p))) for p in sorted(a.sanidad_sfhq.glob("*.jpg"))]
    sfhq_fuera = [e for e in sfhq_fuera if e is not None]
    sfhq_contra = {per: [cad.coseno(e, gal[codigo[per]]) for e in sfhq_fuera] for per in personas}
    for per in personas:
        print(f"  {per}: {cuenta(sfhq_contra[per])}")

    print(f"\n4. M-18: cada foto de prueba contra cada una de las {len(sfhq_gal)} SFHQ de la galería (PC):")
    for per in personas:
        print(f"  {per}: {cuenta([v for r in de(per) for v in r['sfhq']])}")
    print(f"  junto a: {SFHQ_CONTRA_SFHQ_M15}. Solo dato, sin conclusión.")

    print("\n5. Búsquedas 1:N contra la galería de la demo:")
    for per in personas:
        bandas: dict[str, int] = {}
        for r in de(per):
            bandas[r["banda"]] = bandas.get(r["banda"], 0) + 1
        print(f"  {per}, motor real con la galería completa: {bandas}")
    falsos = [r for r in regs if r["otros_cands"]]
    print(f"  búsquedas con un candidato que no es la persona (motor real): {len(falsos)}")
    for r in falsos:
        print(f"    {r['per']}/{r['dia']}/{r['foto']}: {r['otros_cands']}")
    for per in personas:
        print(f"  {per} con la galería sin {per} (PC, máximo sobre las demás): {cuenta([r['max_sin'] for r in de(per)])}")
    if otros_errores:
        print(f"  errores del motor que no entran en ninguna tasa: {len(otros_errores)}")

    # 6. M-31 B3 (adenda)
    tomadas: dict[tuple, int] = {}
    for per, dia, carpeta in a.tomadas:
        tomadas[(per, dia)] = tomadas.get((per, dia), 0) + len(
            list(Path(carpeta).glob("*" + prefijo.get(per, "") + "*.jpg")))

    def suma(dic: dict, claves: list[tuple]) -> int | None:
        return sum(dic.get(k, 0) for k in claves)

    def filas(etiqueta: str, claves: list[tuple], rs: list[dict], impostores_reales: list[float],
              sfhq_fuera_n: list[float] | None) -> None:
        n = len(rs)
        tom = None if any(k not in tomadas for k in claves) else suma(tomadas, claves)
        proc = suma(procesadas, claves)
        print(f"  {etiqueta}:")
        print(f"    pérdida del procesamiento K1 (tomadas que no salen del procesado de la PC): "
              f"{tasa(None if tom is None else tom - proc, tom)}")
        print(f"    falla de captura (rechazos del motor por calidad, sobre las que llegaron al motor): "
              f"{tasa(suma(rech_motor, claves), proc)}")
        print(f"    falso rechazo, contra su propia foto de galería (PC, < {ALTO}): "
              f"{tasa(sum(r['propio'] < ALTO for r in rs), n)}")
        print(f"    falso rechazo, búsqueda 1:N (motor real, la persona no está entre los candidatos): "
              f"{tasa(sum(not r['propio_en_cands'] for r in rs), n)}")
        print(f"    falso negativo, contra su propia foto de galería (PC, < {BAJO}): "
              f"{tasa(sum(r['propio'] < BAJO for r in rs), n)}")
        print(f"    falso negativo, búsqueda 1:N (motor real, banda sin_coincidencia): "
              f"{tasa(sum(r['banda'] == 'sin_coincidencia' for r in rs), n)}")
        print(f"    falsa aceptación por par entre las personas reales (la otra persona contra esta galería; PC, "
              f">= {ALTO}): {tasa(sum(x >= ALTO for x in impostores_reales), len(impostores_reales))}")
        v = [x for r in rs for x in r["sfhq"]]
        print(f"    falsa aceptación por par contra SFHQ, sus fotos contra las {len(sfhq_gal)} SFHQ de la galería "
              f"({SESGO_SFHQ}; PC, >= {ALTO}): {tasa(sum(x >= ALTO for x in v), len(v))}")
        if sfhq_fuera_n is not None:
            print(f"    falsa aceptación por par contra SFHQ, las SFHQ de fuera contra su galería ({SESGO_SFHQ}; "
                  f"PC, >= {ALTO}): {tasa(sum(x >= ALTO for x in sfhq_fuera_n), len(sfhq_fuera_n))}")
        print(f"    falsa aceptación por búsqueda 1:N, galería completa (motor real, candidato >= {ALTO} que no es "
              f"la persona): {tasa(sum(bool(r['otros_cands']) for r in rs), n)}")
        print(f"    falsa aceptación por búsqueda 1:N, galería sin la persona (PC, alguno de los 3 primeros >= {ALTO}): "
              f"{tasa(sum(r['fa_sin'] for r in rs), n)}")
        print(f"    no concluyente de persona ausente (PC, galería sin la persona, máximo en [{BAJO}; {ALTO})): "
              f"{tasa(sum(BAJO <= r['max_sin'] < ALTO for r in rs), n)}")

    print(f"\n6. M-31 B3 · {ENCABEZADO}")
    print("   k/n por persona, por día y en total; cada fila por separado, nunca se suman entre filas.")
    for per in personas:
        otra_de = lambda rs: [r["otra"][per] for r in rs if per in r["otra"]]  # noqa: E731
        for dia in dias[per]:
            filas(f"{per} · {dia}", [(per, dia)], de(per, dia),
                  otra_de([r for r in regs if r["dia"] == dia]), None)
        filas(f"{per} · total", [(per, d) for d in dias[per]], de(per), otra_de(regs), sfhq_contra[per])
    if len(personas) > 1:
        filas("total (todas las personas)", [(p, d) for p in personas for d in dias[p]], regs,
              [v for r in regs for v in r["otra"].values()], [x for p in personas for x in sfhq_contra[p]])

    if difs:
        print(f"\nvalidación PC contra motor: |máx local - score_max| mediana {st.median(difs):.4f}, máx {max(difs):.4f} "
              f"({len(difs)} búsquedas); galería {ver['version_galeria']}, umbral {ver['version_umbral']}")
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
