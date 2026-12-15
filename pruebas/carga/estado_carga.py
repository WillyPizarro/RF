"""Estado del compose antes y después de la carga (M-31 B2.4 y B2.6). Solo lectura.

- GET /salud desde el propio contenedor motor: personas, version_galeria, version_modelo y version_umbral
  contra la línea base (20, g-99503df178596f0b, ...).
- GET /v1/salud por el proxy.
- Revisiones pendientes: GET /v1/revisiones como revisor1 (solo cuenta; nunca decide).
- Contenedores: nombre e instante de creación (para ver que ninguno se recreó).
Imprime solo números, versiones y nombres. No imprime la clave.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import requests
import urllib3

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ok = True
    consulta_salud = (
        "from urllib.request import urlopen; "
        "print(urlopen('http://localhost:8002/salud', timeout=10).read().decode())"
    )
    out = subprocess.run(
        ["docker", "exec", "movil-buscador-motor-1", "python", "-c", consulta_salud],
        capture_output=True, text=True, encoding="utf-8", check=True, timeout=30,
    ).stdout
    salud = json.loads(out)
    for k, v in comun.LINEA_BASE_MOTOR.items():
        igual = salud.get(k) == v
        ok &= igual
        print(f"motor/salud {k}: {salud.get(k)} {'(= línea base)' if igual else f'(DISTINTO de la línea base {v})'}")
    print(f"motor/salud estado: {salud.get('estado')}")
    base = comun.url_base()
    r = requests.get(base + comun.SALUD, verify=False, timeout=10)
    print(f"/v1/salud por el proxy: {r.status_code}")
    s = requests.Session()
    s.verify = False
    r = s.post(base + comun.LOGIN, json={"usuario": comun.REVISOR, "clave": comun.clave()}, timeout=10)
    if r.status_code != 200:
        print(f"login {comun.REVISOR}: {r.status_code}; no se reintenta (HU-01)")
        return 1
    cola = s.get(base + comun.COLA, headers={"Authorization": f"Bearer {r.json()['token_acceso']}"}, timeout=10)
    revs = cola.json().get("revisiones", []) if cola.status_code == 200 else None
    print(f"revisiones pendientes: {len(revs) if revs is not None else f'HTTP {cola.status_code}'}"
          + (f" (más antigua creada {revs[0]['creada_en']}, vence {revs[0]['vence_en']})" if revs else ""))
    ps = subprocess.run(["docker", "ps", "--format", "{{.Names}} {{.CreatedAt}} {{.Status}}"],
                        capture_output=True, text=True, check=True).stdout
    print("contenedores:\n" + ps.rstrip())
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
