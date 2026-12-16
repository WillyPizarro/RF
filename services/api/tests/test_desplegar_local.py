"""T1 (M-20): ejecutar desplegar.ps1 con transporte y servicios simulados."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import RAIZ_REPO


LANZADOR = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [Text.Encoding]::UTF8
[Console]::OutputEncoding = [Text.Encoding]::UTF8
function global:ssh {
    $lineas = @($input)
    $llamada = @{ argumentos = @($args); entrada = ($lineas -join "`n") }
    if ($lineas.Count -gt 0) { $llamada.entrada += "`n" }
    $json = ConvertTo-Json -InputObject $llamada -Compress
    [IO.File]::WriteAllText($env:PRUEBA_SSH, $json)
    & $env:PRUEBA_PYTHON $env:PRUEBA_ARNES --ssh
    $global:LASTEXITCODE = $LASTEXITCODE
}
Set-Alias -Name ssh.exe -Value ssh -Scope Global
function global:scp { throw 'M-20 requiere transporte solo por ssh' }
function global:sftp { throw 'M-20 requiere transporte solo por ssh' }
Set-Alias -Name scp.exe -Value scp -Scope Global
Set-Alias -Name sftp.exe -Value sftp -Scope Global
$parametros = @{
    Servidor = 'deploy@203.0.113.10'
    Llave = (Join-Path $PWD 'llave-vacia')
    Carpeta = '/opt/vps-prueba'
    CargarUsuarios = ($env:PRUEBA_CARGA -eq '1')
}
try {
    & (Join-Path $PWD 'desplegar.ps1') 'rama-de-prueba' @parametros
    exit $LASTEXITCODE
} catch {
    [Console]::Error.WriteLine($_.ToString())
    exit 1
}
"""

ENTORNO_BASH = r"""
if [[ -z ${PRUEBA_RAIZ:-} ]]; then
    export PRUEBA_RAIZ=$PWD
fi
export PATH="$PRUEBA_RAIZ/bin:/usr/bin:/bin"
export TMPDIR="$PRUEBA_RAIZ/tmp"
cd() {
    if [[ $1 == /opt/vps-prueba ]]; then
        builtin cd "$PRUEBA_RAIZ"
    else
        builtin cd "$@"
    fi
}
"""

DOCKER = r"""#!/bin/bash
printf 'docker %s\n' "$*" >> "$PRUEBA_RAIZ/traza"
for argumento in "$@"; do
    case "$argumento" in
        run|exec)
            cat >/dev/null
            if [[ $PRUEBA_CERTIFICADO_AUSENTE == 1 && "$*" == *"fullchain.pem"* ]]; then
                exit 1
            fi
            exit 0
            ;;
    esac
done
"""


