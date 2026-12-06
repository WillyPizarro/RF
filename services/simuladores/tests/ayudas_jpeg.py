"""JPEG sintético generado en tiempo de ejecución, sin bibliotecas de imágenes (CONTRATO-HU-05 §7).

Un JPEG *baseline* en escala de grises, de `ancho` × `alto` píxeles (múltiplos de 8). Cada bloque
de 8×8 es de un gris uniforme elegido al azar con una semilla, así que sale un mosaico de grises:
**no es un rostro** y nunca se versiona. Lleva un segmento COM con una marca única, para que dos
JPEG distintos nunca tengan los mismos bytes y para buscar la marca en claro.

Solo se codifica el coeficiente DC de cada bloque (los AC son 0, con un EOB): con la tabla de
cuantización en 1, un bloque uniforme de valor v tiene DC = 8·(v − 128). Las tablas de Huffman
son la DC de luminancia del Anexo K de la norma y una AC con un solo símbolo (EOB).
"""

from __future__ import annotations

import random
import struct

_DC_BITS = [0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]  # Anexo K.3, DC de luminancia
_DC_VALS = list(range(12))
_AC_BITS = [1] + [0] * 15  # un solo código, de 1 bit: "0"
_AC_VALS = [0x00]          # EOB


def _codigos(bits: list[int], vals: list[int]) -> dict[int, tuple[int, int]]:
    """símbolo → (código, longitud), según el Anexo C."""
    tabla, codigo, k = {}, 0, 0
    for longitud, cuantos in enumerate(bits, start=1):
        for _ in range(cuantos):
            tabla[vals[k]] = (codigo, longitud)
            codigo += 1
            k += 1
        codigo <<= 1
    return tabla


def _segmento(marcador: int, datos: bytes) -> bytes:
    return struct.pack(">HH", 0xFF00 | marcador, len(datos) + 2) + datos


def jpeg_sintetico(semilla: int, marca: str, ancho: int = 64, alto: int = 64) -> bytes:
    assert ancho % 8 == 0 and alto % 8 == 0 and ancho > 0 and alto > 0
    azar = random.Random(semilla)
    dc_tabla, ac_tabla = _codigos(_DC_BITS, _DC_VALS), _codigos(_AC_BITS, _AC_VALS)

    bits_salida: list[int] = []

    def poner(codigo: int, longitud: int) -> None:
        bits_salida.extend((codigo >> (longitud - 1 - i)) & 1 for i in range(longitud))

    anterior = 0
    for _ in range((ancho // 8) * (alto // 8)):
        dc = 8 * (azar.randrange(16, 240) - 128)
        dif, anterior = dc - anterior, dc
        categoria = abs(dif).bit_length()
        poner(*dc_tabla[categoria])
        if categoria:
            poner(dif if dif > 0 else dif + (1 << categoria) - 1, categoria)
        poner(*ac_tabla[0x00])  # EOB
    bits_salida.extend([1] * (-len(bits_salida) % 8))  # relleno con unos

    escaneo = bytearray()
    for i in range(0, len(bits_salida), 8):
        byte = int("".join(map(str, bits_salida[i:i + 8])), 2)
        escaneo.append(byte)
        if byte == 0xFF:
            escaneo.append(0x00)  # relleno de bytes

    def dht(clase_id: int, bits: list[int], vals: list[int]) -> bytes:
        return _segmento(0xC4, bytes([clase_id]) + bytes(bits) + bytes(vals))

    return (b"\xFF\xD8"
            + _segmento(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
            + _segmento(0xFE, marca.encode("ascii"))
            + _segmento(0xDB, b"\x00" + bytes([1] * 64))
            + _segmento(0xC0, struct.pack(">BHHB", 8, alto, ancho, 1) + b"\x01\x11\x00")
            + dht(0x00, _DC_BITS, _DC_VALS)
            + dht(0x10, _AC_BITS, _AC_VALS)
            + _segmento(0xDA, b"\x01\x01\x00\x00\x3F\x00")
            + bytes(escaneo)
            + b"\xFF\xD9")
