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
     Regla de 3 solo con k = 0 Y n >= 30, marcada "nominal: comparaciones no independientes"; con n < 30, solo k/n
     y "n < 30, sin cota"; con k > 0, solo k/n (adenda de la M-32).
     M-32 adenda (ARCH 1579392): --marca DIA "<texto>" pone la marca en las filas de genuinos de ese día y del total
     (las de impostores no llevan marca); --subgrupo PERSONA DIA NOMBRE REGEX parte esa persona y día (p. ej. P2 con
     y sin lentes) con k/n propio en todas las filas donde entra, más el total sin partir; en cada subgrupo se dan
     también el score mínimo y el máximo de los genuinos contra su galería.

Fuente de cada número: el motor real (POST /comparar por la red interna, desde el contenedor api) para la banda,
los candidatos y el máximo de cada búsqueda con la galería completa, y para los rechazos por calidad; la PC (misma
cadena y modelos que el motor, validada contra score_max; ver impostores_sfhq.py) para las comparaciones sueltas y
la galería sin la persona. El informe dice de dónde sale cada número y la desviación local contra el motor.
"""
from __future__ import annotations

import argparse
import csv
import re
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
    """M-31 adenda punto 6 y M-32 adenda punto 3: k/n; regla de 3 solo con k = 0 y n >= 30, marcada nominal."""
    if k is None or n is None:
        return "sin dato"
    if n == 0:
        return "0/0 (sin datos)"
    if n < 30:
        return f"{k}/{n} (n < 30, sin cota)"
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
    ap.add_argument("--marca", nargs=2, action="append", default=[], metavar=("DIA", "TEXTO"),
                    help="marca de las genuinas de ese día (M-32 adenda)")
    ap.add_argument("--subgrupo", nargs=4, action="append", default=[], metavar=("PERSONA", "DIA", "NOMBRE", "REGEX"),
                    help="subgrupo de esa persona y día por nombre de archivo (M-32 adenda); los de un mismo "
                         "PERSONA DIA tienen que partirlo sin huecos ni solapes")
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
    marca = dict(a.marca)
    subgr: dict[tuple, list[tuple[str, re.Pattern]]] = {}
    for per, dia, nombre, rx in a.subgrupo:
        subgr.setdefault((per, dia), []).append((nombre, re.compile(rx)))

    def sub_de(per: str, dia: str, nombre_archivo: str) -> str | None:
        hits = [n for n, rx in subgr.get((per, dia), []) if rx.search(nombre_archivo)]
        if subgr.get((per, dia)) and len(hits) != 1:
            sys.exit(f"ERROR: {nombre_archivo} cae en {len(hits)} subgrupos de {per} {dia}; tienen que partirlo")
        return hits[0] if hits else None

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
    procesadas: dict[tuple, list[str]] = {}
    rech_motor: dict[tuple, list[str]] = {}
    otros_errores: list[str] = []
    filas_csv, difs = [], []
    m: dict = {}
    ver: dict = {}
    for per, dia, carpeta in a.fotos:
        propio = codigo[per]
        for f in sorted(Path(carpeta).glob("*" + prefijo.get(per, "") + "*.jpg")):
            procesadas.setdefault((per, dia), []).append(f.name)
            sub_de(per, dia, f.name)
            datos = f.read_bytes()
            q = cad.embedding(cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR))
            m = motor(datos)
            if m["_status"] == 422 and m.get("codigo") == RECHAZO_CALIDAD:
                rech_motor.setdefault((per, dia), []).append(f.name)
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
                "per": per, "dia": dia, "foto": f.name, "propio": s[propio], "sub": sub_de(per, dia, f.name),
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

    # 6. M-31 B3 (adendas) y M-32 adenda: k/n por persona, día, subgrupo y total.
    tomadas: dict[tuple, list[str]] = {}
    for per, dia, carpeta in a.tomadas:
        tomadas.setdefault((per, dia), []).extend(
            f.name for f in sorted(Path(carpeta).glob("*" + prefijo.get(per, "") + "*.jpg")))

    def nombres(dic: dict, claves: list[tuple], sub: str | None) -> list[str] | None:
        if any(k not in dic for k in claves) and dic is tomadas:
            return None
        return [n for k in claves for n in dic.get(k, []) if sub is None or sub_de(k[0], k[1], n) == sub]

    def filas(etiqueta: str, claves: list[tuple], sub: str | None, rs: list[dict],
              imp: list[tuple[float, str | None]], sfhq_fuera_n: list[float] | None) -> None:
        """imp: (score, subgrupo de la foto impostora) de la otra persona contra la galería de esta."""
        n = len(rs)
        tom = nombres(tomadas, claves, sub)
        proc = nombres(procesadas, claves, sub)
        rech = nombres(rech_motor, claves, sub)
        marcas = [marca[d] for _, d in claves if d in marca]
        print(f"  {etiqueta}:")
        if marcas:
            print(f"    marca de las genuinas (filas de K1, falla de captura, falso rechazo y falso negativo): "
                  f"{' / '.join(dict.fromkeys(marcas))}")
        g = [r["propio"] for r in rs]
        if g:
            print(f"    genuinos contra su galería (PC): mín {min(g):.4f}, máx {max(g):.4f}")
        print(f"    pérdida del procesamiento K1 (tomadas que no salen del procesado de la PC): "
              f"{tasa(None if tom is None else len(tom) - len(proc), None if tom is None else len(tom))}")
        print(f"    falla de captura (rechazos del motor por calidad, sobre las que llegaron al motor): "
              f"{tasa(len(rech), len(proc))}")
        print(f"    falso rechazo, contra su propia foto de galería (PC, < {ALTO}): "
              f"{tasa(sum(x < ALTO for x in g), n)}")
        print(f"    falso rechazo, búsqueda 1:N (motor real, la persona no está entre los candidatos): "
              f"{tasa(sum(not r['propio_en_cands'] for r in rs), n)}")
        print(f"    falso negativo, contra su propia foto de galería (PC, < {BAJO}): "
              f"{tasa(sum(x < BAJO for x in g), n)}")
        print(f"    falso negativo, búsqueda 1:N (motor real, banda sin_coincidencia): "
              f"{tasa(sum(r['banda'] == 'sin_coincidencia' for r in rs), n)}")
        v = [x for x, _ in imp]
        print(f"    falsa aceptación por par entre las personas reales (la otra persona contra esta galería; "
              f"PC, >= {ALTO}): {tasa(sum(x >= ALTO for x in v), len(v))}")
        for s_ in dict.fromkeys(sb for _, sb in imp if sb):
            v = [x for x, sb in imp if sb == s_]
            print(f"      de ellas, {s_}: {tasa(sum(x >= ALTO for x in v), len(v))}; máx {max(v):.4f}")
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
    print("   k/n por persona, por día, por subgrupo y en total; cada fila por separado, nunca se suman entre filas.")
    print("   Regla de 3 solo con k = 0 y n >= 30. Para el umbral bajo manda el día 1 (M-32 adenda).")
    for per in personas:
        def imp_de(rs: list[dict]) -> list[tuple[float, str | None]]:
            return [(r["otra"][per], r["sub"]) for r in rs if per in r["otra"]]
        for dia in dias[per]:
            imp = imp_de([r for r in regs if r["dia"] == dia])
            filas(f"{per} · {dia}", [(per, dia)], None, de(per, dia), imp, None)
            for nombre, _ in subgr.get((per, dia), []):
                filas(f"{per} · {dia} · {nombre}", [(per, dia)], nombre,
                      [r for r in de(per, dia) if r["sub"] == nombre], imp, None)
        filas(f"{per} · total", [(per, d) for d in dias[per]], None, de(per), imp_de(regs), sfhq_contra[per])
    if len(personas) > 1:
        filas("total (todas las personas)", [(p, d) for p in personas for d in dias[p]], None, regs,
              [(v, r["sub"]) for r in regs for v in r["otra"].values()],
              [x for p in personas for x in sfhq_contra[p]])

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
