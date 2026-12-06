"""Configuracion por variables de entorno (ADR-0009). Nunca se registra en logs."""

import os
from dataclasses import dataclass
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version


def _version() -> str:
    try:
        return version("movil-buscador-api")
    except PackageNotFoundError:
        return "0.0.0"


PLACA_REGEX_POR_DEFECTO = r"^[A-Z0-9]{3}-[0-9]{3}$"
PLACA_DESCRIPCION_POR_DEFECTO = "ABC-123 (3 letras o números, guion, 3 números)"


def url_migraciones() -> str:
    """Conexion del dueño de las tablas, solo para migraciones y la carga de usuarios (ADR-0005 §1).
    La API en marcha usa DATABASE_URL (rol api_app)."""
    return os.environ.get("MIGRACION_DATABASE_URL", "").strip() or os.environ.get("DATABASE_URL", "")


@dataclass(frozen=True)
class Config:
    database_url: str
    simuladores_url: str
    timeout_salud_s: float
    # Una URL por fuente (ADR-0006 §2, HU-08); si falta, se usa SIMULADORES_URL.
    fuente_placas_url: str
    fuente_requisitorias_url: str
    fuente_galeria_url: str
    fuente_timeout_s: float
    # Sesion y acceso (HU-01, ADR-0003). Valores provisionales del ADR-0011 (PA #18, #19).
    auth_url: str
    auth_apikey: str
    auth_jwt_secreto: str
    jwt_secreto: str
    sesion_inactividad_s: int
    token_acceso_vigencia_s: int
    bloqueo_intentos: int
    bloqueo_duracion_s: int
    timeout_auth_s: float
    # Consulta de placa (HU-03, ADR-0011). Valores provisionales (PA #20).
    placa_formato_regex: str
    placa_formato_descripcion: str
    # Consulta de rostro (HU-05, ADR-0019, ADR-0008). Decision 5: 8 s hacia el motor, sin reintento.
    motor_url: str
    motor_timeout_s: float
    captura_max_bytes: int
    captura_llave: str
    captura_retencion_s: int
    captura_purga_cada_s: int
    version: str


def _url(nombre: str, respaldo: str) -> str:
    valor = os.environ.get(nombre, "").strip()
    return (valor or respaldo).rstrip("/")


def _entero(nombre: str, por_defecto: int) -> int:
    return int(os.environ.get(nombre, "").strip() or por_defecto)


@lru_cache
def obtener_config() -> Config:
    simuladores_url = _url("SIMULADORES_URL", "http://simuladores:8001")
    return Config(
        database_url=os.environ.get("DATABASE_URL", ""),
        simuladores_url=simuladores_url,
        timeout_salud_s=float(os.environ.get("TIMEOUT_SALUD_S", "3")),
        fuente_placas_url=_url("FUENTE_PLACAS_URL", simuladores_url),
        fuente_requisitorias_url=_url("FUENTE_REQUISITORIAS_URL", simuladores_url),
        fuente_galeria_url=_url("FUENTE_GALERIA_URL", simuladores_url),
        fuente_timeout_s=float(os.environ.get("FUENTE_TIMEOUT_S", "").strip() or "3"),
        auth_url=_url("AUTH_URL", "http://auth:9999"),
        auth_apikey=os.environ.get("AUTH_APIKEY", "").strip(),
        auth_jwt_secreto=os.environ.get("AUTH_JWT_SECRETO", ""),
        jwt_secreto=os.environ.get("JWT_SECRETO", ""),
        sesion_inactividad_s=_entero("SESION_INACTIVIDAD_S", 600),
        token_acceso_vigencia_s=_entero("TOKEN_ACCESO_VIGENCIA_S", 900),
        bloqueo_intentos=_entero("BLOQUEO_INTENTOS", 5),
        bloqueo_duracion_s=_entero("BLOQUEO_DURACION_S", 900),
        timeout_auth_s=float(os.environ.get("TIMEOUT_AUTH_S", "").strip() or "5"),
        placa_formato_regex=os.environ.get("PLACA_FORMATO_REGEX", "").strip() or PLACA_REGEX_POR_DEFECTO,
        placa_formato_descripcion=os.environ.get("PLACA_FORMATO_DESCRIPCION", "").strip()
        or PLACA_DESCRIPCION_POR_DEFECTO,
        motor_url=_url("MOTOR_URL", "http://motor:8002"),
        motor_timeout_s=float(os.environ.get("MOTOR_TIMEOUT_S", "").strip() or "8"),
        captura_max_bytes=_entero("CAPTURA_MAX_BYTES", 1_048_576),
        captura_llave=os.environ.get("CAPTURA_LLAVE", "").strip(),
        captura_retencion_s=_entero("CAPTURA_RETENCION_S", 86_400),
        captura_purga_cada_s=_entero("CAPTURA_PURGA_CADA_S", 300),
        version=_version(),
    )
