"""Esperados de Content-Encoding como httpx 0.28.1 (decode + flush), sin red.

Linea: codificacion, cuerpo en hex, y "OK <hex>" o "ERROR". Correr en la imagen de la API en Python.
"""

import gzip
import random
import zlib

from httpx._decoders import DeflateDecoder, GZipDecoder


def httpx_decodifica(clase, datos):
    try:
        d = clase()
        return "OK", (d.decode(datos) + d.flush()).hex()
    except Exception:  # noqa: BLE001 - DecodingError
        return "ERROR", ""


rnd = random.Random(20261202)
claro = b"hola mundo " * 20 + bytes(range(256))
gz = gzip.compress(claro, mtime=0)
gz_nombre = b"\x1f\x8b\x08\x08\x00\x00\x00\x00\x00\xffnombre.txt\x00" + gz[10:]
zl = zlib.compress(claro)
crudo = zlib.compress(claro)[2:-4]
casos = []
for nombre, base in (("gzip", gz), ("gzip", gz_nombre), ("deflate", zl), ("deflate", crudo)):
    for n in range(0, len(base) + 1, 1 if len(base) < 120 else 3):
        casos.append((nombre, base[:n]))
    for _ in range(40):
        b = bytearray(base)
        i = rnd.randrange(len(b))
        b[i] ^= 1 << rnd.randrange(8)
        casos.append((nombre, bytes(b)))
    casos.append((nombre, base + b"cola"))
for nombre in ("gzip", "deflate"):
    for _ in range(40):
        casos.append((nombre, bytes(rnd.randrange(256) for _ in range(rnd.randint(0, 30)))))
    casos += [(nombre, b""), (nombre, b"x"), (nombre, b"no es gzip"), (nombre, b"\x1f"), (nombre, b"\x1f\x8b"),
              (nombre, b"\x1f\x8b\x07"), (nombre, b"\x1f\x8b\x08\xe0"), (nombre, b"\x78"), (nombre, b"\x78\x9c"),
              (nombre, b"\x78\x01"), (nombre, b"\x78\xbb" + b"\x00" * 6)]
for nombre, datos in casos:
    clase = GZipDecoder if nombre == "gzip" else DeflateDecoder
    estado, salida = httpx_decodifica(clase, datos)
    print(nombre, datos.hex(), estado, salida, sep="\t")
