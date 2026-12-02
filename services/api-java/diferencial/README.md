# Diferencial contra la API en Python (herramientas propias de DEV-B)

No son la suite del TESTER ni cuentan para el veredicto. Comparan la API en Java con la API en Python de
la imagen `movil-buscador-api:latest`. Todo corre en contenedores propios, sin puertos publicados y sin
el compose ni los volúmenes del proyecto. Solo datos sintéticos.

## 1. Utilidades y fuente de placas (JUnit)

Los esperados salen de Python 3.12 + pydantic 2.14.4, en un contenedor sin red, y quedan en
`src/test/resources/diferencial-*.tsv`. Para regenerarlos, desde la raíz del worktree (Git Bash):

    MSYS_NO_PATHCONV=1 docker run --rm --network none -v "$(pwd -W)/services/api-java/diferencial:/d:ro" \
      --entrypoint python movil-buscador-api:latest /d/genera_utilidades.py \
      > services/api-java/src/test/resources/diferencial-python.tsv
    MSYS_NO_PATHCONV=1 docker run --rm --network none -w /app -v "$(pwd -W)/services/api-java/diferencial:/d:ro" \
      --entrypoint python movil-buscador-api:latest /d/genera_fuente.py \
      > services/api-java/src/test/resources/diferencial-fuente.tsv

Y la prueba, con Maven en un contenedor propio y su propio volumen de `.m2`:

    MSYS_NO_PATHCONV=1 docker run --rm -v devb-m2:/root/.m2 -v "$(pwd -W):/build" \
      -w /build/services/api-java maven:3.10.2-eclipse-temurin-21-noble mvn -B test

## 2. Enrutamiento (`rutas.sh`)

Manda los mismos pedidos raros (caminos, métodos, escapes) a la API en Python (`apipy`, uvicorn sin
migrar) y a la Java (`api`) en la red interna del entorno aislado, y compara estado, código, Allow,
Location y Content-Type. Necesita un `.env` propio fuera del repo (POSTGRES_USER, POSTGRES_PASSWORD,
POSTGRES_DB, AUTH_DB_CLAVE, AUTH_JWT_SECRETO, JWT_SECRETO, CAPTURA_LLAVE, API_APP_CLAVE,
CLAVE_USUARIOS_PRUEBA, DATABASE_URL y MIGRACION_DATABASE_URL), con valores aleatorios que no se imprimen.

    C="docker compose -p devb --env-file <.env propio> -f services/api-java/diferencial/compose-aislado.yml"
    $C --profile py up -d --build api apipy
    MSYS_NO_PATHCONV=1 $C run --rm --no-deps -T -v "$(pwd -W)/services/api-java/diferencial/rutas.sh:/rutas.sh:ro" \
      --entrypoint bash api /rutas.sh
    $C --profile py down
