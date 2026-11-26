FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MOTOR_MODELOS_DIR=/modelos

WORKDIR /app

COPY pyproject.toml ./
COPY app ./app
RUN pip install ".[dev]"

# Modelos fijados (ADR-0004): se descargan de opencv_zoo en un commit fijo y se verifican por
# SHA-256; si no coinciden, la imagen no se construye. Viven en la imagen, nunca en el repositorio.
RUN python -m app.modelos --descargar

# Prueba de OpenCV en Linux (CONTRATO-HU-05 v1.2 §3): si la API de OpenCV no funciona con la
# version y los modelos fijados, la construccion falla aqui.
RUN python -m app.autoprueba

COPY . .

# Sin volumenes de escritura: el motor no guarda nada (ADR-0019 §2, ADR-0008).
RUN useradd --create-home --uid 10002 motor && chown -R motor /app
USER motor

EXPOSE 8002

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8002/salud', timeout=2)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002", "--no-access-log"]
