"""ML Kit Face Detection en su variante empaquetada — CONTRATO-HU-05 v1.4 §5 "Minimización".

    python -I pruebas/datos/revisar_variante_face_apk.py <apk> [<aapt.exe>]

Comprueba, sobre el APK (de depuración o de release), dos de las tres señales de la v1.4:
(2) el detector nativo dentro del APK: `lib/<abi>/libface_detector_v2_jni.so` en al menos un ABI;
(3) el manifest fusionado **sin** el meta-data `com.google.mlkit.vision.DEPENDENCIES` con `face`
    (con él, Google Play services descargaría el modelo: variante *thin*). Se lee con
    `aapt dump xmltree <apk> AndroidManifest.xml`; si no se pasa aapt, se busca el de
    `C:/Android/build-tools/*/aapt.exe`.
La señal (1), `com.google.mlkit:face-detection` declarado directo en el build, la verifica el DEV
con el árbol de dependencias de Gradle (guion H0). Por la v1.4, la transitiva
`play-services-mlkit-face-detection` **no** se marca en rojo: solo se informa.

Sale con código 1 si falta la señal 2 o falla la 3. No escribe nada ni descomprime el APK.
"""

from __future__ import annotations

import glob
import re
import subprocess
import sys
import zipfile
from pathlib import Path

DETECTOR = "libface_detector_v2_jni.so"
META = "com.google.mlkit.vision.DEPENDENCIES"


def _aapt(arg: str | None) -> str | None:
    if arg:
        return arg
    candidatos = sorted(glob.glob("C:/Android/build-tools/*/aapt.exe"))
    return candidatos[-1] if candidatos else None


def dependencias_del_manifest(xmltree: str) -> list[str]:
    """Valores de los meta-data `com.google.mlkit.vision.DEPENDENCIES` en la salida de aapt."""
    valores, en_meta = [], False
    for linea in xmltree.splitlines():
        if "E: meta-data" in linea:
            en_meta, nombre = True, None
            continue
        if en_meta and "A: android:name" in linea:
            nombre = META in linea
        if en_meta and "A: android:value" in linea and nombre:
            m = re.search(r'="([^"]*)"', linea)
            valores.append(m.group(1) if m else linea.strip())
            en_meta = False
    return valores


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print(__doc__)
        return 2
    apk = Path(sys.argv[1])
    if not apk.is_file():
        print(f"No existe el APK: {apk}")
        return 2
    with zipfile.ZipFile(apk) as z:
        nombres = z.namelist()
        tamanos = {i.filename: i.file_size for i in z.infolist()}
    detectores = [n for n in nombres if n.startswith("lib/") and n.endswith("/" + DETECTOR)]
    rastros = [n for n in nombres if "play-services-mlkit-face" in n or "play_services_mlkit_face" in n]

    print(f"APK: {apk.name} ({apk.stat().st_size} bytes)")
    print(f"(2) {DETECTOR}: {len(detectores)}")
    for n in detectores:
        print(f"    {n} ({tamanos[n]} bytes)")

    aapt = _aapt(sys.argv[2] if len(sys.argv) == 3 else None)
    if not aapt:
        print("(3) NO VERIFICADO: no se encontró aapt.exe")
        ok3 = None
    else:
        r = subprocess.run([aapt, "dump", "xmltree", str(apk), "AndroidManifest.xml"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(f"(3) NO VERIFICADO: aapt falló: {r.stderr[-500:]}")
            ok3 = None
        else:
            deps = dependencias_del_manifest(r.stdout)
            con_face = [d for d in deps if "face" in d.lower()]
            print(f"(3) meta-data {META}: {deps or 'ninguno'}")
            ok3 = not con_face
            print("    sin 'face': OK" if ok3 else f"    CON 'face' (variante thin): {con_face}")
    print(f"Transitiva play-services-mlkit-face-detection en el APK (solo informativo, v1.4): {len(rastros)}")

    if detectores and ok3:
        print("Variante empaquetada: señales (2) y (3) en verde. La (1) la verifica el DEV (H0).")
        return 0
    if detectores and ok3 is None:
        print("Señal (2) en verde; la (3) queda NO VERIFICADO.")
        return 1
    print("La variante empaquetada NO se confirma (falta la señal 2 o falla la 3).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
