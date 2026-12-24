"""M-21: medir tres recortes y preparar la carpeta local de carga tras elegir uno."""

from __future__ import annotations

import argparse
import hashlib
import io
import math
import os
import statistics
import subprocess
import sys
from pathlib import Path

import cv2 as cv
from PIL import Image


REPO = Path(__file__).resolve().parents[2]
TOMAS = tuple(f"P2_VPS_{i}.jpg" for i in range(1, 4))
SFHQ = tuple(f"SIM-P-{i:04d}__1.jpg" for i in range(1, 19))
P2 = "SIM-P-0020__1.jpg"
LIMITE_SFHQ = 0.28


def leer(carpeta: Path, nombre: str) -> bytes:
    archivo = carpeta / nombre
    if archivo.resolve().parent != carpeta:
        raise ValueError(f"Archivo fuera de su carpeta: {nombre}")
    return archivo.read_bytes()


def recortar(consentidas: Path, salida: Path, modelos: Path) -> None:
    entrada = consentidas / "vps-entrada"
    salida.mkdir()
    entrada.mkdir()
    try:
        for nombre in TOMAS:
            (entrada / nombre).write_bytes(leer(consentidas, nombre))
        resultado = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).with_name("procesar_fotos_consentidas.py")),
             "--entrada", str(entrada), "--salida", str(salida), "--modelos", str(modelos),
             "--piloto"], check=False,
        )
        if resultado.returncode not in (0, 1):
            raise RuntimeError("Falló el recorte")
    finally:
        for nombre in TOMAS:
            (entrada / nombre).unlink(missing_ok=True)
        entrada.rmdir()


def abrir_motor(modelos: Path):
    sys.dont_write_bytecode = True
    for nombre in ("MOTOR_DETECTOR", "MOTOR_RECONOCEDOR", "MOTOR_DETECCION_SCORE_MIN",
                   "MOTOR_NITIDEZ_MIN", "MOTOR_BRILLO_MIN", "MOTOR_BRILLO_MAX"):
        os.environ.pop(nombre, None)
    os.environ["MOTOR_MODELOS_DIR"] = str(modelos)
    sys.path.insert(0, str(REPO / "services/motor"))
    from app import config, modelos as catalogo
    from app.vision import Vision

    for nombre in (catalogo.DETECTOR, catalogo.RECONOCEDOR):
        if catalogo.sha256(modelos / nombre) != catalogo.CATALOGO[nombre][1]:
            raise ValueError(f"Modelo distinto al fijado: {nombre}")
    print(f"OpenCV {cv.__version__}; YuNet y SFace verificados contra el catálogo del motor")
    return Vision(config.cargar())


def metadatos(datos_jpeg: bytes, nombre: str) -> int:
    with Image.open(io.BytesIO(datos_jpeg)) as jpeg:
        jpeg.verify()
        if jpeg.format != "JPEG":
            raise ValueError(f"{nombre}: se esperaba JPEG")
        # JFIF es la cabecera de formato. Todo otro segmento APP o COM cuenta.
        return sum(
            marca != "APP0" or not datos.startswith(b"JFIF\0") or len(datos) != 14
            for marca, datos in jpeg.applist
        )


def angulos_yunet(cara) -> tuple[float, float]:
    """Giro aproximado por desvío de la nariz e inclinación por la línea de los ojos."""
    ojo_izq, ojo_der = sorted((cara[4:6], cara[6:8]), key=lambda ojo: ojo[0])
    dx, dy = ojo_der - ojo_izq
    angulo = math.atan2(dy, dx)
    medio = (ojo_izq + ojo_der) / 2
    nariz_x, nariz_y = cara[8:10] - medio
    desvio = nariz_x * math.cos(angulo) + nariz_y * math.sin(angulo)
    giro_aprox = math.atan2(desvio, math.hypot(dx, dy) / 2)
    return math.degrees(giro_aprox), math.degrees(angulo)


def referencia(motor, datos: bytes, nombre: str):
    evaluacion = motor.evaluar(motor.decodificar(datos), con_calidad=False)
    if evaluacion.rechazo:
        raise ValueError(f"Referencia {nombre}: {evaluacion.rechazo}")
    return motor.embedding(evaluacion.alineado)


