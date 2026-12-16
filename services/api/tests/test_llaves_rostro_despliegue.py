"""D6 y M-20: interfaz local de llaves-rostro.sh con un .env sintético."""

import base64
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import RAIZ_REPO


@pytest.fixture
def bash_local():
    git_bash = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe"
    bash = str(git_bash) if os.name == "nt" and git_bash.is_file() else shutil.which("bash")
    if not bash:
        pytest.fail("Las pruebas locales de despliegue requieren Bash")
    return bash


@pytest.mark.parametrize("estado", ["ausentes", "vacias", "mixtas", "existentes"])
def test_llaves_rostro_se_crean_sin_reemplazarlas(tmp_path, bash_local, estado):
    assert RAIZ_REPO is not None
    script = RAIZ_REPO / "scripts/vps/llaves-rostro.sh"
    assert script.is_file(), "Falta la interfaz scripts/vps/llaves-rostro.sh"
    sandbox = tmp_path / "env sintético"
    nombres = ("SIM_FOTOS_LLAVE", "CAPTURA_LLAVE")
    existentes = {nombre: base64.b64encode(bytes([i]) * 32).decode("ascii")
                 for i, nombre in enumerate(nombres, 1)}
    otras = ["# comentario", "", "VARIABLE_SINTETICA=otra=parte", "CERTBOT_EMAIL="]
    valores = {
        "ausentes": [],
        "vacias": [f"{nombre}=" for nombre in nombres],
        "mixtas": [f"{nombres[0]}={existentes[nombres[0]]}", f"{nombres[1]}="],
        "existentes": [f"{nombre}={existentes[nombre]}" for nombre in nombres],
    }[estado]
    sandbox.write_text("\n".join(otras[:2] + valores + otras[2:]) + "\n", encoding="utf-8")

    def generar():
        resultado = subprocess.run(
            [bash_local, str(script), str(sandbox)], cwd=tmp_path, capture_output=True,
            timeout=30,
        )
        assert resultado.returncode == 0, "El generador de llaves debe salir con 0"
        return resultado.stdout + resultado.stderr

    salida = generar()
    lineas = sandbox.read_text(encoding="utf-8").splitlines()
    assert [linea for linea in lineas if linea.split("=", 1)[0] not in nombres] == otras
    for nombre in nombres:
        entradas = [linea.partition("=")[2] for linea in lineas if linea.startswith(nombre + "=")]
        assert len(entradas) == 1, f"Debe haber exactamente una línea para {nombre}"
        llave = entradas[0].strip("\"'")
        assert len(base64.b64decode(llave, validate=True)) == 32, f"Longitud de {nombre}"
        assert llave.encode() not in salida, f"El generador mostró {nombre}"
        if estado == "existentes" or (estado == "mixtas" and nombre == nombres[0]):
            assert f"{nombre}={existentes[nombre]}" in lineas, f"El generador cambió {nombre}"

    primera_corrida = sandbox.read_bytes()
    salida = generar()
    assert sandbox.read_bytes() == primera_corrida, "Cambió el .env en la segunda corrida"
    for linea in lineas:
        nombre, _, valor = linea.partition("=")
        if nombre in nombres:
            assert valor.strip("\"'").encode() not in salida, f"El generador mostró {nombre}"
