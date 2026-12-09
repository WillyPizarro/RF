"""Esperados de la foto de referencia (app/revisiones.py, _foto_referencia), sin red.

Para cada cuerpo de GET /personas/{id} (bytes, en hex) da lo que hace Python hasta pedir la foto:
  URL <ruta cruda de httpx en hex>     si llega a pedir la foto
  503 <excepcion>                      si la atrapa `referencia` (FUENTE_NO_DISPONIBLE)
  500 <excepcion>                      si no la atrapa nadie
Y para cada persona_id (texto, en hex UTF-8 con surrogatepass) la ruta de GET /personas/{id}.

Correr en la imagen de la API en Python con --network none (ver README.md).
"""

import json
import random

import httpx

BASE = "http://sim:8001"
ATRAPADAS = (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError)


def desenlace(funcion):
    try:
        return "URL", funcion().hex()
    except ATRAPADAS as exc:
        return "503", type(exc).__name__
    except Exception as exc:  # noqa: BLE001
        return "500", type(exc).__name__


def foto(cuerpo: bytes):
    def paso():
        fotos = json.loads(cuerpo).get("foto_ids") or []
        if not fotos:
            raise ValueError("persona sin fotos")
        return httpx.URL(f"{BASE}/personas/p1/fotos/{fotos[0]}").raw_path
    return desenlace(paso)


def persona(texto: str):
    return desenlace(lambda: httpx.URL(f"{BASE}/personas/{texto}").raw_path)


rnd = random.Random(20261202)
ALFABETO = (
    [chr(c) for c in range(0x20, 0x7F)]
    + ["\t", "\n", "\x00", "\x1f", "\x7f", "\x80", "\xa0", "\xad", "é", "ñ", "ﬁ", "\u3000", "\u2028", "\ufeff",
       "€", "😀", "\U000e0001", "\ud800", "\udfff"]
)
ESPECIALES = ["", ".", "..", "./", "../", "a/../b", "a/./b", "%", "%4", "%41", "%zz", "%2e%2e", "%2F", "?", "#",
              "a?b", "a#b", "a?b#c", "a?b c", "a?b\"<>`{}|'", "?#", "//", "a//b", "/..", "../../..", ".%2e",
              "%%", "a%", "\\..\\", "\x00", " ", "a b", "[::1]", "@", ":", "x" * 300]

textos = list(ESPECIALES)
for _ in range(700):
    textos.append("".join(rnd.choice(ALFABETO) for _ in range(rnd.randint(1, 8))))

cuerpos = []
for t in textos:
    cuerpos.append(json.dumps({"foto_ids": [t]}).encode())
VALORES = [
    "[]", "[1]", "[0]", "[true]", "[false]", "[null]", "[1.5]", "[1e400]", "[-0.0]", "[NaN]", "[Infinity]",
    "[-Infinity]", "[[1, \"a\"]]", "[{\"a\": 1}]", "[{\"a\": \"x'y\"}]", "[[\"it's\"]]", "[[\"a\\\"b'c\"]]",
    "[[\"\\u0000\\n\\t\\\\\"]]", "[[\"\\ud800\"]]", "[[\"\\u00ad\\u00a0\\u2028\"]]", "[123456789012345678901234567890]",
    "[0.1]", "[1e16]", "[1e-5]", "[123.0]", "[[]]", "[{}]", "\"\"", "\"abc\"", "\"a b\"", "0", "1", "1.5",
    "true", "false", "null", "{}", "{\"a\": 1}", "{\"0\": 1}", "[[[[1]]]]",
]
for v in VALORES:
    cuerpos.append(b'{"foto_ids": ' + v.encode() + b"}")
cuerpos += [
    b"", b"null", b"[]", b"[1]", b"\"x\"", b"1", b"{}", b"{\"foto_ids\": []}", b"{\"otra\": [\"a\"]}",
    b"{bad", b"\xef\xbb\xbf{\"foto_ids\": [\"a\"]}", b"\xff\xfe{\x00}\x00", b"{\"foto_ids\": [\"a\"]} x",
    b"{\"foto_ids\": [\"a\"], \"foto_ids\": [\"b\"]}", b"{\"foto_ids\": [1" + b"0" * 4300 + b"]}",
    b"{\"foto_ids\": [1" + b"0" * 4299 + b"]}", b"\x80", b"{\"foto_ids\": [\"\xc3\xa9\"]}",
    b"{\"foto_ids\": [\"\xe9\"]}", b"[" * 20000 + b"]" * 20000, b" {\"foto_ids\": [\"a\"]} \n",
]

for c in cuerpos:
    tipo, valor = foto(c)
    print("F", c.hex(), tipo, valor, sep="\t")
for t in textos:
    tipo, valor = persona(t)
    print("P", t.encode("utf-8", "surrogatepass").hex(), tipo, valor, sep="\t")