def medir(motor, consentidas: Path, salida: Path, sfhq: Path) -> set[str]:
    genuinas = []
    for dia in (1, 2):
        carpeta = (consentidas / f"dia{dia}-procesadas").resolve()
        fotos = sorted(carpeta.glob(f"D{dia}_P2_*.jpg"))
        if not fotos:
            raise ValueError(f"No hay referencias de P2 del día {dia}")
        genuinas.extend(referencia(motor, leer(carpeta, p.name), p.name) for p in fotos)
        print(f"Referencias P2 día {dia}: {len(fotos)}")
    carpeta = (consentidas / "galeria-procesadas").resolve()
    genuinas.append(referencia(motor, leer(carpeta, "P2_GAL.jpg"), "P2_GAL.jpg"))
    sint = [referencia(motor, leer(sfhq, nombre), nombre) for nombre in SFHQ]
    print(f"Referencias P2: {len(genuinas)}; referencias SFHQ: {len(sint)}; ojos: NO MEDIDO")
    elegibles = set()
    for nombre in TOMAS:
        ruta = salida / nombre
        if not ruta.is_file():
            print(f"{nombre}: sin recorte")
            continue
        datos = leer(salida, nombre)
        cuenta = metadatos(datos, nombre)
        img = motor.decodificar(datos)
        _, caras = motor._detectar(img)
        evaluacion = motor.evaluar(img, con_calidad=True)
        print(f"{nombre}: {len(caras)} rostro(s), {cuenta} segmentos de metadatos")
        if len(caras) != 1 or cuenta or evaluacion.rechazo:
            print(f"{nombre}: descartada, calidad={evaluacion.rechazo or 'aprobada'}")
            continue
        giro, inclinacion = angulos_yunet(caras[0])
        gris = cv.cvtColor(evaluacion.alineado, cv.COLOR_BGR2GRAY)
        nitidez = cv.Laplacian(gris, cv.CV_64F).var()
        vector = motor.embedding(evaluacion.alineado)
        propios = [motor.similitud(vector, ref) for ref in genuinas]
        sf_max = max(motor.similitud(vector, ref) for ref in sint)
        print(f"{nombre}: nitidez={nitidez:.2f}, giro_aprox={giro:.2f}, inclinación={inclinacion:.2f}, "
              f"luz={gris.mean():.2f}, contraste={gris.std():.2f}, mínimo_P2={min(propios):.5f}, "
              f"mediana_P2={statistics.median(propios):.5f}, máximo_SFHQ={sf_max:.5f}")
        if sf_max < LIMITE_SFHQ:
            elegibles.add(nombre)
        else:
            print(f"{nombre}: descartada por máximo SFHQ")
    return elegibles


def armar(consentidas: Path, salida: Path, sfhq: Path, elegida: str) -> None:
    carga = consentidas / "carga-vps"
    lista = consentidas / "carga-vps.sha256"
    p2 = leer(salida, elegida)
    referencias_p1 = [
        p for carpeta in (consentidas, *(consentidas / f"dia{d}-{s}"
                                         for d in (1, 2) for s in ("entrada", "procesadas")),
                           consentidas / "galeria-entrada", consentidas / "galeria-procesadas")
        for p in carpeta.glob("*.jpg") if "_P1_" in p.name or p.name.startswith("P1_")
    ]
    if not referencias_p1 or any(p2 == p.read_bytes() for p in referencias_p1) or p2 == leer(sfhq, P2):
        raise ValueError("No se pudo comprobar que P2 es distinta de P1 y de la sintética adicional")
    if lista.exists():
        raise FileExistsError("Ya existe carga-vps.sha256")
    carga.mkdir()
    escritos = []
    gestiona_lista = False
    try:
        for nombre in (*SFHQ, P2):
            ruta = carga / nombre
            escritos.append(ruta)
            ruta.write_bytes(p2 if nombre == P2 else leer(sfhq, nombre))
        if {p.name for p in carga.iterdir()} != set((*SFHQ, P2)):
            raise ValueError("Nombres inesperados en la carpeta de carga")
        hashes = {}
        for nombre in (*SFHQ, P2):
            datos = leer(carga, nombre)
            if datos != (p2 if nombre == P2 else leer(sfhq, nombre)):
                raise ValueError(f"Los bytes de {nombre} difieren de su origen")
            hashes[nombre] = hashlib.sha256(datos).hexdigest()
        if len(set(hashes.values())) != 19:
            raise ValueError("La carga debe contener 19 hashes distintos")
        contenido = "".join(f"{hashes[nombre]}  {nombre}\n" for nombre in hashes).encode("ascii")
        with lista.open("xb") as archivo:
            gestiona_lista = True
            archivo.write(contenido)
        if lista.read_bytes() != contenido:
            raise ValueError("La lista SHA-256 no coincide con los archivos verificados")
    except BaseException:
        if gestiona_lista:
            lista.unlink()
        for ruta in escritos:
            ruta.unlink(missing_ok=True)
        carga.rmdir()
        raise
    print(f"Elegida {elegida}; 19 archivos exactos y 19 hashes distintos; 18 iguales a SFHQ; "
          f"P2 distinta por bytes de la sintética extra y de {len(referencias_p1)} archivos de P1")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--consentidas", type=Path, required=True)
    ap.add_argument("--elegida", choices=TOMAS, help="Arma la carga si esta toma pasa los descartes")
    args = ap.parse_args()
    raiz = args.consentidas.resolve(strict=True)
    if raiz.name.lower() != "consentidas" or raiz.is_relative_to(REPO):
        raise ValueError("Usar la carpeta Consentidas, fuera del repositorio")
    modelos = raiz.parent / "modelos"
    sfhq = (raiz.parent / "galeria-sintetica-t6").resolve(strict=True)
    salida = raiz / "vps-procesadas"
    if salida.is_symlink() or (raiz / "vps-entrada").exists():
        raise ValueError("Revisar las carpetas de trabajo existentes antes de continuar")
    motor = abrir_motor(modelos)
    if not args.elegida:
        recortar(raiz, salida, modelos)
    elegibles = medir(motor, raiz, salida, sfhq)
    print(f"Elegibles: {', '.join(sorted(elegibles)) or 'ninguna'}")
    if args.elegida:
        if args.elegida not in elegibles:
            raise ValueError("La toma elegida no cumple M-21")
        armar(raiz, salida, sfhq, args.elegida)
    if args.elegida or not elegibles:
        for nombre in TOMAS:
            (salida / nombre).unlink(missing_ok=True)
        salida.rmdir()
    return 0 if elegibles else 1


if __name__ == "__main__":
    sys.exit(main())