@pytest.fixture
def despliegue(tmp_path):
    if RAIZ_REPO is None:
        pytest.skip("Ejecutar desde el repositorio")
    powershell = shutil.which("powershell") if os.name == "nt" else shutil.which("pwsh")
    git_bash = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe"
    bash = str(git_bash) if os.name == "nt" and git_bash.is_file() else shutil.which("bash")
    assert powershell and bash, "T1 requiere PowerShell y Bash (Git Bash en Windows)"
    shutil.copyfile(RAIZ_REPO / "scripts/desplegar.ps1", tmp_path / "desplegar.ps1")
    (tmp_path / "ejecutar.ps1").write_text(LANZADOR, encoding="utf-8-sig")
    (tmp_path / "entorno-bash").write_text(ENTORNO_BASH, encoding="utf-8", newline="\n")
    (tmp_path / "llave-vacia").touch()
    for nombre in ("infra", "tmp", "bin"):
        (tmp_path / nombre).mkdir()

    falsos = {
        "docker": DOCKER,
        "git": """#!/bin/bash
printf 'git %s\n' "$*" >> "$PRUEBA_RAIZ/traza"
""",
        "curl": """#!/bin/bash
printf 'curl %s\n' "$*" >> "$PRUEBA_RAIZ/traza"
printf '200'
""",
        "ssh": "#!/bin/bash\nexit 97\n",
        "scp": "#!/bin/bash\nexit 97\n",
        "sftp": "#!/bin/bash\nexit 97\n",
    }
    for nombre, contenido in falsos.items():
        ruta = tmp_path / "bin" / nombre
        ruta.write_text(contenido, encoding="utf-8", newline="\n")
        ruta.chmod(0o755)

    def correr(*, dominio=True, correo=True, cargar=False, ssh_vacio=False):
        lineas = ["AUTH_ADMIN_CLAVE=credencial-sintetica"]
        if dominio:
            lineas.append("DOMINIO=203.0.113.10")
        if correo:
            lineas.append("CERTBOT_EMAIL=certificado@example.test")
        (tmp_path / "infra/.env").write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
        variables = {
            "PRUEBA_BASH": bash,
            "PRUEBA_PYTHON": sys.executable,
            "PRUEBA_ARNES": str(Path(__file__).resolve()),
            "PRUEBA_SSH": str(tmp_path / "ssh.json"),
            "PRUEBA_CARGA": str(int(cargar)),
            "PRUEBA_SSH_VACIO": str(int(ssh_vacio)),
            "PRUEBA_CERTIFICADO_AUSENTE": str(int(not correo)),
        }
        resultado = subprocess.run(
            [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", str(tmp_path / "ejecutar.ps1")],
            cwd=tmp_path, env=os.environ | variables, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=35,
        )
        diario = tmp_path / "traza"
        traza = diario.read_text(encoding="utf-8").splitlines() if diario.is_file() else []
        assert (tmp_path / "ssh.json").is_file(), resultado.stdout + resultado.stderr
        return resultado, traza

    return correr


def _ssh_falso():
    llamada = json.loads(Path(os.environ["PRUEBA_SSH"]).read_text(encoding="utf-8"))
    argumentos = llamada["argumentos"]
    if "deploy@203.0.113.10" not in argumentos:
        return 98
    if os.environ["PRUEBA_SSH_VACIO"] == "1":
        return 0
    inicio = argumentos.index("deploy@203.0.113.10") + 1
    comando = " ".join(argumentos[inicio:])
    entorno = os.environ | {"BASH_ENV": "./entorno-bash"}
    resultado = subprocess.run(
        [entorno["PRUEBA_BASH"], "-c", comando], input=llamada["entrada"].encode(),
        env=entorno, timeout=24,
    )
    return resultado.returncode


def test_certbot_registra_sin_correo_si_falta_la_linea(despliegue):
    resultado, traza = despliegue(correo=False, cargar=True)
    assert any(" cargar-usuarios" in linea for linea in traza)
    assert any("--register-unsafely-without-email" in linea for linea in traza), (
        resultado.stdout + resultado.stderr
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


def test_falta_dominio_es_un_error_explicito(despliegue):
    resultado, traza = despliegue(dominio=False)
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode != 0, salida
    assert "Falta DOMINIO en infra/.env" in salida
    assert "Despliegue terminado" not in salida
    assert not any("/v1/salud" in linea for linea in traza)


@pytest.mark.parametrize("cargar", [False, True], ids=["sin-cargar-usuarios", "con-cargar-usuarios"])
def test_docker_puede_consumir_stdin_sin_cortar_el_despliegue(despliegue, cargar):
    resultado, traza = despliegue(cargar=cargar)
    assert any(" migrar" in linea for linea in traza), resultado.stdout + resultado.stderr
    assert any(" cargar-usuarios" in linea for linea in traza) == cargar
    assert any("/v1/salud" in linea for linea in traza), "El remoto no llegó a comprobar la salud"
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert "Despliegue terminado" in resultado.stdout


def test_ssh_exitoso_sin_ejecutar_el_remoto_no_es_un_despliegue(despliegue):
    resultado, traza = despliegue(ssh_vacio=True)
    assert not traza
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode != 0, salida
    assert "Despliegue terminado" not in salida


if __name__ == "__main__" and sys.argv[1:] == ["--ssh"]:
    sys.exit(_ssh_falso())
