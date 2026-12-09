"""CONTRATO-API-JAVA v1.11 §4.3 N10 (V27): margen de 5 s solo en `iat` y `nbf`; `exp` sin margen.

Solo con `--api-java`: contra Python se omite, porque V27 es una diferencia admitida (Python de
`main` rechaza `iat > ahora` sin margen).

Cómo (ENCARGO-API-JAVA M-16):
- La sesión es real: login de `agente1` por la red interna, así que `sid` y `sub` son válidos.
- Del token de acceso real se toma la cabecera y la carga, se cambia solo `iat`, `nbf` o `exp`, y
  la prueba lo vuelve a firmar (HS256) con `JWT_SECRETO`, el secreto que ya lee el arnés de
  `infra/.env`. El secreto no se imprime ni aparece en ningún mensaje.
- Control positivo: el mismo token re-firmado sin cambios da 200. Si no, la firma de la prueba no
  es la de la API y un 401 no probaría nada.
- Se pide `GET /v1/me` (necesita sesión). "Ahora" es el reloj del anfitrión; los márgenes
  (3 s y 10 s frente a 5 s) dejan lugar al desfase medido con la VM (menos de 1 s, §6.4 del
  informe TESTER-API-JAVA).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

import pytest

from ayudas_hu01 import RUTA_ME
from red_interna import leer_env

pytestmark = pytest.mark.skipif(
    "not config.getoption('--api-java')",
    reason="N10 solo con --api-java: V27 es una diferencia admitida de Java (contra Python se omite)",
)


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).decode("ascii").rstrip("=")


def _dec(parte: str) -> dict:
    return json.loads(base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)))


def _firmar(cabecera: dict, carga: dict, secreto: str) -> str:
    """JWT HS256 firmado por la prueba. No imprime ni devuelve el secreto."""
    assert cabecera.get("alg") == "HS256", f"el token de la API no es HS256: alg={cabecera.get('alg')!r}"
    h = _b64(json.dumps(cabecera, separators=(",", ":")).encode())
    c = _b64(json.dumps(carga, separators=(",", ":")).encode())
    firma = hmac.new(secreto.encode("utf-8"), f"{h}.{c}".encode("ascii"), hashlib.sha256).digest()
    return f"{h}.{c}.{_b64(firma)}"


@pytest.fixture
def sesion_real(config_defecto):
    """(sistema, cabecera, carga, secreto) a partir de un login real de agente1."""
    s = config_defecto
    secreto = leer_env(s.env_actual).get("JWT_SECRETO")
    if not secreto:
        pytest.fail("JWT_SECRETO no está en infra/.env: N10 firma con el secreto que lee el arnés")
    tok = s.token("agente1")
    partes = tok.split(".")
    assert len(partes) == 3, "el token de acceso no tiene forma de JWT"
    cabecera, carga = _dec(partes[0]), _dec(partes[1])
    for k in ("sub", "sid", "iat", "exp"):
        assert k in carga, f"el token de acceso no trae {k!r}: claims {sorted(carga)}"
    return s, cabecera, carga, secreto


def _me(s, cabecera, carga, secreto, **cambios):
    nueva = dict(carga)
    nueva.update(cambios)
    return s.pedir("GET", RUTA_ME, token=_firmar(cabecera, nueva, secreto))


def _es_401_no_autenticado(r) -> list[str]:
    problemas = []
    if r.estado != 401:
        problemas.append(f"estado {r.estado}, se esperaba 401")
    else:
        try:
            cuerpo = r.json()
        except ValueError:
            cuerpo = None
        if not isinstance(cuerpo, dict) or cuerpo.get("codigo") != "NO_AUTENTICADO":
            codigo = cuerpo.get("codigo") if isinstance(cuerpo, dict) else None
            problemas.append(f"codigo {codigo!r}, se esperaba 'NO_AUTENTICADO'")
    return problemas


def test_control_positivo_firma_de_la_prueba(sesion_real):
    """Control: el token real re-firmado por la prueba sin cambios → 200."""
    s, cab, carga, secreto = sesion_real
    r = _me(s, cab, carga, secreto)
    assert r.estado == 200, f"el token re-firmado sin cambios dio {r.estado}: la firma de la prueba no es la de la API"


@pytest.mark.parametrize("claim,adelanto_s,esperado", [
    ("iat", 3, 200),
    ("iat", 10, 401),
    ("nbf", 3, 200),
    ("nbf", 10, 401),
])
def test_margen_iat_nbf(sesion_real, claim, adelanto_s, esperado):
    """V27: `iat`/`nbf` = ahora + 3 s → 200; = ahora + 10 s → 401 NO_AUTENTICADO."""
    s, cab, carga, secreto = sesion_real
    r = _me(s, cab, carga, secreto, **{claim: int(time.time()) + adelanto_s})
    if esperado == 200:
        assert r.estado == 200, f"{claim} = ahora + {adelanto_s} s dio {r.estado}, se esperaba 200 (margen de 5 s)"
    else:
        assert _es_401_no_autenticado(r) == [], f"{claim} = ahora + {adelanto_s} s"


def test_exp_sin_margen(sesion_real):
    """V27: `exp` sin margen: `exp` = ahora − 1 s → 401 NO_AUTENTICADO."""
    s, cab, carga, secreto = sesion_real
    r = _me(s, cab, carga, secreto, exp=int(time.time()) - 1)
    assert _es_401_no_autenticado(r) == [], "exp = ahora - 1 s"
