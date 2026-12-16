"""Comprueba los constructores que ML Kit usa por reflexión en un APK release."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import struct
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

REGISTRADORES = (
    "com.google.mlkit.common.internal.CommonComponentRegistrar",
    "com.google.mlkit.vision.common.internal.VisionCommonRegistrar",
    "com.google.mlkit.vision.text.internal.TextRegistrar",
    "com.google.mlkit.vision.face.internal.FaceRegistrar",
)
DEXDUMP_WINDOWS = Path("C:/Android/build-tools/36.0.0/dexdump.exe")


class Dex:
    """Lee las definiciones DEX, sin copiar el APK ni sus cadenas al disco."""

    def __init__(self, datos: bytes) -> None:
        self.datos = datos
        if (len(datos) < 112 or not re.fullmatch(rb"dex\n0(?:3[5789]|40)\x00", datos[:8])
                or self.u32(32) != len(datos) or self.u32(36) != 112
                or self.u32(40) != 0x12345678
                or self.u32(8) != zlib.adler32(datos[12:])
                or datos[12:32] != hashlib.sha1(datos[32:]).digest()):
            raise ValueError("cabecera DEX inválida")
        self.cadenas = self.tabla(56, 4)
        self.tipos = self.tabla(64, 4)
        self.prototipos = self.tabla(72, 12)
        self.metodos = self.tabla(88, 8)
        self.clases = self.tabla(96, 32)

    def u32(self, pos: int) -> int:
        return struct.unpack_from("<I", self.datos, pos)[0]

    def tabla(self, pos: int, ancho: int) -> range:
        cantidad, inicio = struct.unpack_from("<II", self.datos, pos)
        if (cantidad and inicio < 112) or inicio + cantidad * ancho > len(self.datos):
            raise ValueError("tabla DEX fuera de rango")
        return range(inicio, inicio + cantidad * ancho, ancho)

    def uleb(self, pos: int) -> tuple[int, int]:
        valor = 0
        for shift in range(0, 35, 7):
            byte = self.datos[pos]
            pos += 1
            valor |= (byte & 127) << shift
            if byte < 128:
                if valor > 0xFFFFFFFF:
                    break
                return valor, pos
        raise ValueError("ULEB128 fuera de rango")

    def cadena(self, indice: int) -> bytes:
        inicio = self.u32(self.cadenas[indice])
        _, inicio = self.uleb(inicio)
        fin = self.datos.index(0, inicio)
        return self.datos[inicio:fin]

    def tipo(self, indice: int) -> bytes:
        return self.cadena(self.u32(self.tipos[indice]))

    def tiene_constructor(self, clase: int, pos: int) -> bool:
        if not pos:
            return False
        estaticos, pos = self.uleb(pos)
        instancia, pos = self.uleb(pos)
        directos, pos = self.uleb(pos)
        _, pos = self.uleb(pos)  # virtual_methods_size
        for _ in range(2 * (estaticos + instancia)):
            _, pos = self.uleb(pos)
        indice = 0
        encontrado = False
        for _ in range(directos):
            delta, pos = self.uleb(pos)
            indice += delta
            _, pos = self.uleb(pos)  # access_flags
            _, pos = self.uleb(pos)  # code_off
            propietario, proto, nombre = struct.unpack_from("<HHI", self.datos, self.metodos[indice])
            if propietario != clase or self.cadena(nombre) != b"<init>":
                continue
            _, retorno, parametros = struct.unpack_from("<III", self.datos, self.prototipos[proto])
            sin_parametros = parametros == 0 or self.u32(parametros) == 0
            encontrado |= sin_parametros and self.tipo(retorno) == b"V"
        return encontrado

    def registradores(self, buscados: dict[bytes, str]) -> dict[str, bool]:
        resultado = {}
        for pos in self.clases:
            indice = self.u32(pos)
            nombre = buscados.get(self.tipo(indice))
            if nombre is not None:
                if nombre in resultado:
                    raise ValueError("clase repetida")
                resultado[nombre] = self.tiene_constructor(indice, self.u32(pos + 24))
        return resultado


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--dexdump", type=Path)
    args = parser.parse_args()

    dexdump = args.dexdump or (DEXDUMP_WINDOWS if DEXDUMP_WINDOWS.is_file()
                              else shutil.which("dexdump"))
    if not dexdump or not Path(dexdump).is_file():
        print("ERROR: no se encontró dexdump.", file=sys.stderr)
        return 2

    buscados = {f"L{nombre.replace('.', '/')};".encode("ascii"): nombre for nombre in REGISTRADORES}
    hallados = {}
    try:
        with zipfile.ZipFile(args.apk) as apk:
            entradas = [f for f in apk.infolist() if re.fullmatch(r"classes[0-9]*\.dex", f.filename)]
            if not entradas or len({f.filename for f in entradas}) != len(entradas):
                print("ERROR: el APK no tiene un conjunto válido de classes*.dex.", file=sys.stderr)
                return 2
            comprobacion = subprocess.run(
                [str(dexdump), "-c", str(args.apk)], stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=60, check=False,
            )
            # Build-tools 36 en Windows puede fallar al mapear un DEX comprimido en el APK.
            # En ese caso verificamos en memoria las sumas de cada DEX y sus tablas.
            fallo_mapeo = (sys.platform == "win32"
                           and b"Failed anonymous mmap" in comprobacion.stderr
                           and any(f.compress_type != zipfile.ZIP_STORED for f in entradas))
            if comprobacion.returncode != 0 and not fallo_mapeo:
                print("ERROR: dexdump no pudo verificar el APK.", file=sys.stderr)
                return 2
            for entrada in entradas:
                definidos = Dex(apk.read(entrada)).registradores(buscados)
                if hallados.keys() & definidos.keys():
                    raise ValueError("clase repetida entre DEX")
                hallados.update(definidos)
    except (OSError, ValueError, IndexError, RuntimeError, struct.error, zipfile.BadZipFile,
            subprocess.SubprocessError, NotImplementedError, zlib.error):
        print("ERROR: no se pudo leer o verificar el APK y todos sus DEX.", file=sys.stderr)
        return 2

    print(f"DEX revisados: {len(entradas)}")
    errores = 0
    for nombre in REGISTRADORES:
        if nombre not in hallados:
            estado = "clase ausente"
        elif not hallados[nombre]:
            estado = "constructor ausente (<init>()V)"
        else:
            print(f"OK {nombre}: <init>()V")
            continue
        errores += 1
        print(f"FALTA {nombre}: {estado}")
    return int(errores != 0)


if __name__ == "__main__":
    sys.exit(main())
